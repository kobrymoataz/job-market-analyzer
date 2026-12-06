# v0.9.1 - Correcciones de validación RAG

Base: `0d074300d0e3432e8f7d3026585c5953607408bf` (v0.9.0 publicada). No se reemplaza la etiqueta anterior.

## Incidencias observadas el 6 de diciembre de 2026

- ChromaDB 1.3.7 instalado; `pip check` correcto. Imagen Docker 0.9.0 construida. Prueba real de ChromaDB con vectores conocidos superada. El flujo anterior de cinco agentes y Ollama siguió funcionando en Docker.
- 123 pruebas ejecutadas en macOS y Docker: 121 correctas, un fallo y un error de AppTest. El fallo de inicio apareció al añadir el segundo formulario de RAG: la prueba seleccionaba el primer botón por posición. La prueba de cambio de captura intentaba elegir una opción creada después del último render, produciendo `KeyError`.
- Falló `ollama pull nomic-embed-text:v1.5`: la conexión TLS al servidor de descarga presentó un certificado no conforme. El modelo no aparece en `ollama list`. Las consultas `/api/embed` devolvieron HTTP 404. No se verificó RAG con el modelo real.

## Corrección propuesta

Los tests identifican el botón por su etiqueta, preparan ambas capturas antes de seleccionar una y comprueban los argumentos reales de la consulta simulada. Se mantiene la comprobación de aislamiento y de errores; no se eliminan ni se omiten tests. El adaptador RAG conserva su comportamiento de fallo seguro y añade un diagnóstico específico para HTTP 404, con una prueba adicional. No se cambian el modelo, la política geográfica, la recuperación ni la generación.

## Segunda corrección: formato de citas

En macOS Intel y Docker se superaron las 124 pruebas de la primera corrección. La descarga desde el registro de Ollama siguió fallando por TLS. Se descargó el GGUF F16 del repositorio oficial `nomic-ai/nomic-embed-text-v1.5-GGUF` en Hugging Face, se comprobó su SHA-256 (`f7af6f66802f4df86eda10fe9bbcfc75c39562bed48ef6ace719a251cf1c2fdb`) y se importó con `ollama create nomic-embed-text:v1.5 -f Modelfile` (`FROM ./nomic-embed-text-v1.5.f16.gguf`, `PARAMETER num_ctx 2048`). Ollama mostró el ID `10eb3436e46b` y 274 MB. No se desactivó TLS ni se modificó el almacén de certificados.

La prueba de recuperación real devolvió `demo-2` y `Comprobación RAG: OK`. La generación falló dos veces en modo respaldo. El diagnóstico mostró una respuesta JSON válida con `respuesta: "ETL, Python y PostgreSQL"` y una cita literal `{"id":"F1","cita":"ETL, Python y PostgreSQL."}`. Faltaba la marca `[F1]` en la respuesta. El validador la rechazó correctamente según el contrato original.

La segunda corrección refuerza el prompt y formatea exclusivamente las respuestas extractivas de una sola cita cuyo texto coincide literalmente con la cita, salvo espacios exteriores y punto final. No cambia el validador original: se comprueban todavía el ID, la cita original, el ámbito, los enlaces y los límites. Las afirmaciones no literales sin marcas, citas inventadas, IDs incorrectos y respuestas con referencias incoherentes siguen rechazándose. El motivo del respaldo es visible. Se añaden tres pruebas de regresión; el caso reproducido se comprueba sin invocar un LLM real. La calidad semántica y la relevancia de la respuesta no quedan garantizadas por la validación literal.

## Validación pendiente

```bash
python -m pip check
python main.py --version
python -m unittest discover -s tests -p test_panel_ui.py -v
python -m unittest discover -s tests -v
ollama list
python -m scripts.comprobar_rag --solo-busqueda
python -m scripts.comprobar_rag
```

Si la descarga falla por TLS, probar una red de confianza diferente y comprobar la fecha/hora del equipo y la configuración del proxy con el administrador de la red. No desactivar la verificación TLS ni instalar certificados desconocidos. No es necesario reinstalar ChromaDB ni Ollama por el fallo de descarga observado.

Se esperan 127 pruebas correctas sin omisiones, los dos comprobadores RAG correctos, una consulta real con fuentes revisadas, y repetir los ensayos en Docker 0.9.1. No publicar la etiqueta v0.9.1 hasta completar esas verificaciones. La calidad semántica general y la evaluación humana del clasificador siguen pendientes.
