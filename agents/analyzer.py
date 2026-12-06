"""Análisis reproducible de competencias y características de ofertas limpias."""

import csv
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from agents.quality import QualityError, _url_key, _write_atomic, read_csv
from agents.scope import fuera_ambito


class AnalysisError(Exception):
    """Error controlado durante el análisis."""


# Diccionario explícito: los nombres ambiguos (C, R y Go sin contexto) se omiten.
# Los alias de una misma tecnología cuentan una sola vez por oferta.
SKILL_ALIASES = {
    "Python": ("python", "python3"),
    "Java": ("java",),
    "JavaScript": ("javascript",),
    "TypeScript": ("typescript",),
    "C++": ("c++", "cpp"),
    "C#": ("c#", "csharp"),
    ".NET": (".net", "dotnet", "asp.net"),
    "Go": ("golang", "go language", "go programming"),
    "Rust": ("rust",),
    "PHP": ("php",),
    "Ruby": ("ruby",),
    "Kotlin": ("kotlin",),
    "Swift": ("swift",),
    "Scala": ("scala",),
    "SQL": ("sql",),
    "PostgreSQL": ("postgresql", "postgres"),
    "MySQL": ("mysql",),
    "MongoDB": ("mongodb", "mongo db"),
    "Redis": ("redis",),
    "React": ("react", "react.js", "reactjs"),
    "Angular": ("angular", "angularjs"),
    "Vue.js": ("vue.js", "vuejs", "vue"),
    "Node.js": ("node.js", "nodejs", "node js"),
    "Next.js": ("next.js", "nextjs"),
    "Django": ("django",),
    "FastAPI": ("fastapi", "fast api"),
    "Flask": ("flask",),
    "Spring Boot": ("spring boot",),
    "HTML": ("html", "html5"),
    "CSS": ("css", "css3"),
    "Git": ("git",),
    "GitHub": ("github",),
    "Docker": ("docker",),
    "Kubernetes": ("kubernetes", "k8s"),
    "Linux": ("linux",),
    "Terraform": ("terraform",),
    "AWS": ("aws", "amazon web services"),
    "Azure": ("azure", "microsoft azure"),
    "GCP": ("gcp", "google cloud platform", "google cloud"),
    "CI/CD": ("ci/cd", "continuous integration", "continuous delivery"),
    "ETL": ("etl",),
    "Apache Spark": ("apache spark", "pyspark"),
    "Airflow": ("airflow",),
    "Pandas": ("pandas",),
    "Machine Learning": ("machine learning", "aprendizaje automático"),
    "Deep Learning": ("deep learning", "aprendizaje profundo"),
    "LLM": ("llm", "llms", "large language model", "large language models"),
    "LangChain": ("langchain",),
    "LangGraph": ("langgraph",),
    "RAG": ("retrieval augmented generation", "retrieval-augmented generation", "rag"),
    "PyTorch": ("pytorch",),
    "TensorFlow": ("tensorflow",),
    "scikit-learn": ("scikit-learn", "sklearn"),
}

# Los límites impiden encontrar Java en JavaScript, SQL en PostgreSQL o Git en GitHub.
_PATTERNS = {
    skill: re.compile(r"(?<!\w)(?:" + "|".join(re.escape(alias) for alias in aliases)
                      + r")(?!\w)", re.IGNORECASE)
    for skill, aliases in SKILL_ALIASES.items()
}


def extract_skills(text: str) -> set[str]:
    """Detecta menciones de competencias por coincidencias de palabras y alias."""
    return {skill for skill, pattern in _PATTERNS.items() if pattern.search(text)}


def _percentage(count: int, total: int) -> float:
    return round(100 * count / total, 2) if total else 0.0


def _ranking(counts: Counter, total: int, label: str) -> list[dict]:
    """Orden estable: frecuencia descendente y nombre como desempate."""
    return [{label: name, "ofertas": count, "porcentaje": _percentage(count, total)}
            for name, count in sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold(), item[0]))]


def _distribution(rows: list[dict], field: str, multiple: bool = False) -> list[dict]:
    counts = Counter()
    names = {}
    for row in rows:
        raw = row[field].split("|") if multiple else [row[field]]
        values = {" ".join(value.split()) for value in raw if value.strip()}
        # Una categoría repetida o con diferencias de mayúsculas cuenta solo una vez.
        keys = set()
        for value in sorted(values):
            key = value.casefold()
            names.setdefault(key, value)
            keys.add(key)
        counts.update(keys)
    return _ranking(Counter({names[key]: count for key, count in counts.items()}), len(rows), "nombre")


