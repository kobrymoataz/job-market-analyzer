"""Lectura local y validación de resultados para el panel, sin depender de Streamlit."""

import csv
import io
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from agents.analyzer import SKILL_ALIASES
from agents.classifier import CRITERIOS, SIN_CLASIFICAR
from agents.quality import QualityError, read_csv
from agents.reporter import MODELS
from agents.scope import POLITICA_AMBITO, fuera_ambito


class PanelError(ValueError):
    """Una ejecución no contiene resultados compatibles con el panel."""


def ruta_local(carpeta: Path, relativa: Path | str) -> Path:
    """No seguir enlaces simbólicos ni rutas que salgan de la captura local."""
    relativa = Path(relativa)
    if relativa.is_absolute() or not relativa.parts or ".." in relativa.parts or carpeta.is_symlink():
        raise PanelError("Ruta de captura no admitida.")
    actual = carpeta
    for parte in relativa.parts:
        actual = actual / parte
        if actual.is_symlink():
            raise PanelError("No se admiten enlaces simbólicos en los archivos de captura.")
    return actual


def _json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise PanelError(f"No se puede leer {path.name}.") from exc
    if not isinstance(value, dict):
        raise PanelError(f"Formato incorrecto en {path.name}.")
    return value


def _entero(value, minimo=0):
    if type(value) is not int or value < minimo:
        raise PanelError("Recuento no válido en los resultados.")
    return value


def leer_estado(carpeta: Path) -> dict:
    estado = _json(ruta_local(carpeta, "estado.json"))
    if estado.get("estado") not in ("completado", "error"):
        raise PanelError("La ejecución no ha finalizado.")
    if estado.get("fuente") not in ("Himalayas", "DEMO_FICTICIO"):
        raise PanelError("Fuente de ejecución desconocida.")
    if type(estado.get("demo")) is not bool or estado["demo"] != (estado["fuente"] == "DEMO_FICTICIO"):
        raise PanelError("Fuente y modo de ejecución incompatibles.")
    if not estado["demo"] and estado.get("politica_ambito") != POLITICA_AMBITO:
        raise PanelError("Captura anterior al ámbito actual. Ejecuta una nueva búsqueda o reutiliza la captura para volver a filtrarla.")
    eventos = estado.get("eventos")
    if not isinstance(eventos, list) or any(
        not isinstance(e, dict) or any(not isinstance(e.get(k), str) for k in
        ("agente", "decision", "detalle", "fecha_utc")) for e in eventos
    ):
        raise PanelError("Registro de eventos no válido.")
    return estado


def historial(raiz: Path) -> list[tuple[str, dict]]:
    """Enumera solo directorios locales finalizados; nunca sigue la ruta del manifiesto."""
    if not raiz.exists():
        return []
    resultados = []
    for carpeta in raiz.iterdir():
        if carpeta.is_symlink() or not carpeta.is_dir() or not carpeta.name.startswith(("demo_", "real_")):
            continue
        try:
            estado = leer_estado(carpeta)
            if carpeta.name.startswith("demo_") != estado["demo"]:
                continue
            fecha = datetime.fromisoformat(estado["fecha_fin_utc"])
            if fecha.tzinfo is None:
                continue
            resultados.append((fecha, carpeta.name, estado))
        except (PanelError, KeyError, TypeError, ValueError):
            continue
    resultados.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [(nombre, estado) for _, nombre, estado in resultados]


def _ranking(rows, clave: str, total: int):
    if not isinstance(rows, list):
        raise PanelError("Distribución no válida.")
    nombres = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get(clave), str) or not row[clave].strip():
            raise PanelError("Etiqueta no válida en el análisis.")
        if row[clave] in nombres or (clave == "competencia" and row[clave] not in SKILL_ALIASES):
            raise PanelError("Etiqueta duplicada o competencia desconocida.")
        nombres.add(row[clave])
        count = _entero(row.get("ofertas"), 1)
        percentage = row.get("porcentaje")
        if (count > total or type(percentage) not in (int, float)
                or percentage != round(100 * count / total, 2)):
            raise PanelError("Porcentaje incompatible con el tamaño de la muestra.")
    return rows


