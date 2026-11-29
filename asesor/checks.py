"""Numeric requirements decided by code: the model proposes figures, code compares them.

The assessors are good at reading what a person said and bad at arithmetic: in a live test one
marked "yes" for 700 € against a limit of about 650 € and justified it by moving the limit
("ronda los 650-700 €"). So a requirement with a `check` (asesor.contracts.Check) is not left
to the model. One extraction call (asesor.agents.extractor) reads the person's figures from the
facts, each with the facts it rests on; this module compares them with the norm's limits and
writes the explanation from the actual numbers.

Three-valued logic: a comparison is "yes", "no" or "unknown" (a figure is missing). `all`: no if
any is no, yes if all are yes. `any`: yes if any is yes, no if all are no. A figure may be a
bound ("menos de 23.700 €"), which decides a comparison when the bound is enough.

ASESOR_NUMERIC_CHECK=0 turns it off (ablation): the assessors' own marks stand.
"""

from __future__ import annotations

import ast
import os
from dataclasses import dataclass

from pydantic import BaseModel, Field

from asesor.contracts import Check, Comparison, FactSheet, Grant, GrantAssessment, Mark, RequirementMark

# The figures the extractor may read from the facts: id -> (what it is, for the model; short
# Spanish name for "nos falta saber ..."). Person-level, so one extraction serves every grant.
QUANTITIES: dict[str, tuple[str, str]] = {
    "own_monthly_eur": (
        "Ingresos de la persona al mes, en euros (sueldo, paro, pensión...). 0 solo si dice expresamente "
        "que no tiene ningún ingreso: no trabajar ni cobrar el paro no es no tener ingresos (puede cobrar "
        "una pensión u otra prestación); en ese caso, null.",
        "tus ingresos al mes",
    ),
    "household_monthly_eur": (
        "Ingresos al mes de todo su hogar (su unidad de convivencia: pareja, hijos y familia con la que "
        "vive), en euros. Si vive sola, o solo con hijos menores sin ingresos, son sus propios ingresos. Los "
        "compañeros de piso que no son familia no cuentan. 0 solo si dice expresamente que en su casa no "
        "entra ningún ingreso; no tener trabajo no es eso.",
        "los ingresos de tu hogar",
    ),
    "adults": (
        "Número de adultos de su unidad de convivencia, contándola a ella (pareja y familia con la que vive; "
        "no cuentan compañeros de piso que no son familia).",
        "cuántos adultos sois en casa",
    ),
    "minors": (
        "Número de menores de 18 años de su unidad de convivencia. Los hijos, críos o niños que viven con "
        "ella cuentan como menores aunque no diga su edad, salvo que algo indique que son adultos. "
        "0 si dice que vive sola o sin hijos.",
        "cuántos menores viven contigo",
    ),
    "wealth_eur": (
        "Ahorros y bienes del hogar en euros, sin contar la vivienda en la que vive.",
        "tus ahorros y bienes",
    ),
    "rent_eur": ("Alquiler que paga al mes, en euros.", "cuánto pagas de alquiler"),
    "room": (
        "true si alquila una habitación; false si alquila una vivienda entera.",
        "si alquilas una habitación",
    ),
    "has_regular_income": (
        "true si tiene ingresos regulares (trabajo, prestación, pensión...); false si no tiene ninguno.",
        "si tienes ingresos regulares",
    ),
    "receives_imv": ("true si cobra el Ingreso Mínimo Vital; false si no lo cobra.", "si cobras el IMV"),
    "large_family": ("true si es familia numerosa; false si no lo es.", "si sois familia numerosa"),
    "special_situation": (
        "true si tiene una discapacidad de al menos el 33 %, un hijo con discapacidad o es familia "
        "monoparental; false si nada de eso.",
        "si hay discapacidad o es familia monoparental",
    ),
}


class Quantity(BaseModel):
    """One figure read from the facts: an exact value, or a bound (value < below / value > above)."""

    name: str
    value: float | bool | None = None
    below: float | None = None
    above: float | None = None
    fact_ids: list[str] = Field(default_factory=list)

    @property
    def known(self) -> bool:
        return self.value is not None or self.below is not None or self.above is not None


def enabled() -> bool:
    return os.environ.get("ASESOR_NUMERIC_CHECK", "1") != "0"


def names_in(expr: str) -> set[str]:
    return {n.id for n in ast.walk(ast.parse(expr, mode="eval")) if isinstance(n, ast.Name)} - {
        "min",
        "max",
        "True",
        "False",
    }


def needed(grants: list[Grant]) -> set[str]:
    """The quantities the checks of these grants use (what the extractor is asked for)."""
    out: set[str] = set()
    for g in grants:
        for r in g.requirements:
            if r.check:
                for c in r.check.all + r.check.any:
                    out |= names_in(c.value) | names_in(c.limit)
    return out


