# Validación de v0.10.0

Fecha: 6 de diciembre de 2026.

## Resultados

| Prueba | Resultado |
| --- | --- |
| Pruebas en macOS | 170/170 |
| Pruebas en Docker | 170/170 |
| Supervisor con RAG en macOS | 4/4 |
| Supervisor con RAG en Docker | 4/4 |
| Healthcheck | Healthy |
| Tool Calling nativo | Correcto |

## Incidencias resueltas

- Confusión entre operadores AND y OR.
- Reintento guiado de llamadas a herramientas.
- Rechazo de citas no verificables.
- Recuperación mediante selección extractiva
  de evidencias originales.

## Limitaciones

- El resultado 4/4 corresponde a casos
  funcionales de demostración.
- La herramienta de clasificación no se incluye
  en esos cuatro casos de integración.
- La respuesta RAG utilizó la estrategia extractiva
  tras rechazarse la síntesis generativa.
- Las pruebas no demuestran una precisión
  general del sistema en el mercado laboral.

## Conclusión

La versión v0.10.0 ha superado las pruebas
funcionales realizadas en macOS y Docker,
integrando LangGraph, Ollama, Tool Calling
y RAG con ChromaDB.
