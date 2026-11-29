# Job Market Analyzer

Sistema multiagente de análisis de ofertas de empleo

**Asignatura:** Sistemas Multiagentes, Universidad de Castilla-La Mancha (UCLM)  
**Tipo de proyecto:** Individual  
**Versión actual:** v0.4.0  
**Estado:** Recopilación real verificada en el equipo del estudiante (40 ofertas por consulta, según la prueba realizada). Módulos de calidad y análisis implementados y probados con datos ficticios. Está pendiente confirmar el resultado de ambos módulos con la captura real del estudiante. La coordinación multiagente todavía no está implementada.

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
| Biblioteca estándar de Python | Validación, limpieza y control de calidad de datos | v0.3.0 |
| Biblioteca estándar de Python (`re`, `Counter`, `csv`, `json`) | Extracción de competencias y análisis estadístico | v0.4.0 |
| LangChain y LangGraph | Herramientas, decisiones y coordinación de agentes | v0.5.0 |
| Ollama / Llama | Posible opción para ejecutar un LLM localmente | v0.5.0 |
| Streamlit | Posible opción para el panel web | v0.6.0 |
| Docker | Despliegue reproducible | v0.7.0 |

Estas tecnologías son decisiones de diseño previstas, no una lista confirmada de requisitos obligatorios de la asignatura. Se ha sustituido Adzuna por Himalayas para evitar cuentas de pago y credenciales obligatorias. La fuente se limita a ofertas remotas accesibles desde España; no representa todos los empleos españoles. El acceso real se comprobó en el equipo del estudiante. El entorno del modelo y el framework del panel web se validarán en sus respectivas versiones. RAG, ChromaDB, Laya, FastAPI y PostgreSQL son posibles ampliaciones opcionales que no forman parte del alcance inicial.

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

Esta arquitectura es un objetivo de diseño. En v0.4.0 se han implementado el recolector, el módulo de calidad y el módulo de análisis estadístico; todavía no hay coordinación autónoma de agentes.

## 5. Plan de desarrollo por versiones

El desarrollo sigue un enfoque incremental con versionado semántico (Semantic Versioning). Cada versión deberá superar sus criterios de aceptación antes de crear su etiqueta en Git. La planificación y el alcance podrán revisarse en función de los comentarios del profesor.

| Versión | Hito | Entregable principal | Criterio de aceptación | Estado |
| --- | --- | --- | --- | --- |
| v0.1.0 | Configuración inicial | Estructura básica, README, entorno y pruebas de arranque | El punto de entrada y el comando de versión funcionan; las pruebas se superan | Completada |
| v0.2.0 | Recopilación de datos | Integración de una fuente permitida y exportación de datos originales a CSV | Se recopila y guarda una muestra de ofertas reales con metadatos de la fuente | Completada (validación local real) |
| v0.3.0 | Calidad de datos | Validación, normalización y eliminación de duplicados | Los registros de prueba inválidos y duplicados se gestionan correctamente | Implementada; validación real pendiente |
| v0.4.0 | Análisis de datos | Extracción de competencias y cálculo de estadísticas | Las estadísticas coinciden con los valores esperados de un conjunto de prueba conocido | Implementada; pruebas superadas; validación real pendiente |
| v0.5.0 | Sistema multiagente | Agentes recolector, analizador y de informes coordinados mediante LangGraph | El flujo completo funciona y gestiona un fallo de validación o una fuente no disponible | Pendiente |
| v0.6.0 | Panel web | Gráficos, filtros e informes asistidos por IA | El usuario puede explorar los resultados reales del análisis desde un navegador | Pendiente |
| v0.7.0 | Docker y pruebas | Configuración de Docker y pruebas de extremo a extremo | La aplicación se inicia en Docker y supera las pruebas principales | Pendiente |
| v1.0.0 | Versión final | Aplicación estable, documentación, memoria y preparación de la defensa | La versión se puede reproducir y demostrar | Pendiente |

## 6. Estructura actual del proyecto

