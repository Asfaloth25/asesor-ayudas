"""Logic behind the card review app (scripts/revisar_fichas.py), kept apart so it can be tested.

Finds each fragment of a requirement's `legal_text` in its source (BOE article text or BOCM PDF),
locates the PDF page, highlights it, and stores the reviewer's verdicts in docs/revision_humana.yaml.
"""

from __future__ import annotations

import datetime as dt
import html
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
GRANTS = ROOT / "data" / "grants"
SOURCES = ROOT / "data" / "corpus" / "sources.yaml"
PERSONAS = ROOT / "data" / "personas"
PDF_CACHE = ROOT / "data" / "corpus" / "raw" / "pdf"  # gitignored with data/corpus/raw/
VERDICTS = ROOT / "docs" / "revision_humana.yaml"
AI_REVIEW = ROOT / "docs" / "revision_ia.yaml"  # the assisted review, shown next to each requirement

_SPLIT = re.compile(r"\s*\[[^\]]*\]\s*")  # [...] cuts and [editor notes]
_QUOTES = "\"“”«»'’"
_ART = re.compile(r"-art-(\d+)$")


# --------------------------------------------------------------------------- loading


def load_sources() -> dict[str, dict]:
    return {s["id"]: s for s in yaml.safe_load(SOURCES.read_text(encoding="utf-8"))}


def card_paths() -> list[Path]:
    return sorted(GRANTS.rglob("*.yaml"))


