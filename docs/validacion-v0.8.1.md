# Validación funcional de v0.8.1

Fecha: 6 de diciembre de 2026. Evidencia: salidas de terminal del estudiante, no una ejecución independiente de los servicios en el entorno de preparación.

## Versión publicada

- Etiqueta: `v0.8.1`, commit `5901eae0b9b63d21683244e8f469e44edd4b57c5`.
- Verificada la coincidencia entre la etiqueta y `main` al revisar el repositorio.
- Versión interna y de la imagen Docker: `0.8.1`.

## Pruebas en macOS Intel y Docker

| Comprobación | Resultado comunicado |
| --- | --- |
| Pruebas automatizadas nativas | 103/103, 8.353 s, sin omisiones |
| Pruebas automatizadas en Docker | 103/103, 11.942 s, sin omisiones |
| Contenedor | Healthy |
| Comprobador de despliegue, modo reglas | OK; clasificación omitida |
| Comprobador de despliegue con llama3.2:3b | OK; 3/3 ofertas ficticias clasificadas; informe en modo ollama |

## Consulta real posterior a la publicación

Comando: `python main.py run --keywords "software engineer" --pages 1 --sin-ia`.

- Fuente: Himalayas, una página; ámbito de España y exclusión geográfica adicional.
- 16 registros recopilados; 4 descartados por ámbito geográfico.
- 16 registros válidos; cobertura de competencias 93,75 % (15 de 16).
- Estado completado; informe generado en modo reglas por elección del usuario.
- Identificador local: `real_20261206T171822Z_wt8hbbsa`.

La cobertura de competencias no mide la precisión de extracción. Los resultados acreditan la operación funcional en una captura, no una detección geográfica exhaustiva, representatividad nacional ni exactitud del clasificador. La evaluación con etiquetas independientes de ofertas reales continúa pendiente. No se incluyen las ofertas, descripciones ni informes generados en el repositorio.
