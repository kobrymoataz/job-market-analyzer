"""Validación y limpieza reproducible de las ofertas recopiladas."""

import csv
import hashlib
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit, urlunsplit

from agents.collector import FIELDS
from agents.scope import POLITICA_AMBITO, fuera_ambito, referencia_excluida


class QualityError(Exception):
    """Error controlado durante la validación de datos."""


class _TextParser(HTMLParser):
    """Extrae texto visible sin ejecutar ni conservar código HTML."""

    BLOCKS = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3",
              "h4", "h5", "h6", "section", "article", "tr", "td", "hr"}
    HIDDEN = {"script", "style", "template"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = []

    def handle_starttag(self, tag, attrs):
        if tag in self.HIDDEN:
            self.hidden.append(tag)
        elif not self.hidden and tag in self.BLOCKS:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in self.BLOCKS:
            self.parts.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _space(value: str) -> str:
    return " ".join(value.split())


def _description(value: str) -> str:
    parser = _TextParser()
    parser.feed(value)
    parser.close()
    return _space("".join(parser.parts))


def _date(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        return ""


def _url_key(value: str) -> str:
    """Normaliza únicamente elementos seguros para comparar enlaces."""
    try:
        parsed = urlsplit(value)
        if (parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname
                or parsed.username or parsed.password or any(c.isspace() for c in value)):
            return ""
        # Valida el puerto sin cambiar la ruta ni los parámetros de consulta.
        _ = parsed.port
        return urlunsplit((parsed.scheme.lower(), parsed.netloc.lower(),
                           parsed.path or "/", parsed.query, ""))
    except ValueError:
        return ""


def _salary(value: str) -> str:
    if not value:
        return ""
    # Evita cantidades ambiguas, exponenciales o fuera de un formato decimal simple.
    if not re.fullmatch(r"[+]?[0-9]{1,15}(?:\.[0-9]{1,8})?", value):
        return ""
    try:
        amount = Decimal(value)
        if not amount.is_finite() or amount < 0:
            return ""
        return format(amount, "f")
    except InvalidOperation:
        return ""


def read_csv(path: Path) -> tuple[list[dict], str]:
    """Lee una captura UTF-8 y calcula su huella sin modificarla."""
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        if (reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS)
                or set(reader.fieldnames) != set(FIELDS)):
            raise QualityError("El CSV no tiene el esquema de recopilación esperado. Ejecuta collect de nuevo.")
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise QualityError("El CSV contiene una fila con un número incorrecto de columnas.")
            rows.append(row)
        return rows, hashlib.sha256(raw).hexdigest()
    except FileNotFoundError:
        raise QualityError(f"No existe {path}. Ejecuta primero el comando collect correspondiente.") from None
    except (UnicodeError, csv.Error) as exc:
        raise QualityError("No se pudo interpretar el CSV de entrada como UTF-8 válido.") from exc


def clean_offers(rows: list[dict], expected_source: str,
                 now: datetime | None = None) -> tuple[list[dict], dict]:
    """Normaliza registros, descarta inválidos y conserva la primera oferta válida de cada duplicado."""
    if expected_source not in {"Himalayas", "DEMO_FICTICIO"}:
        raise QualityError("Fuente no admitida.")
    if any(_space(str(row.get("fuente") or "")) != expected_source for row in rows):
        raise QualityError("La captura contiene fuentes distintas de la esperada. No mezcles datos reales y de demostración.")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("La fecha de referencia debe incluir zona horaria.")
    now = now.astimezone(timezone.utc)
    cleaned = []
    ids, urls = set(), set()
    rejected, corrections, missing = Counter(), Counter(), Counter()
    duplicates = 0
    for original in rows:
        row = {field: _space(str(original.get(field) if original.get(field) is not None else ""))
               for field in FIELDS}
        row["descripcion"] = _description(str(original.get("descripcion") or ""))
        if fuera_ambito(original) or fuera_ambito(row):
            rejected["fuera_ambito_geografico"] += 1
            continue
        if row["descripcion"] != str(original.get("descripcion") or ""):
            corrections["descripcion_limpiada"] += 1
        row["pais"] = row["pais"].upper()
        row["filtro_ubicacion"] = row["filtro_ubicacion"].upper()
        row["moneda"] = row["moneda"].upper()
        url = _url_key(row["url"])
        if not row["titulo"] or not row["descripcion"] or not url:
            rejected["titulo_descripcion_o_url_invalidos"] += 1
            continue
        if row["pais"] != "ES" or row["filtro_ubicacion"] != "ES":
            rejected["contexto_busqueda_invalido"] += 1
            continue
        for field in ("fecha_publicacion", "fecha_recopilacion", "fecha_caducidad"):
            if row[field]:
                valid = _date(row[field])
                if not valid:
                    corrections[f"{field}_invalida"] += 1
                row[field] = valid
        if row["fecha_caducidad"] and datetime.fromisoformat(row["fecha_caducidad"]) <= now:
            rejected["oferta_caducada"] += 1
            continue
        for field in ("salario_min", "salario_max"):
            if row[field]:
                valid = _salary(row[field])
                if not valid:
                    corrections[f"{field}_invalido"] += 1
                row[field] = valid
        if row["salario_min"] and row["salario_max"]:
            if Decimal(row["salario_min"]) > Decimal(row["salario_max"]):
                row["salario_min"] = row["salario_max"] = ""
                corrections["rango_salarial_invalido"] += 1
        if (row["id"] and row["id"] in ids) or url in urls:
            duplicates += 1
            continue
        if row["id"]:
            ids.add(row["id"])
        urls.add(url)
        # Los datos ausentes se mantienen vacíos; no se inventan salarios o empresas.
        for field in FIELDS:
            if not row[field]:
                missing[field] += 1
        cleaned.append(row)
    report = {
        "fuente": expected_source,
        "politica_ambito": POLITICA_AMBITO,
        "fecha_validacion_utc": now.isoformat(),
        "registros_entrada": len(rows),
        "registros_validos": len(cleaned),
        "duplicados_eliminados": duplicates,
        "registros_invalidos": sum(rejected.values()),
        "motivos_rechazo": dict(sorted(rejected.items())),
        "correcciones": dict(sorted(corrections.items())),
        "valores_ausentes_en_validos": {field: missing[field] for field in FIELDS},
        "consultas": sorted({str(row.get("consulta") or "").strip() for row in rows
                             if not referencia_excluida(str(row.get("consulta") or ""))} - {""}),
        "nota": "Captura local, no garantiza que todas las ofertas sigan vigentes. "
                "No se imputan salarios ni se convierten monedas. Correcciones contadas antes de deduplicar.",
    }
    return cleaned, report


def _write_atomic(path: Path, writer) -> None:
    """Escribe cada archivo en un temporal y lo sustituye al terminar."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", delete=False,
                                dir=path.parent, suffix=".tmp") as file:
            temporary = Path(file.name)
            writer(file)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def process_csv(input_path: Path, output_path: Path, report_path: Path,
                expected_source: str) -> dict:
    """Genera una captura procesada y su informe local sin sobrescribir la original."""
    if len({path.resolve() for path in (input_path, output_path, report_path)}) != 3:
        raise QualityError("La entrada, la salida y el informe deben ser archivos diferentes.")
    rows, digest = read_csv(input_path)
    cleaned, report = clean_offers(rows, expected_source)
    report.update({"archivo_entrada": input_path.name, "sha256_entrada": digest,
                   "archivo_salida": output_path.name})

    def write_csv(file):
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(cleaned)

    _write_atomic(output_path, write_csv)
    _write_atomic(report_path, lambda file: json.dump(report, file, ensure_ascii=False, indent=2))
    return report
