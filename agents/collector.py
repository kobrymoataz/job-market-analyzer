"""Recopilación de ofertas remotas mediante la API pública de Himalayas."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep

import requests

from agents.scope import fuera_ambito, referencia_excluida

API_URL = "https://himalayas.app/jobs/api/search"
KEYWORDS = "software engineer"
COUNTRY = "ES"
FIELDS = (
    "id", "titulo", "empresa", "ubicacion", "descripcion", "url",
    "fecha_publicacion", "categoria", "tipo_contrato", "jornada",
    "salario_min", "salario_max", "salario_estimado", "pais", "fuente",
    "fecha_recopilacion", "consulta", "filtro_ubicacion", "pagina",
    "moneda", "periodo_salario", "restricciones_pais", "fecha_caducidad",
    "seniority", "modalidad", "restricciones_horarias",
)


class CollectionError(Exception):
    """Error controlado durante la recopilación."""


def _parse_results(payload: object) -> list[dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("jobs"), list):
        raise CollectionError("La respuesta no contiene una lista de ofertas válida.")
    if not all(isinstance(item, dict) for item in payload["jobs"]):
        raise CollectionError("La respuesta contiene registros con un formato inesperado.")
    return payload["jobs"]


def _date(value: object) -> str:
    """Admite fechas ISO 8601 y timestamps Unix en segundos o milisegundos."""
    try:
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            seconds = value / 1000 if abs(value) >= 100_000_000_000 else value
            return datetime.fromtimestamp(seconds, tz=timezone.utc).isoformat()
        if isinstance(value, str) and value.strip():
            date = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            return date.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError, OSError):
        pass
    return ""


def _join(value: object) -> str:
    if isinstance(value, list):
        return " | ".join(str(item) for item in value if isinstance(item, str))
    return value if isinstance(value, str) else ""


def _countries(value: object) -> str:
    if not isinstance(value, list):
        return ""
    if not value:
        return "Worldwide"
    return " | ".join(str(item.get("alpha2") or item.get("name") or "")
                      if isinstance(item, dict) else str(item) for item in value)


def _map_offer(offer: dict, source: str, collected_at: str, keywords: str,
               page: int) -> dict:
    """Conserva datos de la fuente y registra el país de búsqueda, no de la empresa."""
    return {
        "id": offer.get("guid", ""),
        "titulo": offer.get("title", ""),
        "empresa": offer.get("companyName", ""),
        "ubicacion": "Remoto (búsqueda desde España)",
        "descripcion": offer.get("description") or offer.get("excerpt", ""),
        "url": offer.get("applicationLink", ""),
        "fecha_publicacion": _date(offer.get("pubDate")),
        "categoria": _join(offer.get("categories")),
        "tipo_contrato": offer.get("employmentType", ""),
        "jornada": "",
        "salario_min": offer.get("minSalary"),
        "salario_max": offer.get("maxSalary"),
        "salario_estimado": "",
        "pais": COUNTRY,
        "fuente": source,
        "fecha_recopilacion": collected_at,
        "consulta": keywords,
        "filtro_ubicacion": COUNTRY,
        "pagina": page,
        "moneda": offer.get("currency", ""),
        "periodo_salario": offer.get("salaryPeriod", ""),
        "restricciones_pais": _countries(offer.get("locationRestrictions")),
        "fecha_caducidad": _date(offer.get("expiryDate")),
        "seniority": _join(offer.get("seniority")),
        "modalidad": "Remoto",
        "restricciones_horarias": _join(offer.get("timezoneRestrictions")),
    }


def collect_offers(keywords: str = KEYWORDS, pages: int = 2,
                   per_page: int = 20, *, estadisticas: dict | None = None) -> list[dict]:
    """Consulta hasta cinco páginas públicas; no requiere cuenta ni clave."""
    if not 1 <= pages <= 5 or not 1 <= per_page <= 20:
        raise CollectionError("Páginas: 1 a 5. Resultados guardados por página: 1 a 20.")
    if not keywords.strip():
        raise CollectionError("La búsqueda debe contener al menos una palabra clave.")
    if referencia_excluida(keywords):
        raise CollectionError("Consulta fuera del ámbito geográfico configurado.")
    collected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    offers = []
    descartadas = revisadas = 0
    with requests.Session() as session:
        for page in range(1, pages + 1):
            try:
                response = session.get(
                    API_URL,
                    params={"country": COUNTRY, "q": keywords.strip(), "sort": "recent", "page": page},
                    headers={"Accept": "application/json", "User-Agent": "JobMarketAnalyzer/0.10.0 (academic project)"},
                    timeout=20,
                )
            except requests.RequestException:
                raise CollectionError("No se pudo conectar con Himalayas. Revisa la conexión.") from None
            if response.status_code == 429:
                raise CollectionError("Límite de peticiones alcanzado. Espera antes de volver a consultar.")
            if response.status_code != 200:
                raise CollectionError(f"Himalayas devolvió un error HTTP {response.status_code}.")
            try:
                payload = response.json()
            except ValueError:
                raise CollectionError("Himalayas no devolvió un JSON válido.") from None
            results = _parse_results(payload)
            if not results:
                break
            for item in results[:per_page]:
                revisadas += 1
                if fuera_ambito(item):
                    descartadas += 1
                    continue
                row = _map_offer(item, "Himalayas", collected_at, keywords.strip(), page)
                expiry = row["fecha_caducidad"]
                if expiry and datetime.fromisoformat(expiry) <= datetime.now(timezone.utc):
                    continue
                offers.append(row)
            if page < pages:
                sleep(1)
    if estadisticas is not None:
        estadisticas.update(revisadas=revisadas, descartadas_ambito=descartadas)
    return offers


def collect_demo(fixture: Path) -> list[dict]:
    """Carga datos ficticios para pruebas sin conexión."""
    try:
        payload = json.loads(fixture.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise CollectionError("No se pudo leer el archivo de demostración.") from None
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return [_map_offer(item, "DEMO_FICTICIO", timestamp, "demo", 1)
            for item in _parse_results(payload) if not fuera_ambito(item)]


def export_csv(offers: list[dict], output: Path) -> int:
    """Guarda una captura CSV de forma atómica si existen resultados."""
    if not offers:
        raise CollectionError("No se encontraron ofertas vigentes dentro del ámbito. No se ha modificado el archivo anterior.")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", delete=False,
                                dir=output.parent, suffix=".tmp") as file:
            temporary = Path(file.name)
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(offers)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return len(offers)
