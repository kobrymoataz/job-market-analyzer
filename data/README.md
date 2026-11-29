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
