"""Pruebas de calidad de datos con registros ficticios y reproducibles."""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from agents.collector import FIELDS, collect_demo, export_csv
from agents.quality import QualityError, clean_offers, process_csv, read_csv

FIXTURE = Path(__file__).parent / "fixtures" / "ofertas_demo.json"
NOW = datetime(2026, 11, 29, tzinfo=timezone.utc)


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.rows = collect_demo(FIXTURE)

    def clean(self, rows):
        return clean_offers(rows, "DEMO_FICTICIO", NOW)

    def test_demo_records_and_missing_salary(self):
        cleaned, report = self.clean(self.rows)
        self.assertEqual(len(cleaned), 3)
        self.assertEqual(cleaned[1]["salario_min"], "")
        self.assertEqual(report["valores_ausentes_en_validos"]["salario_min"], 2)
        self.assertEqual(report["registros_invalidos"], 0)
        self.assertEqual(tuple(cleaned[0]), FIELDS)

    def test_html_and_whitespace(self):
        row = dict(self.rows[0], titulo="  Ingeniero   Python  ", descripcion="<p>Python &amp; SQL</p><p>C++</p><script>NO</script><style>NO</style>", moneda="eur")
        cleaned, report = self.clean([row])
        self.assertEqual(cleaned[0]["descripcion"], "Python & SQL C++")
        self.assertEqual(cleaned[0]["titulo"], "Ingeniero Python")
        self.assertEqual(cleaned[0]["moneda"], "EUR")
        self.assertEqual(report["correcciones"]["descripcion_limpiada"], 1)
        self.assertEqual(row["titulo"], "  Ingeniero   Python  ")

    def test_duplicates_by_id_and_url(self):
        duplicate_id = dict(self.rows[0], url="https://example.invalid/another")
        duplicate_url = dict(self.rows[1], id="other-id", url=self.rows[0]["url"] + "#details")
        unique_query = dict(self.rows[1], id="different-id", url=self.rows[0]["url"] + "?position=2")
        cleaned, report = self.clean([self.rows[0], duplicate_id, duplicate_url, unique_query])
        self.assertEqual(len(cleaned), 2)
        self.assertEqual(report["duplicados_eliminados"], 2)
        self.assertEqual(cleaned[0]["id"], self.rows[0]["id"])

    def test_missing_id_and_company_are_not_invented(self):
        row = dict(self.rows[0], id="", empresa=None)
        cleaned, report = self.clean([row, row])
        self.assertEqual(cleaned[0]["id"], "")
        self.assertEqual(cleaned[0]["empresa"], "")
        self.assertEqual(report["duplicados_eliminados"], 1)

    def test_invalid_records_and_expired(self):
        rows = [dict(self.rows[0], titulo=""), dict(self.rows[0], descripcion="<p> </p>"),
                dict(self.rows[0], url="javascript:alert(1)"),
                dict(self.rows[0], fecha_caducidad="2000-01-01T00:00:00Z"),
                dict(self.rows[0], filtro_ubicacion="US"), self.rows[0]]
        cleaned, report = self.clean(rows)
        self.assertEqual(len(cleaned), 1)
        self.assertEqual(report["registros_invalidos"], 5)
        self.assertEqual(report["motivos_rechazo"]["oferta_caducada"], 1)
        self.assertEqual(report["motivos_rechazo"]["contexto_busqueda_invalido"], 1)
        self.assertEqual(report["registros_entrada"], report["registros_validos"] + report["registros_invalidos"] + report["duplicados_eliminados"])

    def test_salary_and_date_validation(self):
        rows = [dict(self.rows[0], salario_min="NaN", salario_max="-100", fecha_publicacion="mal"),
                dict(self.rows[1], salario_min="50000", salario_max="40000"),
                dict(self.rows[2], fecha_publicacion="2026-01-01T11:00:00+01:00", salario_min="100.50")]
        cleaned, report = self.clean(rows)
        self.assertEqual(cleaned[0]["salario_min"], "")
        self.assertEqual(cleaned[0]["salario_max"], "")
        self.assertEqual(cleaned[0]["fecha_publicacion"], "")
        self.assertEqual(cleaned[1]["salario_min"], "")
        self.assertEqual(cleaned[1]["salario_max"], "")
        self.assertEqual(cleaned[2]["fecha_publicacion"], "2026-01-01T10:00:00+00:00")
        self.assertEqual(cleaned[2]["salario_min"], "100.50")
        self.assertEqual(report["correcciones"]["rango_salarial_invalido"], 1)

    def test_mixed_sources_are_rejected(self):
        with self.assertRaisesRegex(QualityError, "fuentes"):
            self.clean([self.rows[0], dict(self.rows[1], fuente="Himalayas")])
        with self.assertRaises(QualityError):
            clean_offers(self.rows, "Himalayas", NOW)

    def test_csv_and_report_preserve_raw(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw, output, report_path = root / "raw.csv", root / "clean.csv", root / "quality.json"
            export_csv([*self.rows, self.rows[0]], raw)
            original = raw.read_bytes()
            report = process_csv(raw, output, report_path, "DEMO_FICTICIO")
            self.assertEqual(raw.read_bytes(), original)
            self.assertEqual(report["duplicados_eliminados"], 1)
            self.assertEqual(report["registros_validos"], 3)
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)
            self.assertEqual(report["sha256_entrada"], read_csv(raw)[1])
            with output.open(encoding="utf-8", newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 3)

    def test_invalid_schema_missing_and_same_path(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw.csv"
            with self.assertRaisesRegex(QualityError, "No existe"):
                read_csv(raw)
            raw.write_text("titulo,empresa\nPython,Demo\n", encoding="utf-8")
            with self.assertRaisesRegex(QualityError, "esquema"):
                read_csv(raw)
            with self.assertRaisesRegex(QualityError, "diferentes"):
                process_csv(raw, raw, root / "report.json", "DEMO_FICTICIO")

    def test_empty_valid_output_has_header_and_report(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw, out, report_path = root / "raw.csv", root / "clean.csv", root / "quality.json"
            export_csv([dict(self.rows[0], titulo="")], raw)
            report = process_csv(raw, out, report_path, "DEMO_FICTICIO")
            self.assertEqual(report["registros_validos"], 0)
            self.assertEqual(read_csv(out)[0], [])
            self.assertTrue(report_path.exists())


if __name__ == "__main__":
    unittest.main()
