# Job Market Analyzer

Sistema multiagente de análisis de ofertas de empleo

**Asignatura:** Sistemas Multiagentes, Universidad de Castilla-La Mancha (UCLM)  
**Tipo de proyecto:** Individual  
**Versión actual:** v0.1.0  
**Estado:** Configuración inicial completada. La recopilación y el análisis de datos todavía no están implementados.

## 1. Descripción del proyecto

Job Market Analyzer es una aplicación multiagente que se desarrollará para recopilar, procesar y analizar ofertas de empleo del sector tecnológico en España. Su objetivo es identificar las competencias y tecnologías más demandadas, explorar la distribución de las ofertas y presentar los resultados mediante un panel web sencillo.

La idea del proyecto ha sido aprobada por el profesor de la asignatura. La implementación y el alcance se irán ajustando de forma iterativa en función de sus comentarios.

## 2. Objetivos previstos

- Recopilar ofertas de empleo de una fuente de datos cuyo uso esté permitido.
- Validar y limpiar los datos recopilados, incluida la detección de duplicados.
- Extraer competencias técnicas y calcular estadísticas reproducibles.
- Coordinar agentes especializados en la recopilación, el análisis y la elaboración de informes.
- Mostrar estadísticas y resúmenes asistidos por IA en un panel web.
- Proporcionar un despliegue reproducible mediante Docker y documentar el proyecto.

## 3. Tecnologías previstas

| Tecnología | Finalidad | Versión prevista |
| --- | --- | --- |
| Python | Lenguaje principal de programación | v0.1.0 |
| Git y GitHub | Control de versiones y alojamiento del repositorio | v0.1.0 |
| Requests / BeautifulSoup | Recopilación de datos, según la fuente permitida | v0.2.0 |
| CSV | Almacenamiento inicial de datos | v0.2.0 |
| Validación con Python / Pandas | Calidad de datos y análisis estadístico | v0.3.0 - v0.4.0 |
| LangChain y LangGraph | Herramientas, decisiones y coordinación de agentes | v0.5.0 |
| Ollama / Llama | Posible opción para ejecutar un LLM localmente | v0.5.0 |
| Streamlit | Posible opción para el panel web | v0.6.0 |
| Docker | Despliegue reproducible | v0.7.0 |

Estas tecnologías son decisiones de diseño previstas, no una lista confirmada de requisitos obligatorios de la asignatura. La fuente de datos, el entorno de ejecución del modelo y el framework del panel web se validarán antes de su implementación. RAG, ChromaDB, Laya, FastAPI y PostgreSQL son posibles ampliaciones opcionales que no forman parte del alcance inicial.

## 4. Arquitectura prevista

El flujo de trabajo propuesto es el siguiente:

```text
Solicitud del usuario
    |
    v
Coordinador LangGraph
    |
    v
Agente recolector --> Fuente de ofertas permitida
    |
    v
Validación de la calidad de datos
    |        |
    |        +--> Reintentar la recopilación o comunicar un error de validación
    v
Agente analizador --> Extracción de competencias y cálculo de estadísticas
    |
    v
Agente de informes --> Informe asistido por IA basado en estadísticas reales
    |
    v
Panel web
```

Los agentes tendrán responsabilidades, herramientas y reglas de decisión definidas. Los resultados numéricos se calcularán en Python; el modelo de lenguaje interpretará esos resultados en lugar de inventar estadísticas. Se limitará el número de reintentos para evitar bucles infinitos.

Esta arquitectura es un objetivo de diseño. Todavía no está implementada en la versión v0.1.0.

## 5. Plan de desarrollo por versiones

El desarrollo sigue un enfoque incremental con versionado semántico (Semantic Versioning). Cada versión deberá superar sus criterios de aceptación antes de crear su etiqueta en Git. La planificación y el alcance podrán revisarse en función de los comentarios del profesor.