def load_card(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def card_comments(path: Path) -> list[str]:
    """The comments of a card (where its oracle simplifications are written down), one string per
    block of consecutive comment lines, the `reviewed:` line's own comment as a block of its own."""
    blocks: list[list[str]] = [[]]
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("#"):
            blocks[-1].append(s.lstrip("# ").rstrip())
            continue
        if blocks[-1]:
            blocks.append([])
        if line.startswith("reviewed:") and "#" in line:
            blocks[-1:] = [[line.split("#", 1)[1].strip()], []]
    return [" ".join(b) for b in blocks if " ".join(b).strip()]


def field_vocabulary() -> dict[str, str]:
    """`field` -> meaning, from the table in data/personas/README.md."""
    out = {}
    for line in (PERSONAS / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0].startswith("`"):
            for name in re.findall(r"`([^`]+)`", cells[0]):
                out[name] = f"{cells[2]} ({cells[1]})"
    return out


# --------------------------------------------------------------------------- matching


def fragments(legal_text: str) -> list[str]:
    """The checkable pieces of a legal_text: split on "[...]", at least 15 characters."""
    out = []
    for part in _SPLIT.split(legal_text):
        part = " ".join(part.split()).strip(" .,;:")
        if len(part) >= 15:
            out.append(part)
    return out


def fragment_regex(fragment: str) -> re.Pattern:
    """Matches the fragment up to whitespace, line breaks and quote style (case-insensitive).
    PDF hyphenation is undone beforehand by clean_pdf_text."""

    def word(w: str) -> str:
        return "".join(f"[{re.escape(_QUOTES)}]" if c in _QUOTES else re.escape(c) for c in w)

    parts = [word(w) for w in fragment.split()]
    return re.compile(r"\s+".join(parts), re.IGNORECASE)


def clean_pdf_text(text: str) -> str:
    """Undo PDF line hyphenation ("presta-\\nción" -> "prestación")."""
    return re.sub(r"(\w)-\n(\w)", r"\1\2", text)


@dataclass
class Match:
    fragment: str
    span: tuple[int, int] | None


def find(text: str, legal_text: str) -> list[Match]:
    out = []
    for f in fragments(legal_text):
        m = fragment_regex(f).search(text)
        out.append(Match(f, m.span() if m else None))
    return out


def pages_with(pages: list[str], fragment: str) -> list[int]:
    """Every page where a fragment is (also across a page break: page i then counts)."""
    rx = fragment_regex(fragment)
    out = [i for i, p in enumerate(pages) if rx.search(p)]
    if not out:
        out = [i for i in range(len(pages) - 1) if rx.search(pages[i] + "\n" + pages[i + 1])]
    return out


def highlight_html(text: str, matches: list[Match]) -> str:
    """The source text as HTML, the found fragments in <mark>, paragraphs kept."""
    spans = sorted(m.span for m in matches if m.span)
    out, pos = [], 0
    for a, b in spans:
        if a < pos:
            continue
        out.append(html.escape(text[pos:a]))
        out.append(f'<mark id="m{len(out)}">{html.escape(text[a:b])}</mark>')
        pos = b
    out.append(html.escape(text[pos:]))
    return "".join(out).replace("\n", "<br>")


def closest(fragment: str, text: str) -> str:
    """The passage of the source most similar to a fragment that is not literally there."""
    import difflib

    words = text.split()
    n = max(5, len(fragment.split()))
    best, best_r = "", 0.0
    for i in range(0, max(1, len(words) - n + 1), max(1, n // 4)):
        cand = " ".join(words[i : i + n])
        r = difflib.SequenceMatcher(None, fragment.lower(), cand.lower()).ratio()
        if r > best_r:
            best, best_r = cand, r
    return f"{best_r:.0%} parecido: «{best}»"


def best_page(pages: list[str], legal_text: str, citation: str = "") -> int:
    """The PDF page where a requirement's text is: most fragments found, then most words shared,
    then the page where the cited article starts (citation ids end in -art-N)."""
    frags = fragments(legal_text)
    words = {w.lower() for f in frags for w in re.findall(r"\w{5,}", f)}

    def score(i: int) -> tuple:
        text = pages[i]
        found = sum(bool(fragment_regex(f).search(text)) for f in frags)
        shared = len(words & {w.lower() for w in re.findall(r"\w{5,}", text)})
        return (found, shared)

    if not pages:
        return 0
    i = max(range(len(pages)), key=score)
    if score(i) == (0, 0) and (m := _ART.search(citation)):
        art = re.compile(rf"Art[íi]culo\s+{m.group(1)}\b")
        return next((j for j, p in enumerate(pages) if art.search(p)), 0)
    return i


# --------------------------------------------------------------------------- oracle


def oracle_counts(card_path: Path, req_id: str) -> dict[str, int]:
    """How the oracle marks this requirement over the 30 synthetic personas (full profile)."""
    from asesor.contracts import Grant, Persona
    from eval.oracle import gold_marks

    grant = Grant.model_validate(load_card(card_path))
    counts = {"yes": 0, "no": 0, "unknown": 0}
    for p in sorted(PERSONAS.glob("p*.json")):
        persona = Persona.model_validate_json(p.read_text(encoding="utf-8"))
        counts[gold_marks(grant, persona, full_information=True)[req_id]] += 1
    return counts


# --------------------------------------------------------------------------- verdicts


def load_ai_review(path: Path = AI_REVIEW) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_verdicts(path: Path = VERDICTS) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def save_verdict(card_id: str, req_id: str, verdict: dict, path: Path = VERDICTS) -> None:
    data = load_verdicts(path)
    data.setdefault(card_id, {})[req_id] = {**verdict, "fecha": dt.date.today().isoformat()}
    header = (
        "# Revisión humana de las fichas (scripts/revisar_fichas.py). Una entrada por requisito.\n"
        "# veredicto: ok | problema. Las notas de los «problema» son lo que hay que arreglar.\n"
    )
    path.write_text(header + yaml.safe_dump(data, allow_unicode=True, sort_keys=True), encoding="utf-8")


def card_status(card: dict, verdicts: dict) -> str:
    """'revisada' (reviewed: true), 'lista' (every requirement ok), 'problema', 'en curso' or 'pendiente'."""
    if card.get("reviewed"):
        return "revisada"
    mine = verdicts.get(card["id"], {})
    got = [mine.get(r["id"], {}).get("veredicto") for r in card["requirements"]]
    if "problema" in got:
        return "problema"
    if got and all(v == "ok" for v in got):
        return "lista"
    return "en curso" if any(got) else "pendiente"


def mark_reviewed(path: Path) -> None:
    """Set `reviewed: true` in the card file, keeping the rest of it (and its comments) as is."""
    text = path.read_text(encoding="utf-8")
    today = dt.date.today().isoformat()
    line = f"reviewed: true   # revisión humana {today} (docs/revision_humana.yaml)"
    new, n = re.subn(r"^reviewed:.*$", line, text, count=1, flags=re.M)
    if n != 1:
        raise ValueError(f"{path}: no `reviewed:` line")
    path.write_text(new, encoding="utf-8")
