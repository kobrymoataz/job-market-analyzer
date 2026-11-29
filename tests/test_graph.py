"""Pruebas de decisiones, integración LangGraph y gestión de fallos."""

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agents.collector import CollectionError, collect_demo, export_csv
from graph import (ROOT, calidad, analizador, reporter, recolector, ejecutar_flujo)

FIXTURE = ROOT / "tests" / "fixtures" / "ofertas_demo.json"
HAS_GRAPH = importlib.util.find_spec("langgraph") is not None


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = {"demo": True, "reutilizar": False, "sin_ia": True,
                      "modelo": "llama3.2:3b", "keywords": "software engineer",
                      "pages": 1, "per_page": 20, "directorio": str(self.root / "run"),
                      "raw_dir": str(self.root / "raw"), "fixture": str(FIXTURE),
                      "fuente": "DEMO_FICTICIO", "intentos": 0, "eventos": []}

    def aplicar(self, nodo):
        self.state.update(nodo(self.state))

    def test_nodes_demo(self):
        for nodo, siguiente in ((recolector, "calidad"), (calidad, "analizador"),
                                (analizador, "reporter"), (reporter, "fin")):
            self.aplicar(nodo)
            self.assertEqual(self.state["siguiente"], siguiente)
        self.assertEqual(self.state["estado"], "completado")
        self.assertEqual(self.state["analisis"]["resumen"]["total_ofertas"], 3)
        self.assertEqual(len(self.state["eventos"]), 4)
        self.assertTrue((self.root / "run" / "informe.md").is_file())

    def test_reuse_preserves_capture(self):
        self.state["reutilizar"] = True
        origen = self.root / "raw" / "ofertas_demo.csv"
        export_csv(collect_demo(FIXTURE), origen)
        inicial = origen.read_bytes()
        with patch("graph.collect_demo", side_effect=AssertionError("No debe recopilar")):
            self.aplicar(recolector)
        self.assertEqual(Path(self.state["ruta_raw"]).read_bytes(), inicial)
        self.assertEqual(origen.read_bytes(), inicial)

    def test_quality_retry_is_bounded(self):
        self.state.update(demo=False, fuente="Himalayas", intentos=1, ruta_raw="invalid.csv")
        with patch("graph.process_csv", return_value={"registros_validos": 0}):
            self.aplicar(calidad)
            self.assertEqual(self.state["siguiente"], "recolector")
            self.state["intentos"] = 2
            self.aplicar(calidad)
            self.assertEqual(self.state["estado"], "error")
            self.assertEqual(self.state["siguiente"], "fin")

    def test_no_retry_for_demo_or_reuse(self):
        for demo, reutilizar in ((True, False), (False, True)):
            self.state.update(demo=demo, reutilizar=reutilizar, intentos=1, ruta_raw="invalid.csv")
            with patch("graph.process_csv", return_value={"registros_validos": 0}):
                self.aplicar(calidad)
            self.assertEqual(self.state["siguiente"], "fin")

    def test_network_failure_stops(self):
        self.state.update(demo=False, fuente="Himalayas")
        with patch("graph.collect_offers", side_effect=CollectionError("Límite de peticiones")):
            self.aplicar(recolector)
        self.assertEqual(self.state["estado"], "error")
        self.assertEqual(self.state["siguiente"], "fin")
        self.assertEqual(self.state["intentos"], 1)


@unittest.skipUnless(HAS_GRAPH, "Instala langgraph para las pruebas de integración")
class IntegrationTests(unittest.TestCase):
    def test_complete_graph_and_isolated_runs(self):
        with TemporaryDirectory() as directorio:
            root = Path(directorio)
            a = ejecutar_flujo(demo=True, sin_ia=True, output_dir=root)
            b = ejecutar_flujo(demo=True, sin_ia=True, output_dir=root)
            self.assertEqual(a["estado"], "completado", a)
            self.assertEqual(b["estado"], "completado", b)
            self.assertNotEqual(a["directorio"], b["directorio"])
            run = Path(a["directorio"])
            self.assertEqual(json.loads((run / "estado.json").read_text(encoding="utf-8"))["estado"], "completado")
            self.assertTrue((run / "informe.md").is_file())
            self.assertEqual([x["agente"] for x in a["eventos"]], ["recolector", "calidad", "analizador", "reporter"])

    def test_graph_network_failure_stops(self):
        with TemporaryDirectory() as directorio, patch("graph.collect_offers", side_effect=CollectionError("Sin conexión")):
            a = ejecutar_flujo(sin_ia=True, output_dir=Path(directorio))
            self.assertEqual(a["estado"], "error")
            self.assertFalse((Path(a["directorio"]) / "informe.md").exists())
            self.assertEqual(len(a["eventos"]), 1)

    def test_graph_retry_then_success(self):
        valid = collect_demo(FIXTURE)
        for row in valid:
            row["fuente"] = "Himalayas"
        invalid = [{**row, "titulo": ""} for row in valid]
        with TemporaryDirectory() as directorio, patch("graph.collect_offers", side_effect=[invalid, valid]) as fetch:
            a = ejecutar_flujo(sin_ia=True, output_dir=Path(directorio))
            self.assertEqual(a["estado"], "completado", a)
            self.assertEqual(a["intentos"], 2)
            self.assertEqual(fetch.call_count, 2)
            self.assertIn("reintentar", [x["decision"] for x in a["eventos"]])

    def test_graph_twice_invalid_stops(self):
        invalid = [{**row, "titulo": "", "fuente": "Himalayas"} for row in collect_demo(FIXTURE)]
        with TemporaryDirectory() as directorio, patch("graph.collect_offers", return_value=invalid) as fetch:
            a = ejecutar_flujo(sin_ia=True, output_dir=Path(directorio))
            self.assertEqual(a["estado"], "error", a)
            self.assertEqual(fetch.call_count, 2)
            self.assertFalse((Path(a["directorio"]) / "analisis.json").exists())
