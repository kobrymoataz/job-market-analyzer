# Job Market Analyzer

**Sistemas Multiagentes · Universidad de Castilla-La Mancha (UCLM)**
Proyecto individual · Versión del código: **1.0.0 (candidata a entrega)**

Sistema multiagente para explorar competencias técnicas en ofertas de empleo remoto accesibles desde España. Integra análisis determinista, clasificación profesional opcional, recuperación semántica y un supervisor que selecciona herramientas locales. No es un buscador exhaustivo del mercado laboral español ni un sistema de selección de candidatos.

**Estado comprobado:** v0.10.0 publicada (`0efe5f2`), con 170/170 pruebas en macOS Intel y Docker y 4/4 casos de integración Supervisor + RAG en ambos entornos. La v1.0.0 incorpora evaluación ampliada, verificación de archivos y mejoras de presentación. Su validación completa en el equipo de destino sigue pendiente. Los resultados históricos y las limitaciones se conservan en `docs/`.

## 1. Inicio rápido

### Requisitos

- Python 3.12 recomendado (entorno nativo), o Docker con Compose.
- Ollama local y `llama3.2:3b` para las funciones con IA.
- `nomic-embed-text:v1.5` para recuperación semántica. No hace falta para el modo sin IA.
- Conexión a Internet para instalar dependencias, obtener modelos o solicitar una captura nueva a Himalayas. El modo demo no consulta Himalayas.

Las versiones directas de las dependencias están en `requirements.txt`. No se incluyen modelos, credenciales ni capturas reales en el código distribuido. Los modelos locales no requieren una API de IA de pago. El proyecto no exige FastAPI, PostgreSQL ni Laya en producción.

### macOS / Linux

Desde el directorio del repositorio:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python main.py --version
python -m unittest discover -s tests -q
python main.py run --demo --sin-ia
python -m streamlit run app.py
```

Si ya existe un entorno funcional, reutilízalo. No reinstales dependencias para pasar de v0.10.0 a v1.0.0. El panel se abre en http://127.0.0.1:8501.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe main.py run --demo --sin-ia
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Estos comandos son instrucciones de instalación; no constituyen una validación de la v1.0.0 en Windows.

### Ollama y recuperación semántica

Con Ollama iniciado en el anfitrión:

```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text:v1.5
ollama list
python main.py run --demo --clasificar --modelo llama3.2:3b
python -m scripts.comprobar_rag
python -m scripts.comprobar_supervisor --con-rag
```

Si ya tienes ambos modelos, basta `ollama list`. Se admite también `llama3.2:1b`, con menor capacidad observada. Si la descarga de embeddings falla por TLS, no desactives la verificación de certificados. Véase [guía reproducible](docs/guia-reproducible.md) y el antecedente [v0.9.1](docs/validacion-v0.9.1.md).

### Docker

Inicia Docker y, para IA, Ollama en el anfitrión. No inicies otro servidor Streamlit en el mismo puerto.

```bash
mkdir -p data/raw data/processed reports
docker compose up --build -d --wait
docker compose ps
docker compose exec -T app python main.py --version
docker compose exec -T app python -m unittest discover -s tests -q
docker compose exec -T app python -m scripts.comprobar_docker --clasificar
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar
docker compose exec -T app python -m scripts.comprobar_supervisor --con-rag
```

El contenedor ejecuta la aplicación con usuario no root; accede a Ollama en `host.docker.internal:11434`, no carga un segundo modelo. El puerto web se publica solamente en loopback. `./data` y `./reports` son montajes persistentes. Para detenerlo: `docker compose stop`. Para eliminar el contenedor y la red, manteniendo los datos montados: `docker compose down`.

## 2. Capturas y consultas

```bash
# Captura real (hasta 20 registros guardados por página)
python main.py run --keywords "software engineer" --pages 1 --sin-ia
# Captura real nueva con clasificación opcional
python main.py run --keywords "software engineer" --pages 1 --clasificar
```

La aplicación devuelve un identificador de ejecución (`demo_...` o `real_...`). Sustituye `ID_EJECUCION` por un identificador existente en los ejemplos:

```bash
python main.py supervisor ID_EJECUCION --pregunta "Which offers mention Python and SQL?" --sin-ia
python main.py supervisor ID_EJECUCION --pregunta "What are the top 3 skills?"
python main.py supervisor ID_EJECUCION --pregunta "Show professional category distribution"
python main.py rag ID_EJECUCION --pregunta "Describe the technical profile of the data engineer in the sample."
```

La consulta de clasificación solo lee predicciones previamente guardadas y verificadas; no vuelve a clasificar. Las consultas semánticas pueden abstenerse o mostrar únicamente los candidatos recuperados. El modo sin IA acepta una gramática explícita limitada. Usa `python main.py --help` y `python main.py supervisor --help` para conocer las opciones.

### Panel web

Selecciona **Demostración**, **Captura local** o **Himalayas: nueva consulta**; inicia el flujo desde la barra lateral. La clasificación requiere activar IA local. El historial conserva cada ejecución completa separada de las demás. Las ocho pestañas muestran competencias, distribuciones, calidad, informe, agentes, clasificación, RAG y supervisor. Abrir la interfaz, cambiar de pestaña o filtrar resultados no inicia una nueva petición externa. Las consultas se ejecutan al enviar su formulario. La traza del supervisor es exportable en JSON para auditoría local.

## 3. Diseño multiagente

```mermaid
flowchart TD
  A[Recolector: API, demo o captura local] --> B[Calidad]
  B -->|Sin registros válidos, reintento permitido| A
  B -->|Válidos| C[Analizador determinista]
  C --> D{Clasificar?}
  D -->|Sí| E[Clasificador local]
  D -->|No| F[Reporter]
  E --> F
  F --> G[Captura e informe locales]
  G --> H[Supervisor bajo demanda]
  H --> I{Herramienta validada}
  I --> J[Estadísticas]
  I --> K[Ranking]
  I --> L[Búsqueda de competencias]
  I --> M[Clasificación guardada]
  I --> N[RAG: embeddings y ChromaDB]
  J --> O[Resultados y traza]
  K --> O
  L --> O
  M --> O
  N --> O
