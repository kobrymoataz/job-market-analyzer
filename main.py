"""Punto de entrada de Job Market Analyzer."""

import argparse
import sys
from pathlib import Path

from agents.collector import (
    KEYWORDS, CollectionError, collect_demo, collect_offers, export_csv,
)

from agents.quality import QualityError, process_csv
from agents.analyzer import AnalysisError, analyze_csv

VERSION = "0.4.0"
ROOT = Path(__file__).resolve().parent


def main() -> int:
    """Ejecuta la recopilación, limpieza o análisis de las ofertas."""
    parser = argparse.ArgumentParser(description="Job Market Analyzer")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    subparsers = parser.add_subparsers(dest="command")
    collect = subparsers.add_parser("collect", help="Recopilar ofertas de empleo")
    collect.add_argument("--demo", action="store_true", help="Usar datos ficticios de prueba")
    collect.add_argument("--keywords", default=KEYWORDS, help="Palabras clave alternativas")
    collect.add_argument("--pages", type=int, choices=range(1, 6), default=2)
    collect.add_argument("--per-page", type=int, choices=range(1, 21), default=20, help="Máximo guardado por página")
    collect.add_argument("--output-dir", type=Path, default=ROOT / "data" / "raw")
    clean = subparsers.add_parser("clean", help="Validar y limpiar ofertas recopiladas")
    clean.add_argument("--demo", action="store_true", help="Procesar solo datos ficticios")
    clean.add_argument("--input-dir", type=Path, default=ROOT / "data" / "raw")
    clean.add_argument("--output-dir", type=Path, default=ROOT / "data" / "processed")
    analyze = subparsers.add_parser("analyze", help="Calcular estadísticas de ofertas limpias")
    analyze.add_argument("--demo", action="store_true", help="Analizar solo datos ficticios")
    analyze.add_argument("--input-dir", type=Path, default=ROOT / "data" / "processed")
    analyze.add_argument("--output-dir", type=Path, default=ROOT / "reports")
    args = parser.parse_args()

    if args.command is None:
        print("Job Market Analyzer")
        print(f"Versión: {VERSION}")
        print("Recopilación, calidad y análisis de datos implementados.")
        print("Ejecuta: python main.py collect --demo")
        print("Ejecuta: python main.py clean --demo")
        print("Ejecuta: python main.py analyze --demo")
        print("Próximo hito: Sistema multiagente (v0.5.0)")
        return 0

    if args.command == "analyze":
        input_name = "ofertas_demo_clean.csv" if args.demo else "ofertas_clean.csv"
        report_name = "analisis_demo.json" if args.demo else "analisis.json"
        skills_name = "competencias_demo.csv" if args.demo else "competencias.csv"
        source = "DEMO_FICTICIO" if args.demo else "Himalayas"
        try:
            report = analyze_csv(args.input_dir / input_name, args.output_dir / report_name,
                                 args.output_dir / skills_name, source)
        except (AnalysisError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            print("No uses una salida anterior como si fuera el resultado de esta ejecución.", file=sys.stderr)
            return 1
        summary = report["resumen"]
        print(f"Fuente: {source}")
        print(f"Ofertas analizadas: {summary['total_ofertas']}")
        print(f"Empresas distintas conocidas: {summary['empresas_distintas_conocidas']}")
        print(f"Competencias distintas detectadas: {summary['competencias_distintas_detectadas']}")
        print("Competencias más mencionadas (hasta 10):")
        for item in report["competencias"][:10]:
            print(f"  {item['competencia']}: {item['ofertas']} ({item['porcentaje']:.2f} %)")
        if not report["competencias"]:
            print("  Sin coincidencias con el diccionario.")
        print(f"Informe JSON: {(args.output_dir / report_name).resolve()}")
        print(f"Ranking CSV: {(args.output_dir / skills_name).resolve()}")
        return 0

    if args.command == "clean":
        input_name = "ofertas_demo.csv" if args.demo else "ofertas_raw.csv"
        output_name = "ofertas_demo_clean.csv" if args.demo else "ofertas_clean.csv"
        report_name = "calidad_demo.json" if args.demo else "calidad.json"
        source = "DEMO_FICTICIO" if args.demo else "Himalayas"
        try:
            report = process_csv(args.input_dir / input_name, args.output_dir / output_name,
                                 args.output_dir / report_name, source)
        except (QualityError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            print("No uses una salida anterior como si fuera el resultado de esta ejecución.", file=sys.stderr)
            return 1
        print(f"Fuente: {source}")
        print(f"Registros de entrada: {report['registros_entrada']}")
        print(f"Ofertas válidas: {report['registros_validos']}")
        print(f"Duplicados eliminados: {report['duplicados_eliminados']}")
        print(f"Registros inválidos: {report['registros_invalidos']}")
        print(f"Archivo CSV: {(args.output_dir / output_name).resolve()}")
        print(f"Informe de calidad: {(args.output_dir / report_name).resolve()}")
        if not report["registros_validos"]:
            print("No hay ofertas válidas para analizar. Revisa el informe.", file=sys.stderr)
            return 1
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
