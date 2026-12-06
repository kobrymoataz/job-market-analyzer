"""Integración opcional del clasificador, sin consultas reales en las pruebas."""
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import requests

from agents.reporter import generar_informe
from graph import ROOT, recolector, calidad, analizador, clasificador, reporter, ejecutar_flujo


def informe_simulado(analisis, calidad, modelo, sin_ia):
    return generar_informe(analisis, calidad, modelo, sin_ia,
                           decidir=lambda contexto, modelo: {
                               "competencia": contexto["ranking"][0]["competencia"],
                               "enfoque": "ampliar_muestra",
                           })


class ClasificadorNodoTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.carpeta = Path(temp.name)
        self.state = {"demo": True, "reutilizar": False, "sin_ia": False,
                      "clasificar": True, "modelo": "llama3.2:3b", "keywords": "software engineer",
                      "pages": 1, "per_page": 20, "directorio": str(self.carpeta),
                      "raw_dir": str(self.carpeta / "raw"),
                      "fixture": str(ROOT / "tests/fixtures/ofertas_demo.json"),
                      "fuente": "DEMO_FICTICIO", "intentos": 0, "eventos": []}
        env = patch.dict("os.environ", {"OLLAMA_BASE_URL": "http://127.0.0.1:11434"})
        env.start()
        self.addCleanup(env.stop)
        for nodo in (recolector, calidad, analizador):
            self.state.update(nodo(self.state))
        self.assertEqual(self.state["siguiente"], "clasificador")
        self.csv = self.carpeta / "processed/intento_1/ofertas_clean.csv"

    def finalizar(self):
        with patch("graph.generar_informe", side_effect=informe_simulado):
            self.state.update(reporter(self.state))
        self.assertEqual(self.state["estado"], "completado")
        return (self.carpeta / "informe.md").read_text(encoding="utf-8")

    def test_clasificacion_separada_y_trazable(self):
        original = self.csv.read_bytes()
        with patch("agents.classifier._predecir", side_effect=["backend", "data", "frontend"]):
            self.state.update(clasificador(self.state))
        resultado = json.loads((self.carpeta / "clasificacion.json").read_text(encoding="utf-8"))
        self.assertEqual(resultado["estado"], "completada")
        self.assertEqual(resultado["clasificadas"], 3)
        self.assertEqual(resultado["fuente"], "DEMO_FICTICIO")
        self.assertEqual(resultado["sha256_entrada"], hashlib.sha256(original).hexdigest())
        self.assertEqual(self.csv.read_bytes(), original)
        self.assertEqual([x["id"] for x in resultado["resultados"]], ["demo-1", "demo-2", "demo-3"])
        self.assertNotIn("resultados", self.state["clasificacion"])
        self.assertIn("Ofertas clasificadas: 3/3", self.finalizar())

    def test_sin_ia_no_consulta(self):
        self.state["sin_ia"] = True
        with patch("agents.classifier._predecir") as llamada:
            self.state.update(clasificador(self.state))
            llamada.assert_not_called()
        self.assertEqual(self.state["clasificacion"]["estado"], "omitida")
        self.assertEqual(self.state["clasificacion"]["sin_clasificar"], 3)
        self.assertIn("Estado: omitida", self.finalizar())

    def test_fallo_parcial_conserva_informe(self):
        with patch("agents.classifier._predecir", side_effect=["backend", requests.Timeout()]) as llamada:
            self.state.update(clasificador(self.state))
            self.assertEqual(llamada.call_count, 2)
        self.assertEqual(self.state["clasificacion"]["estado"], "parcial")
        self.assertEqual(self.state["clasificacion"]["clasificadas"], 1)
        self.assertIn("Ofertas sin clasificar: 2", self.finalizar())

    def test_error_de_archivo_no_inventa_resultados(self):
        self.csv.unlink()
        self.state.update(clasificador(self.state))
        self.assertEqual(self.state["clasificacion"]["estado"], "error")
        self.assertFalse((self.carpeta / "clasificacion.json").exists())
        self.assertIn("No se dispone de un resultado", self.finalizar())

    def test_ollama_no_disponible(self):
        with patch("agents.classifier._predecir", side_effect=requests.ConnectionError()) as llamada:
            self.state.update(clasificador(self.state))
            llamada.assert_called_once()
        self.assertEqual(self.state["clasificacion"]["estado"], "sin_resultados")
        self.assertEqual(self.state["clasificacion"]["sin_clasificar"], 3)
        self.assertIn("Ofertas clasificadas: 0/3", self.finalizar())


@unittest.skipUnless(importlib.util.find_spec("langgraph"), "Instala langgraph para la integración")
class ClasificadorGrafoTests(unittest.TestCase):
    def test_flujo_opcional_y_manifiesto(self):
        with TemporaryDirectory() as directorio, patch("agents.classifier._predecir") as llamada:
            root = Path(directorio)
            a = ejecutar_flujo(demo=True, sin_ia=True, output_dir=root)
            b = ejecutar_flujo(demo=True, sin_ia=True, clasificar=True, output_dir=root)
            llamada.assert_not_called()
            self.assertEqual(a["estado"], "completado", a)
            self.assertEqual(b["estado"], "completado", b)
            self.assertNotIn("clasificacion", a)
            self.assertEqual(b["clasificacion"]["estado"], "omitida")
            self.assertEqual([e["agente"] for e in b["eventos"]],
                             ["recolector", "calidad", "analizador", "clasificador", "reporter"])
            self.assertFalse((Path(a["directorio"]) / "clasificacion.json").exists())
            self.assertTrue((Path(b["directorio"]) / "clasificacion.json").is_file())
            estado = json.loads((Path(b["directorio"]) / "estado.json").read_text(encoding="utf-8"))
            self.assertEqual(estado["clasificacion"], b["clasificacion"])

    def test_flujo_con_ia_simulada(self):
        with TemporaryDirectory() as directorio, patch.dict("os.environ", {"OLLAMA_BASE_URL": "http://127.0.0.1:11434"}), \
             patch("agents.classifier._predecir", side_effect=["backend", "data", "frontend"]), \
             patch("graph.generar_informe", side_effect=informe_simulado):
            a = ejecutar_flujo(demo=True, clasificar=True, output_dir=Path(directorio))
            self.assertEqual(a["estado"], "completado", a)
            self.assertEqual(a["clasificacion"]["clasificadas"], 3)
            self.assertEqual(a["informe"]["modo"], "ollama")