```

| Componente | Responsabilidad |
| --- | --- |
| Recolector | Consulta acotada a la API, demo o captura existente. |
| Calidad | Normaliza datos, valida esquema, ámbito y fechas; elimina duplicados. |
| Analizador | Calcula menciones y porcentajes en Python, sin pedir cifras al LLM. |
| Clasificador | Predice una de cinco categorías profesionales; registra fallos como sin clasificar. |
| Reporter | Elige un enfoque del informe con Ollama o reglas y genera Markdown. |
| Supervisor | Selecciona de cero a tres herramientas distintas con `tool_calls` nativos y un segundo StateGraph. |
| RAG | Recupera fragmentos mediante Nomic y ChromaDB; valida citas literales y admite abstención. |

Los nodos colaboran mediante un estado compartido y transiciones condicionales en LangGraph. No se afirma que sean agentes autónomos distribuidos ni que exista comunicación P2P. El supervisor no ejecuta código arbitrario ni replantea sin límite. Si el modelo confunde AND/OR en una pregunta explícita, se permite un reintento guiado; si la decisión sigue siendo inválida se registra el respaldo de reglas. RAG distingue estrategias `generativa` y `extractiva`. Los resultados se identifican por captura, fuente y huella SHA-256; esto comprueba consistencia local, no autenticidad criptográfica de la fuente.

## 4. Evaluación y pruebas

```bash
python -m unittest discover -s tests -q
python -m scripts.comprobar_supervisor --sin-ia
python -m scripts.comprobar_supervisor --con-rag
python -m scripts.evaluar_supervisor --sin-ia
python -m scripts.evaluar_supervisor
```

La suite v1.0.0 contiene **191 pruebas**. En el entorno de preparación se ejecutaron 165 correctamente y se omitieron 26 al no disponer de las dependencias de integración. La validación en macOS y Docker de esta versión debe registrarse antes de etiquetarla. Las pruebas funcionales estrictas no aceptan un respaldo como éxito de IA.

El evaluador nuevo mide 15 casos demo: 11 comunes con reglas, una lectura de clasificación guardada, dos consultas RAG y una consulta con varias herramientas. Registra rutas correctas, resultados correctos, éxitos nativos iniciales y con reintento, respaldos, abstenciones y tiempos. Una evaluación puede terminar con errores de predicción: no se confunde su finalización con una prueba de integración superada. El corpus de tres ofertas se conoce desde el desarrollo, por lo que no es un conjunto de prueba independiente.

Para medir la clasificación sobre una captura real histórica, etiqueta manualmente sus filas antes de ejecutar el clasificador:

```bash
python -m scripts.evaluar_reales etiquetar reports/runs/ID_REAL
python -m scripts.evaluar_reales evaluar reports/runs/ID_REAL
```

Escribe el nombre de la categoría, no un número. `q` permite guardar y reanudar. Las etiquetas anteriores a este protocolo no se reutilizan automáticamente. La evaluación lee el mismo CSV limpio verificado, no vuelve a consultar Himalayas ni aplica un filtro de vigencia nuevo. Informa exactitud, cobertura, matriz de confusión y métricas por clase. No se deben cambiar las etiquetas después de conocer las predicciones. Consulta [protocolo de evaluación](docs/protocolo-evaluacion.md).

## 5. Datos, ámbito y límites

Fuente real: [Himalayas](https://himalayas.app/). API: `https://himalayas.app/jobs/api/search`; documentación: https://himalayas.app/docs/remote-jobs-api; condiciones: https://himalayas.app/terms. La consulta utiliza `country=ES`, palabras clave y paginación limitada (hasta cinco páginas, veinte ofertas guardadas por página). Se mantienen las restricciones geográficas configuradas y se descartan ofertas completas sin alterar el original. No se pretende una detección geográfica exhaustiva. Respeta las condiciones y límites vigentes de la fuente; no redistribuyas sus anuncios o fragmentos.

