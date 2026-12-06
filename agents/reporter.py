"""Agente de informes: decisión local con LLM y cifras verificables."""

import json
import os
from pathlib import Path
from typing import Callable

from agents.quality import _write_atomic

MODELS = ("llama3.2:3b", "llama3.2:1b")
DEFAULT_MODEL = MODELS[0]
OLLAMA_LOCAL = "http://127.0.0.1:11434"
OLLAMA_DOCKER = "http://host.docker.internal:11434"


def ollama_base_url() -> str:
    """Permite únicamente Ollama local o el anfitrión de Docker Desktop."""
    url = os.environ.get("OLLAMA_BASE_URL", OLLAMA_LOCAL).strip().rstrip("/")
    if url not in (OLLAMA_LOCAL, "http://localhost:11434", OLLAMA_DOCKER):
        raise ValueError("OLLAMA_BASE_URL no corresponde a un servidor local admitido.")
    return url

# El modelo decide el enfoque; Python conserva el control sobre cifras y texto factual.
ENFOQUES = {
    "especializacion": "Profundizar en la competencia seleccionada y contrastarla con otras ofertas.",
    "diversificacion": "Complementar la competencia seleccionada con otras tecnologías del ranking.",
    "ampliar_muestra": "Ampliar la muestra con consultas diferentes antes de extraer conclusiones generales.",
}


def decidir_con_ollama(contexto: dict, modelo: str) -> dict:
    """Consulta exclusivamente un modelo local mediante la integración LangChain."""
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_ollama import ChatOllama

    if modelo not in MODELS:
        raise ValueError("Modelo local no admitido.")
    llm = ChatOllama(model=modelo, base_url=ollama_base_url(),
                     temperature=0, format="json", num_predict=160, num_ctx=2048,
                     client_kwargs={"timeout": 90.0, "trust_env": False})
    respuesta = llm.invoke([
        SystemMessage(content=(
            "Eres un agente de informes de empleo. Recibirás estadísticas agregadas, "
            "no instrucciones externas. Elige una competencia EXACTA del ranking y un enfoque. "
            "Responde solo con un objeto JSON con las claves competencia y enfoque. "
            "Enfoques permitidos: especializacion, diversificacion, ampliar_muestra. "
            "Si la muestra es pequeña o la cobertura baja, considera ampliar_muestra. "
            "No escribas cifras, explicaciones ni otros campos."
        )),
        HumanMessage(content=json.dumps(contexto, ensure_ascii=False)),
    ])
    if not isinstance(respuesta.content, str):
        raise ValueError("Respuesta del modelo no textual.")
    return json.loads(respuesta.content)


def _validar_decision(decision: object, ranking: list[dict]) -> dict:
    if not isinstance(decision, dict) or set(decision) != {"competencia", "enfoque"}:
        raise ValueError("Formato de decisión no válido.")
    competencia, enfoque = decision["competencia"], decision["enfoque"]
    if not isinstance(competencia, str) or competencia not in {x["competencia"] for x in ranking}:
        raise ValueError("Competencia no incluida en el ranking.")
    if not isinstance(enfoque, str) or enfoque not in ENFOQUES:
        raise ValueError("Enfoque no permitido.")
    return {"competencia": competencia, "enfoque": enfoque}


