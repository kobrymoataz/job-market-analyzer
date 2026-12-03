"""Pruebas del agente de informes, sin un servidor Ollama real."""

import os
import unittest
from unittest.mock import patch
from types import SimpleNamespace
from agents.reporter import generar_informe, decidir_con_ollama
from agents.collector import collect_demo
from agents.quality import clean_offers
from agents.analyzer import analyze_offers
from pathlib import Path
import importlib.util

FIXTURE = Path(__file__).parent / "fixtures" / "ofertas_demo.json"


class ReporterTests(unittest.TestCase):
    def setUp(self):
        rows, self.calidad = clean_offers(collect_demo(FIXTURE), "DEMO_FICTICIO")
        self.analisis = analyze_offers(rows, "DEMO_FICTICIO")

    def test_report_without_ai(self):
        def no_llamar(*args):
            self.fail("No se debe consultar el modelo")
        texto, meta = generar_informe(self.analisis, self.calidad, sin_ia=True, decidir=no_llamar)
        self.assertEqual(meta["modo"], "reglas")
        self.assertIn("Ofertas analizadas: 3", texto)
        self.assertIn("Python: 2 ofertas (66.67 %)", texto)
        self.assertIn("Datos ficticios", texto)

    def test_valid_decision(self):
        def decidir(contexto, modelo):
            self.assertEqual(set(contexto), {"resumen", "ranking", "registros_validos"})
            self.assertEqual(modelo, "llama3.2:3b")
            return {"competencia": "Docker", "enfoque": "diversificacion"}
        texto, meta = generar_informe(self.analisis, self.calidad, decidir=decidir)
        self.assertEqual(meta["modo"], "ollama")
        self.assertIn("Competencia seleccionada: Docker.", texto)
        self.assertIn("Ofertas analizadas: 3", texto)

    def test_invalid_decisions_fallback(self):
        for decision in ({"competencia": "Inexistente", "enfoque": "especializacion"},
                         {"competencia": "Python", "enfoque": "incorrecto"},
                         {"competencia": [], "enfoque": "especializacion"},
                         {"competencia": "Python", "enfoque": "especializacion", "ofertas": 999}):
            with self.subTest(decision=decision):
                texto, meta = generar_informe(self.analisis, self.calidad, decidir=lambda *_: decision)
                self.assertEqual(meta["modo"], "reglas")
                self.assertIsNotNone(meta["aviso"])
                self.assertNotIn("999", texto)

    def test_unavailable_model_fallback(self):
        def fallar(*args):
            raise TimeoutError("error externo")
        texto, meta = generar_informe(self.analisis, self.calidad, decidir=fallar)
        self.assertEqual(meta["modo"], "reglas")
        self.assertIn("TimeoutError", texto)
        self.assertNotIn("error externo", texto)

    def test_empty_ranking(self):
        self.analisis["competencias"] = []
        texto, meta = generar_informe(self.analisis, self.calidad, decidir=lambda *_: self.fail("LLM llamado"))
        self.assertIsNone(meta["decision"]["competencia"])
        self.assertIn("No se encontraron coincidencias", texto)

    @unittest.skipUnless(importlib.util.find_spec("langchain_ollama"), "Instala langchain-ollama")
    def test_langchain_adapter(self):
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://127.0.0.1:11434"}), patch("langchain_ollama.ChatOllama") as chat:
            chat.return_value.invoke.return_value = SimpleNamespace(content='{"competencia":"Python","enfoque":"ampliar_muestra"}')
            resultado = decidir_con_ollama({"ranking": []}, "llama3.2:3b")
            self.assertEqual(resultado["competencia"], "Python")
            self.assertEqual(chat.call_args.kwargs["base_url"], "http://127.0.0.1:11434")
            self.assertEqual(len(chat.return_value.invoke.call_args.args[0]), 2)