- La muestra corresponde a empleo remoto de la fuente accesible desde España; no a todas las empresas ni a todos los empleos españoles.
- Las estadísticas son históricas, no un recuento de ofertas disponibles hoy. Las consultas RAG y del supervisor omiten caducadas conocidas; la clasificación guardada mantiene su denominador histórico.
- Una mención a una tecnología no implica obligatoriedad; el diccionario y los límites léxicos tienen falsos positivos y negativos.
- La cobertura del clasificador no mide su exactitud; la cobertura de competencias tampoco mide su precisión de extracción.
- La recuperación vectorial usa hasta 100 ofertas, trunca textos extensos y reconstruye una colección temporal por consulta. Las citas se comprueban literalmente, no se garantiza la corrección semántica de cada afirmación.
- Los modelos pequeños pueden elegir mal una herramienta, abstenerse o necesitar reintentos. Las reglas no interpretan cualquier pregunta natural.

Los archivos originales, procesados, etiquetas, informes y evidencias se guardan en `data/` y `reports/`, excluidos de Git y del contexto de construcción. No publiques registros reales ni resultados con fragmentos o enlaces individuales. El demo contiene exclusivamente datos ficticios.

## 6. Estructura y documentación

```text
agents/           Recolector, calidad, análisis, clasificación, reporter, RAG, supervisor
main.py           CLI
graph.py         StateGraph de recopilación (archivo en la raíz)
panel.py          Interfaz y presentación de resultados
panel_data.py     Lectura y verificación de capturas locales
scripts/          Comprobaciones y evaluaciones reproducibles
tests/            Pruebas y datos demo ficticios
docs/             Historial, protocolo y documentación académica
Dockerfile        Entorno Linux de la aplicación
docker-compose.yml  Despliegue local y persistencia
requirements.txt  Dependencias directas fijadas
```

Documentación de la candidata final:

- [Cambios de v1.0.0](docs/cambios-v1.0.0.md)
- [Guía de instalación y reproducibilidad](docs/guia-reproducible.md)
- [Protocolo de evaluación](docs/protocolo-evaluacion.md)
- [Borrador de memoria académica](docs/memoria-borrador.md)
- [Guion de presentación y defensa](docs/defensa.md)
- [Validación de v0.10.0](docs/validacion-v0.10.0.md)

## 7. Historial y publicación

| Versión | Hito documentado |
| --- | --- |
| v0.1.0–v0.4.0 | Base, recopilación, calidad, análisis de competencias. |
| v0.5.0–v0.7.0 | LangGraph, Ollama, Streamlit y Docker; 71/71 pruebas. |
| v0.8.0–v0.8.1 | Experimento Laya/Ollama, clasificación y ámbito; 103/103 pruebas en v0.8.1. |
| v0.9.0–v0.9.1 | Embeddings, ChromaDB y RAG; 127/127 pruebas en v0.9.1. |
| v0.10.0 | Supervisor con herramientas, reintento AND/OR y RAG extractivo; 170/170 pruebas y 4/4 casos de integración en ambos entornos. |
| v1.0.0 | Consolidación, evaluación ampliada y documentación; candidata, pendiente de validación completa y revisión de entrega. |

Para actualizar desde v0.10.0, utiliza el parche sobre el repositorio existente y verifica `git apply --check` antes de aplicarlo. Conserva `.git`, `.venv`, `.env`, los datos e informes. No sobrescribas etiquetas anteriores. Antes de publicar la versión final, registra los resultados reales de las pruebas, las evaluaciones y sus limitaciones. El formato académico exacto y los requisitos de entrega deben confirmarse con el profesor.
