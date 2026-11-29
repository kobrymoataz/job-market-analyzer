"""Pruebas del análisis determinista y de sus archivos de salida."""

import csv
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agents.analyzer import AnalysisError, analyze_csv, analyze_offers, extract_skills
from agents.collector import collect_demo, export_csv
from agents.quality import clean_offers, process_csv

FIXTURE = Path(__file__).parent / "fixtures" / "ofertas_demo.json"


class AnalyzerTests(unittest.TestCase):
    def setUp(self):
        self.rows, _ = clean_offers(collect_demo(FIXTURE), "DEMO_FICTICIO")

    def test_exact_demo_statistics(self):
        report = analyze_offers(self.rows, "DEMO_FICTICIO")
        self.assertEqual(report["resumen"], {
            "total_ofertas": 3, "empresas_distintas_conocidas": 3,
            "ofertas_con_competencias_detectadas": 3,
            "ofertas_sin_competencias_detectadas": 0,
            "cobertura_competencias_porcentaje": 100.0,
            "competencias_distintas_detectadas": 7,
            "ofertas_con_salario_informado": 1,
            "ofertas_sin_salario_informado": 2,
        })
        self.assertEqual(report["competencias"][0],
                         {"competencia": "Python", "ofertas": 2, "porcentaje": 66.67})
        self.assertEqual({row["competencia"] for row in report["competencias"]},
                         {"Python", "SQL", "Docker", "ETL", "PostgreSQL", "JavaScript", "React"})
        self.assertEqual(report["categorias"][0],
                         {"nombre": "Engineering", "ofertas": 2, "porcentaje": 66.67})

    def test_aliases_and_word_boundaries(self):
        self.assertEqual(extract_skills("JavaScript PostgreSQL GitHub Node.js React.js"),
                         {"JavaScript", "PostgreSQL", "GitHub", "Node.js", "React"})
        self.assertEqual(extract_skills("C++, C#, .NET, DOTNET, k8s, AWS, Python3"),
                         {"C++", "C#", ".NET", "Kubernetes", "AWS", "Python"})
        self.assertEqual(extract_skills("Please go to the right place; C, R; javaScripted"), set())

    def test_count_once_per_offer(self):
        self.rows[0]["descripcion"] = "Python PYTHON Python3 Docker docker"
        report = analyze_offers(self.rows, "DEMO_FICTICIO")
        counts = {row["competencia"]: row["ofertas"] for row in report["competencias"]}
        self.assertEqual(counts["Python"], 2)
        self.assertEqual(counts["Docker"], 1)

    def test_missing_values_and_multiple_categories(self):
        self.rows[0]["empresa"] = "empresa demo 2"
        self.rows[2]["empresa"] = ""
        self.rows[0]["categoria"] = "Engineering | engineering | Data"
        self.rows[2]["seniority"] = ""
        report = analyze_offers(self.rows, "DEMO_FICTICIO")
        self.assertEqual(report["resumen"]["empresas_distintas_conocidas"], 1)
        self.assertEqual(report["valores_ausentes"]["empresa"], 1)
        self.assertEqual(report["valores_ausentes"]["seniority"], 1)
        categories = {row["nombre"]: row["ofertas"] for row in report["categorias"]}
        self.assertEqual(categories, {"Data": 2, "Engineering": 2})

    def test_no_detected_skills(self):
        for row in self.rows:
            row["titulo"] = "Oferta técnica"
            row["descripcion"] = "Descripción sin coincidencias."
        report = analyze_offers(self.rows, "DEMO_FICTICIO")
        self.assertEqual(report["competencias"], [])
        self.assertEqual(report["resumen"]["ofertas_sin_competencias_detectadas"], 3)

    def test_reject_empty_and_mixed_sources(self):
        with self.assertRaises(AnalysisError):
            analyze_offers([], "DEMO_FICTICIO")
        with self.assertRaises(AnalysisError):
            analyze_offers(self.rows, "Himalayas")
        self.rows[0]["fuente"] = "Himalayas"
        with self.assertRaises(AnalysisError):
            analyze_offers(self.rows, "DEMO_FICTICIO")

    def test_reject_duplicates_and_invalid_context(self):
        with self.assertRaises(AnalysisError):
            analyze_offers(self.rows + [self.rows[0]], "DEMO_FICTICIO")
        self.rows[0]["pais"] = "US"
        with self.assertRaises(AnalysisError):
            analyze_offers(self.rows, "DEMO_FICTICIO")

    def test_csv_and_json_exports_preserve_input(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw, clean = root / "raw.csv", root / "clean.csv"
            export_csv(collect_demo(FIXTURE), raw)
            process_csv(raw, clean, root / "calidad.json", "DEMO_FICTICIO")
            original = clean.read_bytes()
            report_path, skills_path = root / "analisis.json", root / "competencias.csv"
            report = analyze_csv(clean, report_path, skills_path, "DEMO_FICTICIO")
            self.assertEqual(clean.read_bytes(), original)
            self.assertEqual(report["sha256_entrada"], hashlib.sha256(original).hexdigest())
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)
            with skills_path.open(encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows[0], {"competencia": "Python", "ofertas": "2", "porcentaje": "66.67"})

    def test_invalid_csv_and_conflicting_paths(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "clean.csv"
            report, skills = root / "report.json", root / "skills.csv"
            with self.assertRaises(AnalysisError):
                analyze_csv(input_path, report, skills, "DEMO_FICTICIO")
            input_path.write_text("incorrecto\n", encoding="utf-8")
            with self.assertRaises(AnalysisError):
                analyze_csv(input_path, report, skills, "DEMO_FICTICIO")
            with self.assertRaises(AnalysisError):
                analyze_csv(input_path, input_path, skills, "DEMO_FICTICIO")
            self.assertFalse(report.exists())
            self.assertFalse(skills.exists())


if __name__ == "__main__":
    unittest.main()