_ALLOWED = (
    ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Name, ast.Load,
    ast.Constant, ast.Call, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.USub, ast.And, ast.Or, ast.Not,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq,
)  # fmt: skip


def _eval(expr: str, env: dict) -> float | bool:
    """Arithmetic over figures. The expression comes from a reviewed card (never from the model,
    which only supplies numbers and booleans, validated by pydantic); the node whitelist keeps a
    bad card from running anything but arithmetic, comparisons, min and max."""
    tree = ast.parse(expr, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED):
            raise ValueError(f"not allowed in a check: {type(node).__name__}")
        if isinstance(node, ast.Call) and not (
            isinstance(node.func, ast.Name) and node.func.id in ("min", "max")
        ):
            raise ValueError("only min() and max() may be called in a check")
    return eval(compile(tree, "<check>", "eval"), {"__builtins__": {}, "min": min, "max": max}, env)  # noqa: S307


@dataclass
class Outcome:
    mark: Mark
    sentence: str  # why, for the person (empty when unknown)
    used: set[str]  # quantities it rested on (their facts are cited)
    missing: set[str]  # quantities that would have decided it


def _fmt(x: float, other: float | None = None) -> str:
    """Spanish format; whole euros unless rounding would make two different numbers look equal."""
    if isinstance(x, bool):
        return "sí" if x else "no"
    digits = 0 if abs(x) >= 100 else 2
    if other is not None and round(x, digits) == round(other, digits) and x != other:
        digits = 2
    s = f"{x:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _compare(op: str, a: float, b: float) -> bool:
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": a == b}[op]


def _sentence(c: Comparison, ok: bool, shown: str, limit: float | bool) -> str:
    label = c.label[0].upper() + c.label[1:]
    unit = f" {c.unit}" if c.unit else ""
    if c.op == "==":
        return f"{'Cumples' if ok else 'No cumples'} la condición de {c.label}."
    lim = f"{_fmt(limit)}{unit}"
    verbs = {
        ("<", True): "está por debajo del límite de",
        ("<", False): "llega o pasa del límite de",
        ("<=", True): "no pasa del límite de",
        ("<=", False): "pasa del límite de",
        (">", True): "supera el mínimo de",
        (">", False): "no supera el mínimo de",
        (">=", True): "llega al mínimo de",
        (">=", False): "no llega al mínimo de",
    }
    verb = verbs[(c.op, ok)]
    if c.label.split()[0].lower() in ("los", "las", "tus", "sus"):  # «Los ingresos ... están»
        plural = {"está": "están", "llega": "llegan", "pasa": "pasan", "supera": "superan"}
        verb = " ".join(plural.get(w, w) for w in verb.split())
    tail = "así que cumples este requisito" if ok else "así que no cumples este requisito"
    return f"{label} ({shown}{unit}) {verb} {lim}, {tail}."


# Household counts that only make a limit larger (and income per person smaller): with them
# unknown, the smallest household is the strictest case, so passing there means passing for sure.
_HOUSEHOLD_MIN = {"adults": 1, "minors": 0}


def compare(c: Comparison, q: dict[str, Quantity]) -> Outcome:
    out = _compare_exact(c, q)
    gaps = out.missing & set(_HOUSEHOLD_MIN)
    if out.mark != "unknown" or not gaps or c.op not in ("<", "<=") or out.missing - gaps - _bounded(q):
        return out
    # Every limit with adults/minors in the cards grows with the household, and a per-person value
    # shrinks with it: a "yes" with the smallest household is a "yes" for any household. Never a "no".
    filled = dict(q) | {n: Quantity(name=n, value=_HOUSEHOLD_MIN[n]) for n in gaps}
    best = _compare_exact(c, filled)
    if best.mark == "yes":
        note = " (el de un hogar de una persona; con más miembros es más alto)"
        return Outcome(
            "yes", best.sentence.replace(", así que", note + ", así que", 1), best.used - gaps, set()
        )
    return out


def _bounded(q: dict[str, Quantity]) -> set[str]:
    return {k for k, v in q.items() if v.known}


