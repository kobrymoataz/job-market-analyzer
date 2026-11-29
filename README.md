# Job Market Analyzer

Sistema multiagente de análisis de ofertas de empleo

**Asignatura:** Sistemas Multiagentes, Universidad de Castilla-La Mancha (UCLM)  
**Tipo de proyecto:** Individual  
**Versión actual:** v0.2.0  
**Estado:** Recolector implementado y probado sin conexión. Pendiente de verificar la recopilación real mediante la API pública de Himalayas, sin credenciales. El análisis y la coordinación multiagente todavía no están implementados.

## 1. Descripción del proyecto

Job Market Analyzer es una aplicación multiagente que se desarrollará para recopilar, procesar y analizar ofertas de empleo remoto del sector tecnológico accesibles desde España. Su objetivo es identificar las competencias y tecnologías más demandadas, explorar la distribución de las ofertas y presentar los resultados mediante un panel web sencillo.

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
| Requests | Consultas HTTP a la API pública de Himalayas | v0.2.0 |
| CSV | Almacenamiento inicial de datos | v0.2.0 |
| Validación con Python / Pandas | Calidad de datos y análisis estadístico | v0.3.0 - v0.4.0 |
| LangChain y LangGraph | Herramientas, decisiones y coordinación de agentes | v0.5.0 |
| Ollama / Llama | Posible opción para ejecutar un LLM localmente | v0.5.0 |
| Streamlit | Posible opción para el panel web | v0.6.0 |
| Docker | Despliegue reproducible | v0.7.0 |

Estas tecnologías son decisiones de diseño previstas, no una lista confirmada de requisitos obligatorios de la asignatura. Se ha sustituido Adzuna por Himalayas para evitar cuentas de pago y credenciales obligatorias. La fuente se limita a ofertas remotas accesibles desde España; no representa todos los empleos españoles. El acceso real está pendiente de comprobación. El entorno del modelo y el framework del panel web se validarán en sus respectivas versiones. RAG, ChromaDB, Laya, FastAPI y PostgreSQL son posibles ampliaciones opcionales que no forman parte del alcance inicial.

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

Esta arquitectura es un objetivo de diseño. En v0.2.0 solo se ha implementado el módulo recolector y su exportación a CSV; todavía no hay coordinación autónoma de agentes.

## 5. Plan de desarrollo por versiones

El desarrollo sigue un enfoque incremental con versionado semántico (Semantic Versioning). Cada versión deberá superar sus criterios de aceptación antes de crear su etiqueta en Git. La planificación y el alcance podrán revisarse en función de los comentarios del profesor.

| Versión | Hito | Entregable principal | Criterio de aceptación | Estado |
| --- | --- | --- | --- | --- |
| v0.1.0 | Configuración inicial | Estructura básica, README, entorno y pruebas de arranque | El punto de entrada y el comando de versión funcionan; las pruebas se superan | Completada |
| v0.2.0 | Recopilación de datos | Integración de una fuente permitida y exportación de datos originales a CSV | Se recopila y guarda una muestra de ofertas reales con metadatos de la fuente | Implementada; prueba real pendiente |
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
│   ├── __init__.py
│   └── collector.py
├── data/
│   ├── README.md
│   └── raw/                     # Generado localmente; excluido de Git
├── tests/
│   ├── fixtures/
│   │   └── ofertas_demo.json
│   ├── test_collector.py
│   └── test_main.py
├── .env.example
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

`collector.py` consulta la API, mapea los campos recibidos y escribe el CSV. `main.py` proporciona la interfaz de comandos y controla los errores. El archivo JSON contiene tres ejemplos ficticios para pruebas reproducibles, no ofertas reales.

## 7. Instalación y ejecución

Se recomienda Python 3.11. No se requiere Docker ni un modelo de IA en esta versión. Para mantener la historia de Git, copia los archivos de la nueva versión sobre la carpeta existente del proyecto, conservando `.git` y `.venv`. Si ya tienes un entorno virtual, reutilízalo.

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --version
.\.venv\Scripts\python.exe main.py collect --demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Si Python 3.11 no está instalado, comprueba las versiones disponibles mediante `py -0p` y usa una instalación compatible. No crees de nuevo el entorno si ya existe y funciona.

