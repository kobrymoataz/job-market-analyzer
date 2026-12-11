# Job Market Analyzer

Sistema multiagente para el análisis de competencias en ofertas de empleo remoto. Recopila ofertas de Himalayas, procesa los datos y permite consultar las tecnologías mencionadas mediante una interfaz web y una línea de comandos.

Proyecto de la asignatura Sistemas Multiagentes, Grado en Ingeniería Informática, Escuela Superior de Informática de Ciudad Real, Universidad de Castilla-La Mancha (curso 2026/2027).

**Autor:** Abdelmouiz Kobry

**Versión del código:** [v1.0.0](https://github.com/kobrymoataz/job-market-analyzer/tree/v1.0.0)

## Funcionalidades

- Recopilación de ofertas remotas, limpieza de registros y eliminación de duplicados.
- Análisis de menciones de competencias, distribuciones y generación de informes.
- Clasificación profesional experimental mediante un modelo local.
- Consultas semánticas RAG con recuperación de fragmentos y comprobación de citas.
- Supervisor que selecciona herramientas para consultar los resultados de una captura guardada.
- Panel Streamlit con historial de ejecuciones, indicadores, gráficos y exportaciones.

## Arquitectura

LangGraph coordina los componentes mediante un estado compartido. El análisis estadístico se realiza con reglas de Python; los modelos de lenguaje se reservan para la clasificación, las decisiones del informe y las consultas. La coordinación es centralizada, con distintos grados de autonomía y sin comunicación P2P.

| Componente | Responsabilidad |
| --- | --- |
| Recolector | Obtención de ofertas desde la API, el demo o una captura local. |
| Calidad | Normalización, validación y control de duplicados. |
| Analizador | Cálculo de frecuencias, cobertura y distribuciones. |
| Clasificador | Predicción opcional de una categoría profesional. |
| Reporter | Generación del informe en Markdown. |
| Supervisor | Selección y validación de herramientas de consulta. |
| RAG | Recuperación vectorial y respuestas con evidencia textual. |

**Tecnologías:** Python 3.12, Requests, LangGraph, LangChain, Ollama (Llama 3.2 3B y Nomic Embed Text v1.5), ChromaDB, Streamlit, Docker Compose y Git. Laya se evaluó experimentalmente y no es una dependencia de producción.

## Instalación y uso

### Docker (recomendado)

Requiere Docker con Compose. Para las funciones de IA, Ollama debe estar iniciado en el equipo anfitrión y disponer de los modelos locales.

```bash
git clone https://github.com/kobrymoataz/job-market-analyzer.git
cd job-market-analyzer
ollama pull llama3.2:3b
ollama pull nomic-embed-text:v1.5
mkdir -p data/raw data/processed reports
docker compose up --build -d --wait
docker compose ps
```

Abre [http://127.0.0.1:8501](http://127.0.0.1:8501). Selecciona la demostración para comprobar el funcionamiento sin consultar la API. Ollama y los modelos no son necesarios para el modo sin IA. Para detener el contenedor sin eliminar las capturas, ejecuta `docker compose stop`.

### Python (macOS/Linux)

Desde la raíz del repositorio:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python main.py run --demo --sin-ia
python -m streamlit run app.py
```

Para una captura real de ejemplo: `python main.py run --keywords "software engineer" --pages 1 --sin-ia`. El sistema conserva los resultados en `reports/runs/`. Usa `python main.py --help` para conocer las opciones de la CLI. La [guía reproducible](docs/guia-reproducible.md) incluye instalación en Windows, modelos, comandos de comprobación y solución de incidencias.

## Resultados de evaluación

| Comprobación | Resultado registrado |
| --- | --- |
| Pruebas automatizadas en macOS y Docker | 191/191 en cada entorno, sin fallos ni omisiones. |
| Integración Supervisor + RAG | 4/4 casos estrictos en cada entorno. |
| Supervisor, evaluación ampliada en macOS | 11/11 sin IA y 15/15 resultados finales con Ollama; 12/13 casos con herramientas mediante llamadas nativas, incluido el reintento guiado. |
| Clasificación sintética previa a la integración | 39/40 aciertos de Ollama en 20 ejemplos presentados en dos órdenes (97,5 %). |
| Clasificación real exploratoria | 8/13 coincidencias (61,54 %), sobre 16 ofertas; tres referencias dudosas y etiquetado asistido por IA, no independiente. |
| RAG | Respuesta correcta con cita literal en la demostración; problemas de recuperación y generación en consultas reales. |

Las pruebas de software no miden la exactitud general del modelo. Consulta los [resultados detallados](docs/validacion-v1.0.0.md) y el [protocolo de evaluación](docs/protocolo-evaluacion.md).

## Alcance y datos

La fuente real es la [API de Himalayas](https://himalayas.app/docs/remote-jobs-api), con `country=ES` y una política geográfica adicional (`es-exclusion-il-v1`) que excluye ofertas con referencias explícitas a Israel, determinados códigos geográficos o dominios `.il`. Esta decisión de alcance puede descartar ofertas accesibles desde España por menciones incidentales y no constituye una exigencia de la asignatura.

La consulta permite hasta cinco páginas y veinte ofertas guardadas por página. Las muestras no representan todo el mercado laboral. Una mención a una competencia no equivale a un requisito obligatorio. Los resultados del clasificador y RAG son experimentales; la validación literal de citas no garantiza la corrección semántica. Los datos originales, informes locales y credenciales no se incluyen en el repositorio. La demostración contiene tres ofertas ficticias. Las capturas guardadas pueden consultarse sin recopilar de nuevo las ofertas.

## Documentación

- [Memoria del proyecto](docs/Abdelmouiz_Kobry_Job_Market_Analyzer_Memoria.pdf).
- [Guía de instalación y ejecución reproducible](docs/guia-reproducible.md).
- [Validación de v1.0.0](docs/validacion-v1.0.0.md).
- [Protocolo de evaluación](docs/protocolo-evaluacion.md).
- [Comparación de clasificadores](docs/comparacion-clasificadores.md) y [evaluación de Laya](docs/evaluacion-laya.md).
- [Cambios de v1.0.0](docs/cambios-v1.0.0.md) e [historial de versiones](docs/historial/README.md).

## Estructura del repositorio

```text
agents/       Componentes del sistema multiagente
graph.py      Grafo de análisis
main.py       Interfaz de línea de comandos
app.py        Entrada de la aplicación web
panel.py      Interfaz y visualización
panel_data.py Lectura y validación de capturas
scripts/      Comprobaciones y evaluadores
tests/        Pruebas y datos ficticios
docs/         Documentación técnica y académica
```

La etiqueta v1.0.0 identifica el código evaluado. Las actualizaciones posteriores de documentación en `main` no modifican esa etiqueta.
