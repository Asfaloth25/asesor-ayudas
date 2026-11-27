# Informe técnico (W9)

`informe.tex`: informe de 3 páginas que pide el enunciado (problema, diseño, decisiones de
arquitectura, experimentos, métricas, análisis de resultados y escalabilidad). En castellano, a dos
columnas. Ahora ocupa 2 páginas: la tercera es para los resultados, el análisis de fallos y, si
cabe, una figura (curva acierto–preguntas).

## Compilar

```bash
tectonic -X compile report/informe.tex     # descarga solo los paquetes que falten
```

También compila en Overleaf (pdfLaTeX o XeLaTeX). El `pdflatex` local de WSL es una instalación
mínima y no trae `microtype`.

## Lo que falta

Todo lo pendiente sale en **rojo** como `[PENDIENTE: …]` (macro `\pend`), y en la tabla de
resultados como `?`. Para encontrarlo: `grep -n 'pend{' report/informe.tex`.

| Pendiente | De dónde sale |
|---|---|
| Tabla E1/E2 (B frente a A, 0/5/10 preguntas) | `results/<run>.md` de `eval.analyze` (W8) |
| Macro-F1 y *recall* de «Casi» | Hay que añadirlos a `eval/analyze.py` |
| E3 con la reescritura de Qwen | `uv run python -m eval.rag_rewrite_eval --llm` en la DGX |
| 5 fallos analizados | Transcripciones de la evaluación (hoy `ResultRow` no las guarda) |
| Cifra de no solicitud de ayudas | Fuente pública (p. ej. informe de la AIReF sobre el IMV) |
| N.º final de fichas y estado de la revisión | W1 |
| Apellido de Marcos, URL del repo y de la landing | Equipo |
| Coste de *thinking* | Opcional: una ejecución con `ASESOR_LLM_THINKING=1` |
| Oráculo y «Podrías» | Actualizar la limitación si se corrige el oráculo |

Los números de E3 (tabla 2) y los datos de las personas (30, 10 arquetipos, 236/47/17) salen de la
rama `w1-fichas-eval-nocturna` a 27/11/2026: si cambian las fichas o se regeneran las personas,
hay que actualizarlos.
