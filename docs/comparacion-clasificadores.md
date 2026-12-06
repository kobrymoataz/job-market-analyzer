# Comparación experimental de clasificadores

Fecha: 6 de diciembre de 2026.

## Objetivo

Comparar Laya y Ollama para la clasificación
semántica de ofertas de empleo.

## Modelos evaluados

- Laya 0.4.22: modelo english (ModernBERT).
- Ollama 0.40.21: llama3.2:3b.
- Ejecución local mediante CPU Intel.

## Metodología

Se utilizaron las mismas 20 ofertas sintéticas,
distribuidas en cinco categorías profesionales.

Cada oferta se evaluó con dos órdenes diferentes
de las opciones de clasificación.

Ollama utilizó salidas JSON estructuradas,
temperature=0 y seed=42.

## Resultados

| Métrica | Laya | Ollama |
| --- | --- | --- |
| Orden normal | 14/20 | 20/20 |
| Orden inverso | 12/20 | 19/20 |
| Aciertos totales | 26/40 | 39/40 |
| Exactitud conjunta | 65 % | 97,5 % |
| Estabilidad | 85 % | 95 % |
| Aciertos entre acuerdos | 12/17 | 19/19 |
| Respuestas inválidas | 0/40 | 0/40 |
| Tiempo inicial | 18,42 s | 60,01 s |
| Segundo ensayo | No realizado | 49,71 s |

## Reproducibilidad

Los dos ensayos de Ollama produjeron las mismas
predicciones y los mismos resultados de clasificación.

## Limitaciones

- Solo se utilizaron 20 ofertas sintéticas.
- Las predicciones no son observaciones independientes.
- Existe sensibilidad al orden de las categorías.
- Falta una evaluación con ofertas reales etiquetadas.
- Los tiempos incluyen diferentes costes de ejecución
  y carga de los modelos.

## Decisión

Ollama supera los umbrales experimentales establecidos
de exactitud y estabilidad.

Se propone llama3.2:3b como clasificador principal
para la siguiente fase de integración.

Laya se conserva como componente experimental.

La integración definitiva requiere pruebas adicionales,
validación de resultados y tratamiento de errores.
