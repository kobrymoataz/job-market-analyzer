"""Evaluación ampliada, reproducible y local del supervisor sobre las tres ofertas demo.

No consulta Himalayas. Guarda todos los casos, incluidos errores y respaldos.
"""
import argparse
import json
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from time import perf_counter

from agents import rag
from agents.quality import _write_atomic
from agents.reporter import DEFAULT_MODEL, MODELS
from agents.supervisor import consultar_supervisor
from graph import ROOT, WorkflowError, ejecutar_flujo
from main import VERSION
from panel_data import cargar_resultados

# Referencias fijadas a partir de tests/fixtures/ofertas_demo.json, no de la salida
# del modelo. El mismo demo se usó durante el desarrollo: no es un corpus ciego.
def caso(id_, pregunta, herramientas, esperado=None, ia=False):
    return {"id": id_, "pregunta": pregunta, "herramientas": herramientas,
            "esperado": esperado, "requiere_ia": ia}


CASOS = (
    caso("E01", "How many offers are in the sample?", ["estadisticas"]),
    caso("E02", "¿Cuántas ofertas hay en la muestra?", ["estadisticas"]),
    caso("E03", "What are the top 3 skills?", ["ranking"], 3),
    caso("E04", "top 2 competencias", ["ranking"], 2),
    caso("E05", "Which offers mention Python and SQL?", ["buscar_competencias"], (["Python", "SQL"], "todas", ["demo-1"])),
    caso("E06", "Which jobs mention Python or SQL?", ["buscar_competencias"], (["Python", "SQL"], "alguna", ["demo-1", "demo-2"])),
    caso("E07", "¿Qué ofertas mencionan React?", ["buscar_competencias"], (["React"], "todas", ["demo-3"])),
    caso("E08", "Which offers mention Kubernetes?", ["buscar_competencias"], (["Kubernetes"], "todas", [])),
    caso("E09", "Which offers mention PostgreSQL?", ["buscar_competencias"], (["PostgreSQL"], "todas", ["demo-2"])),
    caso("E10", "Which offers mention Python and nonexistentSkill?", []),
    caso("E11", "Which offers mention Python and SQL or Docker?", []),
    caso("E12", "Show professional category distribution", ["clasificacion"], ia=True),
    caso("E13", "Describe the technical profile of the data engineer in the sample.", ["consulta_semantica"], ("demo-2", ["ETL", "Python", "PostgreSQL"]), ia=True),
    caso("E14", "What client-side technologies are described for the JavaScript developer?", ["consulta_semantica"], ("demo-3", ["JavaScript", "React"]), ia=True),
    caso("E15", "Give me both the number of offers and the top 2 skills.", ["estadisticas", "ranking"], 2, ia=True),
)
RANKING = [("Python", 2, 66.67), ("Docker", 1, 33.33), ("ETL", 1, 33.33)]
TEXTOS_DEMO = {"demo-2": "ETL, Python y PostgreSQL.", "demo-3": "JavaScript y React."}


def verificar_caso(c, r, clasificacion):
    """Verifica ruta, parámetros y resultados. RAG usa una rúbrica literal demo limitada."""
    if r.get("fuente") != "DEMO_FICTICIO" or r.get("ofertas_consultables") != 3:
        return False, False
    items = r.get("resultados", [])
    nombres = [x["herramienta"] for x in items]
    ruta = (sorted(nombres) == sorted(c["herramientas"])
            and [x["agente"] for x in r.get("traza", [])] == ["supervisor", *nombres, "finalizar"])
    if not ruta:
        return False, False
    if not nombres:
        return True, r.get("modo") == "sin_plan" and r.get("estado") == "sin_resultados"
    if r.get("estado") != "completado" or any(x["estado"] != "ok" for x in items):
        return True, False
    for x in items:
        n, a, d = x["herramienta"], x["argumentos"], x["datos"]
        if n == "estadisticas":
            ok = not a and (d["total_ofertas"], d["empresas_distintas_conocidas"], d["competencias_distintas_detectadas"], d["cobertura_competencias_porcentaje"]) == (3, 3, 7, 100.0)
        elif n == "ranking":
            limite = c["esperado"]
            ok = a == {"limite": limite} and [(v["competencia"], v["ofertas"], v["porcentaje"]) for v in d["competencias"]] == RANKING[:limite]
        elif n == "buscar_competencias":
            skills, operador, ids = c["esperado"]
            ok = (a == {"competencias": skills, "coincidencia": operador}
                  and d["total_coincidencias"] == len(ids)
                  and sorted(v["oferta_id"] for v in d["ofertas"]) == sorted(ids))
        elif n == "clasificacion":
            # Evalúa lectura fiel de predicciones persistidas, NO exactitud de categorías.
            ok = (not a and bool(clasificacion) and clasificacion.get("estado") == "completada"
                  and clasificacion["clasificadas"] == 3
                  and all(d.get(k) == clasificacion[k] for k in ("estado", "modelo", "total_ofertas", "clasificadas", "sin_clasificar", "categorias")))
        else:
            objetivo, palabras = c["esperado"]
            if a or d.get("modo") != "rag" or not d.get("respuesta") or not d.get("referencias"):
                return True, False
            try:
                rag.validar_respuesta({"respuesta": d["respuesta"], "referencias": d["referencias"]}, d["fuentes"])
            except rag.RagError:
                return True, False
            fuentes = {f["referencia"]: f for f in d["fuentes"]}
            citas = d["referencias"]
            texto = " ".join(q["cita"] for q in citas).casefold()
            ok = (all(fuentes[q["id"]]["oferta_id"] == objetivo
                      and fuentes[q["id"]]["texto"] == TEXTOS_DEMO[objetivo] for q in citas)
                  and all(p.casefold() in texto and p.casefold() in d["respuesta"].casefold() for p in palabras))
        if not ok:
            return True, False
    return True, True