def analyze_offers(rows: list[dict], expected_source: str) -> dict:
    """Calcula estadísticas de la muestra; no inventa valores ni usa un LLM."""
    if expected_source not in {"Himalayas", "DEMO_FICTICIO"}:
        raise AnalysisError("Fuente no admitida.")
    if not rows:
        raise AnalysisError("No hay ofertas limpias para analizar. Ejecuta collect y clean primero.")
    if any(row["fuente"] != expected_source for row in rows):
        raise AnalysisError("La captura no corresponde a la fuente esperada. No mezcles datos reales y demo.")
    ids, urls = set(), set()
    skills = Counter()
    with_skills = 0
    for row in rows:
        if fuera_ambito(row):
            raise AnalysisError("Captura fuera del ámbito actual. Ejecuta clean de nuevo.")
        url = _url_key(row["url"])
        if (not row["titulo"].strip() or not row["descripcion"].strip() or not url
                or row["pais"] != "ES" or row["filtro_ubicacion"] != "ES"):
            raise AnalysisError("Se encontraron registros incompatibles. Ejecuta clean de nuevo.")
        if (row["id"] and row["id"] in ids) or url in urls:
            raise AnalysisError("Se encontraron duplicados. Ejecuta clean de nuevo.")
        if row["id"]:
            ids.add(row["id"])
        urls.add(url)
        mentions = extract_skills(row["titulo"] + " " + row["descripcion"])
        skills.update(mentions)
        with_skills += bool(mentions)
    total = len(rows)
    companies = {" ".join(row["empresa"].split()).casefold() for row in rows if row["empresa"].strip()}
    with_salary = sum(bool(row["salario_min"] or row["salario_max"]) for row in rows)
    missing = {field: sum(not row[field].strip() for row in rows)
               for field in ("empresa", "categoria", "tipo_contrato", "seniority", "fecha_publicacion", "fecha_caducidad")}
    return {
        "fuente": expected_source,
        "url_fuente": "https://himalayas.app/" if expected_source == "Himalayas" else None,
        "ambito": "Ofertas remotas accesibles desde España con filtro geográfico adicional; no representa todo el mercado laboral español.",
        "consultas": sorted({row["consulta"] for row in rows if row["consulta"]}),
        "fechas_recopilacion_utc": sorted({row["fecha_recopilacion"] for row in rows if row["fecha_recopilacion"]}),
        "resumen": {
            "total_ofertas": total,
            "empresas_distintas_conocidas": len(companies),
            "ofertas_con_competencias_detectadas": with_skills,
            "ofertas_sin_competencias_detectadas": total - with_skills,
            "cobertura_competencias_porcentaje": _percentage(with_skills, total),
            "competencias_distintas_detectadas": len(skills),
            "ofertas_con_salario_informado": with_salary,
            "ofertas_sin_salario_informado": total - with_salary,
        },
        "competencias": _ranking(skills, total, "competencia"),
        "categorias": _distribution(rows, "categoria", multiple=True),
        "tipos_contrato": _distribution(rows, "tipo_contrato"),
        "seniority": _distribution(rows, "seniority", multiple=True),
        "valores_ausentes": missing,
        "metodologia": {
            "version_diccionario": "1.0",
            "competencias_en_diccionario": len(SKILL_ALIASES),
            "campos_analizados": ["titulo", "descripcion"],
            "unidad_recuento": "Número de ofertas distintas que mencionan la competencia al menos una vez.",
            "denominador_porcentajes": total,
            "limitaciones": [
                "Las menciones pueden ser requisitos, preferencias o contexto; no equivalen siempre a competencias obligatorias.",
                "El diccionario no cubre todas las tecnologías ni elimina todos los términos ambiguos.",
                "Las categorías, niveles y competencias pueden coexistir; sus porcentajes pueden sumar más de 100.",
                "Los salarios pueden tener monedas y periodos distintos; solo se calcula su disponibilidad.",
                "La muestra depende de las consultas, la captura y la exclusión geográfica adicional. No garantiza vigencia actual ni representatividad nacional.",
            ],
        },
    }


def analyze_csv(input_path: Path, report_path: Path, skills_path: Path, expected_source: str) -> dict:
    """Lee datos procesados y exporta estadísticas JSON y ranking CSV localmente."""
    if len({path.resolve() for path in (input_path, report_path, skills_path)}) != 3:
        raise AnalysisError("La entrada y los dos archivos de salida deben ser distintos.")
    try:
        rows, digest = read_csv(input_path)
    except QualityError as exc:
        raise AnalysisError(f"No se puede leer la captura limpia. Ejecuta clean primero. {exc}") from exc
    report = analyze_offers(rows, expected_source)
    report.update({"archivo_entrada": input_path.name, "sha256_entrada": digest,
                   "fecha_analisis_utc": datetime.now(timezone.utc).isoformat()})

    def write_skills(file):
        writer = csv.DictWriter(file, fieldnames=("competencia", "ofertas", "porcentaje"))
        writer.writeheader()
        writer.writerows(report["competencias"])

    _write_atomic(skills_path, write_skills)
    _write_atomic(report_path, lambda file: json.dump(report, file, ensure_ascii=False, indent=2))
    return report
