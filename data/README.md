# Datos

La versión v0.2.0 genera dos archivos independientes en `raw/`:

- `ofertas_raw.csv`: ofertas remotas consultadas mediante la API pública de Himalayas con `country=ES`.
- `ofertas_demo.csv`: tres ofertas ficticias, exclusivamente para probar el programa.

La búsqueda se refiere a ofertas accesibles desde España, no a empresas ubicadas necesariamente en España. Cada ejecución satisfactoria sustituye la captura anterior de su modo. Si la consulta falla o no devuelve ofertas vigentes, se conserva la captura anterior; no debe mostrarse como actual. Retira los registros caducados y actualiza la captura antes de mostrar ofertas vigentes.

Los datos se guardan en UTF-8. Las descripciones pueden contener HTML. Trátalos como texto al importarlos en una hoja de cálculo y no ejecutes fórmulas procedentes de datos externos. Los salarios pueden tener monedas y periodos diferentes.

Los directorios `raw/` y `processed/` están excluidos de Git. No publiques los datos originales para terceros. Conserva los enlaces originales y la atribución visible a Himalayas (https://himalayas.app/). Condiciones de uso: https://himalayas.app/terms.

En v0.3.0 se incorporará `processed/` para las ofertas validadas, normalizadas y sin duplicados.
