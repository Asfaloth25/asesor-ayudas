**Asunto:** [MGP] PROPUESTA (ID_JAVIER_ESCOBAR/202213736/202204116)

# Propuesta — Asesor de ayudas públicas para la ciudadanía

**Equipo:** Javier Escobar Serrano · Javier Ahumada · Marcos

## Descripción del problema

Una persona en España rara vez sabe a qué ayudas públicas podría acceder. Cada ayuda vive en
una web distinta (BOE, Seguridad Social, SEPE, Comunidad de Madrid, Ayuntamiento) y sus
requisitos están escritos en lenguaje jurídico. Quien más las necesita es quien menos puede
leerlas: se pierden ayudas a las que se tiene derecho y, sobre todo, ayudas a las que *casi*
se tiene derecho, donde un solo requisito cambiable (inscribirse como demandante de empleo,
empadronarse) abriría la puerta.

## Motivación y aplicación

Construimos un **asesor, no un concesor**: un agente que hace de intérprete entre el español
coloquial de la ciudadanía ("me echaron en marzo", "vivo de alquiler con mi pareja") y el
lenguaje del BOE ("situación legal de desempleo", "unidad de convivencia"). El agente
entrevista a la persona, entiende su situación y devuelve una lista de ayudas con cada
requisito marcado (✓ cumple / ✗ no cumple / ? falta dato), explicado en lenguaje claro y
citado a la fuente oficial, en tres secciones:

- ✅ **Puedes solicitar** — cumple todos los requisitos.
- ❓ **Podrías tener derecho** — faltan datos para decidir.
- ⚠️ **Casi** — falla un solo requisito y es cambiable; se indica cómo cambiarlo.

Las convocatorias con plazo cerrado se muestran señaladas, para que la persona se prepare.
No calcula cuantías ni sustituye a una resolución administrativa: es orientación.

Alcance: Madrid en sus tres niveles (estatal, Comunidad de Madrid, Ayuntamiento), unas 28
ayudas. El diseño trata la jurisdicción como dato, de modo que añadir otra ciudad sea añadir
datos y no código; la extensión a otras ciudades y al ámbito nacional se discute en el
informe.

## Arquitectura propuesta

**Sistema multi-agente** textual, en español (entrada coloquial, salida formal):

1. **Agente de entrevista** — pregunta de una en una, eligiendo la pregunta que resuelve más
   ayudas a la vez, con un presupuesto máximo de preguntas y aceptando "no sé". Produce una
   ficha de hechos en palabras de la persona.
2. **Orquestador** — filtra las ayudas aplicables por jurisdicción y lanza en paralelo un
   **subagente evaluador por ayuda**.
3. **Evaluadores** — cada uno lee la ficha de hechos, los requisitos de su ayuda y los
   fragmentos del BOE recuperados (RAG), y marca cada requisito con su justificación y cita.
4. **Clasificador determinista** — asigna la sección a partir de las marcas (no lo decide el
   LLM) y un redactor genera el informe final.

Como línea base, un **agente único** con las mismas herramientas.

## Modelos y frameworks

Qwen3.8-27B-FP8 del servicio central de inferencia (sin reentrenamiento); LangChain 1.x y
LangGraph para agentes y subagentes; recuperación BM25 e híbrida con embeddings ligeros;
fichas de requisitos por ayuda extraídas con el LLM y revisadas a mano.

## Plan preliminar de evaluación

Conjunto de ~30 perfiles sintéticos de Madrid con distintos registros (coloquial, baja
alfabetización, español no nativo). Las etiquetas correctas se obtienen de forma determinista
a partir de las fichas revisadas, y un LLM simula a la persona respondiendo a la entrevista.

- **Métricas de eficacia:** acierto de sección por ayuda, precisión de "puedes solicitar",
  detección de casos "casi", citas existentes.
- **Métricas de coste:** preguntas realizadas, tokens, llamadas al modelo y latencia.
- **Comparación de alternativas:** multi-agente frente a agente único.
- **Ablación:** presupuesto de preguntas 0 / 5 / 10, con su curva de acierto frente a coste.
- **Análisis de fallos:** cinco sesiones concretas.
