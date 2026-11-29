"""Bootstrap confidence intervals over personas, from the per-persona rows already saved.

    uv run python -m eval.ci results/noche.jsonl                       # every configuration
    uv run python -m eval.ci results/noche.jsonl --pair multi:10 single:10
    uv run python -m eval.ci results/noche.jsonl results/sin-cifras.jsonl --pair multi:10 multi:10

Personas are the unit that is resampled (the 15 grants of one persona are not independent).
A paired comparison resamples the same personas for both configurations, so it answers "is B
better than A on these cases", which an overlap of two separate intervals does not.
With two files, the first `--pair` configuration is read from the first file and the second
from the second file (with vs without a feature, same configuration name).
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from eval.analyze import config_metrics, load_rows

METRICS = {
    "acc": ("acierto de sección", "pct"),
    "f1": ("macro-F1", "num"),
    "false_puedes": ("«Puedes» falsos", "int"),
    "prec_puedes": ("precisión de «Puedes»", "pct"),
    "rec_puedes": ("recall de «Puedes»", "pct"),
}


def _fmt(x: float | None, kind: str) -> str:
    if x is None or x != x:  # None or NaN (no sample had a value)
        return "—"
    if kind == "pct":
        return f"{100 * x:.0f} %"
    if kind == "int":
        return f"{x:.1f}".replace(".", ",")
    return f"{x:.2f}".replace(".", ",")


def _percentile(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def bootstrap(rows: list, metric: str, n: int, rng: random.Random) -> tuple[float | None, float, float]:
    point = config_metrics(rows)[metric]
    by_persona = {r.persona_id: r for r in rows}
    ids = sorted(by_persona)
    samples = []
    for _ in range(n):
        v = config_metrics([by_persona[rng.choice(ids)] for _ in ids])[metric]
        if v is not None:
            samples.append(v)
    if not samples:
        return point, float("nan"), float("nan")
    return point, _percentile(samples, 0.025), _percentile(samples, 0.975)


def paired(a: list, b: list, metric: str, n: int, rng: random.Random) -> tuple[float, float, float, float]:
    """Difference a - b on the personas both have, with its interval and the share of samples > 0."""
    ra, rb = {r.persona_id: r for r in a}, {r.persona_id: r for r in b}
    ids = sorted(set(ra) & set(rb))

    def diff(pick: list) -> float:
        return (config_metrics([ra[i] for i in pick])[metric] or 0) - (
            config_metrics([rb[i] for i in pick])[metric] or 0
        )

    point = diff(ids)
    samples = [diff([rng.choice(ids) for _ in ids]) for _ in range(n)]
    return point, _percentile(samples, 0.025), _percentile(samples, 0.975), sum(s > 0 for s in samples) / n


def groups(path: Path) -> dict[str, list]:
    out: dict[str, list] = {}
    for r in load_rows(path):
        if not r.errors:
            out.setdefault(f"{r.arch}:{r.budget}", []).append(r)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--pair", nargs=2, metavar=("A", "B"), help="e.g. multi:10 single:10")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    first = groups(args.files[0])
    lines = [f"# Intervalos de confianza al 95 % (bootstrap por personas, {args.n} muestras)", ""]
    if args.pair:
        second = groups(args.files[1]) if len(args.files) > 1 else first
        a, b = first[args.pair[0]], second[args.pair[1]]
        names = [f"{args.pair[0]} ({args.files[0].name})", f"{args.pair[1]} ({args.files[-1].name})"]
        lines += [
            f"Diferencia {names[0]} − {names[1]}, mismas personas.",
            "",
            "| métrica | diferencia | IC 95 % | muestras con diferencia > 0 |",
            "|---|---|---|---|",
        ]
        for m, (label, kind) in METRICS.items():
            d, lo, hi, share = paired(a, b, m, args.n, rng)
            k = "num" if kind == "int" else kind
            lines.append(f"| {label} | {_fmt(d, k)} | [{_fmt(lo, k)}, {_fmt(hi, k)}] | {100 * share:.0f} % |")
    else:
        lines += [
            "| configuración | personas | " + " | ".join(lbl for lbl, _ in METRICS.values()) + " |",
            "|---|---|" + "---|" * len(METRICS),
        ]
        for cfg, rows in sorted(
            first.items(), key=lambda kv: (kv[0].split(":")[0] != "multi", -int(kv[0].split(":")[1]))
        ):
            cells = []
            for m, (_, kind) in METRICS.items():
                p, lo, hi = bootstrap(rows, m, args.n, rng)
                cells.append(f"{_fmt(p, kind)} [{_fmt(lo, kind)}, {_fmt(hi, kind)}]")
            lines.append(f"| {cfg} | {len(rows)} | " + " | ".join(cells) + " |")
    text = "\n".join(lines) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
