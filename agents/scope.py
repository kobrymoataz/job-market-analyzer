"""Política de alcance geográfico de las ofertas; no modifica el texto fuente."""

import html
import re
import unicodedata
from urllib.parse import unquote, urlsplit

POLITICA_AMBITO = "es-exclusion-il-v1"
PAISES_EXCLUIDOS = frozenset({"IL", "ISR"})

# Nombres explícitos del país (no se buscan nacionalidades de personas).
# Los códigos de dos/tres letras solo se interpretan en campos geográficos.
_NOMBRE = re.compile(r"(?<!\w)(?:israel|اسرا[ىي]يل|اسراييل|اسرائيل|ישראל)(?!\w)")
_CAMPO_GEOGRAFICO = {"restricciones_pais", "pais", "filtro_ubicacion", "ubicacion", "locationrestrictions", "country", "countries", "countrycode", "alpha2", "alpha3", "location", "country_code"}


def _normalizar(texto: str) -> str:
    texto = html.unescape(unquote(texto))
    # Detecta referencias partidas por etiquetas HTML, además del texto normal.
    texto = re.sub(r"</?(?:p|div|li|br|h[1-6]|section|article|td|tr|hr)\b[^>]*>", " ", texto, flags=re.I)
    texto = re.sub(r"<[^>]*>", "", texto)
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c) and c not in "\u0640\u200b\u200c\u200d\ufeff")


def referencia_excluida(texto: str, *, geografico: bool = False) -> bool:
    normal = _normalizar(texto)
    if _NOMBRE.search(normal):
        return True
    if geografico and any(p.strip().upper() in PAISES_EXCLUIDOS
                          for p in re.split(r"[,|;/\s]+", normal)):
        return True
    # Un dominio nacional explícito en un enlace de una oferta.
    if texto.startswith(("https://", "http://")):
        try:
            if (urlsplit(texto).hostname or "").lower().rstrip(".").endswith(".il"):
                return True
        except ValueError:
            pass
    return False


def fuera_ambito(value, *, geografico: bool = False) -> bool:
    """Detecta nombres en texto y códigos de país en campos de ubicación."""
    if isinstance(value, str):
        return referencia_excluida(value, geografico=geografico)
    if isinstance(value, dict):
        return any(fuera_ambito(v, geografico=geografico or str(k).casefold() in _CAMPO_GEOGRAFICO)
                   for k, v in value.items() if k not in {"id", "guid"})
    if isinstance(value, (list, tuple)):
        return any(fuera_ambito(v, geografico=geografico) for v in value)
    return False
