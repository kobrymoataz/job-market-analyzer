# v1.0.0: consolidación y evaluación

Publicada el 7 de diciembre de 2026. Commit de la etiqueta: `e4032a8418624d7d9aa18c1db78b7151c9167932`.

Base publicada: v0.10.0, commit `0efe5f2e56ec78008bfdf30f898857a08042789d`, árbol `ff2cf60827e64a1cb97af3719e1a03a25a089854`. La reconstrucción local de los 56 archivos coincidió con el árbol publicado antes de modificar el código.

## Cambios

- Versión interna, imagen Docker y agente de usuario de recopilación: 1.0.0. Dependencias directas y modelos sin cambios.
- `scripts/evaluar_supervisor.py`: 15 casos fijados sobre el demo conocido; 11 comparables sin IA. Guarda resultados, rutas, modos, reintentos, abstenciones, respaldos y tiempos. Verifica una consulta a la clasificación guardada, dos casos RAG y una pregunta que requiere dos herramientas. No interpreta un éxito de reglas como éxito de tool calling.
- `scripts/evaluar_reales.py`: etiqueta por nombres de categorías; reanuda el progreso, utiliza un archivo de etiquetas nuevo y no hereda anotaciones antiguas. Evalúa el clasificador de producción sobre el CSV histórico exacto, con hash de captura y etiquetas, sin recolección ni relimpieza. Resultados independientes por intento, matriz de confusión completa, precisión, recall y F1 por clase con denominadores explícitos.
- `agents/rag.py` y `panel_data.py`: lectura histórica común, verificación de ruta local y rechazo de enlaces simbólicos en archivos y directorios de la captura. La consulta RAG conserva el filtro de caducidad; la evaluación histórica conserva la muestra original.
- `graph.py`: verifica la huella del CSV frente al análisis antes de ejecutar el clasificador, evitando clasificar una entrada modificada con igual número de filas.
- `panel.py`: guía de uso sin peticiones automáticas, denominadores históricos explícitos, métricas y tablas para las herramientas, enlaces a fuentes originales y exportación local de la consulta con su traza. Se oculta el apartado de clasificación de un informe cuando la clasificación deja de ser verificable.
- Documentación de ejecución reproducible y protocolo de evaluación. Los documentos históricos se conservan.

## Verificación previa en el entorno de preparación

| Prueba | Resultado observado |
| --- | --- |
| Compilación y ayuda de los evaluadores | Correctas |
| Pruebas anteriores (170) tras la auditoría | 147 ejecutadas correctamente; 23 omitidas |
| Suite ampliada (191) | 165 ejecutadas correctamente; 26 omitidas; 0 fallos |
| Pruebas nuevas del protocolo y auditoría | 18 correctas; 1 omitida por falta de LangGraph |
| Validación de los 11 casos comparables sin IA mediante llamadas directas a reglas y herramientas | Correcta en prueba determinista |

Las omisiones corresponden a dependencias de integración no disponibles en el entorno de preparación (LangGraph, Streamlit, ChromaDB y LangChain-Ollama). En ese entorno previo no se ejecutaron Ollama ni Docker real. La verificación posterior en el equipo de desarrollo completó las 191 pruebas en ambos entornos sin omisiones.

## Validación de la versión publicada

- macOS: 191/191 pruebas, 14,361 s.
- Docker: 191/191 pruebas, 21,561 s; contenedor Healthy.
- Supervisor + RAG: 4/4 casos estrictos en macOS y 4/4 en Docker.
- Comprobación del despliegue Docker con Ollama y clasificación: correcta.
- Evaluación ampliada del supervisor: 11/11 casos sin IA y 15/15 resultados finales con Ollama, de los cuales 12 de los 13 casos con herramientas se resolvieron mediante llamadas nativas.

Los resultados agregados y sus limitaciones se resumen en [validación de v1.0.0](validacion-v1.0.0.md).

## Decisiones y límites

Se conserva la arquitectura y se prioriza evaluación y reproducibilidad sobre nuevas funcionalidades. La evaluación real congela la captura histórica; no describe necesariamente ofertas todavía abiertas. El protocolo exige etiquetado humano previo, pero el programa no puede certificar independencia o acuerdo entre anotadores. La evaluación RAG demo exige evidencia literal de la oferta esperada y las tecnologías de referencia; esto no prueba relevancia general ni ausencia de alucinaciones. Las comprobaciones de rutas y huellas no constituyen una auditoría de seguridad exhaustiva ni protegen frente a un atacante con control completo del sistema de archivos. Las dependencias directas fijadas no son un lockfile completo; los modelos y la imagen base tienen etiquetas que pueden cambiar.

La etiqueta v1.0.0 se conserva sin cambios. Esta actualización documental registra las comprobaciones realizadas y no implica cambios en el código ni una nueva ejecución de las pruebas. La evaluación independiente del clasificador y la evaluación sistemática de RAG real permanecen pendientes.
