"""scripts/revision.py: the logic of the card review app (no network, no PDF)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import revision as rv  # noqa: E402


def test_fragments_split_on_cuts_and_editor_notes():
    legal = (
        "1. Los alumnos deberán pertenecer a familias [...] b) otra condición bastante larga. "
        "[Nota: x] g. Familia numerosa con renta"
    )
    assert rv.fragments(legal) == [
        "1. Los alumnos deberán pertenecer a familias",
        "b) otra condición bastante larga",
        "g. Familia numerosa con renta",
    ]


def test_a_fragment_is_found_across_line_breaks_hyphenation_and_quotes():
    pdf_text = rv.clean_pdf_text('Tener plaza de comedor es-\ncolar en centro\n"debidamente" autorizado.')
    (m,) = rv.find(pdf_text, "Tener plaza de comedor escolar en centro «debidamente» autorizado")
    assert m.span is not None
    assert "<mark" in rv.highlight_html(pdf_text, [m])


def test_a_fragment_that_is_not_there_is_reported_with_the_closest_passage():
    (m,) = rv.find("la renta per cápita inferior a 8.400 euros", "renta per cápita inferior a 10.000 euros")
    assert m.span is None
    assert "parecido" in rv.closest(m.fragment, "la renta per cápita inferior a 8.400 euros")


def test_the_page_is_the_one_with_the_text_or_else_the_cited_article():
    pages = [
        "Artículo 1 Objeto",
        "Artículo 5 Requisitos: tener plaza de comedor escolar en centro autorizado",
        "x",
    ]
    assert rv.best_page(pages, "tener plaza de comedor escolar en centro autorizado") == 1
    assert (
        rv.best_page(
            ["Artículo 1", "z", "Artículo 6 Beneficiarios"], "nada de esto aparece aquí", "bocm-x-art-6"
        )
        == 2
    )
    assert rv.pages_with(["primera mitad de un", "fragmento partido"], "mitad de un fragmento partido") == [0]


def test_verdicts_are_stored_and_close_a_card(tmp_path):
    card = {"id": "g", "reviewed": False, "requirements": [{"id": "a"}, {"id": "b"}]}
    store = tmp_path / "revision.yaml"
    assert rv.card_status(card, rv.load_verdicts(store)) == "pendiente"
    rv.save_verdict("g", "a", {"veredicto": "ok"}, store)
    assert rv.card_status(card, rv.load_verdicts(store)) == "en curso"
    rv.save_verdict("g", "b", {"veredicto": "problema", "nota": "falta el paro"}, store)
    assert rv.card_status(card, rv.load_verdicts(store)) == "problema"
    rv.save_verdict("g", "b", {"veredicto": "ok"}, store)
    assert rv.card_status(card, rv.load_verdicts(store)) == "lista"


def test_mark_reviewed_only_touches_the_reviewed_line(tmp_path):
    path = tmp_path / "g.yaml"
    path.write_text("id: g\n# nota\nreviewed: false   # falta revisión\nrequirements: []\n", encoding="utf-8")
    rv.mark_reviewed(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "id: g" and lines[1] == "# nota" and lines[2].startswith("reviewed: true")
    assert lines[3] == "requirements: []"


def test_card_comments_are_blocks():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "g.yaml"
        p.write_text(
            "id: g\nreviewed: false  # pendiente\n# una nota\n# que sigue\nrequirements: []\n# otra\n"
        )
        assert rv.card_comments(p) == ["pendiente", "una nota que sigue", "otra"]


def test_every_card_field_used_by_an_oracle_is_in_the_vocabulary():
    vocab = rv.field_vocabulary()
    assert "employment.status" in vocab and "household.minors" in vocab
    for p in rv.card_paths():
        for r in rv.load_card(p)["requirements"]:
            if r.get("field"):
                assert r["field"] in vocab, (p.name, r["field"])


def test_the_assisted_review_covers_every_requirement():
    ai = rv.load_ai_review()
    for p in rv.card_paths():
        card = rv.load_card(p)
        for r in card["requirements"]:
            entry = ai.get(card["id"], {}).get(r["id"])
            assert entry and entry["estado"] in ("ok", "corregido", "duda"), (card["id"], r["id"])
