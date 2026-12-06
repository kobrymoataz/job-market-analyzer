"""Evaluacion manual de una captura real, sin volver a consultar Himalayas.

Etiquetar antes de ejecutar el clasificador. No publicar los datos locales.
"""
import argparse
import json
from collections import Counter
from pathlib import Path
from textwrap import fill

from agents.classifier import CRITERIOS, SIN_CLASIFICAR
from agents.quality import QualityError, _write_atomic, read_csv
from agents.scope import POLITICA_AMBITO, fuera_ambito


DUDOSA = "dudosa"
MODELO = "llama3.2:3b"


def guardar_json(path, datos):
    _write_atomic(path, lambda f: json.dump(datos, f, ensure_ascii=False, indent=2))


def cargar_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def captura_local(carpeta):
    estado = cargar_json(carpeta / "estado.json")
    if estado["estado"] != "completado" or estado["fuente"] != "Himalayas":
        raise ValueError("Se necesita una captura real completada.")
    if estado.get("politica_ambito") != POLITICA_AMBITO:
        raise ValueError("Captura anterior al ámbito actual. Genera una nueva ejecución real filtrada.")
    intento = int(estado["intentos"])
    if intento not in (1, 2):
        raise ValueError("Intento de captura no valido.")
    ofertas, huella = read_csv(
        carpeta / "processed" / f"intento_{intento}" / "ofertas_clean.csv"
    )
    if not ofertas or any(o["fuente"] != "Himalayas" or fuera_ambito(o) for o in ofertas):
        raise ValueError("Captura vacia o de fuente no valida.")
    return ofertas, huella, carpeta / "raw" / f"intento_{intento}"


def etiquetas_locales(path, ofertas, huella):
    if path.exists():
        datos = cargar_json(path)
        if datos["sha256_entrada"] != huella:
            raise ValueError("El CSV ha cambiado desde el etiquetado.")
    else:
        datos = {"sha256_entrada": huella, "etiquetas": {}}
    etiquetas = datos["etiquetas"]
    for fila, etiqueta in etiquetas.items():
        if fila not in {str(i) for i in range(1, len(ofertas) + 1)}:
            raise ValueError("Fila etiquetada no valida.")
        if etiqueta not in (*CRITERIOS, DUDOSA):
            raise ValueError("Etiqueta manual no valida.")
    return datos


def etiquetar(carpeta):
    ofertas, huella, _ = captura_local(carpeta)
    path = carpeta / "etiquetas_manuales.json"
    datos = etiquetas_locales(path, ofertas, huella)
    opciones = [*CRITERIOS, DUDOSA]
    print("Etiquetado manual. El modelo NO se consulta en esta fase.")
    print("Lee las responsabilidades principales, no solo las tecnologias.")
    print("Other: fuera de las categorias principales o sin categoria clara.")
    print("Dudosa: no puedes asignar una etiqueta de referencia con seguridad.")
    for i, categoria in enumerate(opciones, 1):
        print(f"{i}: {categoria} - {CRITERIOS.get(categoria, 'Revision manual necesaria')}")
    for fila, oferta in enumerate(ofertas, 1):
        if str(fila) in datos["etiquetas"]:
            continue
        print("\n" + "=" * 70)
        print(f"Oferta {fila}/{len(ofertas)}: {oferta['titulo']}")
        print(fill(oferta["descripcion"], width=100))
        while True:
            eleccion = input("Categoria [1-6, q para guardar y salir]: ").strip().lower()
            if eleccion == "q":
                guardar_json(path, datos)
                print("Etiquetas guardadas. Repite el comando para continuar.")
                return
            if eleccion in [str(i) for i in range(1, len(opciones) + 1)]:
                datos["etiquetas"][str(fila)] = opciones[int(eleccion) - 1]
                guardar_json(path, datos)
                break
            print("Seleccion no valida.")
    print(f"Etiquetado completo: {len(datos['etiquetas'])}/{len(ofertas)}.")
    print("Distribucion manual:", dict(Counter(datos["etiquetas"].values())))
    print("Archivo local:", path)


