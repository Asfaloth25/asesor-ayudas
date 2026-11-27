# Context — shared vocabulary

Use these words in code, docs, the report and the slides. Code is in English; text for people
(UI, report, slides) is in Spanish — the Spanish term is given for each.

| Term (code) | Español | Meaning |
|---|---|---|
| **Citizen** | ciudadano/a | The user: a person checking which ayudas they could claim. Speaks colloquial Spanish. |
| **Grant** | ayuda | One public benefit (IMV, Bono Social, RMI…). Never "subvención" (that is for businesses — out of scope). |
| **Jurisdiction** | ámbito | Who runs a grant: `estatal`, `ccaa` (Comunidad de Madrid), `municipal` (Ayuntamiento de Madrid). |
| **Grant card** | ficha de ayuda | The YAML file describing one grant: its requirements, sources, window. Reviewed by a person; the ground truth. |
| **Requirement** | requisito | One condition of a grant, with its legal text, a plain restatement, and whether it is changeable. |
| **Changeable** | cambiable | A requirement the citizen could come to meet by acting (registering as job seeker, empadronarse). Age is not changeable. |
| **Convocatoria** | convocatoria / plazo | The application window of a grant that is not a permanent right. Open, closed or permanent. |
| **Fact** | hecho | One short statement about the citizen, in their terms ("despedida en marzo de 2026"). |
| **Fact sheet** | lo que has contado | All facts of a session plus the municipality. What assessors judge from. Editable in the web. |
| **Mark** | marca | Verdict on one requirement: `yes` ✓ cumple · `no` ✗ no cumple · `unknown` ? falta dato. |
| **Section** | sección | Where a grant lands in the report, computed by code from its marks: `puedes` ✅ Puedes solicitar · `podrias` ❓ Podrías tener derecho · `casi` ⚠️ Casi · `no_aplica` (hidden). |
| **Near miss** | casi | Exactly one ✗, on a changeable requirement, no other ✗. |
| **Intake** | entrevista | The agent that talks with the citizen and builds the fact sheet (grill-me style). |
| **Question budget** | presupuesto de preguntas | Maximum questions the intake may ask (default 10). |
| **Assessor** | evaluador | Subagent that judges one grant: facts + legal text + retrieved chunks → marks. |
| **Orchestrator** | orquestador | Filters grants by jurisdiction, fans out assessors, decides whether to ask more. |
| **Architecture B / multi** | multi-agente | The chosen system: intake + orchestrator + one assessor per grant. |
| **Architecture A / single** | agente único | Baseline: one agent with the same tools. |
| **Report** | informe / tu resultado | The final checklist shown to the citizen. |
| **Persona** | perfil | A synthetic citizen for evaluation: hidden profile + narrative + what they know. |
| **Preset** | perfil común | A persona exposed as a button in the web. |
| **Hidden profile** | perfil oculto | Typed fields of a persona. Only the oracle and the simulated citizen see it — never the agent. |
| **Oracle** | oráculo | Code that applies each card's `oracle` predicates to a hidden profile → gold marks and sections. |
| **Simulated citizen** | ciudadano simulado | LLM that role-plays a persona, answering from the hidden profile only. |
| **Backend** | backend | One running agent server on the DGX. Several can be registered; one is `main`. |
| **Main** | main | The stable backend visitors use by default. |
