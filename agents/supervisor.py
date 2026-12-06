"""Supervisor de solo lectura: tool calling nativo, grafo acotado y resultados verificables."""

import json
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import TypedDict

import requests

from agents import rag
from agents.analyzer import AnalysisError, SKILL_ALIASES, analyze_offers, extract_skills
from agents.reporter import DEFAULT_MODEL, MODELS
from agents.scope import fuera_ambito
from panel_data import PanelError, cargar_resultados

MAX_LLAMADAS = 3
MAX_COMPETENCIAS = 5


class SupervisorError(ValueError):
    """La consulta no se puede ejecutar de forma controlada."""


def _herramienta(nombre, descripcion, propiedades=None):
    propiedades = propiedades or {}
    return {"type": "function", "function": {"name": nombre, "description": descripcion,
            "parameters": {"type": "object", "properties": propiedades,
                           "required": list(propiedades), "additionalProperties": False}}}


TOOLS = [
    _herramienta("estadisticas", "Count job offers, employers and skill coverage in the selected sample. No arguments."),
    _herramienta("ranking", "Return the top N most mentioned skills, exact counts and percentages.",
                 {"limite": {"type": "integer", "minimum": 1, "maximum": 10,
                             "description": "Number of skills; use 5 if unspecified."}}),
    _herramienta("buscar_competencias", "List all offers mentioning specified skills. For AND/both use todas; for OR/either use alguna. Use exact canonical skill names.",
                 {"competencias": {"type": "array", "items": {"type": "string", "enum": list(SKILL_ALIASES)},
                                    "minItems": 1, "maxItems": MAX_COMPETENCIAS, "uniqueItems": True},
                  "coincidencia": {"type": "string", "enum": ["todas", "alguna"],
                                    "description": "todas = ALL requested skills (AND, both, y); alguna = ANY requested skill (OR, either, o)."}}),
    _herramienta("clasificacion", "Read existing verified professional category distribution. No new classification. No arguments."),
    _herramienta("consulta_semantica", "Use local RAG for qualitative questions about job duties or requirements. Not for exact counts, rankings or literal skill mentions. No arguments."),
]
NOMBRES = tuple(t["function"]["name"] for t in TOOLS)
_CANONICAS = {s.casefold(): s for s in SKILL_ALIASES}
_ALIAS = {a.casefold(): s for s, aliases in SKILL_ALIASES.items() for a in (*aliases, s)}
_PREFIJO_MENCIONES = r"(?:which (?:job )?(?:offers|jobs) mention|qué (?:ofertas|empleos) mencionan|cuáles ofertas mencionan) "
_PATRONES = {s: re.compile(r"(?<!\w)(?:" + "|".join(re.escape(a) for a in aliases) + r")(?!\w)", re.I)
             for s, aliases in SKILL_ALIASES.items()}


class EstadoSupervisor(TypedDict, total=False):
    pendientes: list[dict]
    resultados: list[dict]
    traza: list[dict]
    modo: str
    aviso: str | None
    estado: str


@dataclass(frozen=True)
class Captura:
    raiz: Path
    nombre: str
    pregunta: str
    modelo: str
    ofertas: list
    meta: dict
    analisis: dict


def _cargar(raiz, nombre, pregunta, modelo):
    if (not isinstance(pregunta, str) or not 1 <= len(pregunta.strip()) <= rag.MAX_PREGUNTA
            or fuera_ambito(pregunta) or modelo not in MODELS):
        raise SupervisorError("Pregunta o modelo no admitido.")
    try:
        ofertas, meta = rag.cargar_captura(raiz, nombre)
        analisis = analyze_offers([o for _, o in ofertas], meta["fuente"])
    except (rag.RagError, AnalysisError) as exc:
        raise SupervisorError(str(exc)) from exc
    return Captura(raiz, nombre, pregunta.strip(), modelo, ofertas, meta, analisis)


