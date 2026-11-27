# Grant Assessor — Design

*MGP · Proyecto final de cuatrimestre · 2026-11-24*
*Status: approved by the team (2026-11-24) · topic approved by teaching staff*

## 1. Intent

A citizen in Spain rarely knows which public ayudas they could claim. Each grant lives on a
different site (BOE, Seguridad Social, SEPE, Comunidad de Madrid, Ayuntamiento), with its own
requirements written in legal language. People miss grants they qualify for, and miss grants
they *almost* qualify for where one changeable fact (registering as job seeker, empadronarse)
would open the door.

The agent interviews the citizen about their situation, then returns a checklist of grants
grouped by how likely they are to qualify, with every requirement marked and cited. It does
**not** compute amounts and does **not** replace an official resolution: it is orientation.

**It is an assessor, not a grant giver — an interpreter between two languages.** The citizen
speaks everyday Spanish ("me echaron en marzo", "vivo con mi pareja en un piso alquilado");
the law speaks BOE ("situación legal de desempleo", "unidad de convivencia"). The agent's value
is translating both ways: understanding what the citizen says, understanding what the law
requires, judging whether one meets the other, and explaining the result back in plain words.
It is for people for whom the law is not easily read — not for those who already know it.
This is where the agentic advantage lies; a lookup table over structured fields would not
need an LLM.

Why this project (course goals): the assignment grades the *quality of the analysis* over
raw performance — design alternatives, trade-offs, ablations, right metrics, cost. This
domain gives a clean, checkable ground truth (requirements are discrete) and a natural
multi-agent shape (one assessor per grant), so alternatives can be measured, not argued.

