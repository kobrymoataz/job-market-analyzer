# Protocolo de evaluación de la versión final

## 1. Preguntas de evaluación

- ¿Produce el sistema estadísticas coherentes y trazables de una muestra local?
- ¿Selecciona el supervisor las herramientas adecuadas y sus argumentos, incluso cuando necesita un reintento?
- ¿Concuerdan las predicciones profesionales con etiquetas manuales de referencia?
- ¿Recupera RAG evidencia relevante y responde sin introducir afirmaciones no respaldadas?

Se separan pruebas automatizadas (software), comprobaciones funcionales con modelos reales (integración) y evaluación empírica (calidad). No se interpreta el número de pruebas superadas como exactitud de un modelo.

## 2. Supervisor: comparación reproducible sobre un demo conocido

```bash
python -m scripts.evaluar_supervisor --sin-ia
python -m scripts.evaluar_supervisor --modelo llama3.2:3b
```

El primer comando ejecuta los 11 casos comparables sin LLM. El segundo ejecuta 15 casos, con las cinco herramientas, sobre tres ofertas ficticias. Los resultados esperados se fijan en `scripts/evaluar_supervisor.py`; no se derivan de predicciones del modelo. Las dos ejecuciones usan la misma fixture conocida (la fecha de recopilación puede cambiar la huella entre ejecuciones). Se conserva cada informe JSON en `reports/evaluaciones/supervisor_*/evaluacion_supervisor.json`.

| Casos | Objetivo |
| --- | --- |
| E01-E02 | Recuentos en inglés y español. |
| E03-E04 | Ranking y límite. |
| E05-E09 | AND, OR, React, cero resultados y alias. |
| E10-E11 | Abstención ante competencia desconocida o combinación lógica no admitida. |
| E12 | Lectura coherente de clasificación guardada, no exactitud del clasificador. |
| E13-E14 | Recuperación de la evidencia demo esperada y citas literales. |
| E15 | Selección de dos herramientas en la misma pregunta. |

Registrar resultados correctos, rutas correctas, éxitos de tool calling en primer intento y tras reintento, respaldos, abstenciones y tiempos. Para comparar reglas e IA, usar únicamente los 11 casos comunes, no comparar 11 con 15 como si fueran el mismo conjunto. El denominador de éxito nativo excluye las preguntas diseñadas para abstenerse. La latencia corresponde a este equipo y a esta secuencia de ejecución; incluye costes de carga y llamadas y no es una comparación controlada de velocidad de modelos. La rúbrica RAG comprueba palabras y citas literales de una oferta conocida; no constituye una evaluación semántica general. No ajustar los prompts a los casos fallidos y volver a presentar ese mismo conjunto como independiente.

## 3. Clasificación de ofertas reales

Usar una captura histórica completa, filtrada con la política vigente y sin etiquetas o predicciones observadas previamente. Si se conocen las predicciones de una captura anterior, elegir una nueva captura y etiquetar antes de clasificar. Registrar consulta, fecha UTC, tamaño, huella y número de anotadores. La muestra no es representativa de todo el mercado laboral.

Ejemplo de creación de una captura nueva **sin IA**:

```bash
python main.py run --keywords "software engineer" --pages 2 --sin-ia
```

Sustituye `ID_REAL` por el identificador de ejecución devuelto. Etiqueta las responsabilidades principales, no una lista aislada de tecnologías:

```bash
python -m scripts.evaluar_reales etiquetar reports/runs/ID_REAL
```

Escribe uno de estos nombres completos:

| Etiqueta | Criterio |
| --- | --- |
| frontend | Interfaz de usuario y desarrollo web del lado cliente. |
| backend | Servicios, APIs, aplicaciones de servidor y lógica de negocio. |
| data | Ingeniería de datos, analítica y aprendizaje automático. |
| devops | Infraestructura, despliegue, automatización y fiabilidad. |
| other | Rol claramente diferente de los cuatro grupos anteriores. |
| dudosa | No es posible asignar una referencia con suficiente seguridad. |

No introducir números en secuencia. `q` guarda y permite continuar después. El archivo `etiquetas_finales.json` se guarda junto a la captura. No usa `etiquetas_manuales.json` de experimentos anteriores. Para obtener una anotación independiente, no consultar las predicciones hasta completar todas las filas; registrar cualquier asistencia de IA y desacuerdo entre anotadores. Si se dispone de dos anotadores, mantener las anotaciones independientes y documentar cómo se resuelven diferencias; el script evalúa una referencia consolidada, no calcula acuerdo interanotador.

Después de completar el etiquetado:

```bash
python -m scripts.evaluar_reales evaluar reports/runs/ID_REAL --modelo llama3.2:3b
```

