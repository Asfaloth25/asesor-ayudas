"""Results -> report table and landing page (W8 -> W9), so nobody copies numbers by hand.

    uv run python -m eval.to_report                       # reads results/*.jsonl and rag_rewrite.md

Writes:
- report/tabla_e1e2.tex: the rows of the E1/E2 table, which informe.tex \\input's;
- report/tabla_e4.tex:   E4 (evidence) and the re-ask ablation, if those runs exist;
- report/tabla_e3.tex:   the E3 retrieval table, from results/rag_rewrite.md (manual and Qwen rewrites);
- report/thinking.tex:   the cost of Qwen's thinking, from results/pensando.jsonl (B, 0 questions);
- web/resultados.md:     what the landing shows (web/app.py reads it if it exists).

Missing runs are left as "?" so the report still compiles before the evaluation finishes.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from eval.analyze import config_metrics, load_rows, trivial_metrics

ROOT = Path(__file__).resolve().parent.parent
ARCH = {"multi": "B", "single": "A"}


def pct(x: float | None) -> str:
    return "?" if x is None else f"{100 * x:.0f}\\,\\%"


def pct_md(x: float | None) -> str:
    return "—" if x is None else f"{100 * x:.0f} %"


def num(x: float | None, fmt: str = "{:.1f}") -> str:
    return "?" if x is None else fmt.format(x).replace(".", ",")  # decimal comma, as in the report


def groups(path: Path) -> dict[tuple[str, int], dict]:
    if not path.exists():
        return {}
    rows = load_rows(path)
    out: dict[tuple[str, int], list] = {}
    for r in rows:
        out.setdefault((r.arch, r.budget), []).append(r)
    return {k: config_metrics(v) | {"_rows": v} for k, v in out.items()}


def e1e2_tex(g: dict) -> str:
    lines = []
    for arch, budget in [
        ("multi", 10),
        ("multi", 5),
        ("multi", 0),
        ("single", 10),
        ("single", 5),
        ("single", 0),
    ]:
        m = g.get((arch, budget))
        label = f"{ARCH[arch]}, {budget} preg."
        if m is None:
            lines.append(f"{label} & ? & ? & ? & ? & ? & ?\\\\")
            continue
        prec = "--" if m["prec_puedes"] is None else pct(m["prec_puedes"])  # no Puedes predicted
        lines.append(
            f"{label} & {pct(m['acc'])} & {num(m['f1'], '{:.2f}')} & {prec} "
            f"& {pct(m['rec_casi'])} & {num(m['calls'])} & {num(m['tokens'] / 1000, '{:.1f}')}k\\\\"
        )
    any_rows = next((m["_rows"] for m in g.values()), None)
    if any_rows:
        t = trivial_metrics(any_rows)
        lines.append(f"Trivial & {pct(t['acc'])} & {num(t['f1'], '{:.2f}')} & -- & 0\\,\\% & 0 & 0\\\\")
    else:
        lines.append("Trivial & ? & ? & -- & 0\\,\\% & 0 & 0\\\\")
    return "% Generado por eval/to_report.py. No editar a mano.\n" + "\n".join(lines) + "\n"


def extra_tex(fichas: dict, ambas: dict, sin_recheck: dict, sin_cifras: dict | None = None) -> str:
    rows = []
    for label, g, key in [
        ("Ambas, 10 preg.", ambas, ("multi", 10)),
        ("Solo fichas, 10", fichas, ("multi", 10)),
        ("Sin repregunta, 10", sin_recheck, ("multi", 10)),
        ("Sin repregunta, 5", sin_recheck, ("multi", 5)),
        *(
            [
                ("Sin cifras en código, B 10", sin_cifras, ("multi", 10)),
                ("Sin cifras en código, A 10", sin_cifras, ("single", 10)),
            ]
            if sin_cifras
            else []
        ),
    ]:
        m = g.get(key)
        cells = (
            "? & ? & ? & ?"
            if m is None
            else f"{pct(m['acc'])} & {num(m['f1'], '{:.2f}')} & {m['false_puedes']} & {num(m['calls'])}"
        )
        rows.append(f"{label} & {cells}\\\\")
    return "% Generado por eval/to_report.py. No editar a mano.\n" + "\n".join(rows) + "\n"


TEX_HEAD = "% Generado por eval/to_report.py. No editar a mano.\n"
E3_LABELS = {
    "original": "Original",
    "solo manual": "Manual",
    "original + manual": "Orig.\\,+\\,manual",
    "solo qwen": "Qwen",
    "original + qwen": "Orig.\\,+\\,Qwen",
}


def e3_tex(rag_md: Path) -> str:
    """Rows of the E3 table, from the summary table of rag_rewrite.md."""
    if not rag_md.exists():
        return TEX_HEAD + "Original & ? & ? & ? & ? & ? & ?\\\\\n"
    rows = []
    for line in first_table(rag_md.read_text(encoding="utf-8"))[2:]:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] not in E3_LABELS:
            continue
        vals = [c.replace(" %", "\\,\\%") if "%" in c else c.replace(".", ",") for c in cells[1:]]
        rows.append(f"{E3_LABELS[cells[0]]} & " + " & ".join(vals) + "\\\\")
    return TEX_HEAD + "\n".join(rows) + "\n"


def _personas() -> dict:
    import json

    from asesor.contracts import Persona

    return {
        p.stem: Persona.model_validate(json.loads(p.read_text(encoding="utf-8")))
        for p in sorted((ROOT / "data" / "personas").glob("p*.json"))
    }


def marks_acc(rows: list) -> float | None:
    """Share of requirement marks equal to the gold mark (the personas on disk)."""
    personas = _personas()
    hit = tot = 0
    for r in rows:
        gold = personas[r.persona_id].gold_marks if r.persona_id in personas else {}
        for g, marks in r.pred_marks.items():
            for req, m in marks.items():
                gm = gold.get(g, {}).get(req)
                if gm is not None:
                    tot += 1
                    hit += m == gm
    return hit / tot if tot else None


def real_false_puedes(rows: list) -> int:
    """False «Puedes» that stay wrong with the full hidden profile (not the «no sabe» mask)."""
    from asesor.grants import load_grants
    from eval.oracle import gold_section

    grants = {g.id: g for g in load_grants(only_reviewed=False, eval_fields=True)}
    personas = _personas()
    return sum(
        1
        for r in rows
        for g, p in r.pred.items()
        if p == "puedes"
        and r.gold.get(g) != "puedes"
        and gold_section(grants[g], personas[r.persona_id], full_information=True) != "puedes"
    )


def cifras_tex(con: dict, sin: dict) -> str:
    """The night's experiment: figures compared by code or by the model, same cards and personas."""
    rows = []
    for arch, name in (("multi", "B"), ("single", "A")):
        for label, g in (("código", con), ("modelo", sin)):
            m = g.get((arch, 10))
            if m is None:
                rows.append(f"{name}, cifras: {label} & ? & ? & ? & ? & ?\\\\")
                continue
            rs = m["_rows"]
            rows.append(
                f"{name}, cifras: {label} & {pct(m['acc'])} & {num(m['f1'], '{:.2f}')} "
                f"& {m['false_puedes']} ({real_false_puedes(rs)}) & {pct(marks_acc(rs))} & {num(m['calls'])}\\\\"
            )
    return TEX_HEAD + "\n".join(rows) + "\n"