```text
job-market-analyzer/
├── agents/
│   ├── __init__.py
│   ├── collector.py
│   ├── quality.py
│   └── analyzer.py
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
│   └── test_analyzer.py
├── reports/                    # Resultados locales; excluidos de Git
├── .env.example
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

`collector.py` consulta la API, mapea los campos recibidos y escribe el CSV. `quality.py` valida las capturas, normaliza valores y genera un informe. `analyzer.py` extrae menciones de competencias y calcula estadísticas de la captura limpia. `main.py` proporciona la interfaz de comandos y controla los errores. El archivo JSON contiene tres ejemplos ficticios para pruebas reproducibles, no ofertas reales.

## 7. Instalación y ejecución

Se recomienda Python 3.11 o 3.12. La recopilación real de v0.2.0 se comprobó con Python 3.12. No se requiere Docker ni un modelo de IA en esta versión. Para mantener la historia de Git, copia los archivos de la nueva versión sobre la carpeta existente del proyecto, conservando `.git` y `.venv`. Si ya tienes un entorno virtual, reutilízalo.

### Windows (PowerShell)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --version
.\.venv\Scripts\python.exe main.py collect --demo
.\.venv\Scripts\python.exe main.py clean --demo
.\.venv\Scripts\python.exe main.py analyze --demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Si Python 3.11 no está instalado, comprueba las versiones disponibles mediante `py -0p` y usa una instalación compatible. No crees de nuevo el entorno si ya existe y funciona.

### macOS / Linux

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py --version
.venv/bin/python main.py collect --demo
.venv/bin/python main.py clean --demo
.venv/bin/python main.py analyze --demo
.venv/bin/python -m unittest discover -s tests -v
```

La demostración debe guardar tres registros en `data/raw/ofertas_demo.csv`. Las 34 pruebas automatizadas comprueban el arranque, la versión, la recopilación simulada, el esquema CSV, los errores de red, la limpieza, la deduplicación, la separación de fuentes, la conservación de archivos originales y los resultados exactos del análisis. No consumen peticiones reales de la API. El modo de demostración debe producir tres ofertas válidas.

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

Las pruebas locales no consumen peticiones reales. La conexión real se comprobó en el equipo del estudiante durante v0.2.0: tanto la búsqueda predeterminada como la búsqueda de Python guardaron 40 ofertas cada una. La segunda captura sustituyó la primera. No se han utilizado esos datos reales para las pruebas de limpieza y análisis de esta distribución.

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

La calidad de datos utiliza únicamente la biblioteca estándar de Python, sin nuevas dependencias, cuentas ni servicios de pago. Las reglas son heurísticas reproducibles, no una verificación externa de que cada anuncio sea auténtico o esté disponible. La validación con la captura real se debe realizar localmente antes de etiquetar v0.3.0.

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

Todos los informes generados están excluidos de Git. Se mantienen localmente, junto con la atribución a Himalayas y los metadatos de la muestra. El análisis de una búsqueda específica como `Python` no representa la demanda de todas las tecnologías; las estadísticas describen exclusivamente las ofertas encontradas por esa consulta. Las cifras se reutilizarán en LangGraph y el panel web sin delegar su cálculo a un LLM.

## 8. Flujo de trabajo con Git

Se mantiene la rama `main` y se utilizan Conventional Commits y etiquetas semánticas. Conserva el mismo directorio de trabajo que contiene `.git`. No ejecutes `git init` de nuevo ni reemplaces `.git` al copiar los archivos de una versión nueva. Los archivos `.env`, `.venv` y los datos e informes generados permanecen fuera del repositorio.

Antes de avanzar, comprueba que la versión v0.3.0 se haya registrado correctamente. Tras copiar v0.4.0 al repositorio existente, ejecutar la limpieza y el análisis con datos reales y superar las pruebas:

```bash
git status
git check-ignore data/raw/ofertas_raw.csv data/processed/ofertas_clean.csv data/processed/calidad.json reports/analisis.json reports/competencias.csv .env
git add .
git diff --cached --stat
git commit -m "feat: implementar el análisis de competencias y estadísticas"
git tag -a v0.4.0 -m "Análisis de datos"
git push origin main
git push origin v0.4.0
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

La versión v0.5.0 se centrará en integrar el recolector, la calidad de datos y el analizador en un flujo multiagente coordinado mediante LangGraph, con un agente de informes basado en resultados calculados. Antes de avanzar, se debe comprobar que la limpieza y el análisis funcionan con una captura real. El panel web y Docker se añadirán en sus versiones previstas.
