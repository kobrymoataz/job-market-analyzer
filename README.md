# Job Market Analyzer

Sistema multiagente de análisis de ofertas de empleo

**Asignatura:** Sistemas Multiagentes, Universidad de Castilla-La Mancha (UCLM)  
**Tipo de proyecto:** Individual  
**Versión actual:** v0.6.0  
**Estado:** Recopilación, calidad y análisis validados con datos reales en el equipo del estudiante (40 ofertas válidas, 29 empresas conocidas y 49 competencias detectadas en una ejecución de v0.4.0). En v0.5.0 se validaron 49 pruebas y el flujo demo con LangGraph en el equipo del estudiante. El panel Streamlit de v0.6.0 está implementado; pendiente verificar la interfaz y el uso de Ollama real. No se ha confirmado la etiqueta v0.5.0.

## 1. Descripción del proyecto

Job Market Analyzer es una aplicación multiagente desarrollada para recopilar, procesar y analizar ofertas de empleo remoto del sector tecnológico accesibles desde España. Su objetivo es identificar las competencias y tecnologías más demandadas, explorar la distribución de las ofertas y presentar los resultados mediante un panel web sencillo.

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
| Biblioteca estándar de Python | Validación, limpieza y control de calidad de datos | v0.3.0 |
| Biblioteca estándar de Python (`re`, `Counter`, `csv`, `json`) | Extracción de competencias y análisis estadístico | v0.4.0 |
| LangGraph | Estado compartido, coordinación y transiciones condicionales | v0.5.0 |
| LangChain (langchain-core y langchain-ollama) | Integración de mensajes y modelo local | v0.5.0 |
| Ollama / Llama 3.2 | Decisión sobre el enfoque del informe sin API de pago | v0.5.0 |
| Streamlit | Panel web local, gráficos, filtros, historial y exportación | v0.6.0 |
| Docker | Despliegue reproducible | v0.7.0 |

Estas tecnologías son decisiones de diseño previstas, no una lista confirmada de requisitos obligatorios de la asignatura. Se ha sustituido Adzuna por Himalayas para evitar cuentas de pago y credenciales obligatorias. La fuente se limita a ofertas remotas accesibles desde España; no representa todos los empleos españoles. El acceso real se comprobó en el equipo del estudiante. El entorno del modelo y el framework del panel web se validarán en sus respectivas versiones. RAG, ChromaDB, Laya, FastAPI y PostgreSQL son posibles ampliaciones opcionales que no forman parte del alcance inicial.

## 4. Arquitectura multiagente

El flujo de trabajo de v0.5.0 se implementa en `graph.py` mediante `StateGraph` de LangGraph. Cada nodo recibe el estado compartido y devuelve cambios y una decisión observable.

```text
START
  |
  v
Recolector --> API Himalayas / DEMO / captura local
  |                 |
  |                 +--> Error de recopilación --> END (error)
  v
Validar calidad
  |         |
  |         +--> 0 válidas: nueva consulta real (máximo 2 intentos)
  |         +--> Sin posibilidad de recuperación --> END (error)
  v
Analizador --> Estadísticas calculadas en Python
  |         +--> Error de análisis --> END (error)
  v
Reporter --> LangChain + Ollama o reglas locales
  |
  v
END (informe + estado.json)
```

Responsabilidades y decisiones:

| Componente | Percepción / entrada | Acción y decisión |
| --- | --- | --- |
| Recolector | Consulta, modo y disponibilidad de la fuente | Recopila o reutiliza explícitamente una captura; detiene la ejecución ante errores |
| Calidad | Esquema y validez de los registros | Limpia y valida; autoriza el análisis, solicita una nueva captura real o detiene el flujo |
| Analizador | Ofertas limpias | Calcula estadísticas exactas; señala una cobertura baja; entrega el informe agregado |
| Reporter | Estadísticas agregadas y calidad | Elige el enfoque y una competencia mediante LLM local, valida la decisión y genera el informe; usa reglas si la IA no responde |

