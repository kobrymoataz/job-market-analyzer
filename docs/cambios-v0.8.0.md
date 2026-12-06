# v0.8.0 — Clasificación profesional y alcance geográfico

Estado: código completo de la versión candidata. No es una publicación de GitHub ya realizada. Base comprobada: `46e23717f32c66ed379507e3f2dbcc5e15502b72`, rama `feature/ollama-classification`.

## Cambios

- Se conserva el agente clasificador de Ollama integrado en LangGraph, su evaluación comparativa con Laya y las pruebas anteriores. No se añaden dependencias a `requirements.txt`.
- `agents/scope.py`: política de exclusión geográfica explícita (país ISO IL/ISR). La API se consulta desde España y el filtro local descarta ofertas completas que contienen el nombre del país o sus códigos geográficos, incluso dentro de una lista de ubicaciones. No se modifica la descripción original ni se elimina selectivamente un país de ella. No se evalúa la nacionalidad de candidatos. La detección textual tiene límites y puede excluir ofertas internacionales que también admitan España.
- `agents/collector.py`, `agents/quality.py`, `agents/analyzer.py`, `agents/classifier.py`, `graph.py`, `main.py`: aplicación del ámbito, conteo de descartes, protección frente a capturas antiguas, trazabilidad y versión 0.8.0. La captura original reutilizada se mantiene sin alterar; el análisis solo utiliza ofertas que pasan el filtro.
- `panel.py` y `panel_data.py`: nueva opción de clasificación local y sexta pestaña, gráficos, métricas y exportación agregada; validación de categorías, recuentos, filas y SHA-256. El historial real anterior al ámbito nuevo no se muestra. No se borra ningún informe histórico.
- `scripts/evaluar_reales.py`: etiquetado y evaluación opcionales sobre una captura real nueva filtrada; protege las etiquetas frente a cambios del conjunto de datos. Registrar cualquier ayuda de IA al anotador. Los casos dudosos no forman parte del denominador de exactitud.
- `scripts/comprobar_docker.py`, `docker-compose.yml`: imagen 0.8.0 y comprobación estricta opcional del clasificador.
- Pruebas: `tests/test_scope.py`, `tests/test_panel_classifier.py`, ampliación de `tests/test_panel_ui.py` y actualización de la versión en `tests/test_main.py`.

## Instalación / actualización en macOS

El ZIP contiene todo el código fuente, no `.git`, entornos virtuales, modelos, credenciales, ofertas reales ni informes generados. No sustituir el repositorio completo. Si ya existe el script local `scripts/evaluar_reales.py`, guardar una copia fuera del repositorio antes de actualizar.

```bash
cd ~/Projects/job-market-analyzer
git status --short
git branch --show-current
git rev-parse --short HEAD
```

La base esperada es `46e2371` en `feature/ollama-classification`. Si existen otros cambios locales, revisarlos y conservarlos antes de copiar. Tras descargar el archivo `job-market-analyzer-v0.8.0.zip`:

```bash
DEST=$(mktemp -d "$HOME/Downloads/jma-v080.XXXXXX")
unzip -q "$HOME/Downloads/job-market-analyzer-v0.8.0.zip" -d "$DEST"
# Copiar solo archivos del ZIP, sin borrar archivos locales.
rsync -av "$DEST/job-market-analyzer-v0.8.0/" ./
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python main.py --version
python -m unittest discover -s tests -v
```

Si se utiliza el parche en lugar del ZIP, comprobar primero `git apply --check`; un archivo local no versionado con el mismo nombre puede impedir la aplicación. No aplicar el parche después de copiar el ZIP.

## Verificación funcional

```bash
open -a Ollama
python main.py run --demo --clasificar --sin-ia
python main.py run --demo --clasificar --modelo llama3.2:3b
```

Resultados esperados: ejecución completada, informe reglas y clasificación omitida en la primera; tres ofertas clasificadas y modo real Ollama en la segunda. La cobertura no es exactitud. Para probar datos reales y evitar capturas anteriores:

```bash
python main.py run --keywords "software engineer" --pages 2 --clasificar --modelo llama3.2:3b
```

Las ofertas válidas pueden ser menos que el límite de páginas por el filtro. Si no quedan ofertas, el sistema informa del fallo; no utiliza resultados antiguos como sustituto. La evaluación manual es una tarea separada: usar `python -m scripts.evaluar_reales etiquetar RUTA_DE_LA_NUEVA_EJECUCION` y después `evaluar` con la misma ruta. No publicar los datos ni etiquetas locales. No reutilizar etiquetas de la muestra anterior.

```bash
open -a Docker
docker compose up --build -d --wait
docker compose exec -T app python -m unittest discover -s tests -v
docker compose exec -T app python -m scripts.comprobar_docker --clasificar
docker compose exec -T app python -m scripts.comprobar_docker --con-ia --clasificar --modelo llama3.2:3b
```

Abrir http://127.0.0.1:8501, activar IA local y Clasificar áreas profesionales, ejecutar DEMO y revisar la sexta pestaña. No crear la etiqueta de versión si las comprobaciones funcionales fallan.

## Evidencia y limitaciones

En la fase anterior del desarrollo, el estudiante obtuvo 87/87 pruebas correctas en macOS y 18/20 en la prueba sintética del agente integrado, además de un demo clasificado 3/3. Las cifras de Laya y Ollama corresponden a experimentos documentados anteriores, no a una evaluación sobre el mercado laboral completo. No se ha completado una evaluación real con etiquetas independientes. La política nueva requiere una nueva captura. La validación de esta entrega en el Mac, la API real, Streamlit y Docker con Ollama sigue pendiente. Los resultados del entorno de preparación se documentan a continuación sin atribuirlos al dispositivo del estudiante.

En el entorno de preparación se ejecutaron 103 pruebas: 90 superadas, 13 omitidas (dependencias de LangGraph, LangChain-Ollama y Streamlit no instaladas), 0 fallos. Las pruebas nuevas de alcance, validación de datos del panel y comprobación Docker simulada pasaron. Las dos nuevas pruebas de interfaz quedaron omitidas. No se ejecutó el motor Docker ni el modelo real en este entorno. Se necesita `OK` sin omisiones en el equipo del estudiante.
