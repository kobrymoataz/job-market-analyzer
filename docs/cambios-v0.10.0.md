# v0.10.0 — Agente supervisor y herramientas

Base exacta: `7d114faf4224b7728d2ff7afc90ee0096b92a661` (v0.9.1), árbol `68f51449a17a6c237ab4e31cc6f6ffc195bbe035`. Versión candidata, no publicada por esta preparación.

## Diseño y alcance

El flujo de recopilación, calidad, análisis, clasificación opcional e informe permanece intacto. Un segundo grafo de LangGraph, en `agents/supervisor.py`, se activa solo bajo demanda. La captura se valida con `cargar_captura`, incluido SHA-256, fuente, ámbito y caducidad; los recuentos se vuelven a calcular en Python sobre la muestra consultable. No se inicia una nueva consulta a Himalayas.

El supervisor utiliza `/api/chat` de Ollama con las declaraciones `tools` y acepta únicamente `message.tool_calls` con nombres y argumentos permitidos. El modelo recibe la pregunta, no las ofertas completas, para planificar. Se ejecutan como máximo tres herramientas distintas, secuencialmente mediante nodos y aristas condicionales de `StateGraph`. No se evalúa código del modelo ni se aceptan rutas, URLs o comandos como argumentos. No hay un bucle autónomo de replanificación ni una síntesis generativa adicional: se presentan las salidas comprobables de las herramientas. El único generador de texto de respuesta sobre las ofertas sigue siendo RAG. El grafo tiene un límite adicional de recursión. Los tiempos de espera de las peticiones existentes siguen aplicándose; no constituyen un límite global estricto de tiempo.

| Herramienta | Argumentos | Resultado |
| --- | --- | --- |
| `estadisticas` | Ninguno | Resumen exacto de la muestra consultable |
| `ranking` | `limite`, entero 1–10 | Frecuencias y porcentajes del analizador |
| `buscar_competencias` | 1–5 competencias canónicas, `todas`/`alguna` | Filas coincidentes y palabras/alias exactos, con evidencia y URL si es válida |
| `clasificacion` | Ninguno | Distribución guardada y validada, sin reclasificar; denominador de captura histórica |
| `consulta_semantica` | Ninguno | RAG sobre la pregunta original, con fuentes, citas y modo real |

Las herramientas de búsqueda literal analizan título y descripción completos, sin el recorte de RAG. Las coincidencias se verifican dentro de un campo; un alias compuesto que cruzara el límite entre campos se omite de la búsqueda literal. Se heredan las limitaciones léxicas del diccionario (ambigüedades, negaciones, cobertura parcial de tecnologías). No se interpreta una mención como requisito obligatorio. Si el usuario pide todas las ofertas que mencionan Python y SQL mediante la gramática admitida, se exige intersección exacta, no proximidad vectorial. Cero coincidencias es un resultado válido de búsqueda, no un error de ejecución.

## Modos y fallos

- `tool_calling`: plan nativo aceptado. No prueba por sí mismo que la intención de una pregunta abierta se haya interpretado correctamente.
- `reglas`: `--sin-ia`, gramática local explícita, sin Ollama ni embeddings.
- `respaldo_reglas`: el plan del LLM no es válido, no coincide con una consulta explícita verificable o no está disponible; se usa la regla identificada. Nunca cuenta como éxito de tool calling.
- `sin_plan`: no se pudo decidir de forma segura; no se ejecuta una herramienta arbitraria. Preguntas explícitas de menciones con competencias desconocidas o AND/OR mezclados se rechazan.

El estado `completado` indica que todas las herramientas seleccionadas devolvieron un resultado correcto según su contrato, `parcial` que alguna tuvo éxito y otras no, y `sin_resultados` que ninguna lo tuvo o no hubo plan. RAG puede abstenerse o devolver candidatos de respaldo; se muestra su modo original y no se convierte en una respuesta inventada. No se garantiza que una consulta compuesta abierta haya elegido todas las herramientas necesarias. La clasificación previa puede no existir o estar incompleta; se informa de ello y no se arranca una clasificación nueva. Su denominador histórico puede incluir ofertas caducadas, a diferencia de las demás herramientas.

## Estabilización tras la primera prueba funcional (6 de diciembre de 2026)

La primera candidata se ejecutó en macOS Intel y Docker: 161/161 pruebas automatizadas (14,293 s y 24,065 s, respectivamente), contenedor saludable y supervisor sin IA 3/3. El comprobador nativo obtuvo 2/3 y el comprobador con RAG 2/4 en macOS; en Docker, 2/4 con RAG. No se publicó la etiqueta. En una captura real de 16 ofertas, el buscador encontró cuatro que mencionaban Python y SQL (25 % de esa captura), tanto en modo reglas como en respaldo. El resultado no mide la precisión del clasificador ni representa el mercado laboral completo.

El diagnóstico de Ollama mostró dos fallos concretos: la llamada nativa eligió `alguna` (OR) en una pregunta que requería `todas` (AND); la síntesis RAG produjo una cita `ETL` de tres caracteres y no incluyó `[F1]` en la respuesta. Los validadores rechazaron ambos resultados correctamente.

Correcciones de esta candidata, aún con versión 0.10.0:

- Se aclara la semántica AND/OR en el esquema y el prompt. Si la única discrepancia de una consulta inequívoca de menciones es el operador, se permite un segundo intento nativo guiado, limitando el operador del esquema al que exige la gramática. Se mantiene la comprobación de igualdad del plan completo. Solo se usa `tool_calling` si el propio modelo devuelve una nueva llamada nativa válida; el aviso y la traza indican el reintento guiado. No equivale a acertar sin ayuda en el primer intento. Si vuelve a fallar, sigue siendo `respaldo_reglas`.
- Si la respuesta generativa RAG no supera el contrato de formato/citas, se permite una segunda llamada a Ollama con IDs de segmentos literales de 8–220 caracteres de las fuentes recuperadas. El modelo selecciona evidencia o se abstiene. Python reproduce exclusivamente los segmentos elegidos y sus referencias. Se mantiene el validador original; se rechazan IDs inexistentes, duplicados, citas de una misma fuente repetidas y formatos incorrectos. No se reutiliza la síntesis rechazada. La selección puede ser poco relevante y no certifica exhaustividad ni verdad semántica.
- `estrategia_respuesta` distingue `generativa` y `extractiva`; el aviso conserva el fallo inicial. Un resultado extractivo válido es RAG con evidencia seleccionada por el modelo, no una síntesis generativa libre ni un acierto del primer intento. Si la selección falla, se conserva el modo `respaldo` sin respuesta inventada; una abstención no cuenta como éxito. No se reintentan fallos de conexión de la primera generación. Los comprobadores y el panel muestran la estrategia y el aviso; no se han relajado las condiciones de aceptación de los comprobadores.
- Nueve pruebas adicionales reproducen los errores observados, verifican el reintento de AND y OR, rechazan una segunda llamada errónea y comprueban la selección extractiva, abstención, citas y fallos. En el entorno de preparación de la corrección: 170 pruebas descubiertas, 147 correctas, 23 omitidas por dependencias no disponibles, cero fallos. Pendiente repetir las 170 y las comprobaciones reales en macOS y Docker. No se ha comprobado el nuevo comportamiento del LLM real ni una evaluación independiente de su enrutamiento.

## Uso

Conserva el entorno de v0.9.1. No se añaden dependencias ni modelos. `llama3.2:3b` es el modelo predeterminado; `nomic-embed-text:v1.5` solo se utiliza en la herramienta semántica. En CLI:

```bash
python main.py --version
python main.py supervisor ID_EJECUCION --pregunta "How many offers are in the sample?" --sin-ia
python main.py supervisor ID_EJECUCION --pregunta "Which offers mention Python and SQL?"
python main.py supervisor ID_EJECUCION --pregunta "Which offers mention Docker or Kubernetes?"
python main.py supervisor ID_EJECUCION --pregunta "What are the top 3 skills?"
python main.py supervisor ID_EJECUCION --pregunta "Distribución profesional"
```

Reemplaza `ID_EJECUCION` por un identificador de captura completa del historial. Se devuelve JSON con metadatos, argumentos, resultados y traza. La CLI devuelve código 0 solo para estado `completado`; un modo de respaldo completo puede devolver 0 y sigue identificado. La comprobación estricta distingue ese modo. La octava pestaña de Streamlit, **Supervisor y herramientas**, permite elegir el modelo y el modo sin IA. No ejecuta consultas al navegar; invalida los resultados anteriores al cambiar de captura, huella o vigencia conocida. No se guardan automáticamente los resultados del supervisor en el repositorio.

## Comprobaciones de aceptación

En la preparación de esta candidata se ejecutó `compileall` y el descubrimiento de 161 pruebas: 138 correctas, 23 omitidas por dependencias ausentes (LangGraph, Streamlit, ChromaDB y adaptador LangChain-Ollama), cero fallos. No fue posible instalar las dependencias completas en el entorno de preparación. El grafo real, la interfaz completa, Ollama nativo y Docker v0.10.0 requieren la validación del estudiante; no se afirma que hayan superado estas pruebas.

```bash
python -m pip check
python -m unittest discover -s tests -v
python -m scripts.comprobar_supervisor --sin-ia
python -m scripts.comprobar_supervisor
python -m scripts.comprobar_supervisor --con-rag
python -m scripts.comprobar_rag
```

El comprobador sin IA usa tres casos con referencia conocida: total 3 ofertas, 3 empresas, 7 competencias; intersección Python y SQL = `demo-1`; top 3 = Python (2), Docker (1), ETL (1). La ejecución con IA exige exactamente el modo `tool_calling` y las rutas previstas para los mismos casos; un respaldo correcto se considera fallo de integración nativa. `--con-rag` añade una pregunta cualitativa y exige generación RAG con referencia de `demo-2`; puede revelar limitaciones del modelo pequeño. En Docker:

```bash
docker compose up --build -d --wait
docker compose exec -T app python main.py --version
docker compose exec -T app python -m unittest discover -s tests -q
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar
docker compose exec -T app python -m scripts.comprobar_supervisor --sin-ia
docker compose exec -T app python -m scripts.comprobar_supervisor --con-rag
```

Los nuevos tests cubren validación de llamadas nativas, argumentos, límites, ruta dinámica múltiple, AND/OR, búsqueda sobre texto largo, rechazo de capturas alteradas y fuera de ámbito, clasificación ausente, respaldo explícito, CLI y aislamiento de la interfaz. Los tests sin Ollama simulan la decisión del modelo; no demuestran la selección nativa real. No se debe publicar la etiqueta hasta superar las comprobaciones en el equipo de destino. La evaluación humana del clasificador, la calidad de RAG en más consultas y la exactitud del enrutamiento abierto siguen pendientes.

Referencias: [Ollama Tool Calling](https://docs.ollama.com/capabilities/tool-calling), [Ollama Chat API](https://docs.ollama.com/api/chat), [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [Llama 3.2](https://ollama.com/library/llama3.2).
