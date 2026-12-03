"""Pruebas de configuración y verificación del despliegue sin servicios externos."""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agents.reporter import ollama_base_url, OLLAMA_LOCAL, OLLAMA_DOCKER
from scripts import comprobar_docker as comprobacion
from test_panel_data import crear_demo


class ConfiguracionOllamaTests(unittest.TestCase):
    def test_url_local_por_defecto(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ollama_base_url(), OLLAMA_LOCAL)

    def test_url_docker_y_localhost(self):
        for url in (OLLAMA_DOCKER, "http://localhost:11434"):
            with self.subTest(url=url), patch.dict(os.environ, {"OLLAMA_BASE_URL": url + "/"}):
                self.assertEqual(ollama_base_url(), url)

    def test_rechaza_destinos_externos(self):
        for url in ("https://example.com", "http://host.docker.internal:8080", "", "http://127.0.0.1:11434@externo.example"):
            with self.subTest(url=url), patch.dict(os.environ, {"OLLAMA_BASE_URL": url}):
                with self.assertRaises(ValueError):
                    ollama_base_url()


class VerificacionDockerTests(unittest.TestCase):
    def test_http_saludable(self):
        with patch.object(comprobacion, "build_opener") as construir:
            respuesta = construir.return_value.open.return_value.__enter__.return_value
            respuesta.status = 200
            respuesta.read.return_value = b"ok"
            comprobacion.comprobar_http()
            construir.return_value.open.assert_called_once_with(comprobacion.HEALTH_URL, timeout=5)

    def test_http_no_saludable(self):
        with patch.object(comprobacion, "build_opener") as construir:
            respuesta = construir.return_value.open.return_value.__enter__.return_value
            respuesta.status = 503
            respuesta.read.return_value = b"error"
            with self.assertRaises(RuntimeError):
                comprobacion.comprobar_http()

    def test_demo_valida_reglas_y_rechaza_respaldo_con_ia(self):
        with TemporaryDirectory() as directorio, redirect_stdout(io.StringIO()):
            raiz = Path(directorio)
            carpeta = crear_demo(raiz)
            resultado = json.loads((carpeta / "estado.json").read_text(encoding="utf-8"))
            comprobacion.comprobar_resultado(raiz, resultado, False, "llama3.2:3b")
            with self.assertRaisesRegex(RuntimeError, "Modo esperado: ollama"):
                comprobacion.comprobar_resultado(raiz, resultado, True, "llama3.2:3b")

    def test_rechaza_fallo_del_flujo(self):
        with self.assertRaisesRegex(RuntimeError, "falló"):
            comprobacion.comprobar_resultado(Path("."), {"estado": "error", "error": "prueba"}, False, "llama3.2:3b")

    def test_verifica_escritura_y_limpia_temporales(self):
        with TemporaryDirectory() as directorio, redirect_stdout(io.StringIO()):
            raiz = Path(directorio)
            def ejecutar(**kwargs):
                self.assertTrue(kwargs["demo"])
                self.assertTrue(kwargs["sin_ia"])
                self.assertTrue((kwargs["raw_dir"] / "escritura.txt").is_file())
                carpeta = crear_demo(kwargs["output_dir"])
                return json.loads((carpeta / "estado.json").read_text(encoding="utf-8"))
            with patch.object(comprobacion, "ROOT", raiz), patch.object(comprobacion, "comprobar_http"), \
                    patch.object(comprobacion, "ejecutar_flujo", side_effect=ejecutar):
                comprobacion.verificar()
            self.assertEqual(list((raiz / "data" / "raw").iterdir()), [])
            self.assertEqual(list((raiz / "reports").iterdir()), [])