Se combinan agentes basados en reglas con un agente de informes asistido por un LLM. No se trata de tres LLM autónomos ni de una sociedad de agentes distribuida. Los nodos cooperan intercambiando resultados a través del estado compartido. El modelo no ejecuta código ni realiza consultas web, no recibe las descripciones originales y no calcula las cifras. Las decisiones del modelo se restringen a opciones permitidas. Las ramas condicionales y el límite de intentos impiden bucles indefinidos. El panel web de v0.6.0 llama al mismo grafo sin duplicar la lógica de los agentes.

## 5. Plan de desarrollo por versiones

El desarrollo sigue un enfoque incremental con versionado semántico (Semantic Versioning). Cada versión deberá superar sus criterios de aceptación antes de crear su etiqueta en Git. La planificación y el alcance podrán revisarse en función de los comentarios del profesor.

| Versión | Hito | Entregable principal | Criterio de aceptación | Estado |
| --- | --- | --- | --- | --- |
| v0.1.0 | Configuración inicial | Estructura básica, README, entorno y pruebas de arranque | El punto de entrada y el comando de versión funcionan; las pruebas se superan | Completada |
| v0.2.0 | Recopilación de datos | Integración de una fuente permitida y exportación de datos originales a CSV | Se recopila y guarda una muestra de ofertas reales con metadatos de la fuente | Completada (validación local real) |
| v0.3.0 | Calidad de datos | Validación, normalización y eliminación de duplicados | Los registros de prueba inválidos y duplicados se gestionan correctamente | Completada (validación real en el equipo del estudiante) |
| v0.4.0 | Análisis de datos | Extracción de competencias y cálculo de estadísticas | Las estadísticas coinciden con los valores esperados de un conjunto de prueba conocido | Completada (34 pruebas y validación real en el equipo del estudiante) |
| v0.5.0 | Sistema multiagente | Agentes recolector, analizador y de informes coordinados mediante LangGraph | El flujo completo funciona, gestiona fallos y genera un informe local validado | 49 pruebas superadas y demo LangGraph validada; Ollama y etiqueta pendientes de confirmar |
| v0.6.0 | Panel web | Gráficos, filtros e informes asistidos por IA | El usuario puede explorar los resultados reales del análisis desde un navegador | Implementada; pendiente prueba de interfaz local |
| v0.7.0 | Docker y pruebas | Configuración de Docker y pruebas de extremo a extremo | La aplicación se inicia en Docker y supera las pruebas principales | Pendiente |
| v1.0.0 | Versión final | Aplicación estable, documentación, memoria y preparación de la defensa | La versión se puede reproducir y demostrar | Pendiente |

## 6. Estructura actual del proyecto

```text
job-market-analyzer/
├── agents/
│   ├── __init__.py
│   ├── collector.py
│   ├── quality.py
│   ├── analyzer.py
│   └── reporter.py
├── data/
│   ├── README.md
│   ├── raw/                     # Capturas locales; excluidas de Git
│   └── processed/               # Datos limpios e informes; excluidos de Git
├── tests/
│   ├── fixtures/
│   │   └── ofertas_demo.json
│   ├── test_collector.py
│   ├── test_main.py
│   ├── test_quality.py
│   ├── test_analyzer.py
│   ├── test_graph.py
│   ├── test_reporter.py
│   ├── test_panel_data.py
│   └── test_panel_ui.py
├── .streamlit/
│   └── config.toml
├── reports/                    # Resultados locales; excluidos de Git
├── .env.example
├── .gitignore
├── app.py
├── panel.py
├── panel_data.py
├── graph.py
├── main.py
├── requirements.txt
└── README.md
```

