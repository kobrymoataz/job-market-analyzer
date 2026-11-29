"""Punto de entrada de Job Market Analyzer."""

import argparse
import sys
from pathlib import Path

from agents.collector import (
    KEYWORDS, CollectionError, collect_demo, collect_offers, export_csv,
)

VERSION = "0.2.0"
ROOT = Path(__file__).resolve().parent


def main() -> int:
    """Muestra el estado del proyecto o ejecuta la recopilación."""
    parser = argparse.ArgumentParser(description="Job Market Analyzer")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    subparsers = parser.add_subparsers(dest="command")
    collect = subparsers.add_parser("collect", help="Recopilar ofertas de empleo")
    collect.add_argument("--demo", action="store_true", help="Usar datos ficticios de prueba")
    collect.add_argument("--keywords", default=KEYWORDS, help="Palabras clave alternativas")
    collect.add_argument("--pages", type=int, choices=range(1, 6), default=2)
    collect.add_argument("--per-page", type=int, choices=range(1, 21), default=20, help="Máximo guardado por página")
    collect.add_argument("--output-dir", type=Path, default=ROOT / "data" / "raw")
    args = parser.parse_args()

    if args.command is None:
        print("Job Market Analyzer")
        print(f"Versión: {VERSION}")
        print("Recopilación de datos implementada.")
        print("Ejecuta: python main.py collect --demo")
        print("Próximo hito: Calidad de datos (v0.3.0)")
        return 0

    try:
        if args.demo:
            offers = collect_demo(ROOT / "tests" / "fixtures" / "ofertas_demo.json")
            output = args.output_dir / "ofertas_demo.csv"
            source = "DEMO (datos ficticios, sin conexión)"
        else:
            offers = collect_offers(args.keywords, args.pages, args.per_page)
            output = args.output_dir / "ofertas_raw.csv"
            source = "Himalayas (empleo remoto disponible desde España) | https://himalayas.app"
        count = export_csv(offers, output)
    except (CollectionError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Fuente: {source}")
    print(f"Ofertas guardadas: {count}")
    print(f"Archivo CSV: {output.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
