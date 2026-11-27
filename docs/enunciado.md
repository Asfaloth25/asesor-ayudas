# Enunciado: MGP, proyecto final de cuatrimestre

> Transcripción en texto de [`enunciado.pdf`](enunciado.pdf) para poder buscar y citar. Si hay dudas, manda el PDF original.

El proyecto consiste en el diseño, implementación y análisis de un agente. Objetivos:

- definir un caso de uso (la automatización de un proceso mediante un agente)
- analizar alternativas y justificar las decisiones de diseño
- implementar y evaluar empíricamente el agente propuesto (en términos de eficacia y coste)

## 1. Tipo de agentes

Equipos de tres estudiantes. Cada equipo desarrolla una de estas opciones:

1. **Agente textual**: basado en generación textual.
2. **Agente multimodal**: recibe información de varias modalidades (p. ej. texto e imágenes) y genera texto.
3. **Sistema multi-agente**: varios agentes que colaboran y se coordinan para resolver una tarea compleja, cada uno con un rol (planificación, generación, verificación, crítica, etc.).

En todos los casos el agente puede someterse a fine-tuning o basarse en un LLM sin re-entrenarlo. Se puede continuar un agente previo o crear uno nuevo.

**Nuestra elección:** sistema multi-agente, con el LLM sin re-entrenar.

## 2. Elección del problema

Lo elige cada equipo. Ejemplos del enunciado:

1. Agente textual con RAG para análisis jurídico (inspiración: Harvey).
2. Agente multimodal para el ámbito sanitario (inspiración: OpenEvidence).
3. Sistema multi-agente de investigación: un agente principal que descompone la tarea, lanza subagentes en paralelo, sintetiza y responde con referencias (inspiración: el sistema de investigación multi-agente de Anthropic).

## 3. Propuesta inicial

Una página con: descripción del problema, motivación y aplicación, arquitectura tentativa, modelos/frameworks previstos y plan preliminar de evaluación. El equipo docente la valida o sugiere ajustes.

## 4. Recursos de GPU

1. **Servicio central de inferencia.** Qwen3.8-27B-FP8, disponible 24/7 para todos los equipos. Ya desplegado; se usa desde cualquier sesión de la DGX mediante un endpoint de inferencia. Varios equipos lo usan a la vez. Corre sobre un perfil MIG de 71 GiB. No hay que cargar ni configurar el modelo, y no hay acceso a la GPU subyacente para entrenar o cargar otros modelos.
2. **Perfil para entrenamiento y usos especiales.** Perfil MIG de 71 GiB para equipos que necesiten entrenar o usar otro modelo. Cada equipo elige, carga y configura su modelo y entorno.

Hay un documento guía aparte con las instrucciones de acceso a la GPU.

**Nuestra elección:** el servicio central (Qwen3.8-27B-FP8).

## 5. Entregables

1. **Repositorio de código (Git)** con estructura clara, documentación básica y tests unitarios cuando sea razonable.
2. **Landing page** (web) con el problema, la arquitectura, ejemplos de funcionamiento y resultados.
3. **Informe técnico de 3 páginas**: definición del problema, diseño del sistema, decisiones de arquitectura, experimentos, métricas de evaluación y análisis de resultados.
4. **Presentación oral** de unos 20 minutos con diapositivas: problema, arquitectura, decisiones de diseño, resultados y conclusiones. Se muestra la landing page.

## 6. Calendario

| Fecha | Hito |
|---|---|
| 11 de octubre | Propuesta inicial por email a los tres profesores. Asunto: `[MGP] PROPUESTA (ID alumno 1/ID alumno 2/ID alumno 3)` |
| 15 de octubre | Validación o ajuste de la propuesta (respuesta al email) |
| **29 de noviembre** | **Entrega final de repositorio, landing page e informe, por Moodle** |
| 1 y 2 de diciembre | Presentaciones orales |

## 7. Evaluación

Importa más la calidad del análisis que el rendimiento final. Se valora:

- claridad en la formulación del problema
- diseño razonado de la arquitectura
- comparación entre distintas alternativas
- análisis de trade-offs
- ablaciones o experimentos que permitan entender el comportamiento del sistema
- uso de métricas de evaluación adecuadas

El informe debe incluir una breve discusión sobre **escalabilidad**:

- qué cambios harían falta para llevar el sistema a producción
- limitaciones actuales del sistema
