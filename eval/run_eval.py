"""Run the evaluation and write results/<run>.jsonl (interface 9). Owner: W8.

    uv run python -m eval.run_eval --run noche --arch multi,single --budget 0,5,10 --include-unreviewed

One row per (persona, arch, budget). Rows are appended as they finish, and rows already in the
file are skipped, so a crashed or killed run resumes where it stopped (same --run name).
Configurations run in parallel (--workers); each session has its own LLM client and usage
meter, and the simulated citizen uses a separate client so its tokens are not counted as the
system's cost.

Without ASESOR_LLM_BASE_URL it runs offline (stub session, citizen answers "No sé").
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

from asesor.agents.session import Session
from asesor.contracts import Grant, Persona, QuestionEvent, ReportEvent, ResultRow
from asesor.grants import load_grants
from asesor.llm import LLM, llm_from_env, load_dotenv
from asesor.rag.retrieve import is_ready as retrieve_ready
from eval.citizen import SimulatedCitizen

ROOT = Path(__file__).resolve().parent.parent


def run_persona(
    persona: Persona,
    arch: str,
    budget: int,
    run: str,
    model: str,
    commit: str,
    llm: LLM | None = None,
    citizen_llm: LLM | None = None,
    grants: list[Grant] | None = None,
    today: date | None = None,
) -> ResultRow:
    session = Session(arch=arch, budget=budget, today=today or date.today(), grants=grants, llm=llm)
    citizen = SimulatedCitizen(persona, citizen_llm)
    report: ReportEvent | None = None
    errors: list[str] = []
    text = persona.narrative
    try:
        for _ in range(budget + 3):
            question: QuestionEvent | None = None
            for e in session.send(text):
                if isinstance(e, QuestionEvent):
                    question = e
                elif isinstance(e, ReportEvent):
                    report = e
            if question is None:
                break
            text = citizen.answer(question.text, question.options)
    except Exception as e:  # noqa: BLE001 - record and keep the run going
        errors.append(f"{type(e).__name__}: {e}")
    if report is None:
        errors.append("no report")
    pred = {g.grant_id: g.section for g in report.grants} if report else {}
    pred_marks = (
        {g.grant_id: {m.requirement_id: m.mark for m in g.marks} for g in report.grants} if report else {}
    )
    explanations = (
        {g.grant_id: {m.requirement_id: m.explanation for m in g.marks} for g in report.grants}
        if report
        else {}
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
        transcript=list(session.transcript),
        facts=session.sheet.model_copy(deep=True),
        explanations=explanations,
    )


def _done_keys(path: Path) -> set[tuple[str, str, int]]:
    keys = set()
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line cut by a kill; that config is simply redone
            if not r.get("errors"):
                keys.add((r["persona_id"], r["arch"], r["budget"]))
    return keys


def _commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True, help="results/<run>.jsonl; same name resumes")
    ap.add_argument("--arch", default="multi", help="multi, single or multi,single")
    ap.add_argument("--budget", default="10", help="e.g. 0,5,10")
    ap.add_argument("--personas", type=Path, default=ROOT / "data" / "personas")
    ap.add_argument("--limit", type=int, default=0, help="only the first N personas (smoke test)")
    ap.add_argument("--workers", type=int, default=4, help="configurations in parallel")
    ap.add_argument("--include-unreviewed", action="store_true", help="also use cards with reviewed: false")
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    ap.add_argument(
        "--evidence",
        choices=["cards", "rag", "both"],
        help="evaluator evidence (default: ASESOR_EVIDENCE or both)",
    )
    args = ap.parse_args()
    load_dotenv(str(ROOT / ".env"))
    if args.evidence:
        os.environ["ASESOR_EVIDENCE"] = args.evidence
    evidence = os.environ.get("ASESOR_EVIDENCE", "both")
    if evidence != "cards" and retrieve_ready() is False:
        sys.exit("Falta el corpus del RAG: uv run python -m asesor.rag.corpus (o usa --evidence cards)")

    archs = [a.strip() for a in args.arch.split(",") if a.strip()]
    budgets = [int(b) for b in args.budget.split(",") if b.strip()]
    personas = [
        Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted(args.personas.glob("p*.json"))
    ]
    if args.limit:
        personas = personas[: args.limit]
    grants = load_grants(only_reviewed=not args.include_unreviewed)
    if not grants:
        sys.exit("No hay fichas: revisa data/grants o usa --include-unreviewed")

    probe = llm_from_env()
    model = probe.model if probe else "stub"
    commit = _commit()
    out = ROOT / "results" / f"{args.run}.jsonl"
    out.parent.mkdir(exist_ok=True)
    done = _done_keys(out)
    todo = [(p, a, b) for a in archs for b in budgets for p in personas if (p.id, a, b) not in done]
    print(
        f"[run_eval] {len(grants)} fichas, {len(personas)} personas, archs={archs}, budgets={budgets}: "
        f"{len(todo)} pendientes, {len(done)} ya hechas. model={model} commit={commit} "
        f"evidence={evidence} rag={os.environ.get('ASESOR_RAG_MODE', 'hybrid')}",
        flush=True,
    )

    lock = threading.Lock()
    t0 = time.time()

    def job(p: Persona, a: str, b: int) -> ResultRow:
        llm = llm_from_env()
        citizen = llm_from_env()
        try:
            return run_persona(p, a, b, args.run, model, commit, llm, citizen, grants, args.today)
        except Exception as e:  # noqa: BLE001
            return ResultRow(
                run=args.run, persona_id=p.id, arch=a, budget=b, model=model, commit=commit, pred={},
                gold=p.gold, pred_marks={}, questions_asked=0, tokens_in=0, tokens_out=0, llm_calls=0,
                seconds=0.0, errors=[f"{type(e).__name__}: {e}", traceback.format_exc(limit=3)],
            )  # fmt: skip

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool, out.open("a", encoding="utf-8") as f:
        futures = {pool.submit(job, *t): t for t in todo}
        for i, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            with lock:
                f.write(row.model_dump_json() + "\n")
                f.flush()
            hits = sum(row.pred.get(g, "no_aplica") == s for g, s in row.gold.items())
            print(
                f"[{i}/{len(todo)} {time.time() - t0:7.0f}s] {row.persona_id} {row.arch} b={row.budget} "
                f"q={row.questions_asked} acierto={hits}/{len(row.gold)} calls={row.llm_calls} "
                f"tok={row.tokens_in + row.tokens_out} {'ERR ' + row.errors[0][:80] if row.errors else ''}",
                flush=True,
            )
    print(f"[run_eval] terminado: {out}", flush=True)


if __name__ == "__main__":
    main()
