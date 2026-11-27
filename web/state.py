"""Conversation state on the web side, driven only by backend events. Owner: W7.

Pure code (no Streamlit) so it is unit-tested: `apply(chat, event)` folds one event into the
state the page renders from.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from asesor.contracts import Event, Fact, FactSheet, QuestionEvent, ReportEvent

WELCOME = (
    "Hola. Cuéntame tu situación con tus palabras: dónde vives, con quién, "
    "y cómo te va de trabajo e ingresos."
)


@dataclass
class Chat:
    messages: list[dict] = field(
        default_factory=lambda: [{"role": "assistant", "text": WELCOME, "id": "welcome"}]
    )
    question: QuestionEvent | None = None  # open question waiting for an answer
    sheet: FactSheet = field(default_factory=FactSheet)
    report: ReportEvent | None = None
    phase: str | None = None  # interview | assessing | done
    error: str | None = None
    asked: int = 0
    budget: int = 10

    def say(self, text: str) -> None:
        """The citizen's own message, shown at once (the backend does not echo /message)."""
        self.messages.append({"role": "citizen", "text": text, "id": f"c{len(self.messages)}"})
        self.question = None
        self.error = None


def apply(chat: Chat, event: Event) -> None:
    if event.type == "message":
        for m in chat.messages:
            if m["id"] == event.id and m["role"] == event.role:
                m["text"] += event.text  # streamed in pieces with the same id
                return
        chat.messages.append({"role": event.role, "text": event.text, "id": event.id})
        if event.role == "citizen":
            chat.question = None
    elif event.type == "question":
        chat.question = event
        chat.asked, chat.budget = event.n, event.budget
        chat.messages.append({"role": "assistant", "text": event.text, "id": f"q{event.n}"})
    elif event.type == "facts":
        chat.sheet = event.sheet
    elif event.type == "report":
        chat.report = event
        chat.question = None
    elif event.type == "status":
        chat.phase = event.phase
    elif event.type == "error":
        chat.error = event.message


# -- fact editing (the "Lo que has contado" panel) -----------------------------------------


def edit_fact(sheet: FactSheet, fact_id: str, text: str) -> FactSheet:
    """Return a copy with one fact rewritten (origin becomes `edited`); empty text deletes it."""
    text = text.strip()
    facts = []
    for f in sheet.facts:
        if f.id != fact_id:
            facts.append(f)
        elif text:
            facts.append(Fact(id=f.id, text=text, origin="edited" if text != f.text else f.origin))
    return sheet.model_copy(update={"facts": facts})


def add_fact(sheet: FactSheet, text: str) -> FactSheet:
    text = text.strip()
    if not text:
        return sheet
    ids = {f.id for f in sheet.facts}
    n = len(sheet.facts) + 1
    while f"e{n}" in ids:
        n += 1
    return sheet.model_copy(update={"facts": [*sheet.facts, Fact(id=f"e{n}", text=text, origin="edited")]})
