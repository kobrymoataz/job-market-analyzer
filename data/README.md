# Datos

La recopilación genera dos archivos independientes en `raw/`:

- `ofertas_raw.csv`: ofertas remotas consultadas mediante la API pública de Himalayas con `country=ES`.
- `ofertas_demo.csv`: tres ofertas ficticias, exclusivamente para probar el programa.

La búsqueda se refiere a ofertas accesibles desde España, no a empresas ubicadas necesariamente en España. Cada ejecución satisfactoria sustituye la captura anterior de su modo. Si la consulta falla o no devuelve ofertas vigentes, se conserva la captura anterior; no debe mostrarse como actual. Retira los registros caducados y actualiza la captura antes de mostrar ofertas vigentes.

Los datos se guardan en UTF-8. Las descripciones pueden contener HTML. Trátalos como texto al importarlos en una hoja de cálculo y no ejecutes fórmulas procedentes de datos externos. Los salarios pueden tener monedas y periodos diferentes.

Los directorios `raw/` y `processed/` están excluidos de Git. No publiques los datos originales para terceros. Conserva los enlaces originales y la atribución visible a Himalayas (https://himalayas.app/). Condiciones de uso: https://himalayas.app/terms.

## Datos procesados (v0.3.0)

- `processed/ofertas_clean.csv` y `processed/calidad.json`: captura real validada e informe de calidad.
- `processed/ofertas_demo_clean.csv` y `processed/calidad_demo.json`: datos ficticios e informe de demostración.

Ejecuta `python main.py clean` para procesar la captura real y `python main.py clean --demo` para la demostración. La limpieza conserva intactos los archivos de `raw/`. Los valores ausentes permanecen vacíos; no se fabrican datos. El informe identifica la entrada mediante SHA-256 y cuenta registros válidos, inválidos, duplicados y valores ausentes. Si una ejecución falla, no presentes una salida anterior como actual.

No se incluyen archivos de datos reales en la distribución ni en GitHub. Todos los resultados generados se conservan localmente.

## Informes de análisis (v0.4.0)

El comando `python main.py analyze` utiliza la captura limpia y genera `reports/analisis.json` y `reports/competencias.csv`. En el modo `--demo` genera `reports/analisis_demo.json` y `reports/competencias_demo.csv`. No modifica los datos procesados. Los informes contienen estadísticas agregadas, la fuente, la consulta y la huella de la entrada, no los textos de las ofertas. Se conservan localmente y están excluidos de Git.

Las frecuencias de competencias se calculan por oferta, no por número de repeticiones. La muestra corresponde a empleo remoto accesible desde España, no al mercado laboral español completo. Ejecuta `clean` antes de `analyze` para obtener un resultado coherente con la captura elegida.

## Ejecuciones multiagente (v0.5.0)

El comando `python main.py run` crea una captura aislada en `reports/runs/`, con los datos originales de cada intento, los datos limpios, estadísticas agregadas, `informe.md` y `estado.json`. `--reutilizar` copia la captura previa de `data/raw/` sin modificarla. `--demo` utiliza exclusivamente datos ficticios. Comprueba el estado final antes de utilizar los resultados. El modelo local recibe solo datos agregados; las cifras se calculan en Python. Los directorios generados no se incluyen en el repositorio.

## Panel web (v0.6.0)

`python -m streamlit run app.py` ejecuta y consulta las mismas capturas de `reports/runs/` que el comando `run`. Solo se inician nuevas consultas al enviar el formulario. Se mantienen separadas las fuentes y se verifica el estado final antes de mostrar estadísticas. Los archivos reales y los informes generados siguen excluidos de Git; no se distribuyen en el ZIP.

## Persistencia con Docker (v0.7.0)

Docker Compose monta `./data` en `/app/data` y `./reports` en `/app/reports`. Los datos locales y los informes existentes se mantienen al reiniciar o eliminar el contenedor. Se excluyen del contexto de construcción y de Git. La prueba `python -m scripts.comprobar_docker` crea directorios temporales dentro de `data/raw` y `reports` para comprobar los permisos y el flujo demo, y los elimina al finalizar. No modifica las capturas existentes.

## Evaluación final (v1.0.0)

`reports/evaluaciones/` contiene informes del supervisor sobre datos demo; los resultados de `scripts/evaluar_reales` y sus etiquetas se guardan bajo la captura histórica elegida. No se vuelve a descargar ni limpiar la muestra durante esa evaluación. Se verifica el CSV original de análisis y se conservan todas las mediciones por separado. Estos directorios permanecen excluidos de Git. Consulta `docs/protocolo-evaluacion.md` para los criterios y las limitaciones.
