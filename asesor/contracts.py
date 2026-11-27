"""Shared types between workstreams. Source of truth: docs/interfaces.md.

Changing anything here changes a contract: it needs agreement from the owners on both sides.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# ---------------------------------------------------------------------------
# 1. Grant card (W1 -> W2, W3, W5)
# ---------------------------------------------------------------------------

Level = Literal["estatal", "ccaa", "municipal"]


class Jurisdiction(BaseModel):
    level: Level
    region: str | None = None
    city: str | None = None


class Convocatoria(BaseModel):
    opens: date
    closes: date
    recurring: Literal["annual", "none"] = "none"


class Requirement(BaseModel):
    id: str
    legal_text: str
    plain_text: str
    changeable: bool
    how_to_change: str | None = None
    citation: str
    # EVAL ONLY: stripped by asesor.grants.load_grants before reaching any agent.
    field: str | None = None
    oracle: str | None = None

    @model_validator(mode="after")
    def _how_to_change_if_changeable(self) -> Requirement:
        if self.changeable and not self.how_to_change:
            raise ValueError(f"requirement {self.id!r} is changeable but has no how_to_change")
        return self


class Grant(BaseModel):
    id: str
    name: str
    jurisdiction: Jurisdiction
    official_url: str
    sources: list[str]
    convocatoria: Convocatoria | None = None
    reviewed: bool = False
    requirements: list[Requirement]

    @model_validator(mode="after")
    def _unique_requirement_ids(self) -> Grant:
        ids = [r.id for r in self.requirements]
        if len(ids) != len(set(ids)):
            raise ValueError(f"grant {self.id!r} has duplicate requirement ids")
        return self


# ---------------------------------------------------------------------------
# 2. Retrieval (W2 -> W3)
# ---------------------------------------------------------------------------


class Chunk(BaseModel):
    chunk_id: str
    grant_id: str
    source_id: str
    url: str
    text: str
    score: float


# ---------------------------------------------------------------------------
# 3. Fact sheet (W4 -> W3; W6 <-> W7)
# ---------------------------------------------------------------------------


class Fact(BaseModel):
    id: str
    text: str
    origin: Literal["citizen", "edited"]


class FactSheet(BaseModel):
    municipality: str | None = None
    facts: list[Fact] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# 4. Assessment and section (W3 -> W4, W8)
# ---------------------------------------------------------------------------

Mark = Literal["yes", "no", "unknown"]
Section = Literal["puedes", "podrias", "casi", "no_aplica"]
Window = Literal["permanent", "open", "closed"]


class RequirementMark(BaseModel):
    requirement_id: str
    mark: Mark
    fact_ids: list[str] = Field(default_factory=list)
    explanation: str
    citation: str | None = None


class GrantAssessment(BaseModel):
    grant_id: str
    marks: list[RequirementMark]


# ---------------------------------------------------------------------------
# 5. Agent session (W4 -> W6, W8)
# ---------------------------------------------------------------------------

Arch = Literal["multi", "single"]


class Usage(BaseModel):
    tokens_in: int = 0
    tokens_out: int = 0
    llm_calls: int = 0
    seconds: float = 0.0


# ---------------------------------------------------------------------------
# 6. Events (W6 -> W7). One JSON object per SSE `data:` line.
# ---------------------------------------------------------------------------


class _Event(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MessageEvent(_Event):
    type: Literal["message"] = "message"
    role: Literal["assistant", "citizen"]
    text: str
    id: str


class QuestionEvent(_Event):
    type: Literal["question"] = "question"
    text: str
    options: list[str]
    n: int
    budget: int

    @model_validator(mode="after")
    def _always_no_se(self) -> QuestionEvent:
        if "No sé" not in self.options:
            raise ValueError('question options must include "No sé"')
        return self


class FactsEvent(_Event):
    type: Literal["facts"] = "facts"
    sheet: FactSheet


class ReportMark(BaseModel):
    requirement_id: str
    plain_text: str
    legal_text: str
    mark: Mark
    explanation: str
    citation: str | None = None
    how_to_change: str | None = None


class ReportGrant(BaseModel):
    grant_id: str
    name: str
    jurisdiction: Jurisdiction
    section: Section
    window: Window
    official_url: str
    marks: list[ReportMark]


class ReportEvent(_Event):
    type: Literal["report"] = "report"
    grants: list[ReportGrant]


class StatusEvent(_Event):
    type: Literal["status"] = "status"
    phase: Literal["interview", "assessing", "done"]


class ErrorEvent(_Event):
    type: Literal["error"] = "error"
    code: str
    message: str  # Spanish, shown to the user


Event = MessageEvent | QuestionEvent | FactsEvent | ReportEvent | StatusEvent | ErrorEvent

# ---------------------------------------------------------------------------
# 8. Personas (W5 -> W8, W6 presets)
# ---------------------------------------------------------------------------


class Persona(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    id: str
    # JSON key is "register"; renamed in Python because it shadows a BaseModel attribute.
    register_: Literal["colloquial", "low_literacy", "non_native"] = Field(alias="register")
    preset_label: str | None = None
    narrative: str
    hidden_profile: dict
    knows: dict[str, bool] = Field(default_factory=dict)
    gold: dict[str, Section] = Field(default_factory=dict)
    gold_marks: dict[str, dict[str, Mark]] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# 9. Results (W8 -> W9). One row per (persona, configuration) in results/<run>.jsonl
# ---------------------------------------------------------------------------


class ResultRow(BaseModel):
    run: str
    persona_id: str
    arch: Arch
    budget: int
    model: str
    commit: str
    pred: dict[str, Section]
    gold: dict[str, Section]
    pred_marks: dict[str, dict[str, Mark]]
    questions_asked: int
    tokens_in: int
    tokens_out: int
    llm_calls: int
    seconds: float
    errors: list[str] = Field(default_factory=list)
    # For failure analysis (added; old rows without them still load):
    transcript: list[dict] = Field(default_factory=list)  # [{"role": "assistant"|"citizen", "text"}]
    facts: FactSheet | None = None  # the fact sheet the assessors judged
    explanations: dict[str, dict[str, str]] = Field(default_factory=dict)  # grant -> req -> why
