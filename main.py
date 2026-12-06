"""Punto de entrada de Job Market Analyzer."""

import argparse
import sys
from pathlib import Path

from agents.collector import (
    KEYWORDS, CollectionError, collect_demo, collect_offers, export_csv,
)

from agents.quality import QualityError, process_csv
from agents.analyzer import AnalysisError, analyze_csv

VERSION = "0.10.0"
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
    from agents.reporter import DEFAULT_MODEL, MODELS
    run = subparsers.add_parser("run", help="Ejecutar el sistema multiagente completo")
    run.add_argument("--demo", action="store_true", help="Usar datos ficticios")
    run.add_argument("--reutilizar", action="store_true", help="Usar una captura local sin consultar la API")
    run.add_argument("--sin-ia", action="store_true", help="Desactivar las consultas a la IA local")
    run.add_argument("--clasificar", action="store_true", help="Incluir la clasificación profesional opcional")
    run.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    run.add_argument("--keywords", default=KEYWORDS)
    run.add_argument("--pages", type=int, choices=range(1, 6), default=2)
    run.add_argument("--per-page", type=int, choices=range(1, 21), default=20)
    run.add_argument("--output-dir", type=Path, default=ROOT / "reports" / "runs")
    run.add_argument("--raw-dir", type=Path, default=ROOT / "data" / "raw")
    rag = subparsers.add_parser("rag", help="Consultar una ejecución local con RAG")
    rag.add_argument("ejecucion", help="Identificador demo_ o real_ del historial")
    rag.add_argument("--pregunta", required=True)
    rag.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    rag.add_argument("--k", type=int, choices=range(1, 4), default=3)
    rag.add_argument("--solo-busqueda", action="store_true", help="Recuperar candidatos sin generar respuesta")
    rag.add_argument("--output-dir", type=Path, default=ROOT / "reports" / "runs")
    supervisor = subparsers.add_parser("supervisor", help="Consultar una captura mediante herramientas supervisadas")
    supervisor.add_argument("ejecucion", help="Identificador demo_ o real_ del historial")
    supervisor.add_argument("--pregunta", required=True)
    supervisor.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    supervisor.add_argument("--sin-ia", action="store_true", help="Usar únicamente la gramática local; sin embeddings ni LLM")
    supervisor.add_argument("--output-dir", type=Path, default=ROOT / "reports" / "runs")
    args = parser.parse_args()

    if args.command is None:
        print("Job Market Analyzer")
        print(f"Versión: {VERSION}")
        print("Recopilación, calidad y análisis de datos implementados.")
        print("Ejecuta: python main.py collect --demo")
        print("Ejecuta: python main.py clean --demo")
        print("Ejecuta: python main.py analyze --demo")
        print("Sistema multiagente implementado.")
        print("Ejecuta: python main.py run --demo --sin-ia")
        print("Panel web: python -m streamlit run app.py")
        return 0

    if args.command == "supervisor":
        import json
        from agents.supervisor import SupervisorError, consultar_supervisor
        try:
            resultado = consultar_supervisor(args.output_dir, args.ejecucion, args.pregunta,
                                             modelo=args.modelo, sin_ia=args.sin_ia)
        except SupervisorError as exc:
            print(f"Error del supervisor: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0 if resultado["estado"] == "completado" else 1

    if args.command == "rag":
        from agents.rag import RagError, consultar
        import json
        try:
            resultado = consultar(args.output_dir, args.ejecucion, args.pregunta,
                                  modelo=args.modelo, k=args.k, solo_busqueda=args.solo_busqueda)
        except RagError as exc:
            print(f"Error RAG: {exc}", file=sys.stderr)
            return 1
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 1 if resultado["modo"] == "respaldo" else 0

    if args.command == "run":
        from graph import WorkflowError, ejecutar_flujo
        try:
            resultado = ejecutar_flujo(demo=args.demo, reutilizar=args.reutilizar, sin_ia=args.sin_ia,
                                        clasificar=args.clasificar, modelo=args.modelo, keywords=args.keywords, pages=args.pages,
                                        per_page=args.per_page, output_dir=args.output_dir, raw_dir=args.raw_dir)
        except (WorkflowError, OSError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        print(f"Fuente: {resultado['fuente']}")
        for item in resultado["eventos"]:
            print(f"[{item['agente']}] {item['decision']}: {item['detalle']}")
        print(f"Directorio de ejecución: {resultado['directorio']}")
        print(f"Estado: {resultado['estado']}")
        if resultado["error"]:
            print(f"Error: {resultado['error']}", file=sys.stderr)
            return 1
        meta = resultado["informe"]
        print(f"Modo del informe: {meta['modo']}")
        if meta["aviso"]:
            print(f"Aviso: {meta['aviso']}")
        clasificacion = resultado.get("clasificacion")
        if clasificacion is not None:
            print(f"Estado de clasificación: {clasificacion['estado']}")
            if clasificacion["estado"] != "error":
                print(f"Clasificación: {Path(resultado['directorio']) / 'clasificacion.json'}")
        print(f"Informe: {Path(resultado['directorio']) / 'informe.md'}")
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
            conteos = {}
            offers = collect_offers(args.keywords, args.pages, args.per_page, estadisticas=conteos)
            print(f"Descartadas por ámbito geográfico: {conteos['descartadas_ambito']}")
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