def _llamada(nombre, **argumentos):
    return {"herramienta": nombre, "argumentos": argumentos}


def _json_sin_duplicados(pares):
    salida = {}
    for k, v in pares:
        if k in salida:
            raise SupervisorError("Argumentos JSON duplicados.")
        salida[k] = v
    return salida


def validar_llamada(nombre, argumentos):
    if not isinstance(nombre, str) or nombre not in NOMBRES:
        raise SupervisorError("Herramienta no permitida.")
    if isinstance(argumentos, str):
        try:
            argumentos = json.loads(argumentos, object_pairs_hook=_json_sin_duplicados)
        except ValueError as exc:
            raise SupervisorError("Argumentos JSON no válidos.") from exc
    if not isinstance(argumentos, dict):
        raise SupervisorError("Se esperaba un objeto de argumentos.")
    if nombre == "ranking":
        if (set(argumentos) != {"limite"} or type(argumentos["limite"]) is not int
                or not 1 <= argumentos["limite"] <= 10):
            raise SupervisorError("Límite de ranking no válido.")
    elif nombre == "buscar_competencias":
        if set(argumentos) != {"competencias", "coincidencia"}:
            raise SupervisorError("Argumentos de búsqueda no válidos.")
        skills, modo = argumentos["competencias"], argumentos["coincidencia"]
        if (not isinstance(skills, list) or not 1 <= len(skills) <= MAX_COMPETENCIAS
                or any(not isinstance(s, str) or s.casefold() not in _CANONICAS for s in skills)
                or modo not in ("todas", "alguna")):
            raise SupervisorError("Competencias o coincidencia no admitidas.")
        skills = [_CANONICAS[s.casefold()] for s in skills]
        if len(set(skills)) != len(skills):
            raise SupervisorError("Competencias repetidas.")
        argumentos = {"competencias": sorted(skills, key=str.casefold), "coincidencia": modo}
    elif argumentos:
        raise SupervisorError("La herramienta no admite argumentos.")
    return _llamada(nombre, **argumentos)


def validar_plan(mensaje):
    """Solo acepta llamadas nativas; nunca interpreta texto libre como código o plan."""
    if not isinstance(mensaje, dict) or mensaje.get("role") != "assistant":
        raise SupervisorError("Mensaje del supervisor no válido.")
    llamadas = mensaje.get("tool_calls", [])
    if not isinstance(llamadas, list) or len(llamadas) > MAX_LLAMADAS:
        raise SupervisorError("Número de llamadas no admitido.")
    plan, usados = [], set()
    for item in llamadas:
        if not isinstance(item, dict) or item.get("type", "function") != "function":
            raise SupervisorError("Llamada no válida.")
        f = item.get("function")
        if not isinstance(f, dict) or "name" not in f or "arguments" not in f:
            raise SupervisorError("Función no válida.")
        llamada = validar_llamada(f["name"], f["arguments"])
        nombre = llamada["herramienta"]
        if nombre in usados:
            raise SupervisorError("No se admite repetir una herramienta en la misma consulta.")
        usados.add(nombre)
        plan.append(llamada)
    return plan