`collector.py` consulta la API, mapea los campos recibidos y escribe el CSV. `quality.py` valida las capturas, normaliza valores y genera un informe. `analyzer.py` extrae menciones de competencias y calcula estadísticas de la captura limpia. `main.py` proporciona la interfaz de comandos y controla los errores. El archivo JSON contiene tres ejemplos ficticios para pruebas reproducibles, no ofertas reales. `app.py` inicia Streamlit, `panel.py` presenta la interfaz y llama a `ejecutar_flujo`, y `panel_data.py` verifica y prepara los informes locales. `graph.py` coordina los nodos y guarda un manifiesto de cada ejecución. `reporter.py` valida las decisiones del modelo local y genera el informe Markdown.

## 7. Instalación y ejecución

Se recomienda Python 3.11 o 3.12. La recopilación real de v0.2.0 se comprobó con Python 3.12. Se requiere instalar LangGraph, la integración LangChain con Ollama y Streamlit. Docker todavía no es necesario. El modelo local es opcional para el modo de reglas; para validar el modo de IA debe instalarse Ollama y descargarse un modelo compatible. Para mantener la historia de Git, copia los archivos de la nueva versión sobre la carpeta existente del proyecto, conservando `.git` y `.venv`. Si ya tienes un entorno virtual, reutilízalo.

### Windows (PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --version
.\.venv\Scripts\python.exe main.py collect --demo
.\.venv\Scripts\python.exe main.py clean --demo
.\.venv\Scripts\python.exe main.py analyze --demo
.\.venv\Scripts\python.exe main.py run --demo --sin-ia
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Si Python 3.12 no está instalado, comprueba las versiones disponibles mediante `py -0p` y usa una instalación compatible. No crees de nuevo el entorno si ya existe y funciona.

