"""Run the evaluation and write results/<run>.jsonl (interface 9). Owner: W8.

    uv run python -m eval.run_eval --run smoke --arch multi --budget 10

STUB: the citizen only sends the persona narrative and answers "No sé" to every question.
To do (W5/W8): simulated citizen answering from the hidden profile; B vs A; budget 0/5/10.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import date
from pathlib import Path

from asesor.agents.session import new_session
from asesor.contracts import Persona, QuestionEvent, ReportEvent, ResultRow

ROOT = Path(__file__).resolve().parent.parent


def run_persona(persona: Persona, arch: str, budget: int, run: str, model: str, commit: str) -> ResultRow:
    session = new_session(arch=arch, budget=budget, today=date.today())
    report: ReportEvent | None = None
    text = persona.narrative
    errors: list[str] = []
    for _ in range(budget + 2):
        asked = False
        for e in session.send(text):
            if isinstance(e, QuestionEvent):
                asked = True
            elif isinstance(e, ReportEvent):
                report = e
        if not asked:
            break
        text = "No sé"
    if report is None:
        errors.append("no report")
    pred = {g.grant_id: g.section for g in report.grants} if report else {}
    pred_marks = (
        {g.grant_id: {m.requirement_id: m.mark for m in g.marks} for g in report.grants} if report else {}
    )
    u = session.usage
    return ResultRow(
        run=run,
        persona_id=persona.id,
        arch=arch,
        budget=budget,
        model=model,
        commit=commit,
        pred=pred,
        gold=persona.gold,
        pred_marks=pred_marks,
        questions_asked=session.questions_asked,
        tokens_in=u.tokens_in,
        tokens_out=u.tokens_out,
        llm_calls=u.llm_calls,
        seconds=u.seconds,
        errors=errors,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--arch", choices=["multi", "single"], default="multi")
    ap.add_argument("--budget", type=int, default=10)
    ap.add_argument("--personas", type=Path, default=ROOT / "data" / "personas")
    ap.add_argument("--model", default="stub")
    args = ap.parse_args()

    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        commit = "unknown"

    out = ROOT / "results" / f"{args.run}.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for p in sorted(args.personas.glob("*.json")):
            persona = Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
            row = run_persona(persona, args.arch, args.budget, args.run, args.model, commit)
            f.write(row.model_dump_json() + "\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