def plan_reglas(pregunta):
    """Gramática deliberadamente limitada; no adivina intenciones ambiguas."""
    q = " ".join(pregunta.casefold().strip().split()).strip("¿? ")
    if q in ("how many offers are in the sample", "how many offers", "how many jobs",
             "cuántas ofertas hay en la muestra", "cuántas ofertas hay", "cuantas ofertas hay"):
        return [_llamada("estadisticas")]
    if q in ("professional category distribution", "show professional category distribution",
             "distribución de categorías profesionales", "distribución profesional"):
        return [_llamada("clasificacion")]
    m = re.fullmatch(r"(?:what are the |show (?:me )?the )?top (\d{1,2}) (?:skills|competencias)", q)
    if m and 1 <= int(m[1]) <= 10:
        return [_llamada("ranking", limite=int(m[1]))]
    if q in ("most mentioned skills", "what are the most mentioned skills", "competencias más mencionadas"):
        return [_llamada("ranking", limite=5)]
    m = re.fullmatch(_PREFIJO_MENCIONES + r"(.+)", q)
    if m:
        texto = m[1]
        # No se mezclan AND y OR ni se ignoran términos desconocidos.
        tiene_or = bool(re.search(r"\s+(?:or|o)\s+", texto))
        tiene_and = bool(re.search(r"\s+(?:and|y)\s+", texto))
        if tiene_or and (tiene_and or "," in texto):
            return []
        partes = re.split(r"\s*,\s*|\s+(?:and|y|or|o)\s+", texto)
        if 1 <= len(partes) <= MAX_COMPETENCIAS and all(p in _ALIAS for p in partes):
            competencias = [_ALIAS[p] for p in partes]
            if len(set(competencias)) == len(competencias):
                return [validar_llamada("buscar_competencias", {"competencias": competencias,
                        "coincidencia": "alguna" if tiene_or else "todas"})]
    return []


def elegir_con_ollama(pregunta, modelo, *, operador=None):
    """API local /api/chat con tools nativos, no JSON de enrutamiento simulado."""
    tools = TOOLS
    instruccion = ""
    if operador is not None:
        if operador not in ("todas", "alguna"):
            raise SupervisorError("Operador de corrección no válido.")
        # Se restringe solo el operador de una pregunta inequívoca; el LLM
        # debe volver a emitir una llamada nativa completa y válida.
        tools = deepcopy(TOOLS)
        esquema = next(t for t in tools if t["function"]["name"] == "buscar_competencias")
        esquema["function"]["parameters"]["properties"]["coincidencia"]["enum"] = [operador]
        significado = "ALL skills (AND)" if operador == "todas" else "ANY skill (OR)"
        instruccion = (f" Previous call had the wrong conjunction. This explicit question requires "
                       f"{significado}; use coincidencia={operador!r}. Emit a new native tool call, "
                       "keeping all requested skills.")
    with requests.Session() as session:
        session.trust_env = False
        try:
            valor = rag._post(session, "/api/chat", {"model": modelo, "stream": False,
                "tools": tools, "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 256},
                "messages": [{"role": "system", "content": (
                    "You are a read-only job sample supervisor. Select up to three distinct available tools. "
                    "Do not answer from memory. For counts use estadisticas; top skills use ranking; "
                    "offers mentioning named skills use buscar_competencias with every requested skill. "
                    "AND/both means todas (ALL); OR/either means alguna (ANY). Never confuse the operators. "
                    "For qualitative duties use consulta_semantica. For professional category distribution use clasificacion. "
                    "Do not invent arguments, identifiers or tools. If unsupported, call no tool. "
                    "The application constructs the final answer from tool results." + instruccion)},
                    {"role": "user", "content": pregunta}]}, 90)
        except rag.RagError as exc:
            raise SupervisorError(str(exc)) from exc
    if valor.get("done_reason") == "length":
        raise SupervisorError("La decisión del supervisor quedó truncada.")
    return validar_plan(valor.get("message"))


