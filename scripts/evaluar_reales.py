"""Evaluación histórica manual del clasificador, sobre el mismo CSV verificado.

Etiquetar antes de predecir. Las ofertas, etiquetas y resultados son locales.
"""
import argparse
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp
from textwrap import fill
from time import perf_counter

from agents.classifier import CRITERIOS, SIN_CLASIFICAR, clasificar_ofertas
from agents.quality import _write_atomic
from agents.rag import cargar_captura_historica
from agents.reporter import DEFAULT_MODEL, MODELS
from main import VERSION
from panel_data import leer_estado, ruta_local

DUDOSA = "dudosa"
ETIQUETAS = "etiquetas_finales.json"
CATEGORIAS = (*CRITERIOS, SIN_CLASIFICAR)
GUIA = {
    "frontend": "Interfaz de usuario y desarrollo web del lado cliente.",
    "backend": "Servicios, API, aplicaciones de servidor y lógica de negocio.",
    "data": "Ingeniería de datos, analítica o aprendizaje automático.",
    "devops": "Infraestructura, despliegue, automatización y fiabilidad.",
    "other": "Rol diferente o claramente fuera de los cuatro grupos anteriores.",
    DUDOSA: "No se puede asignar una referencia con suficiente seguridad.",
}


def guardar_json(path, datos):
    _write_atomic(path, lambda f: json.dump(datos, f, ensure_ascii=False, indent=2, allow_nan=False))


def captura_local(carpeta):
    # Conserva el diagnóstico específico de capturas anteriores al ámbito actual.
    leer_estado(carpeta)
    filas, meta = cargar_captura_historica(carpeta.parent, carpeta.name)
    if meta["fuente"] != "Himalayas":
        raise ValueError("Se necesita una captura real completada.")
    return [o for _, o in filas], meta


def etiquetas_locales(path, ofertas, huella):
    if path.is_symlink():
        raise ValueError("Archivo de etiquetas no admitido.")
    if path.exists():
        datos = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(datos, dict) or datos.get("protocolo") != 1 or datos.get("sha256_entrada") != huella:
            raise ValueError("Protocolo o huella de etiquetas incompatible.")
    else:
        datos = {"protocolo": 1, "sha256_entrada": huella, "etiquetas": {}}
    etiquetas = datos.get("etiquetas")
    if (not isinstance(etiquetas, dict)
            or any(f not in {str(i) for i in range(1, len(ofertas) + 1)} or e not in GUIA for f, e in etiquetas.items())):
        raise ValueError("Etiquetas manuales no válidas.")
    return datos


def etiquetar(carpeta):
    ofertas, meta = captura_local(carpeta)
    path = ruta_local(carpeta, ETIQUETAS)
    datos = etiquetas_locales(path, ofertas, meta["sha256_entrada"])
    print("Etiquetado de una captura HISTÓRICA. No se consulta el modelo.")
    print("Lee las funciones principales de cada puesto; escribe el nombre de la categoría, NO un número.")
    print("No consultes predicciones del modelo ni modifiques las etiquetas después de conocerlas.")
    print("Las etiquetas antiguas no se reutilizan automáticamente.")
    for categoria, criterio in GUIA.items():
        print(f"{categoria}: {criterio}")
    for fila, oferta in enumerate(ofertas, 1):
        if str(fila) in datos["etiquetas"]:
            continue
        print("\n" + "=" * 70)
        print(f"Oferta {fila}/{len(ofertas)}: {oferta['titulo']}")
        print(fill(oferta["descripcion"], width=100))
        while True:
            eleccion = input("Categoría (nombre completo, q para salir): ").strip().casefold()
            if eleccion == "q":
                guardar_json(path, datos)
                print("Etiquetas guardadas. Repite el comando para continuar.")
                return
            if eleccion in GUIA:
                datos["etiquetas"][str(fila)] = eleccion
                guardar_json(path, datos)
                break
            print("Categoría no válida. Usa: " + ", ".join(GUIA))
    print(f"Etiquetado completo: {len(datos['etiquetas'])}/{len(ofertas)}.")
    print("Distribución manual:", dict(Counter(datos["etiquetas"].values())))
    print("Archivo local:", path)