El evaluador compara el clasificador de producción con las etiquetas congeladas. No vuelve a consultar la API ni elimina ofertas que hayan caducado después de la captura. Verifica huellas antes y después de inferir, conserva todas las mediciones y muestra una matriz de confusión con columna `sin_clasificar`. Una fila dudosa se excluye de la exactitud, pero permanece en el denominador de cobertura. `sin_clasificar` cuenta como error cuando hay referencia manual. Si una clase no tiene soporte, su recall es indefinido (`null`), no cero por defecto.

- Exactitud = aciertos / filas con etiqueta evaluable.
- Cobertura = filas clasificadas / todas las filas.
- Precisión de clase = verdaderos positivos / predicciones evaluables de esa clase.
- Recall de clase = verdaderos positivos / referencias evaluables de esa clase.
- F1 = 2 TP / (soporte + predicciones evaluables de la clase).

El informe se guarda en `reports/runs/ID_REAL/evaluaciones_finales/clasificacion_*/evaluacion_manual.json`. Publicar solo resultados agregados revisados, nunca el CSV ni las etiquetas asociadas a anuncios individuales. La exactitud de una única captura no prueba generalización.

## 4. Revisión humana de RAG sobre datos reales (evaluación sistemática pendiente)

Seleccionar una captura válida. Antes de ejecutar consultas, formular cinco preguntas cualitativas que puedan contrastarse con el texto (responsabilidades, tecnologías, condiciones indicadas), y al menos una pregunta sin evidencia disponible. Leer los anuncios y anotar qué filas y fragmentos respaldarían cada respuesta. No utilizar el propio RAG para construir la referencia. Evitar preguntas de recuento: para ellas se utiliza el supervisor determinista.

Ejecutar `python main.py rag ID_REAL --pregunta "PREGUNTA"` o utilizar la pestaña RAG. Registrar las preguntas, huella de captura, fecha, modelo y modalidad. Para cada caso, revisar: a) si se recuperó al menos una fila de referencia; b) si las citas son literales y proceden de una fuente pertinente; c) si todas las afirmaciones de la respuesta tienen apoyo; d) si la abstención es correcta; e) si existen datos ausentes o truncados. Una respuesta extractiva también puede ser irrelevante o incompleta. Una cita literal válida no garantiza una conclusión válida.

Plantilla de resultados (completar solo con observaciones reales):

| Caso | Filas de referencia | Recuperación pertinente | Apoyo de todas las afirmaciones | Abstención correcta | Observaciones |
| --- | --- | --- | --- | --- | --- |
| R01 | Pendiente | Pendiente | Pendiente | N/A | |
| R02 | Pendiente | Pendiente | Pendiente | N/A | |
| R03 | Pendiente | Pendiente | Pendiente | N/A | |
| R04 | Pendiente | Pendiente | Pendiente | N/A | |
| R05 | Pendiente | Pendiente | Pendiente | N/A | |
| R06 (sin evidencia) | Ninguna, a verificar previamente | N/A | N/A | Pendiente | |

Presentar numeradores y denominadores, distinguir errores de recuperación, síntesis y abstención y conservar ejemplos anonimizados. No atribuir una precisión global a un ensayo tan pequeño.

## 5. Estado de las evaluaciones

Los resultados observados se recogen en [validación de v1.0.0](validacion-v1.0.0.md). El supervisor completó la evaluación ampliada y la comprobación de integración en ambos entornos. La comparación de clasificación sobre 16 ofertas reales obtuvo 8/13 coincidencias con las etiquetas evaluables. La referencia se elaboró con un anotador y asistencia de IA, por lo que no satisface el objetivo de evaluación humana independiente de este protocolo.

Se realizaron consultas RAG manuales sobre capturas reales y una consulta satisfactoria sobre el demo. Estas observaciones son exploratorias; no completan la plantilla R01-R06 ni permiten estimar una tasa general de éxito. Se mantienen los resultados desfavorables y los criterios originales para una futura evaluación independiente.

## 6. Criterios de cierre

1. Comprobado: suite completa sin fallos ni omisiones en macOS y Docker; despliegue con clasificación y comprobación Supervisor + RAG.
2. Evaluaciones realizadas y registradas: supervisor y comparación exploratoria de clasificación. Pendiente: referencia independiente y protocolo sistemático de RAG real. Analizar las limitaciones sin modificar los criterios a posteriori.
3. Comprobado mediante revisión manual de la interfaz y capturas reales: estadísticas, calidad, informe, agentes, clasificación y consultas. Mantener los datos originales y evidencias individuales fuera del repositorio.
4. Actualizar la memoria con los resultados y referencias definitivos, registrar el commit de código evaluado y confirmar formato de entrega con el docente.