### macOS / Linux

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --version
.venv/bin/python main.py collect --demo
.venv/bin/python main.py clean --demo
.venv/bin/python main.py analyze --demo
.venv/bin/python main.py run --demo --sin-ia
.venv/bin/python -m unittest discover -s tests -v
```

La demostración debe producir tres ofertas válidas. Hay 49 pruebas automatizadas: las 34 de la versión anterior y 15 nuevas para decisiones de agentes, informe, fallos e integración. En el entorno de preparación se superaron 44 pruebas y se omitieron 5 de integración porque no fue posible instalar LangGraph y langchain-ollama allí. Tras instalar `requirements.txt` en el equipo del estudiante, se deben ejecutar las 49 sin omisiones antes de etiquetar la versión. Las pruebas utilizan datos ficticios y dobles de prueba, sin llamadas reales a Himalayas ni a un LLM. La prueba manual de Ollama se realiza aparte.

### 7.1. Fuente de datos real: Himalayas

- API pública: https://himalayas.app/jobs/api/search
- Documentación: https://himalayas.app/docs/remote-jobs-api
- Condiciones de uso de la API: https://himalayas.app/terms (apartado 113)
- Fuente de las ofertas: https://himalayas.app/

La API pública permite buscar ofertas remotas mediante parámetros como `country`, `q`, `sort` y `page`. No requiere una cuenta, tarjeta bancaria ni clave de API para el acceso público. Existen límites de peticiones. Cada consulta utiliza un máximo de cinco páginas. El comando `run` puede realizar una segunda consulta solo si la primera captura no contiene registros válidos; no reintenta errores de red ni límites HTTP 429.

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

Las pruebas locales no consumen peticiones reales. La conexión real se comprobó en el equipo del estudiante durante v0.2.0: tanto la búsqueda predeterminada como la búsqueda de Python guardaron 40 ofertas cada una. La segunda captura sustituyó la primera. En la prueba local comunicada de v0.4.0 se recogieron y limpiaron 40 registros reales, sin duplicados ni inválidos; el análisis identificó 29 empresas y 49 competencias distintas. Estas cifras corresponden a esa captura, no a todas las futuras consultas.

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

Los valores ausentes se conservan vacíos. Las descripciones originales pueden contener HTML. Las fechas válidas se convierten a UTC durante la recopilación. La captura original se conserva sin deduplicar; la limpieza se realiza en un archivo separado. El modo de demostración utiliza únicamente datos ficticios. Cada ejecución satisfactoria sustituye la captura anterior del mismo modo; los archivos de demostración y de datos reales son independientes.

### 7.4. Calidad de datos (v0.3.0)

Ejecuta estos comandos desde el mismo repositorio del proyecto. Si ya existe una captura real de v0.2.0, no hace falta consultar la API de nuevo:

```powershell
python main.py clean
```

Si no tienes una captura o quieres actualizarla, ejecuta primero `python main.py collect --pages 2`. Una consulta nueva sustituye la captura anterior; elige una búsqueda general si quieres comparar las competencias de una muestra más amplia que solo las ofertas encontradas con `Python`.

Para probar sin conexión:

```powershell
python main.py collect --demo
python main.py clean --demo
python -m unittest discover -s tests -v
```

Salida esperada para la demostración:

```text
Fuente: DEMO_FICTICIO
Registros de entrada: 3
Ofertas válidas: 3
Duplicados eliminados: 0
Registros inválidos: 0
```

Los resultados se guardan en los siguientes archivos, separados por fuente:

| Modo | Entrada | Salida | Informe |
| --- | --- | --- | --- |
| Real | `data/raw/ofertas_raw.csv` | `data/processed/ofertas_clean.csv` | `data/processed/calidad.json` |
| Demo | `data/raw/ofertas_demo.csv` | `data/processed/ofertas_demo_clean.csv` | `data/processed/calidad_demo.json` |

Reglas de calidad:

- Se comprueba el esquema CSV, la fuente esperada y el filtro de país ES. No se mezclan las capturas reales con las ficticias.
- Se eliminan etiquetas HTML y contenido de `script`, `style` y `template` de las descripciones. Se normalizan los espacios y los códigos de país y moneda.
- Se descartan registros sin título, descripción útil o URL HTTP/HTTPS válida, con contexto de búsqueda incorrecto o con caducidad conocida anterior o igual a la fecha de validación.
- Se conserva la primera oferta válida cuando se repite un identificador no vacío o una URL equivalente (sin fragmento, sin eliminar los parámetros de consulta). El nombre de la empresa y el título no bastan para considerar dos ofertas duplicadas.
- Se normalizan las fechas interpretables a UTC. Las fechas no interpretables se dejan vacías y se cuentan en el informe. Si no se conoce la caducidad, no se puede afirmar que la oferta siga vigente.
- Se validan los importes salariales no negativos de formato decimal. Los importes inválidos se dejan vacíos; si el mínimo supera al máximo, se vacían ambos. No se inventan salarios, empresas ni otros valores ausentes; tampoco se convierten monedas o periodos.

El informe JSON contiene el total de registros, válidos, inválidos y duplicados, los motivos de rechazo, las correcciones y los valores ausentes por campo entre los registros válidos. La suma de válidos, inválidos y duplicados coincide con el total de entrada. Las correcciones se cuentan antes de deduplicar. También incluye la consulta, la fecha de validación UTC y la huella SHA-256 de la captura original para identificar los datos procesados. No contiene los textos completos de las ofertas.

La limpieza no modifica los archivos originales. Los archivos de salida se sustituyen individualmente mediante escritura temporal. Si no quedan ofertas válidas, se genera un CSV con solo la cabecera y un informe, y el comando devuelve un código de error. Si falta la entrada o es incompatible, se informa del error; no se debe utilizar una salida anterior como si fuera el resultado de esa ejecución. Actualiza la captura y vuelve a limpiar antes de presentar ofertas vigentes. Los datos y los informes generados están excluidos de Git.

La calidad de datos utiliza únicamente la biblioteca estándar de Python, sin nuevas dependencias, cuentas ni servicios de pago. Las reglas son heurísticas reproducibles, no una verificación externa de que cada anuncio sea auténtico o esté disponible. La limpieza con datos reales se verificó en el equipo del estudiante durante la validación de v0.4.0.

### 7.5. Análisis de datos (v0.4.0)

El análisis utiliza la biblioteca estándar de Python. Para este volumen de datos no hace falta añadir Pandas, un modelo de IA ni una cuenta externa. El módulo `agents/analyzer.py` contiene un diccionario explícito de 53 competencias y sus alias, expresiones regulares para detectar menciones y contadores para generar estadísticas reproducibles.

Flujo de trabajo completo con datos ficticios, sin consumir peticiones de red:

```powershell
python main.py collect --demo
python main.py clean --demo
python main.py analyze --demo
python -m unittest discover -s tests -v
```

Resultados verificables del ejemplo: 3 ofertas, 3 empresas conocidas, 7 competencias distintas y 2 ofertas que mencionan Python (66,67 %). Docker, ETL, JavaScript, PostgreSQL, React y SQL aparecen en una oferta cada una (33,33 %). Solo una oferta informa de salario. Estos datos son ficticios y no representan el mercado laboral.

Para analizar una captura real existente, ejecuta la limpieza de nuevo y analiza el resultado:

```powershell
python main.py clean
python main.py analyze
```

Si no existe una captura real, ejecuta primero `python main.py collect --pages 2`. Si algún paso falla, detén el proceso y corrige el error antes de continuar. No interpretes un informe anterior como resultado de la ejecución fallida.

| Modo | Entrada | Informe de análisis | Ranking de competencias |
| --- | --- | --- | --- |
| Real | `data/processed/ofertas_clean.csv` | `reports/analisis.json` | `reports/competencias.csv` |
| Demo | `data/processed/ofertas_demo_clean.csv` | `reports/analisis_demo.json` | `reports/competencias_demo.csv` |

El JSON contiene el total de ofertas, empresas distintas conocidas, cobertura de competencias, disponibilidad salarial y distribuciones de categorías, tipos de contrato y niveles de experiencia. También conserva el identificador de la fuente, las consultas, las fechas de recopilación, la fecha de análisis y la huella SHA-256 del CSV limpio. No incluye los textos de las ofertas. El CSV contiene tres columnas: `competencia`, `ofertas` y `porcentaje`. Los resultados se ordenan por frecuencia descendente, con desempate alfabético.

Metodología:

- Se analizan `titulo` y `descripcion` de cada oferta limpia mediante coincidencias insensibles a mayúsculas y minúsculas. Cada competencia cuenta una sola vez por oferta aunque se repita o tenga varios alias.
- Los límites de palabra evitan confundir Java con JavaScript o SQL con PostgreSQL. Se omiten abreviaturas demasiado ambiguas como C, R o Go sin contexto; otras coincidencias ambiguas todavía son posibles.
- El porcentaje se calcula dividiendo el número de ofertas que mencionan la competencia por el total de ofertas analizadas y multiplicando por 100. Las competencias pueden coexistir, por lo que la suma de porcentajes puede superar 100.
- Las categorías y los niveles de experiencia pueden contener varios valores por oferta. Se cuentan una vez por registro y los valores ausentes se indican por separado.
- No se calculan medias salariales mezclando monedas y periodos. No se generan estadísticas por ciudad porque la fuente corresponde al empleo remoto accesible desde España.
- El diccionario es ampliable, pero no identifica todas las competencias ni distingue necesariamente entre requisitos, preferencias y menciones contextuales. No se afirma que toda mención sea un requisito obligatorio.
- El análisis rechaza las capturas vacías, duplicadas o con fuente o contexto incompatibles. Conserva los archivos de entrada y mantiene los resultados reales separados de los ficticios. La vigencia de las ofertas depende de la fecha de la captura y de la limpieza previa.

Consulta los informes en PowerShell con:

```powershell
Get-Content reports/analisis.json -Encoding UTF8
Import-Csv reports/competencias.csv | Format-Table
```

Todos los informes generados están excluidos de Git. Se mantienen localmente, junto con la atribución a Himalayas y los metadatos de la muestra. El análisis de una búsqueda específica como `Python` no representa la demanda de todas las tecnologías; las estadísticas describen exclusivamente las ofertas encontradas por esa consulta. Las cifras se reutilizan en LangGraph y se muestran en el panel web sin delegar su cálculo a un LLM.

### 7.6. Sistema multiagente (v0.5.0)

Se mantiene la interfaz anterior (`collect`, `clean`, `analyze`). El nuevo comando `run` ejecuta automáticamente todas las etapas mediante el grafo. Cada ejecución genera su propio directorio, sin sobrescribir las capturas anteriores ni mezclar datos reales y demo.

#### Prueba de coordinación sin IA ni red

```powershell
python main.py run --demo --sin-ia
python -m unittest discover -s tests -v
```

El flujo esperado tiene cuatro eventos: `recolector/validar`, `calidad/analizar`, `analizador/informar`, `reporter/finalizar`. Debe terminar en `Estado: completado` y `Modo del informe: reglas`. Esta prueba requiere LangGraph instalado aunque no utilice un modelo. Los tres registros y las cifras de la demostración son ficticios.

#### Preparar Ollama localmente (Windows)

Descarga e instala Ollama desde https://ollama.com/download/windows, abre la aplicación y abre una nueva terminal. Usa únicamente modelos locales y no necesitas una clave de API ni cuenta de servicios en la nube.

```powershell
ollama --version
ollama pull llama3.2:3b
ollama list
python main.py run --demo
```

El modelo de 3B ocupa aproximadamente 2 GB de descarga; la memoria necesaria depende del equipo. Si el equipo tiene pocos recursos, descarga `llama3.2:1b` (aproximadamente 1,3 GB) y ejecuta:

```powershell
ollama pull llama3.2:1b
python main.py run --demo --modelo llama3.2:1b
```

La integración utiliza `ChatOllama` y mensajes de LangChain en `http://127.0.0.1:11434`. El modelo elige una competencia existente entre las diez primeras y un enfoque (`especializacion`, `diversificacion` o `ampliar_muestra`). El resultado JSON se valida contra una lista permitida y se genera el texto factual mediante Python. Solo se envían estadísticas agregadas al servidor local. Los conteos y porcentajes no proceden del modelo. Si falla el servidor, hay un timeout, no hay competencias o la respuesta es inválida, se registra el aviso y se genera un informe de reglas. El modo `ollama` solo se declara si se ha aceptado una respuesta válida. El modo `reglas` no demuestra que la IA haya funcionado.