def calcular_metricas(ofertas, etiquetas, resultado):
    """Una etiqueta dudosa no es evaluable; no clasificar sí es un error si hay referencia."""
    total = len(ofertas)
    if not total or set(etiquetas) != {str(i) for i in range(1, total + 1)} or any(e not in GUIA for e in etiquetas.values()):
        raise ValueError("Completa todas las etiquetas antes de evaluar.")
    evaluables = sum(e != DUDOSA for e in etiquetas.values())
    if not evaluables:
        raise ValueError("No hay etiquetas manuales evaluables.")
    predicciones = resultado.get("resultados")
    if (not isinstance(predicciones, list) or len(predicciones) != total
            or resultado.get("total_ofertas") != total):
        raise ValueError("Número de predicciones incoherente.")
    matriz = {c: {p: 0 for p in CATEGORIAS} for c in CRITERIOS}
    detalle = []
    for fila, (oferta, pred) in enumerate(zip(ofertas, predicciones), 1):
        if (not isinstance(pred, dict) or type(pred.get("fila")) is not int or pred["fila"] != fila
                or pred.get("id") != (oferta["id"] or "") or pred.get("categoria_profesional") not in CATEGORIAS
                or type(pred.get("texto_recortado")) is not bool):
            raise ValueError("Predicción no vinculada correctamente a la captura.")
        esperado, categoria = etiquetas[str(fila)], pred["categoria_profesional"]
        if esperado != DUDOSA:
            matriz[esperado][categoria] += 1
        detalle.append({"fila": fila, "esperado": esperado, "prediccion": categoria,
                        "texto_recortado": pred["texto_recortado"], "motivo": pred.get("motivo")})
    conteos = Counter(d["prediccion"] for d in detalle)
    sin = conteos[SIN_CLASIFICAR]
    if (resultado.get("clasificadas") != total - sin or resultado.get("sin_clasificar") != sin
            or resultado.get("categorias") != {c: conteos[c] for c in CATEGORIAS}):
        raise ValueError("Resumen del clasificador incoherente.")
    aciertos = sum(matriz[c][c] for c in CRITERIOS)
    por_categoria = {}
    for c in CRITERIOS:
        soporte = sum(matriz[c].values())
        predichas = sum(matriz[e][c] for e in CRITERIOS)
        tp = matriz[c][c]
        # Una categoría sin ejemplos no proporciona recall evaluable.
        por_categoria[c] = {"soporte": soporte, "predichas_evaluables": predichas, "aciertos": tp,
                          "precision": round(tp / predichas, 4) if predichas else None,
                          "recall": round(tp / soporte, 4) if soporte else None,
                          "f1": round(2 * tp / (soporte + predichas), 4) if soporte + predichas else None}
    return {"total": total, "evaluables": evaluables, "dudosas": total - evaluables,
            "aciertos": aciertos, "exactitud_porcentaje": round(100 * aciertos / evaluables, 2),
            "clasificadas": total - sin, "sin_clasificar": sin,
            "cobertura_porcentaje": round(100 * (total - sin) / total, 2),
            "textos_recortados": sum(d["texto_recortado"] for d in detalle),
            "matriz_confusion": matriz, "por_categoria": por_categoria, "detalle": detalle}


def evaluar(carpeta, modelo=DEFAULT_MODEL):
    ofertas, meta = captura_local(carpeta)
    path = ruta_local(carpeta, ETIQUETAS)
    datos = etiquetas_locales(path, ofertas, meta["sha256_entrada"])
    etiquetas = datos["etiquetas"]
    if len(etiquetas) != len(ofertas) or not any(e != DUDOSA for e in etiquetas.values()):
        raise ValueError("Completa el etiquetado y aporta al menos una etiqueta evaluable antes de inferir.")
    huella_etiquetas = hashlib.sha256(path.read_bytes()).hexdigest()
    print("Evaluando el clasificador de producción sobre el CSV histórico exacto...", flush=True)
    inicio = perf_counter()
    resultado = clasificar_ofertas(ofertas, modelo=modelo)
    segundos = perf_counter() - inicio
    if resultado.get("modelo") != modelo:
        raise ValueError("Modelo devuelto inesperado.")
    _, actual = captura_local(carpeta)
    if actual["sha256_entrada"] != meta["sha256_entrada"] or hashlib.sha256(path.read_bytes()).hexdigest() != huella_etiquetas:
        raise ValueError("La captura o las etiquetas cambiaron durante la evaluación.")
    informe = {"version": VERSION, "fecha_utc": datetime.now(timezone.utc).isoformat(), **meta,
               "modelo": modelo, "sha256_etiquetas": huella_etiquetas,
               "segundos": round(segundos, 3), **calcular_metricas(ofertas, etiquetas, resultado),
               "limitacion": "Evaluación histórica de una captura con un anotador; no estima la exactitud de todo el mercado. No implica vigencia actual ni consenso entre anotadores."}
    # No sobrescribir mediciones anteriores ni modificar los resultados de la captura.
    destino = ruta_local(carpeta, "evaluaciones_finales")
    destino.mkdir(exist_ok=True)
    run = Path(mkdtemp(prefix="clasificacion_", dir=destino))
    guardar_json(run / "evaluacion_manual.json", informe)
    print("\n===== EVALUACIÓN REAL =====")
    for k, v in informe.items():
        if k not in ("detalle", "sha256_entrada", "sha256_etiquetas"):
            print(f"{k}: {v}")
    print("Evaluación guardada:", run / "evaluacion_manual.json")
    return informe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accion", choices=("etiquetar", "evaluar"))
    parser.add_argument("captura", type=Path)
    parser.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    args = parser.parse_args()
    try:
        if args.accion == "etiquetar":
            etiquetar(args.captura)
        else:
            evaluar(args.captura, args.modelo)
    except KeyboardInterrupt:
        print("\nInterrumpido. Las etiquetas ya confirmadas se conservan.")
        return 130
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
