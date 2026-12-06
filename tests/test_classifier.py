"""Pruebas del clasificador sin descargar modelos ni realizar peticiones reales."""

import copy
import json
import unittest
from unittest.mock import Mock, patch

import requests

from agents.classifier import CRITERIOS, MAX_DESCRIPCION, clasificar_ofertas


def oferta():
    return {"id": "demo-1", "titulo": "Frontend engineer",
            "descripcion": "Build React interfaces", "categoria": "Engineering",
            "empresa": "Empresa Demo", "url": "https://example.invalid/demo/1"}


def respuesta(contenido, status=200):
    r = Mock(status_code=status)
    r.json.return_value = {"message": {"content": contenido}}
    return r


class ClassifierTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict("os.environ", {"OLLAMA_BASE_URL": "http://127.0.0.1:11434"})
        env.start()
        self.addCleanup(env.stop)
        client = patch("agents.classifier.requests.Session")
        self.session = client.start().return_value.__enter__.return_value
        self.addCleanup(client.stop)

    def test_categorias_y_datos_originales(self):
        ofertas = [oferta() for _ in CRITERIOS]
        originales = copy.deepcopy(ofertas)
        self.session.post.side_effect = [respuesta(json.dumps({"categoria": c})) for c in CRITERIOS]
        r = clasificar_ofertas(ofertas)
        self.assertEqual(ofertas, originales)
        self.assertEqual(r["clasificadas"], 5)
        self.assertEqual(r["sin_clasificar"], 0)
        self.assertEqual(r["categorias"]["other"], 1)
        self.assertEqual(sum(r["categorias"].values()), r["total_ofertas"])
        self.assertEqual([x["categoria_profesional"] for x in r["resultados"]], list(CRITERIOS))
        self.assertIsNone(r["resultados"][0]["motivo"])

    def test_respuestas_invalidas(self):
        casos = ["not JSON", "[]", '{"categoria":"inventada"}',
                 '{"categoria":"frontend","extra":1}', '{"categoria":[]}']
        self.session.post.side_effect = [respuesta(c) for c in casos]
        r = clasificar_ofertas([oferta() for _ in casos])
        self.assertEqual(r["sin_clasificar"], len(casos))
        self.assertEqual(r["categorias"]["other"], 0)
        self.assertTrue(all(x["motivo"] == "respuesta_no_valida" for x in r["resultados"]))

    def test_sin_ia(self):
        r = clasificar_ofertas([oferta()], sin_ia=True)
        self.assertIsNone(r["modelo"])
        self.assertEqual(r["resultados"][0]["motivo"], "ia_desactivada")
        self.session.post.assert_not_called()

    def test_destino_externo(self):
        with patch.dict("os.environ", {"OLLAMA_BASE_URL": "https://example.com"}):
            r = clasificar_ofertas([oferta()])
        self.assertEqual(r["resultados"][0]["motivo"], "configuracion_no_valida")
        self.session.post.assert_not_called()

    def test_timeout_detiene_nuevas_peticiones(self):
        self.session.post.side_effect = requests.Timeout()
        r = clasificar_ofertas([oferta(), oferta()])
        self.assertEqual(r["sin_clasificar"], 2)
        self.assertTrue(all(x["motivo"] == "ollama_no_disponible" for x in r["resultados"]))
        self.session.post.assert_called_once()

    def test_redireccion_no_permitida(self):
        self.session.post.return_value = respuesta('{"categoria":"frontend"}', status=302)
        r = clasificar_ofertas([oferta()])
        self.assertEqual(r["sin_clasificar"], 1)
        self.assertFalse(self.session.post.call_args.kwargs["allow_redirects"])

    def test_docker_recorte_y_minimizacion_de_datos(self):
        item = oferta()
        item["descripcion"] = "x" * (MAX_DESCRIPCION + 1)
        self.session.post.return_value = respuesta('{"categoria":"frontend"}')
        with patch.dict("os.environ", {"OLLAMA_BASE_URL": "http://host.docker.internal:11434"}):
            r = clasificar_ofertas([item])
        args, kwargs = self.session.post.call_args
        self.assertEqual(args[0], "http://host.docker.internal:11434/api/chat")
        self.assertFalse(self.session.trust_env)
        datos = json.loads(kwargs["json"]["messages"][1]["content"])
        self.assertEqual(set(datos), {"title", "description"})
        self.assertEqual(len(datos["description"]), MAX_DESCRIPCION)
        self.assertTrue(r["resultados"][0]["texto_recortado"])

    def test_texto_vacio(self):
        r = clasificar_ofertas([{"id": "vacio"}])
        self.assertEqual(r["resultados"][0]["motivo"], "texto_vacio")
        self.session.post.assert_not_called()

    def test_modelo_no_admitido(self):
        with self.assertRaises(ValueError):
            clasificar_ofertas([oferta()], modelo="otro-modelo")
        self.session.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