#### Ejecución con datos reales

Reutiliza la captura previa si quieres evitar una petición adicional:

```powershell
python main.py run --reutilizar
```

Para realizar una consulta real nueva:

```powershell
python main.py run --pages 2
```

Para una búsqueda específica o para desactivar explícitamente la IA:

```powershell
python main.py run --keywords "Python" --pages 1 --sin-ia
```

`--reutilizar` copia una captura local ya existente y no usa los parámetros de búsqueda para cambiarla. El informe no garantiza la vigencia actual de esa captura. `--demo` usa exclusivamente datos de prueba. Cada consulta realiza hasta cinco peticiones de página y respeta los errores de límite. Solo se permite una consulta adicional cuando la validación de una captura real nueva devuelve cero registros válidos; no se reintentan errores HTTP, incluido 429. Si no queda ninguna oferta válida, el grafo termina con error sin analizar ni usar resultados de otra ejecución.

#### Archivos y trazabilidad

```text
reports/runs/<real_o_demo_fecha_id>/
  raw/intento_1/ofertas_raw.csv        # o ofertas_demo.csv
  processed/intento_1/ofertas_clean.csv
  processed/intento_1/calidad.json
  analisis.json
  competencias.csv
  informe.md
  estado.json
```

Si hay un segundo intento se conservan ambos en subcarpetas separadas. Un fallo puede dejar una salida parcial, pero `estado.json` identifica la ejecución como `error` y se debe descartar como resultado completo. Los archivos de resultados solo se guardan localmente y están ignorados por Git. En PowerShell puedes consultar la última ejecución (también verifica que corresponda a la fuente deseada):