| Versión | Hito | Entregable principal | Criterio de aceptación | Estado |
| --- | --- | --- | --- | --- |
| v0.1.0 | Configuración inicial | Estructura básica, README, entorno y pruebas de arranque | El punto de entrada y el comando de versión funcionan; las pruebas se superan | Preparado |
| v0.2.0 | Recopilación de datos | Integración de una fuente permitida y exportación de datos originales a CSV | Se recopila y guarda una muestra de ofertas reales con metadatos de la fuente | Pendiente |
| v0.3.0 | Calidad de datos | Validación, normalización y eliminación de duplicados | Los registros de prueba inválidos y duplicados se gestionan correctamente | Pendiente |
| v0.4.0 | Análisis de datos | Extracción de competencias y cálculo de estadísticas | Las estadísticas coinciden con los valores esperados de un conjunto de prueba conocido | Pendiente |
| v0.5.0 | Sistema multiagente | Agentes recolector, analizador y de informes coordinados mediante LangGraph | El flujo completo funciona y gestiona un fallo de validación o una fuente no disponible | Pendiente |
| v0.6.0 | Panel web | Gráficos, filtros e informes asistidos por IA | El usuario puede explorar los resultados reales del análisis desde un navegador | Pendiente |
| v0.7.0 | Docker y pruebas | Configuración de Docker y pruebas de extremo a extremo | La aplicación se inicia en Docker y supera las pruebas principales | Pendiente |
| v1.0.0 | Versión final | Aplicación estable, documentación, memoria y preparación de la defensa | La versión se puede reproducir y demostrar | Pendiente |

## 6. Estructura actual del proyecto

```text
job-market-analyzer/
├── agents/
│   └── __init__.py
├── data/
│   └── README.md
├── tests/
│   └── test_main.py
├── .env.example
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

Solo se incluyen los archivos correspondientes al hito actual. Los archivos del recolector, analizador, generador de informes, grafo, panel web y Docker se añadirán cuando se implementen sus respectivas funcionalidades.

## 7. Instalación y ejecución

Se recomienda Python 3.11 para el entorno de desarrollo. Esta versión inicial solo utiliza la biblioteca estándar de Python y todavía no requiere Docker, descargar un modelo ni disponer de una clave de API.

### Windows (PowerShell)

Abre PowerShell o el terminal de VS Code dentro de la carpeta `job-market-analyzer` extraída.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe main.py --version
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Si Python 3.11 no está instalado, comprueba las versiones disponibles mediante `py -0p` antes de crear el entorno. Utilizar directamente el ejecutable de Python del entorno virtual evita problemas con la política de ejecución de scripts de PowerShell.

### macOS / Linux

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
.venv/bin/python main.py --version
.venv/bin/python -m unittest discover -s tests -v
```

### Salida esperada

```text
Job Market Analyzer
Versión: 0.1.0
La configuración inicial está lista.
Próximo hito: Recopilación de datos (v0.2.0)
```

El conjunto de pruebas de arranque contiene dos pruebas y debe finalizar con `OK`.

## 8. Flujo de trabajo con Git

Al tratarse de un proyecto individual, se utilizará un flujo de trabajo sencillo basado en la rama `main`, con commits pequeños y descriptivos. Se recomienda alojar el repositorio en GitHub, aunque su uso no se ha confirmado como requisito de la asignatura.

Después de comprobar el funcionamiento local de la versión inicial, inicializa el repositorio y crea la primera etiqueta de versión:

```bash
git init -b main
git add .
git commit -m "feat: inicializar la estructura del proyecto"
git tag -a v0.1.0 -m "Configuración inicial"
git status
```

Crea un repositorio privado vacío en GitHub llamado `job-market-analyzer`, sin inicializar un README, una licencia ni un archivo gitignore. Sustituye `TU_USUARIO` por tu nombre de usuario de GitHub:

```bash
git remote add origin https://github.com/TU_USUARIO/job-market-analyzer.git
git push -u origin main
git push origin v0.1.0
```

Utiliza Conventional Commits para los cambios futuros. Por ejemplo:

```text
feat: añadir el recolector de ofertas de empleo
fix: gestionar las ofertas duplicadas
test: añadir pruebas de extracción de competencias
docs: actualizar el plan de desarrollo
```

Estos son ejemplos de futuros commits y no indican que dichas funcionalidades ya estén implementadas. Crea la etiqueta de cada versión solo después de implementar y probar su contenido. Mantén las credenciales y los datos generados fuera de Git.

## 9. Objetivo de la entrega final

La versión v1.0.0 incluirá, según la planificación:

- Una aplicación web funcional para el análisis de ofertas de empleo.
- Un flujo de trabajo multiagente coordinado y resultados de análisis reproducibles.
- Una fuente de datos documentada y un conjunto de datos que pueda compartirse legalmente, o instrucciones para recopilarlo.
- Código fuente, pruebas, configuración de Docker e instrucciones de instalación.
- Una memoria del proyecto y una demostración para la defensa.
- Un repositorio con control de versiones y un archivo comprimido de la versión final si se solicita.

El formato exacto de entrega y la fecha límite deberán confirmarse con el profesor.

## 10. Próximo hito

La versión v0.2.0 se centrará en elegir una fuente permitida de ofertas de empleo reales, definir el esquema de datos e implementar el primer recolector. La versión actual no incluye datos reales, agentes de IA ni un panel web.
