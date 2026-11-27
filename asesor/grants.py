"""Load and validate grant cards (interface 1). Owner: W1."""

from __future__ import annotations

from pathlib import Path

import yaml

from asesor.contracts import Grant

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "data" / "grants"


def load_grants(
    dir: Path | str = DEFAULT_DIR,
    *,
    only_reviewed: bool = True,
    eval_fields: bool = False,
) -> list[Grant]:
    """Load every `<jurisdiction>/<id>.yaml` under `dir`.

    By default only reviewed cards are returned and the eval-only `field` / `oracle` are
    stripped, so the result is safe to put in an agent prompt. The eval oracle (W5) passes
    `eval_fields=True`.
    """
    grants: list[Grant] = []
    seen: set[str] = set()
    for path in sorted(Path(dir).rglob("*.yaml")):
        grant = Grant.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
        if grant.id != path.stem:
            raise ValueError(f"{path}: id {grant.id!r} does not match file name")
        if grant.id in seen:
            raise ValueError(f"{path}: duplicate grant id {grant.id!r}")
        seen.add(grant.id)
        if only_reviewed and not grant.reviewed:
            continue
        if not eval_fields:
            grant = grant.model_copy(
                update={
                    "requirements": [
                        r.model_copy(update={"field": None, "oracle": None}) for r in grant.requirements
                    ]
                }
            )
        grants.append(grant)
    return grants
