"""Revisión humana de las fichas, requisito a requisito, con la fuente al lado.

    uv run --group review streamlit run scripts/revisar_fichas.py

Para cada requisito enseña lo que dice la ficha (texto legal, texto llano, oráculo) junto a la
fuente que cita: el artículo del BOE (API de datos abiertos) o la página del PDF del BOCM, con
los fragmentos del texto legal resaltados. El veredicto se guarda en docs/revision_humana.yaml;
cuando todos los requisitos de una ficha están bien, un botón pone `reviewed: true` en la ficha.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import httpx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import revision as rv  # noqa: E402

importlib.reload(rv)  # Streamlit only reloads this script; pick up edits to revision.py too
from fetch_boe import fetch_block  # noqa: E402

st.set_page_config(page_title="Revisión de fichas", layout="wide")
st.markdown(
    """<style>
    mark {background:#ffe066; padding:0 2px; border-radius:2px}
    .fuente {height:620px; overflow-y:auto; padding:0.8em 1em; border:1px solid #ddd; border-radius:6px;
             font-size:0.92em; line-height:1.5; background:rgba(127,127,127,0.04)}
    .legal {border-left:4px solid #ffe066; padding:0.4em 0.8em; font-size:0.95em}
    .llano {border-left:4px solid #74c0fc; padding:0.4em 0.8em; font-size:0.95em}
    </style>""",
    unsafe_allow_html=True,
)

ICON = {"revisada": "✅", "lista": "🟢", "problema": "🔴", "en curso": "🟡", "pendiente": "⚪"}


# --------------------------------------------------------------------------- cached sources


@st.cache_data(show_spinner="Pidiendo el artículo al BOE…")
def boe_text(boe_id: str, block: str) -> tuple[str, str]:
    return fetch_block(boe_id, block)


def pdf_path(url: str) -> Path:
    return rv.PDF_CACHE / url.rsplit("/", 1)[-1]


@st.cache_data(show_spinner="Leyendo el PDF…")
def pdf_pages(path: str, mtime: float) -> list[str]:
    import pymupdf as fitz

    with fitz.open(path) as doc:
        return [rv.clean_pdf_text(p.get_text()) for p in doc]


@st.cache_data(show_spinner=False)
def pdf_png(path: str, page: int, legal_text: str, mtime: float) -> bytes:
    """The page as an image, with the legal_text fragments highlighted."""
    import pymupdf as fitz

    with fitz.open(path) as doc:
        p = doc[page]
        for frag in rv.fragments(legal_text):
            words = frag.split()
            # windows of 6 words survive line breaks; none shorter, or a lone word lights up everywhere
            for i in sorted({min(i, max(0, len(words) - 6)) for i in range(0, len(words), 5)}):
                chunk = " ".join(words[i : i + 6])
                for rect in p.search_for(chunk):
                    p.add_highlight_annot(rect)
        return p.get_pixmap(dpi=120).tobytes("png")


@st.cache_data(show_spinner=False, ttl=3600)
def url_status(url: str) -> str:
    try:
        r = httpx.get(url, follow_redirects=True, timeout=15, headers={"User-Agent": "revision-fichas"})
        return str(r.status_code)
    except httpx.HTTPError as e:
        return type(e).__name__


@st.cache_data(show_spinner="Aplicando el oráculo a las 30 personas…")
def oracle_counts(path: str, req_id: str, mtime: float) -> dict[str, int]:
    return rv.oracle_counts(Path(path), req_id)


# --------------------------------------------------------------------------- sidebar

sources = rv.load_sources()
verdicts = rv.load_verdicts()
paths = rv.card_paths()
cards = {p: rv.load_card(p) for p in paths}
status = {p: rv.card_status(c, verdicts) for p, c in cards.items()}

with st.sidebar:
    st.header("Fichas")
    done = sum(s in ("revisada", "lista") for s in status.values())
    st.progress(done / len(paths), text=f"{done} de {len(paths)} listas o revisadas")
    path = st.radio(
        "Ficha",
        paths,
        format_func=lambda p: f"{ICON[status[p]]} {cards[p]['id']}",
        label_visibility="collapsed",
    )
    st.caption(" · ".join(f"{v} {k}" for k, v in ICON.items()))

card = cards[path]
reqs = card["requirements"]
mine = verdicts.get(card["id"], {})

# --------------------------------------------------------------------------- card header

st.title(card["name"])
st.caption(f"`{path.relative_to(rv.ROOT)}` · {ICON[status[path]]} {status[path]}")

code = url_status(card["official_url"])
if code == "200":
    st.markdown(f"Página oficial: [{card['official_url']}]({card['official_url']}) ✅")
else:
    st.error(
        f"La página oficial no responde ({code}): {card['official_url']}. Hay que actualizar `official_url`."
    )

notes = rv.card_comments(path)
if notes:
    st.info(
        "**Simplificaciones anotadas en la ficha** (el oráculo puede apartarse de la ley solo en esto):\n\n"
        + "\n".join(f"- {n}" for n in notes)
    )

req = reqs[
    st.radio(
        "Requisito",
        range(len(reqs)),
        horizontal=True,
        format_func=lambda i: (
            {"ok": "✅", "problema": "🔴"}.get(mine.get(reqs[i]["id"], {}).get("veredicto"), "⚪")
            + " "
            + reqs[i]["id"]
        ),
    )
]
src = sources.get(req["citation"], {})

ai = rv.load_ai_review()
ai_card = ai.get("_ficha", {}).get(card["id"])
ai_req = ai.get(card["id"], {}).get(req["id"], {})
if ai_card:
    st.warning(f"**Revisión asistida, ficha:** {ai_card}")
if ai_req:
    show = {"ok": st.success, "corregido": st.warning, "duda": st.error}.get(ai_req.get("estado"), st.info)
    show(
        f"**Revisión asistida (Claude): {ai_req.get('estado')}.** {ai_req.get('nota', '')}  \n"
        "Compruébalo con la fuente: tu veredicto, abajo, es el que cuenta."
    )

# --------------------------------------------------------------------------- source text

text, html_src, page_img, where = None, None, None, ""
boe = src.get("boe")
if boe:
    try:
        text, date = boe_text(boe["id"], boe["block"])
        where = f"BOE {boe['id']}, bloque {boe['block']}, versión {date}"
    except httpx.HTTPError as e:
        st.error(f"No se pudo pedir el artículo al BOE: {e}")
elif src.get("url", "").lower().endswith(".pdf"):
    pdf = pdf_path(src["url"])
    if not pdf.exists():
        st.warning(f"El PDF de esta fuente no está descargado: {src['url']}")
        if st.button("Descargar el PDF del BOCM"):
            with st.spinner("Descargando…"):
                r = httpx.get(src["url"], follow_redirects=True, timeout=60)
            if r.status_code == 200 and r.content.startswith(b"%PDF"):
                pdf.parent.mkdir(parents=True, exist_ok=True)
                pdf.write_bytes(r.content)
                st.rerun()
            st.error(f"No es un PDF (HTTP {r.status_code}). Ábrelo a mano: {src['url']}")
    else:
        mtime = pdf.stat().st_mtime
        pages = pdf_pages(str(pdf), mtime)
        guess = rv.best_page(pages, req["legal_text"], req["citation"])
        page = (
            st.number_input(
                f"Página del PDF (1–{len(pages)}; sugerida {guess + 1})",
                1,
                len(pages),
                guess + 1,
                key=f"page-{card['id']}-{req['id']}",
            )
            - 1
        )
        text = pages[page]
        page_img = pdf_png(str(pdf), page, req["legal_text"], mtime)
        where = f"{pdf.name}, página {page + 1}"

matches = rv.find(text, req["legal_text"]) if text is not None else []
# PDF: a fragment that is not on this page may be on another one (or across a page break).
elsewhere = {m.fragment: rv.pages_with(pages, m.fragment) for m in matches if not m.span} if page_img else {}
literal_ok = bool(matches) and all(m.span or elsewhere.get(m.fragment) for m in matches)

# --------------------------------------------------------------------------- layout

left, right = st.columns([1, 1.25], gap="large")

with left:
    st.subheader("Lo que dice la ficha")
    st.markdown("**Texto legal** (debe estar tal cual en la fuente)")
    st.markdown(f'<div class="legal">{req["legal_text"]}</div>', unsafe_allow_html=True)
    if matches:
        for m in matches:
            if m.span:
                st.markdown(f"✅ literal: «{m.fragment[:90]}…»")
            elif elsewhere.get(m.fragment):
                where_else = ", ".join(str(i + 1) for i in elsewhere[m.fragment])
                st.markdown(f"✅ literal en la página {where_else}: «{m.fragment[:90]}…»")
            else:
                st.markdown(f"❌ **no está literal**: «{m.fragment[:90]}…»  \n{rv.closest(m.fragment, text)}")
    st.markdown("**Texto llano** (lo que lee la persona: ¿dice lo mismo, sin quitar ni añadir condiciones?)")
    st.markdown(f'<div class="llano">{req["plain_text"]}</div>', unsafe_allow_html=True)
    if req.get("changeable"):
        st.markdown(f"**Cambiable** → {req.get('how_to_change')}")
    else:
        st.markdown("**No cambiable** (no sale en *Casi*)")

    st.markdown("**Oráculo** (calcula la respuesta correcta en la evaluación)")
    st.code(req.get("oracle") or "(sin oráculo: siempre «falta dato»)", language="python")
    vocab = rv.field_vocabulary()
    fields = sorted({f for f in vocab if f in (req.get("oracle") or "")}, key=len, reverse=True)
    if fields:
        st.markdown("\n".join(f"- `{f}`: {vocab[f]}" for f in fields))
    if req.get("oracle"):
        c = oracle_counts(str(path), req["id"], path.stat().st_mtime)
        st.caption(
            f"En las 30 personas sintéticas: {c['yes']} cumplen · {c['no']} no · {c['unknown']} sin dato"
        )

    st.divider()
    st.subheader("Veredicto")
    prev = mine.get(req["id"], {})
    key = f"{card['id']}-{req['id']}"
    checks = [
        st.checkbox(
            "El texto legal está tal cual en la fuente", prev.get("literal", literal_ok), key=f"l-{key}"
        ),
        st.checkbox("El texto llano dice lo mismo que la ley", prev.get("llano", False), key=f"p-{key}"),
        st.checkbox(
            "El oráculo sigue la ley (o una simplificación anotada)",
            prev.get("oraculo", False),
            key=f"o-{key}",
        ),
    ]
    note = st.text_area("Nota (qué está mal y cómo arreglarlo)", prev.get("nota", ""), key=f"n-{key}")
    a, b = st.columns(2)
    if a.button("✅ Bien", disabled=not all(checks), use_container_width=True, key=f"ok-{key}"):
        rv.save_verdict(
            card["id"],
            req["id"],
            {"veredicto": "ok", "literal": True, "llano": True, "oraculo": True, "nota": note},
        )
        st.rerun()
    if b.button("🔴 Hay un problema", disabled=not note.strip(), use_container_width=True, key=f"ko-{key}"):
        rv.save_verdict(
            card["id"],
            req["id"],
            {
                "veredicto": "problema",
                "literal": checks[0],
                "llano": checks[1],
                "oraculo": checks[2],
                "nota": note,
            },
        )
        st.rerun()
    if prev:
        st.caption(f"Guardado: {prev.get('veredicto')} ({prev.get('fecha')})")

with right:
    st.subheader("Lo que dice la fuente")
    st.caption(f"`{req['citation']}` · {where} · [abrir original]({src.get('url', '')})")
    if page_img is not None:
        tab_img, tab_txt = st.tabs(["Página", "Texto de la página"])
        tab_img.image(page_img, use_container_width=True)
        tab_txt.markdown(
            f'<div class="fuente">{rv.highlight_html(text, matches)}</div>', unsafe_allow_html=True
        )
    elif text is not None:
        st.markdown(f'<div class="fuente">{rv.highlight_html(text, matches)}</div>', unsafe_allow_html=True)

# --------------------------------------------------------------------------- close the card

st.divider()
if card.get("reviewed"):
    st.success("Esta ficha ya está marcada como revisada (`reviewed: true`).")
elif status[path] == "lista":
    if st.button("Marcar la ficha como revisada (`reviewed: true`)", type="primary"):
        rv.mark_reviewed(path)
        st.rerun()
else:
    left_to_do = [r["id"] for r in reqs if mine.get(r["id"], {}).get("veredicto") != "ok"]
    st.caption(
        "Para marcar la ficha como revisada, todos sus requisitos tienen que estar ✅. Faltan: "
        + ", ".join(left_to_do)
    )