def evaluar(carpeta):
    from graph import ejecutar_flujo

    ofertas, huella, raw_dir = captura_local(carpeta)
    path = carpeta / "etiquetas_manuales.json"
    datos = etiquetas_locales(path, ofertas, huella)
    etiquetas = datos["etiquetas"]
    if len(etiquetas) != len(ofertas):
        raise ValueError("Completa el etiquetado antes de evaluar.")
    evaluables = sum(e != DUDOSA for e in etiquetas.values())
    if not evaluables:
        raise ValueError("No hay etiquetas manuales evaluables.")
    if not (raw_dir / "ofertas_raw.csv").is_file():
        raise ValueError("No se encuentra la captura original. No se consultara la API.")
    print("Ejecutando el grafo con la captura local y Ollama...", flush=True)
    estado = ejecutar_flujo(
        reutilizar=True, clasificar=True, modelo=MODELO,
        keywords="software engineer", pages=1, per_page=20, raw_dir=raw_dir,
    )
    print("Estado del flujo:", estado["estado"])
    if estado["estado"] != "completado":
        raise ValueError(f"El flujo no ha terminado correctamente: {estado.get('error')}")
    run = Path(estado["directorio"])
    resultado = cargar_json(run / "clasificacion.json")
    if resultado.get("sha256_entrada") != huella:
        raise ValueError("La captura limpia ha cambiado. No se calcula exactitud.")
    if resultado.get("fuente") != "Himalayas" or resultado.get("modelo") != MODELO:
        raise ValueError("Fuente o modelo inesperado.")
    if resultado.get("estado") not in {"completada", "parcial", "sin_resultados"}:
        raise ValueError("Estado de clasificacion no evaluable.")
    predicciones = resultado["resultados"]
    if len(predicciones) != len(ofertas) or resultado["total_ofertas"] != len(ofertas):
        raise ValueError("Numero de predicciones incoherente.")
    matriz = {c: Counter() for c in CRITERIOS}
    detalle = []
    aciertos = 0
    for fila, (oferta, pred) in enumerate(zip(ofertas, predicciones), 1):
        categoria = pred["categoria_profesional"]
        if (pred["fila"] != fila or pred["id"] != (oferta["id"] or "")
                or categoria not in (*CRITERIOS, SIN_CLASIFICAR)):
            raise ValueError("Prediccion no vinculada correctamente a la captura.")
        esperado = etiquetas[str(fila)]
        if esperado != DUDOSA:
            matriz[esperado][categoria] += 1
            aciertos += int(categoria == esperado)
        detalle.append({
            "fila": fila, "esperado": esperado, "prediccion": categoria,
            "texto_recortado": pred["texto_recortado"], "motivo": pred["motivo"],
        })
    sin_clasificar = sum(d["prediccion"] == SIN_CLASIFICAR for d in detalle)
    recortadas = sum(bool(d["texto_recortado"]) for d in detalle)
    total = len(ofertas)
    informe = {
        "modelo": MODELO, "fuente": "Himalayas", "sha256_entrada": huella,
        "total": total, "evaluables": evaluables, "dudosas": total - evaluables,
        "aciertos": aciertos, "exactitud_porcentaje": round(100 * aciertos / evaluables, 2),
        "clasificadas": total - sin_clasificar, "sin_clasificar": sin_clasificar,
        "cobertura_porcentaje": round(100 * (total - sin_clasificar) / total, 2),
        "textos_recortados": recortadas,
        "matriz_confusion": {c: dict(matriz[c]) for c in CRITERIOS},
        "detalle": detalle,
        "limitacion": "Una captura; muestra no representativa. Documentar el anotador y cualquier ayuda de IA.",
    }
    guardar_json(run / "evaluacion_manual.json", informe)
    print("\n===== EVALUACION REAL =====")
    for d in detalle:
        print(f"{d['fila']:02d} | esperado={d['esperado']} | prediccion={d['prediccion']}")
    for k, v in informe.items():
        if k not in ("detalle", "sha256_entrada"):
            print(f"{k}: {v}")
    print("Evaluacion guardada:", run / "evaluacion_manual.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("etiquetar", "evaluar"))
    parser.add_argument("captura", type=Path)
    args = parser.parse_args()
    try:
        if args.accion == "etiquetar":
            etiquetar(args.captura)
        else:
            evaluar(args.captura)
    except KeyboardInterrupt:
        print("\nInterrumpido. Las etiquetas ya confirmadas se conservan.")
        return 130
    except (OSError, ValueError, KeyError, QualityError) as exc:
        print(f"Error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