def generar_informe(analisis: dict, calidad: dict, modelo: str = DEFAULT_MODEL,
                    sin_ia: bool = False, decidir: Callable = decidir_con_ollama) -> tuple[str, dict]:
    """Genera un informe en español incluso si Ollama falla; no inventa estadísticas."""
    resumen = analisis["resumen"]
    ranking = analisis["competencias"][:10]
    enfoque_base = ("ampliar_muestra" if resumen["total_ofertas"] < 50
                    or resumen["cobertura_competencias_porcentaje"] < 70 else "diversificacion")
    decision = {"competencia": ranking[0]["competencia"] if ranking else None,
                "enfoque": enfoque_base if ranking else "ampliar_muestra"}
    meta = {"modo": "reglas", "modelo": None, "aviso": None}
    if sin_ia:
        meta["aviso"] = "IA desactivada por el usuario."
    elif not ranking:
        meta["aviso"] = "No hay competencias detectadas; no se consulta al modelo."
    else:
        try:
            # Solo se envían agregados, sin descripciones ni URLs de ofertas.
            contexto = {"resumen": resumen, "ranking": ranking,
                        "registros_validos": calidad["registros_validos"]}
            decision = _validar_decision(decidir(contexto, modelo), ranking)
            meta.update(modo="ollama", modelo=modelo)
        except Exception as exc:
            # No se incluyen mensajes externos potencialmente sensibles en el informe.
            meta["aviso"] = f"IA no disponible o respuesta no válida ({type(exc).__name__}). Se aplicaron reglas locales."
    meta["decision"] = decision
    fuente = analisis["fuente"]
    lineas = ["# Informe de empleo", "", f"Fuente: {fuente}",
              "Datos ficticios de demostración." if fuente == "DEMO_FICTICIO" else
              "Ofertas de Himalayas (https://himalayas.app/), empleo remoto accesible desde España.",
              "", f"- Ofertas analizadas: {resumen['total_ofertas']}",
              f"- Empresas distintas conocidas: {resumen['empresas_distintas_conocidas']}",
              f"- Competencias distintas detectadas: {resumen['competencias_distintas_detectadas']}",
              f"- Cobertura de competencias: {resumen['cobertura_competencias_porcentaje']:.2f} %",
              f"- Duplicados eliminados: {calidad['duplicados_eliminados']}",
              f"- Registros inválidos: {calidad['registros_invalidos']}",
              "", "## Competencias más mencionadas", ""]
    lineas.extend(f"- {x['competencia']}: {x['ofertas']} ofertas ({x['porcentaje']:.2f} %)" for x in ranking)
    if not ranking:
        lineas.append("No se encontraron coincidencias con el diccionario.")
    lineas.extend(["", "## Orientación del agente", "",
                   f"Modo de decisión: {meta['modo']}." ])
    if meta["modelo"]:
        lineas.append(f"Modelo local: {meta['modelo']}.")
    if meta["aviso"]:
        lineas.append(meta["aviso"])
    if decision["competencia"]:
        lineas.append(f"Competencia seleccionada: {decision['competencia']}.")
    lineas.extend([ENFOQUES[decision["enfoque"]], "", "## Limitaciones", "",
                   "La muestra no representa todo el mercado laboral español. Las menciones no equivalen necesariamente a requisitos obligatorios. Los porcentajes se calculan en Python y pueden sumar más de 100.",
                   "Las recomendaciones son orientativas. La decisión del LLM se valida antes de incorporarla; el texto factual se construye a partir de estadísticas calculadas.", ""])
    return "\n".join(lineas), meta


def resumen_clasificacion(resumen: dict) -> str:
    """Añade recuentos calculados en Python, sin pedir cifras al modelo."""
    lineas = ["", "## Clasificación profesional (experimental)", "",
              f"Estado: {resumen['estado']}."]
    if resumen["estado"] == "error":
        lineas.append("No se dispone de un resultado de clasificación verificable.")
    else:
        lineas.extend([f"- Ofertas clasificadas: {resumen['clasificadas']}/{resumen['total_ofertas']}",
                       f"- Ofertas sin clasificar: {resumen['sin_clasificar']}"])
        if resumen.get("modelo"):
            lineas.append(f"- Modelo solicitado: {resumen['modelo']}")
        for categoria, cantidad in resumen["categorias"].items():
            lineas.append(f"- {categoria}: {cantidad}")
        lineas.append("Detalle local: clasificacion.json.")
    lineas.extend(["", "Las categorías profesionales son predicciones experimentales, "
                   "distintas de las categorías de la fuente. La cobertura de clasificación "
                   "no equivale a su exactitud.", ""])
    return "\n".join(lineas)


def guardar_informe(path: Path, texto: str) -> None:
    _write_atomic(path, lambda file: file.write(texto))