def thinking_tex(base: dict, thinking: dict) -> str:
    """The thinking cell of the decisions table: B with 0 questions, same personas, on vs off."""
    unmeasured = "No: latencia y tokens (sin medir).%\n"
    on = thinking.get(("multi", 0))
    if on is None:
        return unmeasured
    ids = {r.persona_id for r in on["_rows"]}
    off_rows = [r for r in base.get(("multi", 0), {}).get("_rows", []) if r.persona_id in ids]
    if not off_rows:
        return unmeasured
    off = config_metrics(off_rows)
    tok = on["tokens"] / off["tokens"] if off["tokens"] else None
    sec = on["seconds"] / off["seconds"] if off["seconds"] else None
    return (
        f"No: con \\emph{{thinking}}, {num(tok)}$\\times$ tokens y {num(sec)}$\\times$ tiempo, "
        f"acierto {pct(on['acc'])} frente a {pct(off['acc'])} "
        f"({on['personas']} personas, B sin preguntas).%\n"
    )


def thousands(x: float) -> str:
    """86355 -> '86.355' (Spanish thousands separator, as in the rest of the page)."""
    return f"{x:,.0f}".replace(",", ".")


def decimal_comma(cell: str) -> str:
    """'0.20' -> '0,20' inside a table cell; percentages and words are left as they are."""
    return re.sub(r"(\d)\.(\d)", r"\1,\2", cell)


