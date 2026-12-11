# Validación de la versión v0.7.0

Fecha: 6 de diciembre de 2026.

## Entorno de ejecución

- macOS 26.6.2
- Intel Core i7-9750H
- 16 GB de RAM
- Python 3.12.2
- Docker Desktop 4.101.0
- Docker Engine 29.10.1
- Docker Compose 5.8.1
- Ollama 0.40.21
- Modelo principal: llama3.2:3b

## Resultados de las pruebas

| Prueba | Resultado |
| --- | --- |
| Pruebas automatizadas en macOS | 71/71 |
| Pruebas automatizadas en Docker | 71/71 |
| Construcción de la imagen Docker | Correcta |
| Healthcheck del contenedor | Healthy |
| Servidor Streamlit | Correcto |
| Integración con Ollama | Correcta |
| Persistencia de informes | Correcta |
| Conexión con Himalayas API | Correcta |

## Prueba con datos reales

Consulta: software engineer.
Fuente: Himalayas API.
Páginas solicitadas: 1.

Se realizaron dos ejecuciones independientes,
una mediante reglas y otra mediante Ollama.

En ambas ejecuciones:

- 20 ofertas recopiladas.
- 20 ofertas válidas.
- Cobertura de competencias: 95 %.
- Estado: completado.

La ejecución con llama3.2:3b finalizó en modo
ollama, sin recurrir al mecanismo de respaldo.

## Incidencias y limitaciones

- Se produjo un timeout inicial en una prueba de
  Streamlit. Las ejecuciones posteriores finalizaron
  correctamente sin modificar el código.
- El modelo llama3.2:1b produjo un JSON no válido
  durante una prueba. El mecanismo de respaldo funcionó.
- El modelo llama3.2:3b completó las pruebas realizadas.
- La cobertura de competencias no equivale a la
  precisión de su extracción.
- La muestra de ofertas no representa la totalidad
  del mercado laboral español.

## Conclusión

La versión v0.7.0 ha sido validada funcionalmente
en macOS Intel y Docker, incluyendo la integración
con Ollama y la recopilación de ofertas reales.

Esta versión constituye la base para incorporar
clasificación semántica, RAG y agentes inteligentes.
