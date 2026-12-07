"""Coordinación de agentes especializados mediante un StateGraph de LangGraph."""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from tempfile import mkdtemp
from typing import TypedDict

from agents.analyzer import AnalysisError, analyze_csv
from agents.classifier import clasificar_ofertas
from agents.collector import CollectionError, KEYWORDS, collect_demo, collect_offers, export_csv
from agents.quality import QualityError, _write_atomic, process_csv, read_csv
from agents.reporter import DEFAULT_MODEL, generar_informe, guardar_informe, resumen_clasificacion
from agents.scope import POLITICA_AMBITO, referencia_excluida

ROOT = Path(__file__).resolve().parent
MAX_INTENTOS = 2


class WorkflowError(Exception):
    """No se puede iniciar o ejecutar el flujo."""


class Estado(TypedDict, total=False):
    demo: bool
    reutilizar: bool
    sin_ia: bool
    clasificar: bool
    clasificacion: dict
    modelo: str
    keywords: str
    pages: int
    per_page: int
    directorio: str
    raw_dir: str
    fixture: str
    fuente: str
    intentos: int
    ruta_raw: str
    calidad: dict
    analisis: dict
    informe: dict
    eventos: list[dict]
    siguiente: str
    error: str | None
    estado: str


def evento(state: Estado, agente: str, decision: str, detalle: str, **updates) -> dict:
    """Registra decisiones observables; cada nodo devuelve cambios de estado."""
    return {**updates, "eventos": [*state.get("eventos", []), {
        "agente": agente, "decision": decision, "detalle": detalle,
        "fecha_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }]}


def recolector(state: Estado) -> dict:
    """Decide si recupera una captura local o consulta la fuente; no usa datos antiguos ante un fallo."""
    intento = state.get("intentos", 0) + 1
    carpeta = Path(state["directorio"])
    nombre = "ofertas_demo.csv" if state["demo"] else "ofertas_raw.csv"
    # Conservar cada intento facilita la auditoría sin alterar capturas previas.
    destino = carpeta / "raw" / f"intento_{intento}" / nombre
    try:
        if state["reutilizar"]:
            origen = Path(state["raw_dir"]) / nombre
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(origen, destino)
            detalle = "Captura local copiada; no implica vigencia actual."
        else:
            conteos = {}
            ofertas = (collect_demo(Path(state["fixture"])) if state["demo"] else
                       collect_offers(state["keywords"], state["pages"], state["per_page"], estadisticas=conteos))
            cantidad = export_csv(ofertas, destino)
            detalle = f"{cantidad} registros recopilados."
            if conteos:
                detalle += f" {conteos['descartadas_ambito']} descartados por ámbito geográfico."
        return evento(state, "recolector", "validar", detalle, intentos=intento,
                      ruta_raw=str(destino), siguiente="calidad", error=None)
    except (CollectionError, OSError) as exc:
        # No reintentar errores HTTP, especialmente límites 429, ni entradas ausentes.
        return evento(state, "recolector", "detener", str(exc), intentos=intento,
                      siguiente="fin", error=f"Recopilación: {exc}", estado="error")


def calidad(state: Estado) -> dict:
    """Evalúa la captura y pide otra solo si no hay registros válidos y es una consulta real."""
    carpeta = Path(state["directorio"]) / "processed" / f"intento_{state['intentos']}"
    try:
        informe = process_csv(Path(state["ruta_raw"]), carpeta / "ofertas_clean.csv",
                              carpeta / "calidad.json", state["fuente"])
    except (QualityError, OSError) as exc:
        return evento(state, "calidad", "detener", str(exc), siguiente="fin",
                      error=f"Calidad: {exc}", estado="error")
    validos = informe["registros_validos"]
    if validos:
        return evento(state, "calidad", "analizar", f"{validos} registros válidos.",
                      calidad=informe, siguiente="analizador", error=None)
    if not state["demo"] and not state["reutilizar"] and state["intentos"] < MAX_INTENTOS:
        return evento(state, "calidad", "reintentar", "No hay ofertas válidas. Se permite una nueva consulta.",
                      calidad=informe, siguiente="recolector", error=None)
    return evento(state, "calidad", "detener", "No hay ofertas válidas para analizar.",
                  calidad=informe, siguiente="fin", error="Calidad: no hay ofertas válidas.", estado="error")


def analizador(state: Estado) -> dict:
    """Calcula estadísticas exactas y señala cobertura baja o ausencia de competencias."""
    carpeta = Path(state["directorio"])
    try:
        informe = analyze_csv(carpeta / "processed" / f"intento_{state['intentos']}" / "ofertas_clean.csv",
                              carpeta / "analisis.json", carpeta / "competencias.csv", state["fuente"])
    except (AnalysisError, OSError) as exc:
        return evento(state, "analizador", "detener", str(exc), siguiente="fin",
                      error=f"Análisis: {exc}", estado="error")
    cobertura = informe["resumen"]["cobertura_competencias_porcentaje"]
    detalle = f"Cobertura de competencias: {cobertura:.2f} %."
    if cobertura < 70:
        detalle += " Cobertura baja: interpretar el ranking con cautela."
    siguiente = "clasificador" if state.get("clasificar", False) else "reporter"
    decision = "clasificar" if siguiente == "clasificador" else "informar"
    return evento(state, "analizador", decision, detalle, analisis=informe,
                  siguiente=siguiente, error=None)


def clasificador(state: Estado) -> dict:
    """Clasifica la captura limpia del intento vigente; conserva el análisis si falla."""
    carpeta = Path(state["directorio"])
    relativa = Path("processed") / f"intento_{state['intentos']}" / "ofertas_clean.csv"
    try:
        ofertas, huella = read_csv(carpeta / relativa)
        total = state["analisis"]["resumen"]["total_ofertas"]
        if (huella != state["analisis"].get("sha256_entrada")
                or len(ofertas) != total or total != state["calidad"]["registros_validos"]
                or any(x["fuente"] != state["fuente"] for x in ofertas)):
            raise ValueError("La captura no coincide con los resultados del análisis.")
        resultado = clasificar_ofertas(ofertas, modelo=state["modelo"], sin_ia=state["sin_ia"])
        if state["sin_ia"]:
            modo = "omitida"
        elif resultado["sin_clasificar"] == 0:
            modo = "completada"
        elif resultado["clasificadas"]:
            modo = "parcial"
        else:
            modo = "sin_resultados"
        resultado.update(estado=modo, fuente=state["fuente"],
                         archivo_entrada=relativa.as_posix(), sha256_entrada=huella)
        _write_atomic(carpeta / "clasificacion.json",
                      lambda file: json.dump(resultado, file, ensure_ascii=False, indent=2))
        resumen = {k: v for k, v in resultado.items() if k != "resultados"}
        detalle = (f"Clasificación {modo}: {resumen['clasificadas']}/{total} ofertas "
                   f"clasificadas; {resumen['sin_clasificar']} sin clasificar.")
    except (QualityError, OSError, ValueError, KeyError, TypeError) as exc:
        # Un fallo de esta etapa opcional no invalida las estadísticas ya calculadas.
        resumen = {"estado": "error", "motivo": type(exc).__name__}
        detalle = f"Clasificación no disponible ({type(exc).__name__}). Se conserva el análisis."
    return evento(state, "clasificador", "informar", detalle,
                  clasificacion=resumen, siguiente="reporter", error=None)


def reporter(state: Estado) -> dict:
    """Selecciona el enfoque del informe con IA local o reglas y registra el modo real."""
    try:
        texto, meta = generar_informe(state["analisis"], state["calidad"], state["modelo"], state["sin_ia"])
        if state.get("clasificacion") is not None:
            texto += resumen_clasificacion(state["clasificacion"])
        guardar_informe(Path(state["directorio"]) / "informe.md", texto)
    except (OSError, ValueError, KeyError) as exc:
        return evento(state, "reporter", "detener", str(exc), siguiente="fin",
                      error=f"Informe: {exc}", estado="error")
    return evento(state, "reporter", "finalizar", f"Informe generado en modo {meta['modo']}.",
                  informe=meta, siguiente="fin", estado="completado", error=None)


def ruta(state: Estado) -> str:
    return state["siguiente"]


def construir_grafo():
    """Compila el grafo real; no sustituye LangGraph por una ejecución simulada."""
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError as exc:
        raise WorkflowError("Instala las dependencias con python -m pip install -r requirements.txt.") from exc
    grafo = StateGraph(Estado)
    grafo.add_node("recolector", recolector)
    grafo.add_node("validar_calidad", calidad)
    grafo.add_node("analizador", analizador)
    grafo.add_node("clasificador", clasificador)
    grafo.add_node("reporter", reporter)
    grafo.add_edge(START, "recolector")
    grafo.add_conditional_edges("recolector", ruta, {"calidad": "validar_calidad", "fin": END})
    grafo.add_conditional_edges("validar_calidad", ruta, {"analizador": "analizador", "recolector": "recolector", "fin": END})
    grafo.add_conditional_edges("analizador", ruta, {"clasificador": "clasificador", "reporter": "reporter", "fin": END})
    grafo.add_edge("clasificador", "reporter")
    grafo.add_edge("reporter", END)
    return grafo.compile()


def ejecutar_flujo(*, demo: bool = False, reutilizar: bool = False, sin_ia: bool = False,
                   clasificar: bool = False, modelo: str = DEFAULT_MODEL, keywords: str = KEYWORDS, pages: int = 2,
                   per_page: int = 20, output_dir: Path = ROOT / "reports" / "runs",
                   raw_dir: Path = ROOT / "data" / "raw", fixture: Path = ROOT / "tests" / "fixtures" / "ofertas_demo.json") -> dict:
    """Ejecuta una captura aislada y registra estado final y eventos para la futura interfaz."""
    if not keywords.strip() or not 1 <= pages <= 5 or not 1 <= per_page <= 20:
        raise WorkflowError("Parámetros de recopilación no válidos.")
    if not demo and not reutilizar and referencia_excluida(keywords):
        raise WorkflowError("Consulta fuera del ámbito geográfico configurado.")
    from agents.reporter import MODELS
    if modelo not in MODELS:
        raise WorkflowError("Modelo local no admitido.")
    grafo = construir_grafo()
    output_dir.mkdir(parents=True, exist_ok=True)
    prefijo = ("demo" if demo else "real") + "_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_"
    carpeta = Path(mkdtemp(prefix=prefijo, dir=output_dir)).resolve()
    estado: Estado = {"demo": demo, "reutilizar": reutilizar, "sin_ia": sin_ia, "modelo": modelo,
                      "clasificar": clasificar, "keywords": keywords, "pages": pages, "per_page": per_page, "directorio": str(carpeta),
                      "raw_dir": str(raw_dir.resolve()), "fixture": str(fixture.resolve()),
                      "fuente": "DEMO_FICTICIO" if demo else "Himalayas", "intentos": 0,
                      "eventos": [], "estado": "en_progreso", "error": None}
    try:
        final = grafo.invoke(estado, config={"recursion_limit": 12})
    except Exception as exc:
        # Una ejecución incompleta nunca se confunde con un resultado válido anterior.
        final = {**estado, "estado": "error", "error": f"Fallo del grafo: {type(exc).__name__}"}
    manifiesto = {key: final.get(key) for key in ("estado", "fuente", "directorio", "demo", "reutilizar", "intentos", "error", "informe", "eventos")}
    if clasificar:
        manifiesto["clasificacion"] = final.get("clasificacion")
    manifiesto["politica_ambito"] = POLITICA_AMBITO
    manifiesto["fecha_fin_utc"] = datetime.now(timezone.utc).isoformat()
    _write_atomic(carpeta / "estado.json", lambda file: json.dump(manifiesto, file, ensure_ascii=False, indent=2))
    return manifiesto
