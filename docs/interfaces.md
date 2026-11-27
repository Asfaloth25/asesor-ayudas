# Interfaces between workstreams

Fixed contracts so every workstream can start today against a stub. Internals are each owner's
call; changing a contract needs agreement from the owners on both sides. Terms: [`CONTEXT.md`](../CONTEXT.md).
**The consumer writes the contract test and the stub for what it uses.**

Python types live in `asesor/contracts.py` (Pydantic v2). Names below are exact.

## 1. Grant card (W1 → W2, W3, W5)

One YAML per grant under `data/grants/<jurisdiction>/<id>.yaml`:

```yaml
id: es-sepe-subsidio-desempleo          # unique, kebab-case
name: Subsidio por desempleo
jurisdiction: {level: estatal, region: null, city: null}   # level: estatal | ccaa | municipal
official_url: https://...
sources: [boe-rdl-2-2024-art-274]       # source ids from data/corpus/sources.yaml
convocatoria: null                      # permanent right; else {opens: 2026-05-04, closes: 2026-06-15, recurring: annual | none}
reviewed: true                          # only reviewed cards are used by the agent and the eval
requirements:
  - id: inscrito_demandante             # unique within the card
    legal_text: "Figurar inscrito como demandante de empleo ..."   # as in the source
    plain_text: "Estar apuntado/a al paro en tu oficina de empleo"
    changeable: true
    how_to_change: "Inscríbete en tu oficina de empleo"            # required if changeable
    citation: boe-rdl-2-2024-art-274
    field: employment.registered_job_seeker                        # EVAL ONLY
    oracle: "employment.registered_job_seeker == True"             # EVAL ONLY
```

`asesor.grants.load_grants(dir) -> list[Grant]` validates; `field` and `oracle` are stripped
before anything reaches an agent prompt.

## 2. Retrieval (W2 → W3)

```python
retrieve(grant_id: str, query: str, k: int = 4) -> list[Chunk]
# Chunk: chunk_id: str, grant_id: str, source_id: str, url: str, text: str, score: float
```

Only chunks of that grant's sources. Empty list is valid. Every `chunk_id` returned must
resolve with `get_chunk(chunk_id) -> Chunk` (used to check citations).

## 3. Fact sheet (W4 → W3; W6 ⇄ W7)

```python
Fact:      id: str, text: str, origin: Literal["citizen", "edited"]
FactSheet: municipality: str | None, facts: list[Fact]
```

## 4. Assessment and section (W3 → W4, W8)

```python
assess_grant(facts: FactSheet, grant: Grant) -> GrantAssessment
# GrantAssessment: grant_id: str, marks: list[RequirementMark]
# RequirementMark: requirement_id: str, mark: Literal["yes","no","unknown"],
#                  fact_ids: list[str], explanation: str, citation: str | None

compute_section(grant: Grant, a: GrantAssessment) -> Literal["puedes","podrias","casi","no_aplica"]
window_status(grant: Grant, today: date) -> Literal["permanent","open","closed"]
```

Rules for `compute_section` (pure code): all `yes` → `puedes`; no `no` and ≥1 `unknown` →
`podrias`; exactly one `no`, on a `changeable` requirement → `casi`; else `no_aplica`.
A mark for a requirement id not in the card is dropped; a missing one counts as `unknown`.

## 5. Agent session (W4 → W6, W8)

```python
new_session(arch: Literal["multi","single"] = "multi", budget: int = 10, today: date | None = None) -> Session
Session.send(text: str) -> Iterator[Event]           # citizen message
Session.edit_facts(sheet: FactSheet) -> Iterator[Event]  # re-assess, no new questions
Session.usage -> Usage                                # tokens_in, tokens_out, llm_calls, seconds
```

Same `Session` is used by the API (W6) and by the evaluation (W8), so reported numbers come
from the real system.

## 6. Events and HTTP API (W6 → W7)

Each event is one JSON object (SSE `data:` line):

| `type` | fields |
|---|---|
| `message` | `role` (`assistant`\|`citizen`), `text` (streamed: may arrive in pieces with the same `id`), `id` |
| `question` | `text`, `options: list[str]` (always includes "No sé"), `n`, `budget` |
| `facts` | `sheet: FactSheet` |
| `report` | `grants: [{grant_id, name, jurisdiction, section, window, official_url, marks: [{requirement_id, plain_text, legal_text, mark, explanation, citation, how_to_change}]}]` |
| `status` | `phase` (`interview`\|`assessing`\|`done`) |
| `error` | `code`, `message` (Spanish, shown to the user) |

Endpoints:

```
GET  /health                         → {"status":"ok"|"down", "owner", "model", "archs":["multi","single"], "commit", "public_key"?}
POST /session {arch, budget}         → {"session_id"}
POST /session/{id}/message {text}    → SSE stream of events
POST /session/{id}/simulate {persona_id} → SSE stream (simulated citizen talks; "Tomar el control" = client stops reading and POSTs /message)
PUT  /session/{id}/facts {sheet}     → SSE stream (re-assessment)
GET  /presets                        → [{persona_id, label}]
```

## 7. Backend registry (W6 → W7)

Each teammate exposes their backend with **ngrok on their own free static domain** (fixed URL),
started by `deploy/serve_ngrok.sh` (ARCA pattern; `NGROK_ARGS=--url=<domain>.ngrok-free.app`).

- **Exactly four backends**, fixed in `web/backends.json` (committed, seen by every visitor):
  `main`, `dev/escobar`, `dev/javi`, `dev/marcos` —
  `[{"name": "main", "owner": "…", "url": "https://….ngrok-free.app"}, {"name": "dev/javi", "owner": "Javi", "url": "…"}, …]`.
  No way to add a backend from the UI (team decision).
- The **browser calls the backend URL directly**; the web host only serves static files.
- Every request sends header `ngrok-skip-browser-warning: 1` (skips ngrok's browser interstitial).
- Backend CORS: allow the web's origin(s), methods GET/POST/PUT, headers `Content-Type` and
  `ngrok-skip-browser-warning`.
- The web polls `{url}/health` every 30 s and offers only live backends; default `main`.

## 8. Personas (W5 → W8, W6 presets)

`data/personas/<id>.json`:

```json
{"id": "p017", "register": "colloquial|low_literacy|non_native", "preset_label": null,
 "narrative": "pues vivo en carabanchel con mis dos crios...",
 "hidden_profile": {"municipality": "Madrid", "employment": {"registered_job_seeker": false}, "...": "..."},
 "knows": {"assets.net_worth": false},
 "gold": {"es-sepe-subsidio-desempleo": "casi"},
 "gold_marks": {"es-sepe-subsidio-desempleo": {"inscrito_demandante": "no"}}}
```

`preset_label` set → shown as a button in the web.

## 9. Results (W8 → W9)

`results/<run>.jsonl`, one row per (persona, configuration):

`run, persona_id, arch, budget, model, commit, pred: {grant_id: section}, gold: {grant_id: section},
pred_marks, questions_asked, tokens_in, tokens_out, llm_calls, seconds, errors`
