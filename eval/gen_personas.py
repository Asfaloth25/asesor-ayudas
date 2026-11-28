"""Generate synthetic personas with oracle gold labels (interface 8). Owner: W5.

    uv run python -m eval.gen_personas --n 30 --seed 7

Each persona is an archetype (parado, madre sola, joven de alquiler...) with numbers drawn
near the cards' thresholds, so the eval has hard cases. The hidden profile follows the field
vocabulary in data/personas/README.md; gold sections and marks come from the cards' oracles
(eval.oracle), so they are consistent with the cards by construction. Synthetic data only.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from asesor.contracts import Persona
from asesor.grants import load_grants
from eval.oracle import gold_marks, gold_section

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "personas"

PRESETS = {
    "madre_sola": "Madre sola con 2 hijos",
    "parado_mayor": "Parado mayor de 52",
    "joven_alquiler": "Joven <35 de alquiler",
    "jubilada_sin_pension": "Mayor sin pensión",
    "discapacidad": "Persona con discapacidad",
}


def _base(r: random.Random) -> dict:
    return {
        "municipality": "Madrid",
        "age": r.randint(25, 60),
        "residence": {"legal_years": r.choice([0.5, 3, 8, 15, 30])},
        "employment": {
            "status": "employed",
            "registered_job_seeker": False,
            "involuntary_unemployment": False,
            "exhausted_benefit": False,
            "contributed_days_6y": r.randint(400, 2190),
            "company_director": False,
        },
        "income": {"own_monthly_eur": 1400, "household_monthly_eur": 1400, "has_regular_income": True},
        "household": {
            "adults": 1,
            "minors": 0,
            "single_parent": False,
            "large_family": False,
            "child_disability": False,
        },
        "wealth": {"net_eur": r.choice([0, 2000, 8000, 30000])},
        "health": {"disability_pct": 0},
        "benefits": {"imv": False, "bono_social_electrico": False, "other_child_benefit": False},
        "electricity": {"supply_holder": r.random() < 0.7, "pvpc": r.random() < 0.4},
        "housing": {
            "tenure": "rent",
            "rent_contract": True,
            "rent_eur": r.choice([450, 650, 850]),
            "room": False,  # rents a room, not a whole flat (no random draw: profiles stay the same)
            "owns_home": False,
        },
    }


def _unemployed(p: dict, r: random.Random, exhausted: bool) -> None:
    e = p["employment"]
    e.update(status="unemployed", involuntary_unemployment=True, exhausted_benefit=exhausted)
    e["registered_job_seeker"] = r.random() < 0.6
    e["contributed_days_6y"] = r.choice([120, 300, 500, 1500]) if not exhausted else r.randint(400, 2000)
    own = r.choice([0, 0, 450, 950])
    p["income"].update(own_monthly_eur=own, household_monthly_eur=own, has_regular_income=own > 0)


def archetype(kind: str, r: random.Random) -> tuple[dict, list[str]]:
    """Return (hidden_profile, narrative sentences in the citizen's words)."""
    p = _base(r)
    say: list[str] = []
    if kind == "parado_reciente":
        _unemployed(p, r, exhausted=False)
        say += ["me echaron del curro hace poco", "vivo solo en madrid"]
    elif kind == "parado_mayor":
        p["age"] = r.randint(52, 63)
        _unemployed(p, r, exhausted=True)
        say += [f"tengo {p['age']} años", "se me acabo el paro y nadie me contrata"]
    elif kind == "madre_sola":
        p["household"].update(adults=1, minors=2, single_parent=True)
        p["age"] = r.randint(28, 45)
        inc = r.choice([0, 500, 900, 1300])
        p["income"].update(own_monthly_eur=inc, household_monthly_eur=inc, has_regular_income=inc > 0)
        if inc == 0:
            _unemployed(p, r, exhausted=r.random() < 0.5)
        say += ["estoy sola con mis dos crios", "en madrid de alquiler"]
    elif kind == "joven_alquiler":
        p["age"] = r.randint(19, 37)
        inc = r.choice([900, 1300, 1900, 2400])
        p["income"].update(own_monthly_eur=inc, household_monthly_eur=inc)
        p["housing"]["rent_contract"] = r.random() < 0.7
        p["housing"]["rent_eur"] = r.choice([350, 550, 750])
        p["housing"]["room"] = True
        say += [f"tengo {p['age']} años y trabajo", "pago alquiler de una habitacion en madrid"]
    elif kind == "jubilada_sin_pension":
        p["age"] = r.randint(65, 82)
        p["employment"].update(status="retired", contributed_days_6y=0)
        inc = r.choice([0, 300, 800])
        p["income"].update(own_monthly_eur=inc, household_monthly_eur=inc, has_regular_income=inc > 0)
        p["residence"]["legal_years"] = r.choice([6, 40])
        p["housing"].update(tenure="own", owns_home=True, rent_contract=False, rent_eur=0)
        say += [f"tengo {p['age']} años", "nunca cotice porque trabajaba en casa"]
    elif kind == "discapacidad":
        p["health"]["disability_pct"] = r.choice([45, 65, 75])
        p["age"] = r.randint(20, 60)
        p["residence"]["legal_years"] = r.choice([8, 30])
        inc = r.choice([0, 400, 1100])
        p["income"].update(
            own_monthly_eur=inc, household_monthly_eur=inc + r.choice([0, 1200]), has_regular_income=inc > 0
        )
        p["household"]["adults"] = 1 if p["income"]["household_monthly_eur"] == inc else 2
        p["employment"].update(status="inactive", contributed_days_6y=0)
        say += ["tengo reconocida una discapacidad", "vivo en madrid"]
    elif kind == "familia_numerosa":
        p["household"].update(adults=2, minors=3, large_family=True, child_disability=r.random() < 0.4)
        inc = r.choice([1200, 2000, 3200])
        p["income"].update(own_monthly_eur=inc // 2, household_monthly_eur=inc)
        p["benefits"]["other_child_benefit"] = r.random() < 0.3
        say += ["somos cinco en casa, mi pareja yo y tres niños", "en madrid"]
    elif kind == "inmigrante_reciente":
        p["residence"]["legal_years"] = r.choice([0.5, 2])
        p["age"] = r.randint(22, 45)
        inc = r.choice([0, 600])
        p["income"].update(own_monthly_eur=inc, household_monthly_eur=inc, has_regular_income=inc > 0)
        p["employment"].update(status="unemployed", contributed_days_6y=r.choice([0, 100]))
        p["electricity"]["supply_holder"] = False
        say += ["llegue a españa hace poco", "estoy en madrid buscando trabajo"]
    elif kind == "imv_cobrando":
        p["benefits"]["imv"] = True
        p["benefits"]["bono_social_electrico"] = r.random() < 0.5
        p["household"].update(adults=2, minors=r.choice([0, 1, 2]))
        p["income"].update(
            own_monthly_eur=0, household_monthly_eur=r.choice([300, 700]), has_regular_income=True
        )
        p["employment"].update(status="unemployed", contributed_days_6y=r.choice([0, 200]))
        say += ["cobramos el ingreso minimo vital", "vivimos en madrid"]
    elif kind == "autonomo":
        p["employment"].update(status="self_employed", company_director=True)
        p["wealth"]["net_eur"] = r.choice([5000, 40000])
        inc = r.choice([600, 2500])
        p["income"].update(own_monthly_eur=inc, household_monthly_eur=inc)
        say += ["tengo una pequeña empresa, una sl", "este año me va fatal"]
    else:
        raise ValueError(kind)
    return p, say


KINDS = [
    "madre_sola",
    "parado_mayor",
    "joven_alquiler",
    "jubilada_sin_pension",
    "discapacidad",
    "parado_reciente",
    "familia_numerosa",
    "inmigrante_reciente",
    "imv_cobrando",
    "autonomo",
]
REGISTERS = ["colloquial", "colloquial", "low_literacy", "non_native"]
# Fields citizens often do not know; the simulated citizen answers "No sé" for them.
OFTEN_UNKNOWN = [
    "wealth.net_eur",
    "employment.contributed_days_6y",
    "electricity.pvpc",
    "income.household_monthly_eur",
]


def add_regional_fields(p: dict, r: random.Random) -> None:
    """Fields the Comunidad de Madrid cards need (RMI, becas de comedor).

    Drawn from their own generator so the fields above keep the values they had before these
    cards existed (same seed -> same personas, plus these fields).
    """
    p["residence"]["madrid_years"] = min(p["residence"]["legal_years"], r.choice([0.5, 3, 12, 30]))
    minors = p["household"]["minors"]
    p["household"]["school_children"] = minors  # every minor in the household goes to school (0-16)
    p["household"]["school_meal_place"] = minors > 0 and r.random() < 0.6
    # Drawn last so the draws above keep their values. Pregnant (week 21+) or a child under 2.
    p["household"]["pregnancy_or_baby"] = p["age"] <= 40 and r.random() < 0.3
    under3 = 1 if minors > 0 and r.random() < 0.35 else 0
    p["household"]["children_under3"] = under3
    p["household"]["under3_private_nursery"] = under3 > 0 and r.random() < 0.4


def make_persona(i: int, kind: str, r: random.Random, grants) -> Persona:
    profile, say = archetype(kind, r)
    add_regional_fields(profile, random.Random(f"regional-{i}"))
    knows = {f: r.random() > 0.35 for f in OFTEN_UNKNOWN}
    p = Persona(
        id=f"p{i:03d}",
        register=r.choice(REGISTERS),
        preset_label=PRESETS.get(kind) if i < len(KINDS) else None,
        narrative=", ".join(say) + ". ¿me toca alguna ayuda?",
        hidden_profile={"archetype": kind, **profile},
        knows=knows,
    )
    p.gold = {g.id: gold_section(g, p) for g in grants}
    p.gold_marks = {g.id: gold_marks(g, p) for g in grants}
    return p


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    r = random.Random(args.seed)
    grants = load_grants(only_reviewed=False, eval_fields=True)
    args.out.mkdir(parents=True, exist_ok=True)
    for old in args.out.glob("p*.json"):
        old.unlink()
    for i in range(args.n):
        p = make_persona(i, KINDS[i % len(KINDS)], r, grants)
        (args.out / f"{p.id}.json").write_text(
            json.dumps(p.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(f"wrote {args.n} personas to {args.out}")


if __name__ == "__main__":
    main()
