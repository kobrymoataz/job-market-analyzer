# v0.9.0 — Recuperación aumentada por generación (RAG)

Estado: código candidato para validar en macOS y Docker. Base exacta: `5901eae0b9b63d21683244e8f469e44edd4b57c5` (v0.8.1). Se conserva la historia de Git y el flujo de los cinco agentes; la consulta RAG es un servicio local bajo demanda, no un nodo que se ejecute automáticamente al recopilar ofertas.

## Diseño

1. El usuario elige una ejecución completa del historial, real o ficticia. Se comprueban estado, fuente, totales, política de ámbito y SHA-256 del CSV limpio. No se aceptan rutas externas ni enlaces simbólicos en la captura.
2. Se excluyen ofertas caducadas con fecha conocida y se rechazan registros fuera del ámbito. Una fecha ausente no garantiza vigencia.
3. Se divide la descripción en fragmentos de 1000 caracteres con 150 de solape; hasta 8000 caracteres de descripción y 200 de título por oferta. Se informa del recorte. Máximo 100 ofertas por captura.
4. Ollama genera embeddings con `nomic-embed-text:v1.5` (768 dimensiones). Se añaden los vectores y fragmentos a una colección ChromaDB temporal, sin función de embeddings externa, con distancia coseno. Se recuperan hasta tres fuentes distintas; puede haber menos por la deduplicación de candidatos.
5. En modo generación, `llama3.2:3b` (o `llama3.2:1b`) recibe solo la pregunta y los fragmentos elegidos, con instrucciones para contestar en español y citar los fragmentos. La respuesta estructurada debe contener citas literales verificables y referencias coherentes. Si no hay evidencia suficiente, puede abstenerse. Si falla la generación o la verificación, se muestran únicamente candidatos recuperados, no una respuesta ficticia.
6. La colección se elimina al terminar (también ante fallos). No hay índice persistente, servicios Chroma Cloud, nuevas peticiones a Himalayas ni almacenamiento de conversaciones. El panel conserva temporalmente la última respuesta en sesión; la CLI imprime JSON local. No compartir salidas reales.

La distancia coseno no es una probabilidad de relevancia. La búsqueda devuelve candidatos próximos incluso ante preguntas sin respuesta. La validación literal de citas no demuestra que todas las afirmaciones del modelo estén sustentadas; se requiere revisión humana. La recuperación no calcula frecuencias globales: para ello se conserva el análisis determinista del proyecto. El modelo de embeddings elegido está orientado al inglés; las preguntas en español pueden rendir peor. No se evalúa todavía la calidad semántica con un conjunto de preguntas reales. Cada consulta reconstruye el índice, lo que limita el rendimiento en CPU; se evita introducir persistencia y nuevas dependencias operativas innecesarias.

## Actualización y dependencias

Se añade `chromadb==1.3.7` a `requirements.txt`. Esta versión tiene wheels CPython ABI3 para macOS Intel y Linux x86_64; comprobar la resolución de todas las dependencias en el entorno real. Se mantiene Python 3.12 y el modelo generativo existente. No se necesita un servidor Chroma independiente.

Desde el repositorio existente, después de copiar la versión o aplicar el parche (no ambos):

```bash
source .venv/bin/activate
python -m pip install --only-binary=:all: -r requirements.txt
python -m pip check
python main.py --version
python -m unittest discover -s tests -v
open -a Ollama
ollama pull nomic-embed-text:v1.5
python -m scripts.comprobar_rag --solo-busqueda
python -m scripts.comprobar_rag
```

La comprobación funcional utiliza tres ofertas ficticias, exige recuperar `demo-2` y, en modo generación, una respuesta con citas válidas. Es una prueba de integración, no una evaluación de precisión general. Si no se puede instalar una dependencia, conservar el entorno y revisar el error; Docker Linux es una alternativa a la instalación nativa. No actualizar masivamente Homebrew ni cambiar de modelo sin repetir las pruebas.

## Consultar una captura local

```bash
python main.py rag real_20261206T171822Z_wt8hbbsa --pregunta "Which offers mention Python and SQL?" --solo-busqueda
python main.py rag real_20261206T171822Z_wt8hbbsa --pregunta "Which offers mention Python and SQL?"
```

El identificador corresponde a la captura real comunicada por el estudiante; sustituirlo por una ejecución nueva si no existe o ya no quedan ofertas indexables. Para la demo, ejecutar primero `python main.py run --demo --sin-ia` y utilizar el identificador de ejecución resultante. La opción `--solo-busqueda` sigue utilizando IA para embeddings, pero no llama al modelo generativo. En Streamlit elegir una ejecución y abrir la séptima pestaña **Consulta RAG**. No se consulta el modelo al cambiar de pestaña o historial. Una respuesta anterior se descarta al cambiar de captura o si deja de ser verificable.

## Docker

```bash
docker compose up --build -d --wait
docker compose exec -T app python main.py --version
docker compose exec -T app python -m unittest discover -s tests -v
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar --modelo llama3.2:3b
docker compose exec -T app python -m scripts.comprobar_rag --solo-busqueda
docker compose exec -T app python -m scripts.comprobar_rag
```

Abrir `http://127.0.0.1:8501`. El contenedor reutiliza Ollama del anfitrión. No se expone el servicio de embeddings ni se envían anuncios a una API externa de IA.

## Validación de esta entrega

- 123 pruebas descubiertas en el entorno de preparación: 108 superadas, 15 omitidas por falta de LangGraph, LangChain-Ollama, Streamlit y ChromaDB, 0 fallos.
- Las pruebas nuevas de huella, ámbito, caducidad, fragmentación, adaptadores simulados, citas y comprobador se ejecutaron sin servicios externos.
- La prueba vectorial real con ChromaDB (vectores conocidos), la nueva prueba AppTest y los ensayos con los modelos reales de Ollama siguen pendientes en el equipo del estudiante. No se ha construido Docker para esta versión en el entorno de preparación.
- Antes de etiquetar `v0.9.0`: 123 pruebas sin omisiones ni fallos, comprobaciones funcionales de Docker y RAG, revisión de una consulta real y de sus fuentes. La evaluación humana independiente de clasificación profesional sigue siendo una tarea separada pendiente.

## Fuentes técnicas y uso de los datos

- ChromaDB: https://pypi.org/project/chromadb/1.3.7/ y https://docs.trychroma.com/docs/querying-collections/query-and-get
- API local de embeddings: https://docs.ollama.com/api/embed
- Modelo: https://ollama.com/library/nomic-embed-text:v1.5
- Himalayas: https://himalayas.app/terms (condiciones de API, apartado 113). Mantener atribución, enlaces originales y uso local; respetar límites y caducidad. No publicar los anuncios ni el contenido recuperado, ni entregar un corpus de datos a terceros.