def decidir(pregunta, modelo, sin_ia=False):
    regla = plan_reglas(pregunta)
    if not regla and re.match(_PREFIJO_MENCIONES, " ".join(pregunta.casefold().strip().split()).strip("¿? ")):
        return [], "sin_plan", "Consulta explícita no admitida: usa de una a cinco competencias del diccionario, sin mezclar AND y OR."
    if sin_ia:
        return regla, "reglas" if regla else "sin_plan", None if regla else "Pregunta fuera de la gramática local."
    try:
        plan = elegir_con_ollama(pregunta, modelo)
        if regla and plan != regla:
            if (len(plan) == len(regla) == 1
                    and plan[0]["herramienta"] == regla[0]["herramienta"] == "buscar_competencias"
                    and plan[0]["argumentos"]["competencias"] == regla[0]["argumentos"]["competencias"]
                    and plan[0]["argumentos"]["coincidencia"] != regla[0]["argumentos"]["coincidencia"]):
                # Solo se reintenta el error de operador observado; no se
                # sobrescribe la llamada original ni se ejecutan planes inválidos.
                corregido = elegir_con_ollama(pregunta, modelo,
                    operador=regla[0]["argumentos"]["coincidencia"])
                if corregido == regla:
                    return corregido, "tool_calling", "Llamada nativa válida tras un reintento guiado de AND/OR."
                raise SupervisorError("La llamada nativa siguió siendo incorrecta tras un reintento de AND/OR.")
            raise SupervisorError("La decisión no coincide con la consulta explícita verificable.")
        if plan:
            return plan, "tool_calling", None
        motivo = "El modelo no solicitó ninguna herramienta."
    except SupervisorError as exc:
        motivo = str(exc)
    if regla:
        return regla, "respaldo_reglas", motivo
    return [], "sin_plan", motivo


def buscar_menciones(ofertas, competencias, coincidencia):
    """Intersección/unión de menciones; mismo diccionario y límites léxicos del analizador."""
    resultado = []
    for fila, oferta in ofertas:
        menciones = extract_skills(oferta["titulo"] + " " + oferta["descripcion"])
        presentes = [s for s in competencias if s in menciones]
        if (coincidencia == "todas" and len(presentes) != len(competencias)) or not presentes:
            continue
        evidencias = []
        for s in presentes:
            for campo in ("titulo", "descripcion"):
                match = _PATRONES[s].search(oferta[campo])
                if match:
                    evidencias.append({"competencia": s, "campo": campo, "cita": match.group()})
                    break
            else:
                # El analizador une título y descripción: un alias compuesto podría cruzar el límite.
                continue
        if len(evidencias) != len(presentes):
            presentes = [e["competencia"] for e in evidencias]
            if not presentes or (coincidencia == "todas" and len(presentes) != len(competencias)):
                continue
        resultado.append({"fila": fila, "oferta_id": oferta["id"], "titulo": oferta["titulo"],
                          "url": oferta["url"] if rag.enlace_valido(oferta["url"]) else None,
                          "menciones": evidencias})
    return {"total_coincidencias": len(resultado), "ofertas": resultado,
            "limitacion": "Menciones de palabras o alias del diccionario, no requisitos obligatorios ni búsqueda exhaustiva de otras tecnologías."}


def ejecutar_herramienta(captura, llamada):
    llamada = validar_llamada(llamada["herramienta"], llamada["argumentos"])
    nombre, args = llamada["herramienta"], llamada["argumentos"]
    salida = {**llamada, "estado": "ok"}
    try:
        if nombre == "estadisticas":
            salida["datos"] = captura.analisis["resumen"]
        elif nombre == "ranking":
            salida["datos"] = {"competencias": captura.analisis["competencias"][:args["limite"]]}
        elif nombre == "buscar_competencias":
            salida["datos"] = buscar_menciones(captura.ofertas, **args)
        elif nombre == "clasificacion":
            datos = cargar_resultados(captura.raiz, captura.nombre)
            c = datos["clasificacion"]
            if (not c or c.get("estado") not in ("completada", "parcial")
                    or c.get("sha256_entrada") != captura.meta["sha256_entrada"]):
                salida.update(estado="no_disponible", aviso="No hay clasificación profesional utilizable en esta captura. No se recalcula automáticamente.")
            else:
                salida["datos"] = {k: c[k] for k in ("estado", "modelo", "total_ofertas", "clasificadas", "sin_clasificar", "categorias")}
                salida["datos"]["alcance"] = "Captura histórica completa, incluidas posibles ofertas caducadas; denominador propio."
        elif nombre == "consulta_semantica":
            r = rag.consultar(captura.raiz, captura.nombre, captura.pregunta, modelo=captura.modelo)
            if (r["ejecucion"] != captura.nombre or r["fuente"] != captura.meta["fuente"]
                    or r["sha256_entrada"] != captura.meta["sha256_entrada"]
                    or r["ofertas_indexadas"] != captura.meta["ofertas_indexadas"]):
                raise SupervisorError("La captura cambió durante la consulta RAG.")
            salida["datos"] = r
            if r["modo"] != "rag":
                salida.update(estado="sin_evidencia" if r["modo"] == "sin_evidencia" else "error",
                              aviso=r["aviso"] or "RAG no generó una respuesta con evidencia suficiente.")
    except (rag.RagError, PanelError, SupervisorError, OSError) as exc:
        salida.update(estado="error", aviso=str(exc))
    return salida


