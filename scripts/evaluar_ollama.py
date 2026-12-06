"""Evaluación de clasificación profesional con Ollama."""

import json
from time import perf_counter

import requests

from scripts.evaluar_laya import CASOS, CRITERIOS


MODELO = "llama3.2:3b"
URL = "http://127.0.0.1:11434/api/chat"


def predecir(session, texto, criterios):
    categorias = list(criterios)

    schema = {
        "type": "object",
        "properties": {
            "categoria": {
                "type": "string",
                "enum": categorias,
            }
        },
        "required": ["categoria"],
        "additionalProperties": False,
    }

    opciones = "\n".join(
        f"{k}: {v}" for k, v in criterios.items()
    )

    prompt = (
        "Which professional category best matches "
        "the primary responsibilities of this job?\n\n"
        f"Categories:\n{opciones}\n\n"
        f"Job advertisement:\n{texto}\n\n"
        "Return exactly one category as JSON."
    )

    response = session.post(
        URL,
        json={
            "model": MODELO,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "format": schema,
            "stream": False,
            "keep_alive": "10m",
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_predict": 64,
            },
        },
        timeout=120,
    )

    response.raise_for_status()

    try:
        contenido = response.json()["message"]["content"]
        resultado = json.loads(contenido)
        categoria = resultado["categoria"]

        if categoria in categorias:
            return categoria

    except (ValueError, KeyError, TypeError):
        pass

    return "ERROR"


def main():
    session = requests.Session()
    session.trust_env = False

    inverso = dict(reversed(list(CRITERIOS.items())))

    aciertos_normal = 0
    aciertos_inverso = 0
    acuerdos = 0
    acuerdos_correctos = 0
    errores = 0

    inicio = perf_counter()

    for i, (texto, esperado) in enumerate(CASOS, 1):
        normal = predecir(session, texto, CRITERIOS)
        reverse = predecir(session, texto, inverso)

        aciertos_normal += normal == esperado
        aciertos_inverso += reverse == esperado

        errores += int(normal == "ERROR")
        errores += int(reverse == "ERROR")

        if normal == reverse and normal != "ERROR":
            acuerdos += 1
            acuerdos_correctos += normal == esperado

        print(
            f"{i:02d} | esperado={esperado:8s} "
            f"| normal={normal:8s} "
            f"| inverso={reverse:8s}",
            flush=True,
        )

    total = len(CASOS)

    print("\n===== RESULTADOS OLLAMA =====")
    print(f"Modelo: {MODELO}")
    print(f"Orden normal: {aciertos_normal}/{total}")
    print(f"Orden inverso: {aciertos_inverso}/{total}")
    print(f"Estabilidad: {acuerdos}/{total}")
    print(f"Acuerdos correctos: {acuerdos_correctos}/{acuerdos}")
    print(f"Respuestas inválidas: {errores}/{total * 2}")
    print(f"Tiempo total: {perf_counter() - inicio:.2f} s")

    session.close()


if __name__ == "__main__":
    main()