### macOS / Linux

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --version
.venv/bin/python main.py collect --demo
.venv/bin/python -m unittest discover -s tests -v
```

La demostración debe guardar tres registros en `data/raw/ofertas_demo.csv`. Las 13 pruebas automatizadas comprueban el arranque, la versión, el modo de demostración, el esquema CSV, la paginación simulada sin credenciales, las fechas, la caducidad y la gestión de errores. No consumen peticiones reales de la API.

### 7.1. Fuente de datos real: Himalayas

- API pública: https://himalayas.app/jobs/api/search
- Documentación: https://himalayas.app/docs/remote-jobs-api
- Condiciones de uso de la API: https://himalayas.app/terms (apartado 113)
- Fuente de las ofertas: https://himalayas.app/

La API pública permite buscar ofertas remotas mediante parámetros como `country`, `q`, `sort` y `page`. No requiere una cuenta, tarjeta bancaria ni clave de API para el acceso público. Existen límites de peticiones. El proyecto consulta un máximo de cinco páginas por ejecución y no realiza reintentos automáticos.

El filtro `country=ES` se refiere a la disponibilidad para candidatos en España, no a la sede de la empresa ni a la ciudad de trabajo. Pueden aparecer ofertas internacionales accesibles desde España. Las restricciones horarias y los requisitos de cada oferta también deben considerarse. Por tanto, los resultados describen únicamente la muestra de empleo remoto de la fuente y no todo el mercado laboral español.

Se conservará la atribución visible a Himalayas y los enlaces de cada oferta en el futuro panel web. Los datos se utilizarán en la aplicación del proyecto y no se publicarán como un conjunto de datos para terceros. Se respetarán los límites de acceso, se evitarán consultas repetitivas innecesarias y se retirarán las ofertas caducadas. La caché se debe renovar antes de mostrar resultados vigentes; una captura anterior que se conserve tras un fallo no debe presentarse como actual.

No hace falta crear `.env` en esta versión. Si ya tenías credenciales de Adzuna, no se utilizan. Puedes retirar esas variables de tu archivo local. `.env.example` queda reservado para posibles configuraciones futuras.

### 7.2. Recopilación de ofertas reales

```powershell
.\.venv\Scripts\python.exe main.py collect --pages 2
```

La búsqueda predeterminada es `software engineer` con `country=ES`. Se guardan hasta 40 resultados (2 páginas de hasta 20 ofertas guardadas por página) en `data/raw/ofertas_raw.csv`, según la disponibilidad de datos. El parámetro `--per-page` limita los registros guardados localmente y no cambia el tamaño de página del servidor.

Para realizar una consulta concreta:

```powershell
.\.venv\Scripts\python.exe main.py collect --keywords "Python" --pages 1
```

También se puede abrir en el navegador la siguiente consulta pública:

https://himalayas.app/jobs/api/search?country=ES&q=software%20engineer&page=1

Se utiliza un tiempo de espera de 20 segundos por petición y una pausa de un segundo entre páginas. El recolector omite las ofertas cuya fecha de caducidad sea conocida y ya haya pasado. La API puede responder con un código 429 si se supera el límite; en ese caso se debe esperar y evitar realizar más consultas. No se sustituye el CSV existente si no hay resultados o la consulta falla. Si existe una captura del proveedor anterior, no debe mezclarse con la de Himalayas.

Las pruebas locales no consumen peticiones reales. La conexión real no se ha podido comprobar desde el entorno de desarrollo por restricciones de red; se debe ejecutar una consulta desde el equipo del estudiante antes de etiquetar la versión.

### 7.3. Esquema de datos

| Campos | Contenido |
| --- | --- |
| `id`, `titulo`, `empresa` | Identificador, puesto y empresa de la oferta |
| `ubicacion`, `pais`, `filtro_ubicacion`, `modalidad` | Contexto de búsqueda: empleo remoto accesible desde España; no identifica la ciudad ni la sede de la empresa |
| `descripcion`, `url`, `fecha_publicacion`, `fecha_caducidad` | Texto disponible, enlace original de Himalayas y fechas |
| `categoria`, `tipo_contrato`, `seniority` | Categorías y características publicadas por la fuente |
| `salario_min`, `salario_max`, `moneda`, `periodo_salario` | Importes, moneda y periodo cuando estén informados; no se convierten ni se comparan directamente |
| `jornada`, `salario_estimado` | Campos reservados por compatibilidad, vacíos si no están disponibles |
| `restricciones_pais`, `restricciones_horarias` | Restricciones de elegibilidad; `Worldwide` indica ausencia de restricciones de país en la lista recibida |
| `fuente`, `fecha_recopilacion`, `consulta`, `pagina` | Metadatos de procedencia y recopilación |

Los valores ausentes se conservan vacíos. Las descripciones pueden contener HTML, que se limpiará en v0.3.0. Las fechas válidas se convierten a UTC. Se mantiene la muestra sin deduplicar ni normalizar todavía. El modo de demostración utiliza únicamente datos ficticios. Cada ejecución satisfactoria sustituye la captura anterior del mismo modo; los archivos de demostración y de datos reales son independientes.

## 8. Flujo de trabajo con Git

Se mantiene la rama `main` y se utilizan Conventional Commits y etiquetas semánticas. No se debe ejecutar `git init` de nuevo si el repositorio ya está inicializado. Los archivos `.env`, `.venv` y los datos generados permanecen fuera del repositorio.

Tras completar las pruebas de la versión y verificar que la consulta real genera un CSV no vacío:

```bash
git status
git add .
git diff --cached --stat
git commit -m "feat: recopilar ofertas mediante la API pública de Himalayas"
git tag -a v0.2.0 -m "Recopilación de datos"
git push origin main
git push origin v0.2.0
```

No se debe etiquetar la versión como validada antes de comprobar la fuente real. Si ya existe la etiqueta v0.2.0 para el recolector anterior, crea v0.2.1 para este cambio tras validarlo; no sobrescribas etiquetas publicadas. Si la demostración funciona pero la API todavía no está disponible, se puede registrar un commit sin crear la etiqueta y completar la validación después. Se recomienda mantener el repositorio privado para el proyecto académico.

## 9. Objetivo de la entrega final

La versión v1.0.0 incluirá, según la planificación:

- Una aplicación web funcional para el análisis de ofertas de empleo.
- Un flujo de trabajo multiagente coordinado y resultados de análisis reproducibles.
- Una fuente de datos documentada e instrucciones para recopilar los datos permitidos localmente.
- Código fuente, pruebas, configuración de Docker e instrucciones de instalación.
- Una memoria del proyecto y una demostración para la defensa.
- Un repositorio con control de versiones y un archivo comprimido de la versión final si se solicita.

El formato exacto de entrega y la fecha límite deberán confirmarse con el profesor.

## 10. Próximo hito

La versión v0.3.0 se centrará en la validación, normalización, detección de duplicados y generación de un CSV procesado. Antes de avanzar, se debe confirmar que la recopilación real funciona. Los agentes de IA, el panel web y Docker se añadirán en las versiones previstas.