Lineage: successor to the team's ARCA project (IMV + CAPI amount calculation with a trained
1.7B model). This one trades training and maths for breadth: many grants, a bigger model
(Qwen3.8-27B-FP8 on the course's central inference service), no fine-tuning.

## 2. User

**Citizen self-checking their own situation.** Not a social worker; not a business.

- **Spanish only.** (Team decision.)
- **Colloquial in:** the agent must understand everyday, low-literacy and non-native Spanish —
  slang, typos, vague dates, code-switching ("me echaron", "cobro en negro", "yo tener papeles
  desde 2022").
- **Formal out:** replies and report in correct standard Spanish, never mirroring slang.
  Legal terms are named once and explained in plain words, so the citizen can both
  understand the report and use the right term at the office. (Team decision.)

## 3. Goals, non-goals, anti-goals

**Goals**
- Conversational intake that learns the citizen's profile with as few questions as possible.
- Per-grant, per-requirement verdict (✓ cumple / ✗ no cumple / ? falta dato), each cited to an
  official source.
- Report in sections (below), with official link for each grant.
- Every requirement restated in plain language, and every verdict explained with reference to
  what the citizen actually said ("dijiste que te despidieron en marzo → situación legal de
  desempleo ✓").
- Jurisdiction-aware: Madrid city fully covered (3 layers); secondary city and national
  expansion argued in the report, built only if time allows.
- Empirical evaluation on effectiveness **and** cost, sized to what the brief requires: one
  comparison of alternatives, one ablation, the trade-off between them, concrete failures.

**Non-goals (for now)**
- Calculating amounts (that was ARCA).
- Action plan / document checklist / filing applications (option "B" — later).
- Uploading documents (nómina, padrón) — multimodal, later.
- Business subvenciones.
- Full national coverage of all 17 CCAA and municipalities.

**Anti-goals** (would make it a failure even if it runs)
- Inventing a grant or a requirement that is not in the sources.
- Telling someone they qualify with confidence when a requirement is unknown.
- Interrogating the citizen: long, repetitive or irrelevant questioning.
- Retaining personal data beyond the session.
- Plain-language restatements that change the legal meaning (simplifying into a wrong rule).
- Requiring the citizen to speak legal language to be understood.

## 4. Output: the report

Three visible sections, plus one hidden bucket. **The section is computed deterministically
from the requirement marks** — the LLM marks requirements, it never picks the section.

| Section | Rule |
|---|---|
| ✅ **Puedes solicitar** | every requirement ✓ |
| ❓ **Podrías tener derecho** | no ✗, at least one ? |
| ⚠️ **Casi — un requisito se puede cambiar** | exactly one ✗, that requirement is `changeable`, no other ✗ (? allowed) |
| (hidden) No aplica | ≥2 ✗, or 1 ✗ that is not changeable |

Sketch:

```
✅ Puedes solicitar
  Bono Social Eléctrico                       [Estatal]
   ✓ Titular del suministro  ✓ Ingresos < umbral  ✓ Vivienda habitual
   → Cómo solicitarlo: comercializadora de referencia · RD 897/2017 art. 3

❓ Podrías tener derecho (faltan datos)
  Renta Mínima de Inserción                   [Comunidad de Madrid]
   ✓ Residencia en la CAM  ✓ Edad 25–65  ? Patrimonio bajo el límite
   → Falta saber: tu patrimonio

⚠️ Casi — un requisito te falla, pero se puede cambiar
  Subsidio por desempleo                      [Estatal]
   ✓ Prestación agotada  ✓ Rentas < 75 % SMI  ✗ Inscrito como demandante de empleo
   → Cómo cambiarlo: inscríbete en tu oficina de empleo
```

**Application windows.** Many regional/municipal ayudas are *convocatorias* that open for a
few weeks a year. A grant whose window is closed is **still shown in its section, flagged**
("Plazo cerrado — la última convocatoria abrió en mayo de 2026; suele repetirse cada año"),
so the citizen can prepare. Permanent rights (IMV, subsidios) carry no window. Window status
is computed from the card's dates and the session date, not by the LLM. (Team decision.)

Footer disclaimer: orientation only, check with the administering body.

## 4b. Web: landing + demo (team decisions, 2026-11-24)

**One site** = landing page (problem, architecture, example sessions, results) + live demo
("Pruébalo"). Same link for the professor and the presentation.

```
┌────────────────┬───────────────────────────────┬─────────────────────────┐
│ PERFILES       │ CHAT                          │ LO QUE HAS CONTADO   ✎  │
│ [Madre sola…]  │ 🤖 Cuéntame tu situación...   │ • Vive en Carabanchel ✎✕│
│ [Parado 55+]   │ 👤 me echaron en marzo y...   │ • Despedido 03/2026  ✎✕ │
│ [Joven alquiler│ 🤖 ¿Estás apuntado al paro?   │ ? Patrimonio: no sabe   │
│ [Empezar de 0] │ [Tomar el control]            │ [+ dato] [Volver a evaluar]
├────────────────┴───────────────────────────────┴─────────────────────────┤
│ RESULTADO   ✅ Puedes solicitar  ❓ Podrías  ⚠️ Casi                       │
└──────────────────────────────────────────────────────────────────────────┘
```

- **Preset profiles are a product feature:** common profiles ("madre sola con dos hijos",
  "parado mayor de 52"…) a citizen can start from and then edit by hand.
- **Clicking a preset runs an automatic conversation:** the simulated citizen answers the
  agent on its own, streamed live; the fact panel fills as it goes. "Tomar el control" stops
  the simulation and lets the visitor continue typing. "Empezar de 0" = empty chat.
- **What the user said is always visible and editable** (fact panel): edit / delete / add a
  fact, then "Volver a evaluar" re-runs assessment **without repeating the interview**.
- **No "expected result" shown** for presets — the page stays a citizen product; evaluation
  lives in the results section.
- Clicking a requirement in the report expands its BOE text, plain explanation and official
  link. (Claude's call.)
- Initial presets (~5): madre sola con 2 hijos · parado mayor de 52 · joven <35 de alquiler ·
  pensionista con ingresos bajos · persona migrante con papeles recientes. (Claude's call.)
- Visual style: sober, sede-electrónica-like but readable. (Claude's call.)
- **The landing's "ejemplos de funcionamiento" are the live preset profiles** — run them,
  then modify the facts and re-assess. Being editable is the point (team decision). The screen
  recording is only the projector fallback, not page content.

**Deployment**
- **Web (static landing + chat UI + thin relay) is hosted independently of the DGX:** free host
  or the team's Raspberry Pi. Always up.
- **Agent backend, corpus, grant cards and retrieval run on the DGX**, next to the model, so
  tool calls stay low-latency. Accept a slow (~5 min) start-up over ~300 ms per tool call.
- Web reaches the backend through a tunnel from a DGX session. **Health check:** if the backend
  (or the model behind it) does not answer its health endpoint, the chat shows
  **"En mantenimiento"** and disables input/presets. No fallback model.
- Rate limit per visitor (shared class endpoint).
- **Availability (team decision):** web always up; backend + model brought up by hand only
  when needed (the live demo at the presentation). Otherwise "En mantenimiento".
- **Grading window (team decision):** the team asks the professor to say when they will review;
  the backend is opened for an 8-hour session then.
- **Recorded demo = screen recording (team decision):** the team records the screen while
  using the live system and plays the video on the projector if the live demo fails. No replay
  feature in the web.

**Backend shape (Claude's calls)**
- FastAPI on the DGX; endpoints: `GET /health` (backend + model), `POST /session` (id +
  public key), `POST /session/{id}/message` (SSE stream), `POST /session/{id}/simulate` (preset
  → simulated citizen), `PUT /session/{id}/facts` (edit facts → re-assess, no re-interview).
- Session state in memory only; dropped on close or after 30 min idle.
- One LangGraph graph serves both the web and the evaluation harness (eval calls the same API),
  so reported numbers come from the real system.
- Heavy steps offline: corpus ingest, card extraction, persona generation are scripts; their
  outputs are versioned or rebuilt at start-up (~5 min start-up accepted).
- Simulated citizen is another agent in the same backend (presets + evaluation).

**Backend selector (team decision)** — the web is also the team's test bench:
- Each teammate can run their own backend in their own DGX session, exposed with **ngrok on
  their own free static domain** (fixed link). **Exactly four backends**, fixed in
  `web/backends.json` in the repo: `main`, `dev/escobar`, `dev/javi`, `dev/marcos`. No way to add
  one from the UI (team decision).
  The browser calls the ngrok URL directly; the web host only serves static files. Requests send
  `ngrok-skip-browser-warning`; the backend allows CORS from the web origin.
- The web polls `/health` on every registered backend and shows a **dropdown of the live ones**
  (owner, model, architecture, commit). One is designated **main** (stable); the others are
  dev. Visitors default to main; teammates pick theirs to test without anyone else bringing
  anything up.
- **The web is high priority:** it counts towards the grade and is how the team tests models.

**Encryption of user messages (team decision; separate extra workstream, last priority)**
- Browser ⇄ DGX backend application-layer encryption: browser encrypts each message with the
  backend's public key (X25519 + AEAD, e.g. libsodium/tweetnacl ⇄ PyNaCl); the web host,
  relay and tunnel provider only ever see ciphertext; replies come back encrypted to a
  per-session browser key.
- **Honest scope:** the backend and the model must read plaintext to understand Spanish, so
  plaintext exists inside the DGX (agent process and the shared vLLM service). "End-to-end"
  means citizen ⇄ assessor, not citizen ⇄ nobody. The page explains this.
- Key authenticity: backend public-key fingerprint shown on the page and pinned in the
  frontend build, so the relay cannot swap keys.
- Nothing stored after the tab closes.

## 5. Constraints

- **Deadline:** repo + landing page + 3-page report due **Sun 29 Nov 2026** (Moodle).
  Oral presentation (~20 min, shows landing page) **1–2 Dec**. Work starts Tue 24 Nov.
- **Team of three:** Javier Escobar, Javi (Javier Ahumada), Marcos.
- **Model:** Qwen3.8-27B-FP8 on the central vLLM service (OpenAI-compatible endpoint,
  reachable from DGX sessions). No access to its GPU. Any other model (e.g. embeddings) must
  run on CPU or on the separate training/special-use MIG profile.
- **High-level libraries allowed and encouraged.** Course stack: LangChain 1.x
  (`create_agent`, middleware), LangGraph (checkpointer, interrupts), Deep Agents, CrewAI
  (see `../use_case_walkthrough`, `../agent_guardrails`).
- **Sources must be public and licence-documented** (BOE, sede electrónica pages).
- **Personal data:** session-only; PII redaction in logs/traces.
- Deliverables require: Git repo with clear structure, basic docs, unit tests where
  reasonable; report must include a scalability section (production changes + limitations).
- **Governing brief:** `MGP_Proyecto_final_cuatrimestre_1.pdf` (this course's final project),
  *not* the ARCA práctica rubric — no API contract, Docker endpoint or grading script is
  required. Deliverables: Git repo (clear structure, basic docs, unit tests where reasonable),
  landing page (problem, architecture, examples, results), 3-page technical report (problem,
  design, architecture decisions, experiments, metrics, analysis, scalability: production
  changes + limitations), ~20-min oral with slides showing the landing page. Grading values
  analysis over raw performance: problem clarity, reasoned architecture, comparison of
  alternatives, trade-offs, ablations, adequate metrics.
- Proposal: approved by the teaching staff for this topic.

## 6. Approaches considered

| | A. Single agent | **B. Multi-agent (chosen)** | C. Fixed pipeline |
|---|---|---|---|
| Shape | One `create_agent` with tools: search grants, get requirements, ask user, mark | Intake agent + orchestrator + one assessor subagent per candidate grant, deterministic sectioner, report writer | Hard-wired LangGraph: extract → filter → judge → report; LLM only at narrow points |
| Pros | Fewest calls, simplest | Per-grant context isolated; parallel fan-out; scales by adding grants; matches walkthrough delegation and the "multi-agente" option | Cheapest, most predictable |
| Cons | Context grows with grants × requirements; 30–40 Madrid grants stress it | More calls → more tokens; coordination code | Least agentic; adaptive questioning hard to express |

**Chosen: B.** Team picked it. **A is kept as the baseline** (same tools, same data, same
eval) so the report can show what multi-agent buys and what it costs. C is not built; it is
discussed as the production-hardening direction.

## 7. Architecture (B)

```
citizen ⇄ Intake agent ("grill") ──profile──▶ Orchestrator
              ▲                                  │ jurisdiction filter → candidate grants
              │                                  ▼ fan-out (parallel)
        next question ◀── ? aggregator ◀── Assessor subagent × grant
                                                   (requirement card + retrieved chunks
                                                    → ✓/✗/? per requirement, cited)
                                                   │
                                     deterministic sectioner ──▶ Report writer ──▶ report
```

**Intake agent** — recycles the `grill-me` pattern:
- One question at a time; each question offers likely answers ("¿Alquiler, propiedad o
  cedida?").
- Walks the eligibility "decision tree": prefers the question whose answer would move the most
  candidate grants between sections (from the ? aggregator).
- Never asks what is inferable (age from birth date, CCAA from municipality) or already said.
- Changes vs. grill-me: not relentless — **hard question budget** (default 10); "no sé" is
  always a valid answer and leaves the requirement as ?.
- Output: a **fact sheet in the citizen's own terms** — a list of short factual statements
  ("vive en Carabanchel desde 2021", "despedido en marzo de 2026", "dos hijos de 4 y 9 años",
  "no sabe su patrimonio") plus the municipality (needed for the jurisdiction filter). **No
  typed profile fields reach the assessors** — typed fields exist only in the eval oracle.
  Intake knows what to ask from the plain-language text of the requirements still marked ?.
  (Team decision.)

**Orchestrator** — maps municipality → applicable jurisdictions (estatal + CCAA + city),
selects candidate grants, fans out assessors, gathers marks, loops back to intake while
budget remains and ? marks could still change a section.

**Assessor subagent (one per grant)** — the interpreter. Inputs: the fact sheet, that
grant's requirement card (legal text + plain-language restatement), retrieved corpus chunks for
that grant. It does the real judging: does what the citizen said satisfy what the law says?
Output per requirement: mark ✓/✗/?, the citizen fact(s) it relied on, a one-line plain
explanation, citation (chunk/source id). Must return ? rather than guess when the facts don't
settle it.

**Sectioner** — pure Python, rules in §4. Unit-tested.

**Report writer** — renders sections in plain Spanish with citations and official links.
Can be a template plus a short LLM paraphrase; citations validated against the corpus.

**Guardrails** — PII redaction middleware on traces/logs; citation existence check; no
section claims beyond what the sectioner computed.

## 8. Data

### 8.1 Grant cards (the core asset)

One YAML file per grant, e.g. `grants/madrid/ayto/tarjeta_familias.yaml`:

```yaml
id: es-sepe-subsidio-desempleo
name: Subsidio por desempleo
jurisdiction: {level: estatal, region: null, city: null}
official_url: https://...
sources: [boe-rdl-2-2024-art-274, sepe-subsidio-faq]
convocatoria: null        # permanent right; for calls: {opens: 2026-05-04, closes: 2026-06-15, recurring: annual}
requirements:
  - id: inscrito_demandante
    legal_text: Figurar inscrito como demandante de empleo ...   # as written in the source
    plain_text: Estar apuntado al paro en tu oficina de empleo     # restatement for citizens
    field: employment.registered_job_seeker                        # eval only
    changeable: true
    how_to_change: Inscríbete en tu oficina de empleo
    citation: boe-rdl-2-2024-art-274
    oracle: "profile.employment.registered_job_seeker == True"   # eval only
```

- Built **semi-automatically**: LLM extracts requirements from the official text, a team
  member reviews and fixes every card. Reviewed cards are ground truth.
- `field` and `oracle` are used **only by the evaluation label oracle**, never shown to the
  agent. `plain_text` is reviewed for faithfulness to `legal_text`.

### 8.2 Coverage target

| Layer | Target grants |
|---|---|
| Estatal | ~12 (IMV, CAPI, subsidios SEPE, PNC, bono social eléctrico/térmico, Bono Alquiler Joven, deducción maternidad, prestación hijo a cargo con discapacidad, becas MEC, …) |
| Comunidad de Madrid | ~8 (RMI, ayudas alquiler, becas CAM, …) |
| Ayuntamiento de Madrid | ~8 (ayudas emergencia social, Tarjeta Familias, comedor, …) |
| Secondary city (optional, only if time allows) | ~6–8, one CCAA + one city |

Final list is the builder's call within these targets; prefer grants with clear, discrete
requirements.

### 8.3 Corpus

Official pages and BOE articles for every grant, ingested with a reproducible script, chunked,
tagged `{grant_id, level, region, city, source_id}`. Retrieval: BM25 (default) and hybrid with
a small embedding model on CPU. Sources and licences listed in the repo.

### 8.4 Evaluation set (synthetic)

- **Persona generator:** samples structured hidden profiles, deliberately covering
  thresholds, near-misses (exactly one changeable ✗) and missing-knowledge cases. Target
  ~30 Madrid personas (more if endpoint throughput allows).
- **Label oracle:** runs each card's `oracle` predicates on the hidden profile → gold mark
  per requirement → gold section per grant (via the same sectioner).
- **Simulated citizen:** an LLM role-plays the persona; opening message is a natural-language
  narrative in everyday register (never legal vocabulary), with register varied across
  personas: standard colloquial, low literacy (typos, vague dates), non-native Spanish; answers questions only from the hidden profile; says "no sé" for things that
  persona would plausibly not know (field flag `knows_it`).
- ~20 personas hand-checked by the team for oracle sanity.

## 9. Evaluation

**Effectiveness**
- Section accuracy per grant (4-way: puedes / podrías / casi / no aplica); macro-F1.
- "Puedes solicitar" precision (false positives are the costliest error) and recall.
- Near-miss recall (did "casi" grants surface).
- Requirement-level mark accuracy (✓/✗/?) — localises errors.
- Hallucination rate: grants/requirements not in the cards; citation existence.
- Explanation grounding: does each verdict cite a fact the citizen actually stated (fact
  sheet vs. hidden profile) — catches invented facts.

**Cost**
- Questions asked per session; tokens in/out; LLM calls; wall-clock latency.

**Running the experiments (Claude's call)**
- Measure endpoint throughput on day 1; size the persona count from it (~30 Madrid personas).
- One factor at a time from the B default configuration, not a full grid.
- Cache intake transcripts per persona so optional ablations can replay the same
  conversation instead of re-interviewing.
- Long runs go through the DGX job runner (no SSH; see the `dgx-runner` workflow used in ARCA).

**Why evaluate at all.** The brief makes it most of the grade: objective "implementar y
evaluar empíricamente el agente propuesto (en términos de eficacia y coste)"; graded on
"comparación entre distintas alternativas", "análisis de trade-offs", "ablaciones o
experimentos", "métricas de evaluación adecuadas"; the report must contain experiments,
metrics and analysis of results. It does not ask for exhaustive evaluation. (Team decision:
minimum set below.)

**Required experiments** — one per brief criterion:

| Brief criterion | Experiment |
|---|---|
| Comparison of alternatives | **B (multi-agent) vs. A (single agent)** |
| Ablation | **Question budget 0 / 5 / 10** → accuracy-vs-questions curve |
| Trade-offs | From the two above: accuracy vs. tokens / calls / latency |
| Adequate metrics | Section accuracy, "puedes solicitar" precision, cost metrics above |
| Behaviour understanding | **Failure analysis of 5 concrete sessions** |

**Optional, only if time allows** (in this order): evidence (cards vs. RAG vs. both); intake
style (grill vs. fixed questionnaire vs. one-shot); jurisdiction filter on/off; secondary-city
generalisation.

## 10. Decided vs. left to the builder

**Decided by the team**
- Topic: general grant assessor (idea 2), not ARCA extension.
- User: citizen.
- Geography: Madrid (estatal + CAM + Ayto) first, secondary cities next, national last.
- Evaluation: minimum set that covers the brief (A vs. B, question-budget ablation, 5
  failures); other experiments optional.
- Output: report only (option A) with ✓/✗/? checklist and three sections incl. near-miss for
  changeable requirements.
- Intake recycles grill-me.
- Spanish only; colloquial in, formal out.
- Grants with a closed application window are shown, flagged with last window dates.
- Framing: assessor/interpreter between citizen language and BOE language, not a grant giver.
- Assessors judge from free-text facts + legal text (option a), not typed fields.
- Eval data: synthetic.
- Architecture: B (multi-agent).

**Calls made in this document (Claude's, open to correction)**
- Single agent (A) kept as baseline.
- Section computed deterministically from marks.
- Hard question budget (10) and "no sé" allowed.
- YAML grant cards (legal + plain text) with eval-only field/oracle; semi-automatic extraction
  + human review.
- Persona/eval size (~30 Madrid), simulated citizen via LLM.
- LangChain 1.x + LangGraph; BM25 default, hybrid on CPU.
- PII redaction in traces.

**Left to the builder**
- Repo layout, module names, test layout.
- Exact grant list within §8.2 targets; which secondary city (if built).
- Frontend technology for the single landing + chat page (see §4b; hosted off-DGX).
- Tunnel from the DGX session to the web host (pattern: ARCA's `smoke/serve_ngrok.sh`).
- Prompt wording; chunking parameters; parallelism mechanism.
- Work split and day-by-day schedule within the deadline.

## 11. Open questions / risks

- Central endpoint tool-calling: must verify vLLM serves Qwen3.8-27B with auto tool choice
  (the walkthrough's `--check-model` probe).
- Qwen3 thinking mode inflates tokens; decide on/off per role and report the cost.
- Five days for corpus + cards + personas + two architectures + experiments + report + landing
  page: tight even with the minimum experiment set; optional items stay optional.
