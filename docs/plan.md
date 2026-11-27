# Project plan

The skeleton the team works from: what we build, how the work splits into workstreams people
can pick up, and the rules that keep three people from blocking each other. Implementation
choices belong to each workstream's owner and are listed as **open questions**, not decided here.

Design: [`superpowers/specs/2026-11-24-grant-assessor-design.md`](superpowers/specs/2026-11-24-grant-assessor-design.md).
Vocabulary: [`CONTEXT.md`](../CONTEXT.md). Contracts: [`interfaces.md`](interfaces.md).
Team board: [`dashboard.html`](dashboard.html).

## Course constraints

- Deliverables via Moodle **Sun 29 Nov**: Git repo (structure, docs, tests), landing page
  (problem, architecture, examples, results), **3-page** report (incl. scalability).
- Oral presentation ~**20 min** with slides, showing the landing page.
- Graded on analysis over raw performance: alternatives compared, trade-offs, ablations,
  adequate metrics, effectiveness **and** cost.

## What we build

A citizen describes their situation in colloquial Spanish; a multi-agent system interviews
them, judges every requirement of ~28 Madrid ayudas (estatal + Comunidad + Ayuntamiento)
against what they said and what the BOE says, and returns a cited checklist:
✅ Puedes solicitar · ❓ Podrías tener derecho · ⚠️ Casi (one changeable requirement fails).
One web page = landing + live demo with editable preset profiles and a backend selector.

## Workstreams

"Needs" lists only what a workstream must wait for; everything can start against the stubs in
`tests/contracts/`.

### W1 — Grant cards & corpus · **highest risk**
- **Output:** ~28 reviewed YAML cards (≈12 estatal, 8 CAM, 8 Ayuntamiento) + `data/corpus/sources.yaml`
  (url, licence, grant) + fetch script.
- **Needs:** nothing — start now. Everything downstream waits for reviewed cards.
- **Open questions:** final grant list; LLM-assisted extraction prompt and review workflow;
  which requirements get an `oracle`; how to cite pages that are not BOE.

### W2 — Retrieval (RAG)
- **Output:** `retrieve()` / `get_chunk()` (interface 2): ingest, chunking, BM25 + hybrid index.
- **Needs:** W1 sources (start on 2–3 grants).
- **Open questions:** chunker and sizes; embedding model on CPU vs. slice; λ for hybrid; index
  build at start-up vs. versioned.

### W3 — Assessor, sections & report
- **Output:** `assess_grant`, `compute_section`, `window_status` (interface 4) + report payload.
- **Needs:** interfaces 1–3 (stubs).
- **Open questions:** one LLM call per grant or per requirement; structured-output method with
  Qwen (tool call vs. JSON mode); retry on invalid output; plain-language style.

### W4 — Intake, orchestrator (B) & single agent (A)
- **Output:** `new_session` / `Session` (interface 5) for both architectures.
- **Needs:** W3 contract (stub).
- **Open questions:** how the next question is chosen (deterministic ranking of unknowns + LLM
  phrasing?); which grants to re-assess after each answer; parallelism; thinking mode on/off.

### W5 — Personas, oracle & simulated citizen
- **Output:** ~30 eval personas + 5 presets (interface 8), `oracle.py`, simulated-citizen agent.
- **Needs:** W1 card schema (stub cards first).
- **Open questions:** profile sampler; forcing near-miss coverage; register variation; how the
  simulated citizen says "no sé"; ~20 hand-checks.

### W6 — API & DGX deployment
- **Output:** FastAPI (interface 6), CORS + ngrok header (interface 7), `deploy/serve_ngrok.sh`
  (ARCA pattern: start backend, wait for `/health`, ngrok on own static domain), rate limit.
- **Needs:** W4 `Session` (stub until then).
- **Open questions:** session idle timeout; logging without PII; who runs `main`.

### W7 — Web (landing + chat + backend selector) · **high priority**
- **Output:** the mockup made real: landing sections, presets, live chat, editable fact panel,
  report, "En mantenimiento", backend dropdown with the four fixed backends in `web/backends.json`
  (`main`, `dev/escobar`, `dev/javi`, `dev/marcos`);
  static, hosted off-DGX (raspi or free host).
- **Needs:** nothing — start now against a mock backend that replays fixed events (interface 6).
- **Open questions:** frontend tech (vanilla JS vs. small framework); hosting; tú vs. usted in UI copy.

### W8 — Evaluation & experiments
- **Output:** `eval/run_eval.py`, metrics, plots; results for B vs. A, question budget 0/5/10,
  5 failures analysed (interface 9).
- **Needs:** W4 + W5.
- **Open questions:** measure endpoint throughput first; persona count; how tokens are counted.

### W9 — Report, slides & landing results
- **Output:** 3-page report, ~20-min slides, results section of the landing, backup screen video.
- **Needs:** W8 (structure and problem/architecture sections can start now).
- **Open questions:** report format (LaTeX/Word); slide tool; who does the final pass.

### W10 — End-to-end encryption · **extra, last**
- **Output:** browser ⇄ backend application-layer encryption (X25519 + AEAD), key fingerprint on
  the page, honest explanation text.
- **Needs:** W6 + W7 working.
- **Open questions:** libsodium/tweetnacl ⇄ PyNaCl; key per backend in the dropdown; key rotation.

## Critical path

**W1 → W2 → W3 → W4 → W8 → W9**, and **W1 → W5 → W8**. Late cards delay every result.
Start today: **W1**, **W7** (mock backend), **W3** and **W5** against stub cards, **W6** against a stub `Session`.

## Rules

1. `main` always runs: branch, PR, merge only with tests green.
2. Each workstream owns its folder; cross folders only through `docs/interfaces.md`.
3. The consumer writes the contract test and the stub for what it uses.
4. No secrets, raw corpus, indices or model files in git — scripts regenerate them.
5. Code and docstrings in English; anything a person reads (UI, report, slides) in Spanish.
6. Use the words in `CONTEXT.md`.
7. Never send real personal data to the model during development: presets and personas only.

## To decide as a team

- GitHub repo owner/name.
- Report and slides format.
- Web host: raspi or free host.
- UI address form: tú or usted.