def cargar_resultados(raiz: Path, nombre: str) -> dict:
    """Lee una única ejecución completa; no utiliza archivos globales ni de otra captura."""
    if not nombre or Path(nombre).name != nombre or nombre in (".", "..") or not nombre.startswith(("demo_", "real_")):
        raise PanelError("Identificador de ejecución no válido.")
    carpeta = raiz / nombre
    if carpeta.is_symlink() or not carpeta.is_dir():
        raise PanelError("Directorio de ejecución no disponible.")
    estado = leer_estado(carpeta)
    if nombre.startswith("demo_") != estado["demo"]:
        raise PanelError("La fuente no coincide con el directorio.")
    if estado["estado"] != "completado":
        raise PanelError("La ejecución falló; no contiene un resultado completo.")
    intento = _entero(estado.get("intentos"), 1)
    if intento > 2:
        raise PanelError("Número de intentos no válido.")
    analisis = _json(ruta_local(carpeta, "analisis.json"))
    calidad = _json(ruta_local(carpeta, Path("processed") / f"intento_{intento}" / "calidad.json"))
    if analisis.get("fuente") != estado["fuente"] or calidad.get("fuente") != estado["fuente"]:
        raise PanelError("Los informes no corresponden a la misma fuente.")
    resumen = analisis.get("resumen")
    if not isinstance(resumen, dict):
        raise PanelError("Resumen de análisis no válido.")
    total = _entero(resumen.get("total_ofertas"), 1)
    validos = _entero(calidad.get("registros_validos"))
    entrada = _entero(calidad.get("registros_entrada"))
    if total != validos or entrada != validos + _entero(calidad.get("duplicados_eliminados")) + _entero(calidad.get("registros_invalidos")):
        raise PanelError("Los totales de calidad y análisis no coinciden.")
    for key in ("empresas_distintas_conocidas", "ofertas_con_competencias_detectadas", "ofertas_sin_competencias_detectadas", "ofertas_con_salario_informado", "ofertas_sin_salario_informado"):
        if _entero(resumen.get(key)) > total:
            raise PanelError("Recuento superior al tamaño de la muestra.")
    con = resumen["ofertas_con_competencias_detectadas"]
    if (con + resumen["ofertas_sin_competencias_detectadas"] != total
            or resumen["ofertas_con_salario_informado"] + resumen["ofertas_sin_salario_informado"] != total
            or resumen.get("cobertura_competencias_porcentaje") != round(100 * con / total, 2)):
        raise PanelError("Cobertura de datos incoherente.")
    for key in ("consultas", "fechas_recopilacion_utc"):
        valores = analisis.get(key)
        if not isinstance(valores, list) or any(not isinstance(v, str) for v in valores):
            raise PanelError("Metadatos de la captura no válidos.")
    ranking = _ranking(analisis.get("competencias"), "competencia", total)
    if _entero(resumen.get("competencias_distintas_detectadas")) != len(ranking):
        raise PanelError("El número de competencias no coincide con el ranking.")
    for key in ("categorias", "tipos_contrato", "seniority"):
        _ranking(analisis.get(key), "nombre", total)
    meta = estado.get("informe")
    if not isinstance(meta, dict) or meta.get("modo") not in ("ollama", "reglas"):
        raise PanelError("Modo de informe desconocido.")
    try:
        informe = ruta_local(carpeta, "informe.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise PanelError("No se puede leer el informe final.") from exc
    if not informe.strip():
        raise PanelError("Informe final vacío.")
    if not estado["demo"]:
        if calidad.get("politica_ambito") != POLITICA_AMBITO:
            raise PanelError("Captura sin validación del ámbito actual.")
        if fuera_ambito(analisis) or fuera_ambito(calidad) or fuera_ambito(informe):
            raise PanelError("Resultados fuera del ámbito actual. Genera una nueva ejecución.")
    clasificacion, error_clasificacion = None, None
    if "clasificacion" in estado:
        try:
            clasificacion = cargar_clasificacion(carpeta, estado, total)
        except (PanelError, QualityError, OSError, TypeError, ValueError, KeyError) as exc:
            error_clasificacion = "Clasificación no verificable. Se conserva el análisis de competencias."
    return {"estado": estado, "analisis": analisis, "calidad": calidad, "informe": informe,
            "clasificacion": clasificacion, "error_clasificacion": error_clasificacion}


def cargar_clasificacion(carpeta: Path, estado: dict, total: int) -> dict:
    """Verifica resumen, filas y huella; devuelve únicamente datos agregados."""
    meta = estado.get("clasificacion")
    if not isinstance(meta, dict):
        raise PanelError("Metadatos de clasificación ausentes.")
    modo = meta.get("estado")
    if modo == "error":
        return {"estado": "error"}
    if modo not in ("completada", "parcial", "sin_resultados", "omitida"):
        raise PanelError("Estado de clasificación desconocido.")
    resultado = _json(ruta_local(carpeta, "clasificacion.json"))
    if {k: v for k, v in resultado.items() if k != "resultados"} != meta:
        raise PanelError("El resumen no coincide con la clasificación guardada.")
    relativa = Path("processed") / f"intento_{estado['intentos']}" / "ofertas_clean.csv"
    ofertas, huella = read_csv(ruta_local(carpeta, relativa))
    if (len(ofertas) != total or resultado.get("total_ofertas") != total
            or resultado.get("fuente") != estado["fuente"]
            or resultado.get("archivo_entrada") != relativa.as_posix()
            or resultado.get("sha256_entrada") != huella
            or any(o["fuente"] != estado["fuente"] or fuera_ambito(o) for o in ofertas)):
        raise PanelError("La clasificación no corresponde a la captura.")
    if (modo == "omitida" and resultado.get("modelo") is not None
            or modo != "omitida" and resultado.get("modelo") not in MODELS):
        raise PanelError("Modelo de clasificación no válido.")
    filas = resultado.get("resultados")
    if not isinstance(filas, list) or len(filas) != total:
        raise PanelError("Número de filas de clasificación incorrecto.")
    categorias = (*CRITERIOS, SIN_CLASIFICAR)
    conteos = Counter()
    for i, (oferta, fila) in enumerate(zip(ofertas, filas), 1):
        if (not isinstance(fila, dict) or type(fila.get("fila")) is not int
                or fila["fila"] != i or fila.get("id") != (oferta["id"] or "")
                or fila.get("categoria_profesional") not in categorias
                or type(fila.get("texto_recortado")) is not bool):
            raise PanelError("Fila de clasificación no válida.")
        conteos[fila["categoria_profesional"]] += 1
    recuentos = {c: conteos[c] for c in categorias}
    sin = _entero(resultado.get("sin_clasificar"))
    con = _entero(resultado.get("clasificadas"))
    if (not isinstance(resultado.get("categorias"), dict)
            or any(type(v) is not int for v in resultado["categorias"].values())
            or resultado["categorias"] != recuentos or sin != conteos[SIN_CLASIFICAR]
            or con + sin != total):
        raise PanelError("Recuentos de clasificación incoherentes.")
    esperado = "completada" if sin == 0 else "parcial" if con else "sin_resultados"
    if (modo == "omitida" and con != 0) or (modo != "omitida" and modo != esperado):
        raise PanelError("Estado incompatible con los recuentos.")
    return {**meta, "textos_recortados": sum(f["texto_recortado"] for f in filas)}


def filtrar_competencias(ranking: list[dict], texto: str = "", limite: int = 10) -> list[dict]:
    """Filtra etiquetas sin alterar el porcentaje ni el denominador original."""
    if type(limite) is not int or limite < 1:
        raise PanelError("El límite debe ser positivo.")
    texto = texto.strip().casefold()
    return [row.copy() for row in ranking if texto in row["competencia"].casefold()][:limite]


def csv_competencias(ranking: list[dict]) -> str:
    salida = io.StringIO(newline="")
    writer = csv.DictWriter(salida, fieldnames=("competencia", "ofertas", "porcentaje"))
    writer.writeheader()
    for fila in ranking:
        # Las competencias pertenecen a un diccionario fijo, no a texto de ofertas.
        if fila["competencia"] not in SKILL_ALIASES:
            raise PanelError("Competencia desconocida.")
        writer.writerow({key: fila[key] for key in writer.fieldnames})
    return salida.getvalue()