def landing_md(g: dict, rag_md: Path, sin_cifras: dict | None = None, version: str = "") -> str:
    """The results block of the landing (web/app.py prints the «Resultados» heading itself)."""
    out: list[str] = []
    if not g:
        return "\n".join(out + ["La evaluación todavía no ha terminado.", ""])
    any_rows = next(m["_rows"] for m in g.values())
    t = trivial_metrics(any_rows)
    ranked = sorted(g.items(), key=lambda kv: (kv[0][0] != "multi", -kv[0][1]))
    (best_arch, best_budget), best = max(g.items(), key=lambda kv: kv[1]["f1"])
    commit = any_rows[0].commit[:7]
    out += [
        (version or f"Evaluación del sistema en el commit `{commit}`.")
        + f" 30 personas sintéticas de Madrid, {len(any_rows[0].gold)} ayudas cada una. "
        "**B** = multi-agente (un evaluador por ayuda); **A** = un solo agente.",
        "",
        "| Configuración | Acierto de sección | macro-F1 | Precisión de «Puedes» | Recall de «Puedes» "
        "| «Puedes» falsos | Preguntas | Llamadas al LLM | Tokens | Segundos |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for (arch, budget), m in ranked:
        out.append(
            f"| {ARCH[arch]}, hasta {budget} preguntas | {pct_md(m['acc'])} | {num(m['f1'], '{:.2f}')} "
            f"| {pct_md(m['prec_puedes'])} | {pct_md(m['rec_puedes'])} | {m['false_puedes']} "
            f"| {num(m['questions'])} | {num(m['calls'])} | {thousands(m['tokens'])} | {num(m['seconds'], '{:.0f}')} |"
        )
    b10, a10 = g.get(("multi", 10)), g.get(("single", 10))
    out += [
        f"| Respuesta fija «nada aplica» | {pct_md(t['acc'])} | {num(t['f1'], '{:.2f}')} | — | 0 % | 0 | 0 | 0 | 0 | 0 |",
        "",
        f"**Cómo leer el acierto.** Unos 3 de cada 4 pares persona–ayuda son «no aplica», así que "
        f"contestar siempre eso acierta el {pct_md(t['acc'])} de las secciones sin hacer nada"
        + (
            ", más que cualquier configuración del sistema"
            if all(m["acc"] < t["acc"] for m in g.values())
            else ""
        )
        + ". Por eso comparamos con el **macro-F1**, que pesa igual "
        f"las cuatro secciones: {ARCH[best_arch]} con {best_budget} preguntas llega a "
        f"{num(best['f1'], '{:.2f}')} frente al {num(t['f1'], '{:.2f}')} de la respuesta fija. Y miramos aparte "
        "los «Puedes» falsos, el error más caro, junto con su precisión y su recall: una precisión alta con "
        "recall bajo solo dice que el sistema casi nunca contesta «Puedes».",
    ]
    if b10 and a10:
        out += [
            "",
            f"**B frente a A.** Con 10 preguntas, el agente único iguala al multi-agente ({pct_md(a10['acc'])} "
            f"frente a {pct_md(b10['acc'])} de acierto; F1 {num(a10['f1'], '{:.2f}')} frente a "
            f"{num(b10['f1'], '{:.2f}')})"
            + (
                f" con {num(b10['calls'] / a10['calls'], '{:.1f}')} veces menos llamadas"
                if a10["calls"]
                else ""
            )
            + "; con 30 personas la diferencia no se distingue del ruido. El multi-agente se justifica por escalar "
            "a muchas más ayudas sin meterlas todas en un mismo contexto, no por acertar más con 15.",
            "",
            f"**Recall bajo** ({pct_md(b10['rec_puedes'])}–{pct_md(a10['rec_puedes'])} de «Puedes»): de cada "
            "cuatro casos con derecho, el sistema solo da uno por seguro. Los demás no los descarta: casi todos "
            "quedan en «Podrías tener derecho», con el dato que falta para decidir.",
        ]
    if sin_cifras and b10 and sin_cifras.get(("multi", 10)):
        out += [
            "",
            "### ¿Quién compara las cifras con el límite?",
            "",
            "Mismas fichas y personas, 10 preguntas; solo cambia quién compara ingresos, ahorros o alquiler "
            "con el límite de la ley. «Reales»: los «Puedes» falsos que siguen mal con el perfil completo (los "
            "demás salen de que la evaluación oculta datos que la persona sí da).",
            "",
            "| Configuración | Acierto de sección | macro-F1 | «Puedes» falsos (reales) | Acierto por requisito |",
            "|---|---|---|---|---|",
        ]
        for arch in ("multi", "single"):
            for label, src in (("el código", g), ("el modelo", sin_cifras)):
                m = src.get((arch, 10))
                if m:
                    out.append(
                        f"| {ARCH[arch]}, compara {label} | {pct_md(m['acc'])} | {num(m['f1'], '{:.2f}')} "
                        f"| {m['false_puedes']} ({real_false_puedes(m['_rows'])}) | {pct_md(marks_acc(m['_rows']))} |"
                    )
    if rag_md.exists():
        out += [
            "",
            "### Recuperación con reescritura de consultas",
            "",
            "Artículo correcto entre los 3 primeros (hit@3) y MRR@5, 16 consultas coloquiales. "
            "«Solo manual» es una reescritura hecha a mano: el techo, no algo que haga el sistema; "
            "«qwen» es la reescritura que hace el sistema.",
            "",
            *(decimal_comma(line) for line in first_table(rag_md.read_text(encoding="utf-8"))),
        ]
    return "\n".join(out) + "\n"


def first_table(md: str) -> list[str]:
    """The first Markdown table of a document (the summary table of rag_rewrite.md)."""
    out: list[str] = []
    for line in md.splitlines():
        if line.startswith("|"):
            out.append(line)
        elif out:
            break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--main-run", default="noche")
    ap.add_argument(
        "--version",
        default=(
            "**Versión medida:** evaluación v2 del 28/11/2026 (umbrales de 2026, cifras comparadas por "
            "código). Los arreglos del 29/11 tras la revisión externa (ningún ✓ de ingresos sin una cifra, "
            "sesión perdida, la entrevista no se cierra sin preguntar) están desplegados pero aún no medidos."
        ),
        help="first sentence of the landing's results block: which version the table measures",
    )
    args = ap.parse_args()
    main_g = groups(args.results / f"{args.main_run}.jsonl")
    (ROOT / "report" / "tabla_e1e2.tex").write_text(e1e2_tex(main_g), encoding="utf-8")
    (ROOT / "report" / "tabla_e4.tex").write_text(
        extra_tex(
            groups(args.results / "solo-fichas.jsonl"),
            main_g,
            groups(args.results / "sin-recheck.jsonl"),
            groups(args.results / "sin-cifras.jsonl"),
        ),
        encoding="utf-8",
    )
    (ROOT / "report" / "tabla_e3.tex").write_text(e3_tex(args.results / "rag_rewrite.md"), encoding="utf-8")
    (ROOT / "report" / "tabla_cifras.tex").write_text(
        cifras_tex(main_g, groups(args.results / "sin-cifras.jsonl")), encoding="utf-8"
    )
    # The thinking run was made with the v1 code: compare it with the v1 baseline when there is one.
    base_v1 = args.results / "v1" / f"{args.main_run}.jsonl"
    (ROOT / "report" / "thinking.tex").write_text(
        thinking_tex(
            groups(base_v1) if base_v1.exists() else main_g, groups(args.results / "pensando.jsonl")
        ),
        encoding="utf-8",
    )
    md = landing_md(
        main_g,
        args.results / "rag_rewrite.md",
        groups(args.results / "sin-cifras.jsonl"),
        version=args.version,
    )
    (ROOT / "web" / "resultados.md").write_text(md, encoding="utf-8")
    print(md)
    print("-> report/tabla_e1e2.tex, tabla_e3.tex, tabla_e4.tex, thinking.tex, web/resultados.md")


if __name__ == "__main__":
    main()
