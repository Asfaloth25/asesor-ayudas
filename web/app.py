"""Landing + live demo in one page (W7), after docs/mockup/project/Main.dc.html.

    uv run --group web streamlit run web/app.py

The page only talks HTTP to a backend from web/backends.json (interface 6-7), so it runs off
the DGX. Streams are consumed at the end of the script run, updating placeholders as events
arrive, then the page reruns to show the widgets; any click during a stream ("Tomar el
control") interrupts it, which is how the automatic interview hands over to the visitor.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402
import yaml  # noqa: E402

from asesor.contracts import FactSheet  # noqa: E402
from web import client as wc  # noqa: E402  (module lookup so tests can swap the client)
from web import render  # noqa: E402
from web.backends import Backend, label, load_backends, poll  # noqa: E402
from web.state import Chat, add_fact, apply, edit_fact  # noqa: E402

st.set_page_config(page_title="Asesor de ayudas — Madrid", page_icon="⚖️", layout="wide")
ss = st.session_state


# -- data from outside -------------------------------------------------------------------


@st.cache_data(ttl=30, show_spinner=False)
def health_of(backends: tuple[Backend, ...]) -> dict[str, dict]:
    return poll(list(backends), client_for=wc.BackendClient)


@st.cache_data(ttl=300, show_spinner=False)
def presets_of(url: str) -> list[dict]:
    return wc.BackendClient(url).presets()


@st.cache_resource
def sources() -> dict[str, str]:
    """Citation id -> official URL (sources.yaml), plus `doc:<id>` -> "BOE-ID|title" for the RAG
    documents (corpus.yaml), so a retrieved fragment reads «Ley 19/2021, art. 10» (render.cite)."""
    out: dict[str, str] = {}
    try:
        rows = yaml.safe_load((ROOT / "data" / "corpus" / "sources.yaml").read_text(encoding="utf-8"))
        out |= {r["id"]: r["url"] for r in rows or [] if isinstance(r, dict) and "id" in r and "url" in r}
    except (OSError, yaml.YAMLError):
        pass
    try:
        docs = yaml.safe_load((ROOT / "data" / "corpus" / "corpus.yaml").read_text(encoding="utf-8"))
        out |= {
            f"doc:{d['id']}": f"{d.get('boe', '')}|{d.get('title', '')}"
            for d in docs or []
            if isinstance(d, dict) and "id" in d
        }
    except (OSError, yaml.YAMLError):
        pass
    return out


# -- session state and callbacks ---------------------------------------------------------


def reset() -> None:
    ss.chat = Chat(budget=ss.get("budget", 10))
    ss.sid = None
    ss.mode = "manual"  # "auto" while the simulated citizen talks
    ss.preset = None
    ss.pending = None  # ("send", text) | ("simulate", persona_id) | ("facts", FactSheet)
    ss.draft = None  # FactSheet being edited in the panel, None = the backend's


if "chat" not in ss:
    ss.budget = 10
    ss.arch = "multi"
    reset()
chat: Chat = ss.chat


def start_preset(persona_id: str, name: str) -> None:
    reset()
    ss.mode, ss.preset, ss.pending = "auto", name, ("simulate", persona_id)


def take_control() -> None:
    ss.mode, ss.pending = "manual", None
    ss.chat.phase = None


def send(text: str) -> None:
    text = (text or "").strip()
    if text:
        ss.chat.say(text)
        ss.pending = ("send", text)


def send_input() -> None:
    send(ss.get("chat_in", ""))


def current_sheet() -> FactSheet:
    return ss.draft if ss.draft is not None else ss.chat.sheet


def save_fact(fact_id: str) -> None:
    ss.draft = edit_fact(current_sheet(), fact_id, ss.get(f"edit_{fact_id}", ""))


def delete_fact(fact_id: str) -> None:
    ss.draft = edit_fact(current_sheet(), fact_id, "")


def new_fact() -> None:
    ss.draft = add_fact(current_sheet(), ss.get("new_fact", ""))
    ss.new_fact = ""


def reassess() -> None:
    ss.pending = ("facts", current_sheet())


# -- page --------------------------------------------------------------------------------

st.html(render.CSS)
backends = load_backends()
health = health_of(tuple(backends))
live = [b for b in backends if health.get(b.name, {}).get("status") == "ok"]
available = bool(live)
names = [b.name for b in live]
if available and ss.get("backend") not in names:
    ss.backend = names[0]  # main first in backends.json: visitors default to it
backend: Backend | None = next((b for b in live if b.name == ss.get("backend")), None)
info = health.get(backend.name, {}) if backend else {}
demo = bool(info.get("demo"))  # no model behind: label it, never "Asistente disponible"
scripted = info.get("free_text") is False  # replays an example only: free text is pointless

st.html(render.header(available, demo))
st.html(render.HERO)
st.html(render.PROBLEM)

with st.container(horizontal=True, vertical_alignment="bottom"):
    st.html(
        '<h2 id="pruebalo" class="aa-h2">Pruébalo</h2>'
        '<p class="aa-lead">Elige un perfil común y mira la entrevista, o cuenta tu propia situación.</p>'
        + render.catalog(info)
    )
    if available:
        # Team test bench (design 4b), kept out of the visitor's way.
        with st.popover("Opciones avanzadas", help="Para el equipo: asesor, arquitectura y preguntas"):
            st.selectbox(
                "Asesor",
                names,
                key="backend",
                format_func=lambda n: label(next(b for b in live if b.name == n), health[n]),
                on_change=reset,
            )
            archs = info.get("archs") or ["multi"]
            if ss.arch not in archs:
                ss.arch = archs[0]
            st.radio(
                "Arquitectura",
                archs,
                key="arch",
                format_func=lambda a: {"multi": "Multi-agente (B)", "single": "Agente único (A)"}.get(a, a),
                on_change=reset,
            )
            st.select_slider("Máximo de preguntas", [0, 5, 10], key="budget", on_change=reset)

if not available:
    st.html(render.MAINTENANCE)
elif demo:
    st.html(render.DEMO if scripted else render.DEMO_STUB)

busy = ss.pending is not None
locked = not available or busy
done = chat.report is not None and chat.question is None and not busy

col_presets, col_chat, col_facts = st.columns([1.15, 2.6, 1.55], gap="medium")

with col_presets, st.container(border=True, key="presets"):
    st.html('<span class="aa-label">Perfiles comunes</span>')
    for p in presets_of(backend.url) if backend else []:
        st.button(
            p["label"],
            key=f"preset_{p['persona_id']}",
            on_click=start_preset,
            args=(p["persona_id"], p["label"]),
            type="primary" if ss.preset == p["label"] else "secondary",
            disabled=locked,
            width="stretch",
        )
    st.divider()
    st.button("Empezar de cero", on_click=reset, disabled=not available, width="stretch")

with col_chat, st.container(border=True):
    with st.container(horizontal=True, vertical_alignment="center"):
        st.html(render.chat_bar(ss.mode, ss.preset, chat.asked, chat.budget, available, done))
        if ss.mode == "auto" and not scripted:
            st.button("Tomar el control", on_click=take_control, width="content")
    chat_box = st.empty()
    chat_box.html(render.chat(chat.messages, typing=busy, error=chat.error))
    if chat.question and not busy and ss.mode == "manual":
        with st.container(horizontal=True, key="options"):
            for i, opt in enumerate(chat.question.options):
                st.button(opt, key=f"opt_{chat.question.n}_{i}", on_click=send, args=(opt,), disabled=locked)
    st.chat_input(
        "En la demo solo se puede ver el perfil de ejemplo" if scripted else "Escribe aquí con tus palabras…",
        key="chat_in",
        on_submit=send_input,
        disabled=locked or scripted or ss.mode == "auto",
    )

with col_facts, st.container(border=True):
    st.html(render.FACTS_HEAD)
    facts_box = st.empty()
    sheet = current_sheet()
    with facts_box.container():
        if sheet.municipality:
            st.html(f'<p class="aa-muted">Municipio: {render.esc(sheet.municipality)}</p>')
        if not sheet.facts:
            st.html('<p class="aa-muted">Todavía no has contado nada.</p>')
        for f in sheet.facts:
            # The fact itself opens its editor (mockup: one row per fact with "Editar").
            with st.popover(
                render.fact_label(f),
                icon=":material/edit:",
                disabled=locked,
                width="stretch",
                key=f"pop_{f.id}",
            ):
                st.text_input("Dato", value=f.text, key=f"edit_{f.id}")
                with st.container(horizontal=True):
                    st.button("Guardar", key=f"save_{f.id}", on_click=save_fact, args=(f.id,), type="primary")
                    st.button("Borrar", key=f"del_{f.id}", on_click=delete_fact, args=(f.id,))
    with st.popover("+ Añadir dato", disabled=locked, width="stretch"):
        st.text_input("Nuevo dato", key="new_fact", placeholder="p. ej. Estoy apuntada al paro")
        st.button("Añadir", on_click=new_fact, type="primary")
    if ss.draft is not None:
        st.html('<p class="aa-muted">Has cambiado datos: pulsa «Volver a evaluar».</p>')
    st.button(
        "Volver a evaluar",
        on_click=reassess,
        type="primary",
        disabled=locked or not sheet.facts,
        width="stretch",
    )

report_box = st.empty()
with report_box.container(border=True):
    st.html(render.report_head())
    if chat.report is None:
        st.html('<p class="aa-muted">Aquí aparecerá tu resultado cuando el asesor termine la entrevista.</p>')
    elif not chat.report.grants:
        st.html(render.report_empty())
    else:
        src = sources()
        for section in ("puedes", "podrias", "casi"):
            grants = [g for g in chat.report.grants if g.section == section]
            if not grants:
                continue
            st.html(render.section_header(section))
            for g in grants:
                st.html(render.grant_card(g, src))
                with st.expander("Ver cada requisito, el texto legal y por qué"):
                    st.html("".join(render.requirement_detail(m, src) for m in g.marks))

st.html(render.HOW)
st.html('<h2 id="resultados" class="aa-h2">Resultados</h2>')
results_md = Path(__file__).resolve().parent / "resultados.md"
if results_md.exists():
    st.html(render.METHOD + "</div>")
    with st.container(border=True):
        st.markdown(results_md.read_text(encoding="utf-8"))
else:
    st.html(render.RESULTS_PENDING)
st.html(render.PRIVACY)
st.html(render.FOOTER)


# -- run the pending stream (last, so every widget above is already on screen) -------------


def _open_session(client: wc.BackendClient) -> str | None:
    """A new session; mid-conversation, rebuilt from the facts we keep, never from scratch."""
    known = chat.sheet if chat.sheet.facts else None
    return client.new_session(ss.arch, ss.budget, known, chat.asked)


def _events(client: wc.BackendClient, kind: str, payload):
    if kind == "send":
        return client.send(ss.sid, payload)
    if kind == "simulate":
        return client.simulate(ss.sid, payload)
    return client.edit_facts(ss.sid, payload)


def run_pending() -> None:
    kind, payload = ss.pending
    client = wc.BackendClient(backend.url)
    if ss.sid is None:
        ss.sid = _open_session(client)
    if ss.sid is None:
        chat.error, ss.pending = wc.UNREACHABLE, None
        return
    chat.error = None
    rebuilt = False
    events = _events(client, kind, payload)
    while events is not None:
        stream, events = events, None
        for ev in stream:
            if (
                ev.type == "error"
                and ev.code == "session_lost"
                and kind != "simulate"  # a profile replays from the start anyway
                and chat.sheet.facts
                and not rebuilt
            ):
                # The server lost the session (restart, idle): rebuild it from the facts on screen and
                # resend, instead of judging this answer alone as if it were a new conversation.
                rebuilt = True
                ss.sid = _open_session(client)
                if ss.sid is not None:
                    events = _events(client, kind, payload)
                    break
            apply(chat, ev)
            if ev.type == "facts":
                ss.draft = None
                facts_box.html(render.facts_static(chat.sheet))
            elif ev.type == "error" and ev.code == "session_lost":
                ss.sid = None
            waiting = ev.type not in ("question", "error") and chat.phase != "done"
            chat_box.html(render.chat(chat.messages, typing=waiting, error=chat.error))
    # The automatic interview ends when the stream does: the visitor carries on.
    ss.pending, ss.mode = None, "manual"


if ss.pending is not None and backend is not None:
    run_pending()
    st.rerun()
elif ss.pending is not None:
    ss.pending = None
