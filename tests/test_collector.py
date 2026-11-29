"""Pruebas reproducibles del recolector sin consumir la API pública."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import requests

from agents.collector import (
    API_URL, FIELDS, CollectionError, collect_demo, collect_offers, export_csv,
)

FIXTURE = Path(__file__).parent / "fixtures" / "ofertas_demo.json"


def response(payload=None, status=200):
    result = Mock(status_code=status)
    result.json.return_value = payload
    return result


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.jobs = json.loads(FIXTURE.read_text(encoding="utf-8"))["jobs"]

    def test_demo_fields_and_source(self):
        records = collect_demo(FIXTURE)
        self.assertEqual(len(records), 3)
        self.assertEqual(tuple(records[0]), FIELDS)
        self.assertEqual(records[0]["empresa"], "Empresa Demo 1")
        self.assertIsNone(records[1]["salario_min"])
        self.assertEqual(records[1]["restricciones_pais"], "Worldwide")
        self.assertTrue(all(row["fuente"] == "DEMO_FICTICIO" for row in records))

    def test_csv_export(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "raw" / "ofertas_demo.csv"
            self.assertEqual(export_csv(collect_demo(FIXTURE), path), 3)
            with path.open(encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                self.assertEqual(tuple(reader.fieldnames), FIELDS)
                self.assertEqual(len(list(reader)), 3)
            with self.assertRaises(CollectionError):
                export_csv([], path)
            self.assertTrue(path.exists())

    @patch("agents.collector.sleep")
    @patch("agents.collector.requests.Session")
    def test_pages_without_credentials(self, session, pause):
        get = session.return_value.__enter__.return_value.get
        get.side_effect = [response({"jobs":self.jobs[:1]}), response({"jobs":self.jobs[1:]})]
        records = collect_offers("Python", pages=2)
        self.assertEqual(len(records), 3)
        self.assertEqual(records[-1]["pagina"], 2)
        self.assertTrue(all(r["fuente"] == "Himalayas" for r in records))
        self.assertEqual(get.call_args_list[0].args[0], API_URL)
        self.assertEqual(get.call_args_list[0].kwargs["params"],
                         {"country":"ES", "q":"Python", "sort":"recent", "page":1})
        self.assertEqual(get.call_args_list[1].kwargs["params"]["page"], 2)
        pause.assert_called_once_with(1)

    @patch("agents.collector.requests.Session")
    def test_local_page_limit_and_expired(self, session):
        self.jobs[0]["expiryDate"] = "2000-01-01T00:00:00Z"
        session.return_value.__enter__.return_value.get.return_value = response({"jobs":self.jobs})
        records = collect_offers(pages=1, per_page=2)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "demo-2")

    @patch("agents.collector.requests.Session")
    def test_timestamp_milliseconds(self, session):
        self.jobs[0]["pubDate"] = 1704067200000
        session.return_value.__enter__.return_value.get.return_value = response({"jobs":self.jobs[:1]})
        self.assertEqual(collect_offers(pages=1)[0]["fecha_publicacion"], "2024-01-01T00:00:00+00:00")

    @patch("agents.collector.requests.Session")
    def test_empty_page(self, session):
        get = session.return_value.__enter__.return_value.get
        get.return_value = response({"jobs":[]})
        self.assertEqual(collect_offers(pages=5), [])
        get.assert_called_once()

    @patch("agents.collector.requests.Session")
    def test_rate_limit(self, session):
        session.return_value.__enter__.return_value.get.return_value = response(status=429)
        with self.assertRaisesRegex(CollectionError, "Límite"):
            collect_offers()

    @patch("agents.collector.requests.Session")
    def test_http_and_connection_errors(self, session):
        get = session.return_value.__enter__.return_value.get
        get.return_value = response(status=503)
        with self.assertRaisesRegex(CollectionError, "503"):
            collect_offers()
        get.side_effect = requests.ConnectionError()
        with self.assertRaisesRegex(CollectionError, "conectar"):
            collect_offers()

    @patch("agents.collector.requests.Session")
    def test_invalid_payload(self, session):
        get = session.return_value.__enter__.return_value.get
        get.return_value = response({"jobs":"invalid"})
        with self.assertRaisesRegex(CollectionError, "lista"):
            collect_offers()
        get.return_value.json.side_effect = ValueError()
        with self.assertRaisesRegex(CollectionError, "JSON"):
            collect_offers()

    def test_invalid_parameters(self):
        for kwargs in ({"pages":0},{"per_page":21},{"keywords":" "}):
            with self.assertRaises(CollectionError):
                collect_offers(**kwargs)


if __name__ == "__main__":
    unittest.main()