```powershell
$run = Get-ChildItem reports/runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-Content (Join-Path $run.FullName estado.json) -Encoding UTF8
Get-Content (Join-Path $run.FullName informe.md) -Encoding UTF8
```

El manifiesto incluye el estado final, fuente, número de intentos, error si existe, eventos y modo del informe. Los eventos son decisiones observables, no razonamientos internos del LLM. No se publican las capturas ni los informes generados en GitHub. Se recomienda no activar servicios de trazado en la nube.

Referencias técnicas:

- LangGraph: https://docs.langchain.com/oss/python/langgraph/graph-api
- Integración ChatOllama: https://docs.langchain.com/oss/python/integrations/chat/ollama
- Ollama y modelos Llama 3.2: https://ollama.com/library/llama3.2

Antes de etiquetar v0.5.0, valida las 49 pruebas, el grafo en modo demo, una ejecución real y el modo `ollama` (si el equipo lo permite). Documenta cualquier limitación que obligue a utilizar el modo de reglas. La coordinación se implementa con LangGraph real; no hay una simulación que lo sustituya si falta la dependencia.

### 7.7. Panel web (v0.6.0)

El panel es una interfaz local en español que utiliza directamente `ejecutar_flujo` de `graph.py`. Los comandos `collect`, `clean`, `analyze` y `run` siguen disponibles. No necesita cuentas, claves de API, servicios de alojamiento ni suscripciones. Las dependencias se instalan una vez; el modo demo sin IA funciona sin red tras instalarlas.