def _compare_exact(c: Comparison, q: dict[str, Quantity]) -> Outcome:
    limit_names, value_names = names_in(c.limit), names_in(c.value)
    exact = {k: v.value for k, v in q.items() if v.value is not None}
    missing = {n for n in limit_names if n not in exact}
    if missing:
        return Outcome(
            "unknown", "", set(), missing | {n for n in value_names if n not in q or not q[n].known}
        )
    limit = _eval(c.limit, exact)
    used = set(limit_names)
    bare = c.value.strip()
    if bare in value_names and len(value_names) == 1 and c.value.strip().isidentifier():
        qv = q.get(bare)
        if qv is None or not qv.known:
            return Outcome("unknown", "", set(), {bare})
        used.add(bare)
        if qv.value is not None:
            ok = _compare(c.op, qv.value, limit)
            return Outcome("yes" if ok else "no", _sentence(c, ok, _fmt(qv.value, limit), limit), used, set())
        # A bound: value < below, or value > above.
        if c.op in ("<", "<=") and qv.below is not None and qv.below <= limit:
            return Outcome("yes", _sentence(c, True, f"menos de {_fmt(qv.below)}", limit), used, set())
        if c.op in ("<", "<=") and qv.above is not None and qv.above >= limit:
            return Outcome("no", _sentence(c, False, f"más de {_fmt(qv.above)}", limit), used, set())
        if c.op in (">", ">=") and qv.above is not None and qv.above >= limit:
            return Outcome("yes", _sentence(c, True, f"más de {_fmt(qv.above)}", limit), used, set())
        if c.op in (">", ">=") and qv.below is not None and qv.below <= limit:
            return Outcome("no", _sentence(c, False, f"menos de {_fmt(qv.below)}", limit), used, set())
        return Outcome("unknown", "", set(), {bare})
    gaps = {n for n in value_names if n not in exact}
    if gaps:
        return Outcome("unknown", "", set(), gaps)
    value = _eval(c.value, exact)
    ok = _compare(c.op, value, limit)
    return Outcome(
        "yes" if ok else "no", _sentence(c, ok, _fmt(value, limit), limit), used | value_names, set()
    )


def decide(check: Check, q: dict[str, Quantity]) -> Outcome:
    outs = [compare(c, q) for c in (check.all or check.any)]
    yes = [o for o in outs if o.mark == "yes"]
    no = [o for o in outs if o.mark == "no"]
    unknown = [o for o in outs if o.mark == "unknown"]
    missing = set().union(*(o.missing for o in unknown)) if unknown else set()
    if check.all:
        if no:
            return Outcome("no", no[0].sentence, no[0].used, set())
        if not unknown:
            return Outcome(
                "yes", " ".join(o.sentence for o in yes), set().union(*(o.used for o in yes)), set()
            )
        return Outcome("unknown", "", set(), missing)
    if yes:
        return Outcome("yes", yes[0].sentence, yes[0].used, set())
    if not unknown:
        return Outcome("no", " ".join(o.sentence for o in no), set().union(*(o.used for o in no)), set())
    return Outcome("unknown", "", set(), missing)


def usable(quantities: list[Quantity], facts: FactSheet) -> dict[str, Quantity]:
    """Figures that rest on a fact the person really gave: the model proposes, code checks."""
    ids = {f.id for f in facts.facts}
    out = {}
    for qn in quantities:
        cited = [f for f in qn.fact_ids if f in ids]
        if qn.name in QUANTITIES and qn.known and cited:
            out[qn.name] = qn.model_copy(update={"fact_ids": cited})
    return out


def _missing_sentence(missing: set[str]) -> str:
    names = [QUANTITIES[n][1] for n in sorted(missing) if n in QUANTITIES]
    if not names:
        return "Nos falta algún dato para comprobarlo."
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " y " + names[-1]
    return f"Para comprobarlo nos falta saber {listed}."


def _unknown(m: RequirementMark, why: str) -> RequirementMark:
    return m.model_copy(update={"mark": "unknown", "fact_ids": [], "citation": None, "explanation": why})


def apply(grant: Grant, assessment: GrantAssessment, q: dict[str, Quantity]) -> GrantAssessment:
    """Replace the model's marks on checked requirements with the code's decision."""
    by_id = {r.id: r for r in grant.requirements}
    marks: list[RequirementMark] = []
    for m in assessment.marks:
        req = by_id.get(m.requirement_id)
        if req is None or req.check is None:
            marks.append(m)
            continue
        o = decide(req.check, q)
        if o.mark == "no" and not req.check.can_reject:
            # Other routes of the norm may still apply, so code does not impose a "no"; but the
            # figures refute the route it checks, so a model's "yes" becomes "?".
            if m.mark == "yes":
                why = o.sentence.replace(", así que no cumples este requisito.", "")
                marks.append(_unknown(m, f"{why}; podrías cumplirlo por otra vía que aquí no comprobamos."))
            else:
                marks.append(m)
            continue
        if o.mark == "unknown":
            # Code cannot decide (a figure is missing). A model's "no" stands (a decision is more
            # useful than "?"), but never a "yes": a false "Puedes" is the costliest error, and
            # without a figure the model can only have assumed one ("no trabaja" -> 0 €).
            marks.append(_unknown(m, _missing_sentence(o.missing)) if m.mark == "yes" else m)
            continue
        fact_ids = sorted({f for n in o.used if n in q for f in q[n].fact_ids})
        marks.append(
            m.model_copy(
                update={
                    "mark": o.mark,
                    "fact_ids": fact_ids,
                    "explanation": o.sentence,
                    "citation": m.citation or req.citation,
                }
            )
        )
    return assessment.model_copy(update={"marks": marks})
