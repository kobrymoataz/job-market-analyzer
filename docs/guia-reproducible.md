# Guía de ejecución reproducible

## Entorno y preparación

El entorno utilizado para validar v1.0.0 fue macOS Intel, i7-9750H, 16 GB de RAM, Python 3.12.2, Ollama local y Docker Desktop. Los resultados están recogidos en [validación de v1.0.0](validacion-v1.0.0.md). No se presupone que otras plataformas o versiones produzcan resultados idénticos.

1. Obtén el código del repositorio y comprueba la etiqueta/commit. Si utilizas un ZIP de la etiqueta v1.0.0, descomprímelo en un directorio nuevo. No sobrescribas la historia de Git ni los datos existentes.
2. Para Python nativo, crea un entorno 3.12, instala `requirements.txt` y ejecuta `python -m pip check`. Si usas Docker, los paquetes se instalan durante la construcción.
3. Antes de activar IA, verifica `python main.py run --demo --sin-ia` y `python -m unittest discover -s tests -q`. La demo tiene 3 ofertas, 3 empresas conocidas, 7 competencias y cobertura de menciones del 100 %.
4. Instala e inicia Ollama en el anfitrión. Obtén `llama3.2:3b` y `nomic-embed-text:v1.5` mediante `ollama pull`. Registra `ollama list`. La prueba sin IA no necesita modelos.

### Instalación nativa en Windows (PowerShell)

Desde la raíz del repositorio:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
.\.venv\Scripts\python.exe main.py run --demo --sin-ia
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Son instrucciones de instalación; no se ha validado v1.0.0 en Windows.

### Alternativa documentada para embeddings (incidencia histórica)

La descarga del modelo Nomic mediante Ollama falló en el entorno del estudiante por un certificado TLS no conforme. Se importó desde el repositorio oficial de Nomic en Hugging Face, sin desactivar TLS. El fichero utilizado fue `nomic-embed-text-v1.5.f16.gguf`, en https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF. El SHA-256 observado fue `f7af6f66802f4df86eda10fe9bbcfc75c39562bed48ef6ace719a251cf1c2fdb`.

Si necesitas reproducir exactamente esa alternativa, verifica el hash del archivo antes de usarlo y crea un `Modelfile` en su directorio:

```text
FROM ./nomic-embed-text-v1.5.f16.gguf
PARAMETER num_ctx 2048
```

```bash
ollama create nomic-embed-text:v1.5 -f Modelfile
ollama list
python -m scripts.comprobar_rag --solo-busqueda
```

No importes archivos con huellas discrepantes ni utilices esta opción como reparación de TLS. La distribución GGUF importada no es necesariamente idéntica al artefacto del registro de Ollama. Si ya tienes un modelo válido, no hace falta volver a descargarlo.

## Comprobaciones de aceptación

Desde la raíz, con el entorno virtual activado:

```bash
python main.py --version
python -m unittest discover -s tests -q
python -m scripts.comprobar_supervisor --sin-ia
python -m scripts.comprobar_rag --solo-busqueda
python -m scripts.comprobar_rag
python -m scripts.comprobar_supervisor --con-rag
```

Deben aparecer `1.0.0`, 191 pruebas sin fallos ni omisiones en el entorno completo, y las confirmaciones de los comprobadores. Las pruebas de modelo pueden fallar aunque las unitarias pasen. Conserva ese resultado y diagnostica el motivo; no cambies criterios para ocultarlo.

Con Docker y Ollama iniciados:

```bash
docker compose up --build -d --wait
docker compose ps
docker compose exec -T app python -m unittest discover -s tests -q
docker compose exec -T app python -m scripts.comprobar_docker --clasificar
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar
docker compose exec -T app python -m scripts.comprobar_supervisor --con-rag
```

Abre http://127.0.0.1:8501. Comprueba visualmente la demo, el historial, el informe, la consulta del supervisor y sus exportaciones. No se necesita una nueva captura real para demostrar el funcionamiento. Para detener la aplicación, `docker compose stop`.

## Capturas y consultas desde la CLI

Con los modelos locales disponibles si se activa IA:

```bash
python main.py run --keywords "software engineer" --pages 1 --sin-ia
python main.py run --keywords "software engineer" --pages 1 --clasificar
```

Sustituye `ID_EJECUCION` por un identificador de captura existente:

```bash
python main.py supervisor ID_EJECUCION --pregunta "Which offers mention Python and SQL?" --sin-ia
python main.py supervisor ID_EJECUCION --pregunta "What are the top 3 skills?"
python main.py supervisor ID_EJECUCION --pregunta "Show professional category distribution"
python main.py rag ID_EJECUCION --pregunta "Describe the technical profile of the data engineer in the sample."
```

El supervisor lee la clasificación previamente guardada; no vuelve a clasificar. Las consultas semánticas pueden abstenerse o mostrar candidatos sin respuesta. El modo sin IA acepta un conjunto limitado de preguntas. Consulta `python main.py --help` y `python main.py supervisor --help` para ver las opciones.

En el panel, selecciona Demostración, Captura local o Himalayas: nueva consulta. Los formularios inician las operaciones al enviarlos y el historial permite consultar ejecuciones guardadas sin recopilar otra vez los datos.

## Registrar el entorno y las mediciones

Los comandos siguientes guardan información local para reproducibilidad, no para publicación automática:

```bash
mkdir -p reports/entorno
python --version > reports/entorno/python.txt
python -m pip freeze > reports/entorno/pip-freeze.txt
ollama --version > reports/entorno/ollama.txt
ollama list >> reports/entorno/ollama.txt
docker version > reports/entorno/docker.txt
docker compose version >> reports/entorno/docker.txt
git rev-parse HEAD > reports/entorno/commit-base.txt
git status --short > reports/entorno/cambios-locales.txt
```

`commit-base.txt` registra el commit de HEAD al ejecutar el comando. Si hay cambios locales, conserva también su estado y las diferencias pertinentes; el hash por sí solo no identifica esos cambios. La etiqueta de referencia es v1.0.0 (`e4032a8`). Los informes pueden revelar detalles del entorno; revisa y anonimiza antes de compartir. Las versiones directas están fijadas, pero las transitivas y la imagen `python:3.12-slim` pueden cambiar. Para reproducibilidad más estricta, conserva la lista exacta de paquetes, identificadores de modelos y digest de imagen de la ejecución evaluada. No se ha creado un lockfile universal ni se ha probado una reproducción bit a bit.

## Solución de incidencias

| Síntoma | Comprobación |
| --- | --- |
| No se abre el panel | Docker activo, contenedor Healthy, puerto 8501 libre; revisar `docker compose logs app`. |
| Modo reglas o respaldo inesperado | Ollama iniciado, modelo disponible en `ollama list`, aviso de la ejecución. |
| HTTP 404 en embeddings | Comprobar `nomic-embed-text:v1.5`, servidor y API local correctos. |
| Problema de TLS en la descarga | No desactivar certificados; usar una red de confianza o la alternativa oficial documentada. |
| Captura no verificable | No modificar manualmente CSV ni manifiestos; ejecutar una nueva captura o usar otra válida. |
| RAG sin evidencia | Revisar fragmentos recuperados y vigencia. No asumir que no existen ofertas pertinentes. |
| Etiquetas incompletas | Repetir `etiquetar` y continuar; `evaluar` no infiere hasta terminar. |
