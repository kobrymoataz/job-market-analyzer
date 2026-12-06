"""Comprobación estricta del supervisor con una captura ficticia conocida."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from agents.reporter import DEFAULT_MODEL, MODELS
from agents.supervisor import consultar_supervisor
from graph import ROOT, ejecutar_flujo

CASOS = (
    ("How many offers are in the sample?", "estadisticas"),
    ("Which offers mention Python and SQL?", "buscar_competencias"),
    ("What are the top 3 skills?", "ranking"),
)


def comprobar_resultado(r, herramienta, sin_ia=False):
    modo = "reglas" if sin_ia else "tool_calling"
    if (r.get("modo") != modo or r.get("estado") != "completado"
            or r.get("fuente") != "DEMO_FICTICIO" or r.get("ofertas_consultables") != 3
            or [x["herramienta"] for x in r.get("resultados", [])] != [herramienta]
            or [x["agente"] for x in r.get("traza", [])] != ["supervisor", herramienta, "finalizar"]):
        raise RuntimeError(f"Se esperaba {herramienta} en modo {modo}, no un respaldo o una ruta distinta.")
    item = r["resultados"][0]
    if item["estado"] != "ok":
        raise RuntimeError("La herramienta no terminó correctamente.")
    d = item["datos"]
    if herramienta == "estadisticas":
        correcto = (d["total_ofertas"], d["empresas_distintas_conocidas"], d["competencias_distintas_detectadas"]) == (3, 3, 7)
    elif herramienta == "buscar_competencias":
        correcto = (item["argumentos"] == {"competencias": ["Python", "SQL"], "coincidencia": "todas"}
                    and d["total_coincidencias"] == 1 and len(d["ofertas"]) == 1
                    and d["ofertas"][0]["oferta_id"] == "demo-1"
                    and {m["competencia"] for m in d["ofertas"][0]["menciones"]} == {"Python", "SQL"})
    elif herramienta == "ranking":
        correcto = (item["argumentos"] == {"limite": 3}
                    and [(x["competencia"], x["ofertas"], x["porcentaje"]) for x in d["competencias"]]
                    == [("Python", 2, 66.67), ("Docker", 1, 33.33), ("ETL", 1, 33.33)])
    else:
        correcto = (d["modo"] == "rag" and bool(d["respuesta"]) and bool(d["referencias"])
                    and any(f["oferta_id"] == "demo-2" and f["referencia"] in {c["id"] for c in d["referencias"]}
                            for f in d["fuentes"]))
    if not correcto:
        raise RuntimeError(f"Resultado de {herramienta} distinto de la referencia demo.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sin-ia", action="store_true", help="Verificar solo reglas y grafo; no usa Ollama")
    parser.add_argument("--con-rag", action="store_true", help="Añadir prueba estricta de delegación a RAG")
    parser.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    args = parser.parse_args()
    if args.sin_ia and args.con_rag:
        parser.error("--sin-ia y --con-rag son incompatibles")
    casos = list(CASOS)
    if args.con_rag:
        casos.append(("Describe the technical profile of the data engineer in the sample.", "consulta_semantica"))
    errores = []
    try:
        (ROOT / "reports").mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="prueba_supervisor_", dir=ROOT / "reports") as temp:
            raiz = Path(temp)
            resultado = ejecutar_flujo(demo=True, sin_ia=True, output_dir=raiz)
            if resultado["estado"] != "completado":
                raise RuntimeError("El flujo demo falló.")
            nombre = Path(resultado["directorio"]).name
            for pregunta, herramienta in casos:
                print(f"\nPregunta: {pregunta}", flush=True)
                try:
                    r = consultar_supervisor(raiz, nombre, pregunta, modelo=args.modelo, sin_ia=args.sin_ia)
                    print(f"Modo: {r['modo']} · Estado: {r['estado']}", flush=True)
                    print("Traza:", " -> ".join(x["agente"] for x in r["traza"]), flush=True)
                    if r["aviso"]:
                        print("Aviso:", r["aviso"], flush=True)
                    for item in r["resultados"]:
                        print(f"  {item['herramienta']}: {item['estado']} {item['argumentos']}", flush=True)
                        if item.get("aviso"):
                            print("  Aviso:", item["aviso"], flush=True)
                        if item["herramienta"] == "consulta_semantica" and item.get("datos"):
                            d = item["datos"]
                            print("  Estrategia RAG:", d.get("estrategia_respuesta"), flush=True)
                            print("  Respuesta:", d.get("respuesta"), flush=True)
                            print("  Citas:", d.get("referencias"), flush=True)
                            if d.get("aviso") and not item.get("aviso"):
                                print("  Aviso RAG:", d["aviso"], flush=True)
                    comprobar_resultado(r, herramienta, args.sin_ia)
                    print("Caso: OK", flush=True)
                except Exception as exc:
                    errores.append(herramienta)
                    print(f"Caso: ERROR ({exc})", file=sys.stderr, flush=True)
    except Exception as exc:
        print(f"Comprobación del supervisor fallida: {exc}", file=sys.stderr)
        return 1
    print(f"\nCasos correctos: {len(casos)-len(errores)}/{len(casos)}")
    if errores:
        print("Comprobación Supervisor: ERROR", file=sys.stderr)
        return 1
    print("Comprobación Supervisor: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