#### Inicio rápido (Windows PowerShell)

Desde el repositorio original que contiene `.git` y `app.py`:

```powershell
python main.py --version
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

Si utilizas un entorno virtual, sustituye `python` por `.\.venv\Scripts\python.exe`. Abre http://localhost:8501 en tu navegador si no se abre automáticamente. Si el puerto está ocupado, utiliza `python -m streamlit run app.py --server.port 8502` y abre http://localhost:8502. Para detener Streamlit, pulsa Ctrl+C en la terminal. La configuración de `.streamlit/config.toml` limita el acceso a la máquina local y desactiva las estadísticas de uso de Streamlit. No se debe exponer el panel a Internet: no incluye autenticación ni control de acceso multiusuario.

#### Uso del panel

1. Selecciona **Demostración** y deja desactivada la opción **Usar IA local (Ollama)**. Pulsa **Ejecutar sistema multiagente**. Deben aparecer tres ofertas, tres empresas, siete competencias y una cobertura del 100 %. Python aparece en dos ofertas (66,67 %). Estos resultados son ficticios.
2. En **Captura local**, el sistema copia `data/raw/ofertas_raw.csv`, si existe, y ejecuta la validación y el análisis. No realiza una consulta a Himalayas. La fecha y las palabras clave mostradas proceden de la captura, no de los parámetros desactivados de la interfaz.
3. En **Himalayas: nueva consulta**, introduce las palabras clave, páginas (1 a 5) y el máximo de ofertas por página (1 a 20). Solo se inicia la recopilación al enviar el formulario. El resultado depende de la fuente y puede contener menos ofertas de las solicitadas. El grafo conserva su política de recuperación limitada y detención ante errores de la API.
4. Para usar IA, inicia Ollama, comprueba `ollama list` y activa **Usar IA local (Ollama)**. Elige un modelo local admitido. El panel indica si el modo final es `ollama` o `reglas` y muestra cualquier aviso de respaldo. Un informe en modo reglas no demuestra que Ollama haya funcionado.
5. Usa **Historial de ejecuciones** para seleccionar una ejecución finalizada, incluso si se generó mediante la CLI en v0.5.0. No se vuelve a consultar la API ni el modelo al cambiar de ejecución, pestaña o filtro. Los datos demo están identificados expresamente y no se mezclan con datos reales. Si falla el inicio, el resultado previo queda oculto hasta volver al historial de forma explícita. Si el manifiesto indica error, se muestran el error y los eventos, no las estadísticas parciales.

| Pestaña | Contenido |
| --- | --- |
| Competencias | Ranking, barras horizontales, filtro textual, límite de resultados y CSV del ranking completo |
| Distribuciones | Categorías, tipos de contrato, experiencia, disponibilidad de salarios y valores ausentes |
| Calidad | Recuentos del intento final, motivos de rechazo, correcciones y valores ausentes |
| Informe | Informe Markdown, descarga del informe y estadísticas agregadas JSON |
| Agentes | Registro de decisiones, fechas UTC e intentos de recopilación |

Los filtros del ranking solo cambian la visualización: el denominador sigue siendo el total de ofertas de la ejecución seleccionada. No se filtran las ofertas originales ni se recalculan las métricas globales. Se visualizan recuentos y porcentajes calculados por Python, no cifras generadas por el LLM. No se ofrecen descargas de las descripciones originales; las exportaciones agregadas son para uso académico local, respetando las condiciones de Himalayas. El panel revisa fuente, estado, totales y porcentajes antes de mostrar los informes completos; no reconstruye ni audita criptográficamente todos los archivos.

#### Validación y pruebas de v0.6.0

```powershell
python -m unittest discover -s tests -v
```

Hay 63 pruebas: las 49 anteriores, 10 pruebas de lectura y validación de resultados del panel y 4 pruebas de interfaz con `streamlit.testing.v1.AppTest`. En el entorno de preparación se superaron 54 pruebas y se omitieron 9 por no estar disponibles Streamlit, LangGraph y LangChain-Ollama. No se pudo iniciar el navegador ni validar una ejecución real de Ollama en ese entorno. Las pruebas omitidas deben ejecutarse en el equipo del estudiante tras instalar las dependencias. El objetivo es `Ran 63 tests` seguido de `OK` sin omisiones.

Comprobación manual: iniciar el panel, ejecutar DEMO sin IA, probar un filtro, abrir las cinco pestañas y cambiar de ejecución en el historial. Después reutilizar la captura real y comprobar que la fuente y la fecha son correctas. Probar también el modo Ollama, si está instalado. No crear la etiqueta v0.6.0 hasta validar las funciones principales y documentar las limitaciones.

Referencias: https://docs.streamlit.io/ y https://docs.streamlit.io/develop/concepts/app-testing.

## 8. Flujo de trabajo con Git

Se mantiene la rama `main` y se utilizan Conventional Commits y etiquetas semánticas. Conserva el mismo directorio de trabajo que contiene `.git`. No ejecutes `git init` de nuevo ni reemplaces `.git` al copiar los archivos de una versión nueva. Los archivos `.env`, `.venv` y los datos e informes generados permanecen fuera del repositorio.

Antes de copiar v0.6.0 comprueba que la versión v0.5.0 se haya registrado correctamente. Tras copiar v0.6.0 al repositorio existente, instalar las dependencias y validar la interfaz y las pruebas:

```bash
git status
git check-ignore data/raw/ofertas_raw.csv data/processed/ofertas_clean.csv data/processed/calidad.json reports/analisis.json reports/competencias.csv .env
git add .
git diff --cached --stat
git commit -m "feat: incorporar el panel web de análisis con Streamlit"
git tag -a v0.6.0 -m "Panel web"
git push origin main
git push origin v0.6.0
```

Revisa los archivos preparados antes del commit. No incluyas las capturas reales ni las salidas procesadas. No sobrescribas etiquetas ya publicadas. Se recomienda mantener el repositorio privado para el proyecto académico.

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

La versión v0.7.0 incorporará Docker, configuración reproducible del servicio web, persistencia local de datos e informes y pruebas de extremo a extremo. Se deberá verificar la comunicación con Ollama desde el contenedor. Antes de avanzar, valida v0.6.0 en el equipo del estudiante y registra las limitaciones de las pruebas.
