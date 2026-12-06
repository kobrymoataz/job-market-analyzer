"""Prueba funcional local de ChromaDB y Ollama con tres ofertas ficticias."""
import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from agents.rag import consultar
from agents.reporter import DEFAULT_MODEL, MODELS
from graph import ROOT, ejecutar_flujo


def comprobar_resultado(r, solo_busqueda):
    esperado = "solo_busqueda" if solo_busqueda else "rag"
    if (r.get("modo") != esperado or r.get("fuente") != "DEMO_FICTICIO"
            or r.get("ofertas_indexadas") != 3 or r.get("fragmentos_indexados") != 3
            or len(r.get("fuentes", [])) != 1 or r["fuentes"][0]["oferta_id"] != "demo-2"):
        raise RuntimeError("La consulta demo no recuperó la evidencia esperada o no generó una respuesta válida.")
    if not solo_busqueda and (not r.get("respuesta") or not r.get("referencias")):
        raise RuntimeError("Respuesta sin citas verificables.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo-busqueda", action="store_true", help="Probar ChromaDB y embeddings sin generación")
    parser.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    args = parser.parse_args()
    try:
        (ROOT / "reports").mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="prueba_rag_", dir=ROOT / "reports") as temp:
            raiz = Path(temp)
            resultado = ejecutar_flujo(demo=True, sin_ia=True, output_dir=raiz)
            if resultado["estado"] != "completado":
                raise RuntimeError("El flujo demo falló.")
            nombre = Path(resultado["directorio"]).name
            r = consultar(raiz, nombre, "Data engineer: which ETL and PostgreSQL technologies are mentioned?",
                          modelo=args.modelo, k=1, solo_busqueda=args.solo_busqueda)
            print("ChromaDB: 3 ofertas, 3 fragmentos.")
            print("Modo:", r["modo"])
            print("Fuente recuperada:", r["fuentes"][0]["oferta_id"])
            if r["respuesta"]:
                print("Estrategia:", r.get("estrategia_respuesta"))
                print("Respuesta:", r["respuesta"])
                print("Citas:", r["referencias"])
            if r.get("aviso"):
                print("Aviso:", r["aviso"])
            comprobar_resultado(r, args.solo_busqueda)
        print("Comprobación RAG: OK")
        return 0
    except Exception as exc:
        print(f"Comprobación RAG fallida: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
