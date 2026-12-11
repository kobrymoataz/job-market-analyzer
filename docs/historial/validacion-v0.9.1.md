# Validación funcional de v0.9.1

Fecha: 6 de diciembre de 2026. Evidencia: registros de ejecución del estudiante en macOS Intel y Docker. Etiqueta publicada: `v0.9.1`, commit `7d114faf4224b7728d2ff7afc90ee0096b92a661`. El historial de incidencias se conserva en [correccion-v0.9.1.md](correccion-v0.9.1.md).

| Comprobación | Resultado observado |
| --- | --- |
| Pruebas automatizadas macOS | 127/127; 10.967 s |
| Pruebas automatizadas Docker | 127/127; 16.109 s |
| Construcción imagen 0.9.1 | Correcta; contenedor Healthy |
| Nomic y ChromaDB | Recuperación demo correcta (`demo-2`) |
| Generación RAG demo macOS | `modo: rag`, cita literal válida, OK |
| Generación RAG demo Docker | `modo: rag`, cita literal válida, OK |
| Git | Commit y etiqueta publicados; main sincronizada |

El modelo de embeddings se importó desde el GGUF F16 oficial de Nomic, con SHA-256 verificado (`f7af6f66802f4df86eda10fe9bbcfc75c39562bed48ef6ace719a251cf1c2fdb`). La descarga desde el registro de Ollama había fallado por TLS; no se desactivó la validación de certificados. El ID local observado fue `10eb3436e46b`.

## Captura real y limitación observada

- Consulta de recopilación: `software engineer`, una página, filtro ES y política geográfica adicional.
- 20 registros revisados, 4 excluidos por ámbito; 16 válidos. Cobertura de menciones de competencias: 93.75% (15/16). No equivale a exactitud de extracción.
- Consulta RAG: `Which offers mention Python and SQL?`. Se indexaron 16 ofertas y 85 fragmentos; una oferta recortada. El primer fragmento recuperado contenía ambas menciones. Sin embargo, el modelo devolvió `modo: sin_evidencia` y respuesta vacía. Es una abstención incorrecta en este caso, no un fallo de descarga ni de indexación.
- No se publica el texto de las ofertas ni el resultado completo de la consulta real. La verificación funcional no demuestra exactitud general, recuperación exhaustiva ni representatividad nacional. La evaluación humana del clasificador sigue pendiente.

Este caso motiva la separación de búsqueda literal y recuperación semántica en el supervisor de v0.10.0.