def construir_grafo(captura, sin_ia=False):
    """El plan validado determina los nodos ejecutados; nunca hay acceso arbitrario a funciones."""
    from langgraph.graph import END, START, StateGraph

    def supervisor(state):
        plan, modo, aviso = decidir(captura.pregunta, captura.modelo, sin_ia)
        return {"pendientes": plan, "modo": modo, "aviso": aviso, "resultados": [],
                "traza": [{"agente": "supervisor", "decision": modo,
                           "herramientas": [p["herramienta"] for p in plan], "aviso": aviso}]}

    def siguiente(state):
        return state["pendientes"][0]["herramienta"] if state["pendientes"] else "finalizar"

    def nodo(nombre):
        def ejecutar(state):
            llamada = state["pendientes"][0]
            if llamada["herramienta"] != nombre or len(state["resultados"]) >= MAX_LLAMADAS:
                raise SupervisorError("Ruta de herramienta incoherente.")
            resultado = ejecutar_herramienta(captura, llamada)
            return {"pendientes": state["pendientes"][1:], "resultados": [*state["resultados"], resultado],
                    "traza": [*state["traza"], {"agente": nombre, "decision": resultado["estado"],
                                                "argumentos": llamada["argumentos"]}]}
        return ejecutar

    def finalizar(state):
        resultados = state["resultados"]
        exitos = sum(r["estado"] == "ok" for r in resultados)
        estado = "completado" if resultados and exitos == len(resultados) else "parcial" if exitos else "sin_resultados"
        return {"estado": estado, "traza": [*state["traza"], {"agente": "finalizar", "decision": estado}]}

    grafo = StateGraph(EstadoSupervisor)
    grafo.add_node("supervisor", supervisor)
    grafo.add_node("finalizar", finalizar)
    rutas = {n: n for n in (*NOMBRES, "finalizar")}
    grafo.add_edge(START, "supervisor")
    grafo.add_conditional_edges("supervisor", siguiente, rutas)
    for nombre in NOMBRES:
        grafo.add_node(nombre, nodo(nombre))
        grafo.add_conditional_edges(nombre, siguiente, rutas)
    grafo.add_edge("finalizar", END)
    return grafo.compile()


def consultar_supervisor(raiz: Path, nombre: str, pregunta: str, modelo=DEFAULT_MODEL, sin_ia=False):
    captura = _cargar(raiz, nombre, pregunta, modelo)
    try:
        grafo = construir_grafo(captura, sin_ia)
    except ImportError as exc:
        raise SupervisorError("Instala LangGraph desde requirements.txt.") from exc
    estado = grafo.invoke({"pendientes": [], "resultados": [], "traza": []}, config={"recursion_limit": 10})
    meta = dict(captura.meta)
    meta["ofertas_consultables"] = meta.pop("ofertas_indexadas")
    return {**meta, "pregunta": captura.pregunta, "modelo_supervisor": None if sin_ia else modelo,
            **{k: estado[k] for k in ("modo", "estado", "aviso", "resultados", "traza")},
            "limitacion": "Muestra local de ofertas remotas. Se omiten caducadas conocidas salvo en la clasificación histórica. No representa todo el mercado español. El enrutamiento y RAG pueden equivocarse."}
