# Evaluación experimental de Laya

## Objetivo

Evaluar la capacidad de Laya para clasificar ofertas
de empleo y estudiar su sensibilidad al orden de
las opciones de clasificación.

## Entorno

- macOS Intel
- Intel Core i7-9750H
- RAM: 16 GB
- Python: 3.11.8
- Laya: 0.4.22
- PyTorch: 2.2.2
- NumPy: 1.26.4
- Transformers: 4.57.6
- Dispositivo: CPU
- Modelo: english (ModernBERT)

## Experimento

Se utilizaron 20 ofertas sintéticas distribuidas
en cinco categorías profesionales.

Cada oferta se evaluó dos veces, invirtiendo
el orden de las opciones.

## Resultados

| Métrica | Resultado |
| --- | --- |
| Aciertos en orden normal | 14/20 (70 %) |
| Aciertos en orden inverso | 12/20 (60 %) |
| Estabilidad | 17/20 (85 %) |
| Aciertos entre acuerdos | 12/17 (70,59 %) |
| Tiempo total | 18,42 segundos |

## Resultados por categoría

| Categoría | Normal | Inverso |
| --- | --- | --- |
| Frontend | 4/4 | 3/4 |
| Backend | 2/4 | 2/4 |
| Data | 3/4 | 3/4 |
| DevOps | 4/4 | 4/4 |
| Other | 1/4 | 0/4 |

## Limitaciones

- Sensibilidad al orden de las opciones.
- Tendencia a clasificar ofertas como DevOps.
- Advertencias sobre la calibración del modelo.
- Conjunto de evaluación reducido y sintético.
- Incompatibilidad de torch.compile con Python 3.12
  en la combinación de versiones probada.
- Falta de evaluación con ofertas reales etiquetadas.

## Conclusión

Laya funciona localmente, pero no alcanza el
umbral experimental de acierto del 80 %.

Se conserva como componente experimental.
No se recomienda su integración como clasificador
principal sin una evaluación adicional.
