"""Web state reducer and HTML pieces."""

from __future__ import annotations

from asesor.contracts import (
    ErrorEvent,
    Fact,
    FactsEvent,
    FactSheet,
    Jurisdiction,
    MessageEvent,
    QuestionEvent,
    ReportEvent,
    ReportGrant,
    ReportMark,
    StatusEvent,
)
from web import render
from web.state import WELCOME, Chat, add_fact, apply, edit_fact


def rmark(mark, plain="Requisito", how=None, citation="boe-x"):
    return ReportMark(
        requirement_id=plain, plain_text=plain, legal_text="Texto legal", mark=mark,
        explanation="porque sí", citation=citation, how_to_change=how,
    )  # fmt: skip


def rgrant(section, marks, window="permanent", url="https://www.sepe.es/", j=None):
    return ReportGrant(
        grant_id="g", name="Ayuda <b>X</b>", jurisdiction=j or Jurisdiction(level="estatal"),
        section=section, window=window, official_url=url, marks=marks,
    )  # fmt: skip


# -- state -------------------------------------------------------------------------------


def test_chat_starts_with_welcome_and_folds_events():
    chat = Chat()
    assert chat.messages[0]["text"] == WELCOME
    chat.say("me echaron")
    apply(chat, StatusEvent(phase="interview"))
    apply(
        chat,
        FactsEvent(
            sheet=FactSheet(municipality="Madrid", facts=[Fact(id="f1", text="Despedida", origin="citizen")])
        ),
    )
    apply(chat, QuestionEvent(text="¿Paro?", options=["Sí", "No sé"], n=1, budget=10))
    assert chat.question and chat.question.options == ["Sí", "No sé"]
    assert (chat.asked, chat.budget, chat.phase) == (1, 10, "interview")
    assert [m["role"] for m in chat.messages] == ["assistant", "citizen", "assistant"]
    assert chat.sheet.facts[0].text == "Despedida"

    chat.say("No sé")
    assert chat.question is None
    apply(chat, ReportEvent(grants=[]))
    apply(chat, StatusEvent(phase="done"))
    assert chat.report is not None and chat.phase == "done"


def test_streamed_message_pieces_join_and_errors_show():
    chat = Chat()
    apply(chat, MessageEvent(role="assistant", text="Hola, ", id="m1"))
    apply(chat, MessageEvent(role="assistant", text="¿qué tal?", id="m1"))
    assert chat.messages[-1]["text"] == "Hola, ¿qué tal?"
    apply(chat, ErrorEvent(code="x", message="Algo falló"))
    assert chat.error == "Algo falló"


def test_fact_editing_marks_origin_and_keeps_ids_unique():
    sheet = FactSheet(
        facts=[Fact(id="f1", text="a", origin="citizen"), Fact(id="e3", text="b", origin="edited")]
    )
    assert edit_fact(sheet, "f1", "a").facts[0].origin == "citizen"  # unchanged text
    assert edit_fact(sheet, "f1", "otra").facts[0] == Fact(id="f1", text="otra", origin="edited")
    assert [f.id for f in edit_fact(sheet, "f1", "  ").facts] == ["e3"]
    added = add_fact(sheet, "nuevo")
    assert added.facts[-1].id == "e4" and added.facts[-1].origin == "edited"
    assert add_fact(sheet, "   ") is sheet
    assert len(sheet.facts) == 2  # never mutated


# -- render ------------------------------------------------------------------------------


def test_backend_text_is_escaped_and_bad_links_dropped():
    html = render.chat([{"role": "citizen", "text": "<script>alert(1)</script>", "id": "c"}])
    assert "<script>" not in html and "&lt;script&gt;" in html
    card = render.grant_card(rgrant("puedes", [rmark("yes")], url="javascript:alert(1)"))
    assert "javascript:" not in card and "Ayuda &lt;b&gt;X&lt;/b&gt;" in card


def test_fact_label_escapes_markdown_and_flags_edits():
    assert render.fact_label(Fact(id="f1", text="cobro *en negro* [x]", origin="citizen")) == (
        "cobro \\*en negro\\* \\[x\\]"
    )
    assert render.fact_label(Fact(id="e1", text="Tengo 40", origin="edited")) == "Tengo 40 · editado"


def test_podrias_lists_what_is_missing():
    card = render.grant_card(
        rgrant("podrias", [rmark("yes", "Edad"), rmark("unknown", "Patrimonio", citation=None)])
    )
    assert "Falta saber: <strong>Patrimonio</strong>" in card
    assert "aa-unk" in card and "aa-yes" in card


def test_casi_says_how_to_change_and_closed_window_is_flagged():
    j = Jurisdiction(level="ccaa", region="Comunidad de Madrid")
    card = render.grant_card(
        rgrant("casi", [rmark("no", "Empadronada", how="Empadrónate")], window="closed", j=j),
        {"boe-x": "https://www.boe.es/x"},
    )
    assert "Cómo cambiarlo: Empadrónate" in card
    assert "Plazo cerrado · Comunidad de Madrid" in card
    assert 'href="https://www.boe.es/x"' in card


def test_rag_citations_read_as_law_and_article():
    """Review of 29/11: the «Fuente» line showed the retriever's ids («grant|doc:Artículo10:1»)."""
    sources = {
        "doc:boe-ley-19-2021-imv": (
            "BOE-A-2021-21007|Ley 19/2021, por la que se establece el ingreso mínimo vital"
        )
    }
    assert render.cite("es-inss-ingreso-minimo-vital|boe-ley-19-2021-imv:Artículo10:1", sources) == (
        "Ley 19/2021, art. 10",
        "https://www.boe.es/buscar/act.php?id=BOE-A-2021-21007#a10",
    )
    assert render.cite("x|boe-ley-19-2021-imv:AnexoI:2", sources)[0] == "Ley 19/2021, anexo I"
    marks = [
        rmark("yes", "A", citation="g|boe-ley-19-2021-imv:Artículo10:1"),
        rmark("yes", "B", citation="g|boe-ley-19-2021-imv:Artículo10:2"),
    ]
    card = render.grant_card(rgrant("puedes", marks), sources)
    assert card.count("Ley 19/2021, art. 10") == 1 and "|" not in card.split("Fuente:")[1]


def test_requirement_detail_and_badges():
    detail = render.requirement_detail(rmark("no", "Inscrita", how="Apúntate"), {})
    assert "Lo que dice la ley" in detail and "Apúntate" in detail and "porque sí" in detail
    assert (
        render.jurisdiction_badge(Jurisdiction(level="municipal", city="Madrid")) == "Ayuntamiento de Madrid"
    )
    assert "En mantenimiento" in render.header(False) and "Asistente disponible" in render.header(True)
    demo = render.header(True, demo=True)
    assert "Demo con respuestas simuladas" in demo and "Asistente disponible" not in demo


def test_chat_bar_says_when_the_interview_is_over_and_catalog_line():
    assert "pregunta 2 de 10" in render.chat_bar("manual", None, 2, 10, True)
    assert "Entrevista completada en 2 preguntas" in render.chat_bar("manual", None, 2, 10, True, done=True)
    assert "pregunta" not in render.chat_bar("manual", None, 0, 10, True, done=True)
    line = render.catalog({"catalog": {"grants": 3, "as_of": "2026-11-27"}})
    assert "3 ayudas en el catálogo · texto legal a 27/11/2026" in line
    assert render.catalog({}) == "" and render.catalog({"catalog": {"grants": 0}}) == ""