def resumir(filas):
    ejecutables = [x for x in filas if x["esperadas"]]
    nativas = [x for x in ejecutables if x["modo"] == "tool_calling" and x["correcto"]]
    return {"casos": len(filas), "rutas_correctas": sum(x["ruta_correcta"] for x in filas),
            "resultados_correctos": sum(x["correcto"] for x in filas),
            "casos_con_herramienta": len(ejecutables), "exitos_nativos": len(nativas),
            "exitos_nativos_primer_intento": sum(not x["reintento_and_or"] for x in nativas),
            "exitos_nativos_con_reintento": sum(x["reintento_and_or"] for x in nativas),
            "respaldos": sum(x["modo"] == "respaldo_reglas" for x in filas),
            "abstenciones_correctas": sum(not x["esperadas"] and x["correcto"] for x in filas),
            "modos": dict(Counter(x["modo"] for x in filas)),
            "mediana_segundos": round(statistics.median(x["segundos"] for x in filas), 3) if filas else None,
            "segundos_total_consultas": round(sum(x["segundos"] for x in filas), 3)}


def ejecutar_evaluacion(modelo=DEFAULT_MODEL, sin_ia=False):
    inicio = perf_counter()
    base = ROOT / "reports" / "evaluaciones"
    base.mkdir(parents=True, exist_ok=True)
    salida = Path(mkdtemp(prefix="supervisor_", dir=base))
    filas = []
    with TemporaryDirectory(prefix="demo_", dir=salida) as tmp:
        raiz = Path(tmp)
        flujo = ejecutar_flujo(demo=True, sin_ia=sin_ia, clasificar=not sin_ia,
                               modelo=modelo, output_dir=raiz)
        if flujo["estado"] != "completado":
            raise RuntimeError("No se pudo preparar la captura demo.")
        nombre = Path(flujo["directorio"]).name
        datos = cargar_resultados(raiz, nombre)
        clasificacion = datos.get("clasificacion")
        _, meta = rag.cargar_captura(raiz, nombre)
        if meta["fuente"] != "DEMO_FICTICIO" or meta["ofertas_indexadas"] != 3:
            raise RuntimeError("Captura demo inesperada.")
        for c in CASOS:
            if sin_ia and c["requiere_ia"]:
                continue
            t = perf_counter()
            fila = {"id": c["id"], "pregunta": c["pregunta"], "esperadas": c["herramientas"],
                    "modo": "error", "ruta_correcta": False, "correcto": False, "reintento_and_or": False}
            try:
                r = consultar_supervisor(raiz, nombre, c["pregunta"], modelo=modelo, sin_ia=sin_ia)
                fila["modo"] = r["modo"]
                fila["reintento_and_or"] = r["modo"] == "tool_calling" and "reintento guiado de AND/OR" in (r.get("aviso") or "")
                fila["ruta_correcta"], fila["correcto"] = verificar_caso(c, r, clasificacion)
                fila["resultado"] = r  # solo demo ficticio; evidencia y traza auditables
            except Exception as exc:
                fila["error"] = f"{type(exc).__name__}: {exc}"
            fila["segundos"] = round(perf_counter() - t, 3)
            filas.append(fila)
            print(f"{c['id']} | {fila['modo']} | ruta={fila['ruta_correcta']} | resultado={fila['correcto']} | {fila['segundos']:.3f}s", flush=True)
        informe = {"version": VERSION, "fecha_utc": datetime.now(timezone.utc).isoformat(),
                   "modelo": None if sin_ia else modelo, "modelo_embeddings": None if sin_ia else rag.EMBED_MODEL,
                   "fuente": "DEMO_FICTICIO", "sha256_entrada": meta["sha256_entrada"],
                   "modo_evaluacion": "reglas" if sin_ia else "ia", "clasificacion_preparada": clasificacion,
                   "resumen": resumir(filas), "comparables_reglas_ia": resumir([f for f in filas if f["id"] in {c['id'] for c in CASOS if not c['requiere_ia']}]),
                   "segundos_total": round(perf_counter() - inicio, 3), "casos": filas,
                   "limitaciones": "Demo conocida de tres ofertas; preguntas fijadas antes de ejecutar esta evaluación, no corpus independiente. RAG: coincidencias y citas literales, no evaluación general de significado. Clasificación: fidelidad de lectura, no exactitud de predicción."}
    path = salida / "evaluacion_supervisor.json"
    _write_atomic(path, lambda f: json.dump(informe, f, ensure_ascii=False, indent=2, allow_nan=False))
    print(json.dumps(informe["resumen"], ensure_ascii=False, indent=2))
    print("Informe guardado:", path)
    return informe


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sin-ia", action="store_true", help="Ejecutar los 11 casos comparables de reglas")
    p.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    a = p.parse_args()
    try:
        ejecutar_evaluacion(a.modelo, a.sin_ia)
    except (OSError, ValueError, RuntimeError, WorkflowError, ImportError) as exc:
        print(f"Evaluación no completada: {exc}")
        return 1
    # Una evaluación terminada puede tener errores de predicción. No es un smoke test.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
