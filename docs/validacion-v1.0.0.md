# Validación de v1.0.0

Versión de referencia: [v1.0.0](https://github.com/kobrymoataz/job-market-analyzer/tree/v1.0.0), commit `e4032a8418624d7d9aa18c1db78b7151c9167932`, publicada el 7 de diciembre de 2026.

Las cifras de esta página proceden de los registros de ejecución del equipo de desarrollo y de las comprobaciones manuales de la interfaz. Las pruebas de aceptación se realizaron sobre el código que mostraba la versión 1.0.0 antes de crear la etiqueta. Esta revisión documental no ejecuta de nuevo las pruebas. Los resultados agregados se publican sin anuncios originales, enlaces individuales ni rutas personales.

## 1. Entorno y pruebas de aceptación

Equipo macOS Intel, Core i7-9750H, 16 GB de RAM, Python 3.12.2 y Docker Desktop. Ollama se ejecuta en el anfitrión; los modelos utilizados son `llama3.2:3b` y `nomic-embed-text:v1.5`. Véase la [guía reproducible](guia-reproducible.md) para los comandos y la incidencia histórica de instalación del modelo de embeddings.

| Comprobación | macOS | Docker |
| --- | --- | --- |
| Suite automatizada | 191/191 | 191/191 |
| Fallos y omisiones | 0 | 0 |
| Tiempo de la suite | 14,361 s | 21,561 s |
| Supervisor + RAG (casos estrictos) | 4/4 | 4/4 |
| Estado del contenedor | No aplicable | Healthy |
| Despliegue con clasificación e informe Ollama | No aplicable | Correcto, 3/3 ofertas demo clasificadas |

El 7 de diciembre se comprobó también el supervisor sin IA (3/3) en macOS. El ensayo estricto de Supervisor + RAG utilizó la selección nativa de herramientas; el caso AND necesitó un reintento guiado y el caso RAG utilizó una respuesta extractiva tras rechazarse una síntesis. Un éxito extractivo con cita verificable es distinto de un respaldo sin respuesta.

Comandos principales:

```bash
python main.py --version
python -m pip check
python -m unittest discover -s tests -q
python -m scripts.comprobar_supervisor --sin-ia
python -m scripts.comprobar_supervisor --con-rag
python -m scripts.evaluar_supervisor --sin-ia
python -m scripts.evaluar_supervisor
docker compose up --build -d --wait
docker compose exec -T app python -m unittest discover -s tests -q
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar
docker compose exec -T app python -m scripts.comprobar_supervisor --con-rag
```

No se ha validado esta versión en Windows. Los tiempos dependen del equipo y de la carga del modelo.

## 2. Evaluación ampliada del supervisor

Casos definidos en `scripts/evaluar_supervisor.py`, sobre un corpus conocido de tres ofertas ficticias. Evaluación ampliada realizada en macOS.

| Indicador | Sin IA | Con Ollama |
| --- | --- | --- |
| Casos totales | 11 | 15 |
| Rutas y resultados finales correctos | 11/11 | 15/15 |
| Casos que requieren herramientas | 9 | 13 |
| Llamadas nativas correctas | No aplicable | 12/13 (92,31 %) |
| Correctas al primer intento | No aplicable | 9/13 (69,23 %) |
| Correctas tras reintento | No aplicable | 3/13 |
| Respaldo de reglas | 0 | 1 (E04, ranking de dos competencias) |
| Abstenciones esperadas | 2 | 2 |
| Mediana de tiempo | 0,012 s | 2,671 s |
| Tiempo total de consultas | 0,139 s | 77,341 s |

Las dos abstenciones corresponden a consultas no admitidas por el sistema; no demuestran por sí solas una capacidad de abstención del modelo. Los 15 resultados correctos incluyen un respaldo de reglas. No equivalen a 15 aciertos nativos ni a una medida de precisión sobre consultas nuevas. Los dos conjuntos contienen distinto número de casos y los tiempos no constituyen un ensayo controlado de velocidad.

## 3. Clasificación profesional

La [comparación histórica de clasificadores](comparacion-clasificadores.md) obtuvo 39/40 respuestas correctas de Ollama (97,5 %) sobre 20 ejemplos sintéticos presentados en dos órdenes. Es un experimento previo a la integración definitiva, no 40 ofertas independientes ni una estimación de la exactitud del clasificador de producción.

La comparación exploratoria del 7 de diciembre utilizó una captura histórica de 16 ofertas reales. Se completaron las etiquetas antes de la ejecución evaluada, con un anotador y asistencia de IA. Por tanto, las etiquetas no constituyen una referencia humana independiente.

| Indicador | Resultado |
| --- | --- |
| Ofertas de la captura | 16 |
| Referencias evaluables | 13 |
| Referencias dudosas | 3 |
| Coincidencias | 8 |
| Concordancia con las referencias evaluables | 61,54 % |
| Ofertas clasificadas | 16/16 |
| Cobertura de clasificación | 100 % |
| Textos recortados | 13/16 |
| Tiempo observado | 232,103 s |

Matriz de confusión de las 13 referencias evaluables (filas: referencia; columnas: predicción):

| Referencia | frontend | backend | data | devops | other | sin_clasificar |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| frontend | 0 | 0 | 0 | 0 | 1 | 0 |
| backend | 0 | 3 | 0 | 0 | 0 | 0 |
| data | 0 | 0 | 0 | 0 | 1 | 0 |
| devops | 0 | 0 | 0 | 0 | 1 | 0 |
| other | 0 | 2 | 0 | 0 | 5 | 0 |

La clase mayoritaria de las referencias evaluables es other (7/13, 53,85 %). Una predicción constante de esa clase habría acertado siete casos, frente a los ocho del clasificador. Las clases minoritarias tienen solo un ejemplo cada una; no es posible extraer conclusiones sólidas por clase. No se comparan directamente el 97,5 % sintético y el 61,54 % real como si fueran mediciones equivalentes. Queda pendiente una evaluación independiente con una muestra mayor y equilibrada.

## 4. Pruebas manuales sobre ofertas reales

Capturas de la consulta `software engineer` obtenidas de Himalayas. Las ejecuciones son independientes y no deben sumarse como un único conjunto.

| Captura (UTC) | Ofertas válidas | Empresas conocidas | Competencias | Cobertura de menciones |
| --- | ---: | ---: | ---: | ---: |
| 7 diciembre, 08:41 | 16 | 13 | 29 | 93,75 % |
| 7 diciembre, 09:25 | 34 | 28 | 37 | 88,24 % |
| 7 diciembre, 09:31 | 7 | 7 | 23 | 85,71 % |
| 9 diciembre, 13:02 | 8 | 7 | 27 | 62,50 % |

En la captura de 34 ofertas, el agente recolector registró seis descartes por ámbito; el control de calidad recibió 34 registros válidos, sin duplicados ni inválidos. El clasificador etiquetó las 34 ofertas, con 11 en backend y 23 en other; se recortaron 21 textos. El informe se generó en modo ollama. La ausencia de predicciones en otras clases no acredita su ausencia en la muestra.

El supervisor devolvió las estadísticas correctas de esa captura (34 ofertas, 28 empresas y 37 competencias) mediante la herramienta `estadisticas`. En la captura de ocho ofertas seleccionó `ranking` con límite 3 y devolvió Git (3/8), TypeScript (3/8) y Angular (2/8). En ambos casos se observó modo `tool_calling` y estado completado.

## 5. Recuperación semántica y respuestas RAG

| Ensayo observado | Resultado |
| --- | --- |
| Demo, perfil de ingeniería de datos | 3 ofertas, 3 fragmentos; modo rag, estrategia generativa, respuesta con ETL, Python y PostgreSQL y cita F1 verificable. |
| Muestra de 34 ofertas, consulta sobre Java backend | 168 fragmentos; recuperó una oferta pertinente, pero se rechazaron la síntesis y la selección extractiva. Modo respaldo. |
| Muestra de 8 ofertas, consulta sobre servicios ASO | 47 fragmentos; modo sin_evidencia. La oferta buscada no apareció entre los candidatos, sin comprobar su ausencia en toda la captura. |
| Misma muestra de 8 ofertas, consulta sobre tecnologías de un puesto full-stack | Recuperó la oferta correcta pero un fragmento sin la evidencia específica que se había observado anteriormente. Modo sin_evidencia. |

Son comprobaciones exploratorias, no un benchmark independiente ni una estimación de la tasa global de acierto. La abstención evita presentar una respuesta sin evidencia validada, pero una abstención ante una pregunta cuya respuesta está en la captura también revela una limitación. La validación de citas literales no garantiza apoyo semántico de todas las afirmaciones.

## 6. Alcance y conclusiones

El sistema utiliza un único proveedor de ofertas y un grafo de coordinación centralizado con estado compartido. No implementa un sistema distribuido de agentes móviles, BDI completo ni negociación entre agentes. El análisis de competencias detecta menciones, no requisitos obligatorios. La política geográfica adicional de exclusión descrita en el README puede descartar ofertas accesibles desde España por menciones incidentales y limita la representatividad de la muestra; no deriva de una exigencia del profesor.

La versión 1.0.0 superó las comprobaciones técnicas registradas. El rendimiento empírico de clasificación y RAG permanece experimental. La evaluación independiente del clasificador y la revisión sistemática de RAG sobre datos reales, descritas en el [protocolo de evaluación](protocolo-evaluacion.md), no se dan por concluidas. No se modifica la etiqueta publicada al actualizar este registro.
