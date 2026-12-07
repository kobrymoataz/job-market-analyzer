"""Pruebas de interfaz con AppTest; no realizan consultas externas."""

import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_panel_data import crear_demo

HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None
HAS_GRAPH = importlib.util.find_spec("langgraph") is not None


@unittest.skipUnless(HAS_STREAMLIT, "Instala Streamlit para las pruebas de interfaz")
class PanelUITests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = AppTest.from_string(
            "from pathlib import Path\nfrom panel import render\n"
            f"render(output_dir=Path({str(self.root)!r}), raw_dir=Path({str(self.root / 'raw')!r}))",
            default_timeout=30,
        )

    def test_inicio_no_ejecuta_automaticamente(self):
        with patch("panel.ejecutar_flujo", side_effect=AssertionError("No ejecutar sin pulsar")):
            self.app.run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("Selecciona Demostración" in e.value for e in self.app.info))
        self.assertFalse(list(self.root.iterdir()))

    def test_historial_y_filtro_sin_ejecucion_nueva(self):
        crear_demo(self.root)
        with patch("panel.ejecutar_flujo", side_effect=AssertionError("No ejecutar al filtrar")):
            self.app.run()
            self.assertFalse(self.app.exception)
            self.assertEqual(self.app.metric[0].value, "3")
            self.app.text_input(key="filtro_competencia").set_value("inexistente").run()
            self.assertFalse(self.app.exception)
            self.assertTrue(any("No hay competencias" in e.value for e in self.app.info))
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_error_de_inicio_no_muestra_resultado_anterior(self):
        from graph import WorkflowError
        crear_demo(self.root)
        self.app.run()
        with patch("panel.ejecutar_flujo", side_effect=WorkflowError("Fallo de prueba")):
            next(b for b in self.app.button if b.label == "Ejecutar sistema multiagente").click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("Fallo de prueba" in e.value for e in self.app.error))
        self.assertFalse(self.app.metric)

    @unittest.skipUnless(HAS_GRAPH, "Instala LangGraph para probar el botón de ejecución")
    def test_ejecutar_demo_con_grafo_real(self):
        self.app.run()
        next(b for b in self.app.button if b.label == "Ejecutar sistema multiagente").click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("Ejecución completada" in e.value for e in self.app.success))
        self.assertEqual(self.app.metric[0].value, "3")
        self.assertEqual(len(list(self.root.iterdir())), 1)

    def test_historial_muestra_clasificacion(self):
        from test_panel_classifier import demo_clasificado
        demo_clasificado(self.root)
        with patch("panel.ejecutar_flujo", side_effect=AssertionError("No ejecutar al navegar")):
            self.app.run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any(m.label == "Ofertas clasificadas" and m.value == "3" for m in self.app.metric))

    @unittest.skipUnless(HAS_GRAPH, "Instala LangGraph para probar la clasificación")
    def test_boton_clasificacion_con_ia_simulada(self):
        self.app.run()
        self.app.checkbox(key="con_ia").check().run()
        self.app.checkbox(key="clasificar_profesional").check().run()
        from test_graph_classifier import informe_simulado
        with patch("agents.classifier._predecir", side_effect=["backend", "data", "frontend"]), \
             patch("graph.generar_informe", side_effect=informe_simulado):
            next(b for b in self.app.button if b.label == "Ejecutar sistema multiagente").click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any(m.label == "Ofertas clasificadas" and m.value == "3" for m in self.app.metric))

    def test_rag_solo_al_enviar_y_no_mezcla_capturas(self):
        from agents.rag import cargar_captura
        carpeta = crear_demo(self.root, "demo_rag_1")
        otra = crear_demo(self.root, "demo_rag_2")
        _, meta = cargar_captura(self.root, carpeta.name)
        r = dict(meta, pregunta="Python", modo="solo_busqueda", fragmentos_indexados=3,
                 ofertas_recortadas=0, respuesta="", referencias=[], aviso=None, fuentes=[])
        with patch("panel.consultar", return_value=r) as consultar:
            self.app.run()
            self.assertFalse(self.app.exception)
            self.app.selectbox(key="ejecucion_elegida").set_value(carpeta.name).run()
            self.assertFalse(self.app.exception)
            consultar.assert_not_called()
            self.app.checkbox(key="solo_busqueda_rag").check()
            self.app.text_input(key="pregunta_rag").set_value("Python")
            boton = next(b for b in self.app.button if b.label == "Consultar RAG")
            boton.click().run()
            self.assertFalse(self.app.exception)
            consultar.assert_called_once_with(
                self.root, carpeta.name, "Python", modelo="llama3.2:3b", solo_busqueda=True
            )
            self.assertTrue(any("Pregunta procesada: Python" in c.value for c in self.app.caption))
            self.app.selectbox(key="ejecucion_elegida").set_value(otra.name).run()
            self.assertFalse(self.app.exception)
            self.assertFalse(any("Pregunta procesada:" in c.value for c in self.app.caption))
            consultar.assert_called_once()

    def test_supervisor_solo_al_enviar_y_aisla_capturas(self):
        from agents.rag import cargar_captura
        carpeta = crear_demo(self.root, "demo_sup_1")
        otra = crear_demo(self.root, "demo_sup_2")
        _, meta = cargar_captura(self.root, carpeta.name)
        meta["ofertas_consultables"] = meta.pop("ofertas_indexadas")
        r = dict(meta, pregunta="How many offers?", modo="reglas", estado="completado", aviso=None,
                 resultados=[], traza=[], limitacion="Muestra demo")
        with patch("panel.consultar_supervisor", return_value=r) as consultar:
            self.app.run()
            self.app.selectbox(key="ejecucion_elegida").set_value(carpeta.name).run()
            self.assertFalse(self.app.exception)
            consultar.assert_not_called()
            self.app.checkbox(key="sin_ia_supervisor").check()
            self.app.text_input(key="pregunta_supervisor").set_value("How many offers?")
            next(b for b in self.app.button if b.label == "Consultar supervisor").click().run()
            self.assertFalse(self.app.exception)
            consultar.assert_called_once_with(self.root, carpeta.name, "How many offers?", modelo="llama3.2:3b", sin_ia=True)
            self.assertTrue(any("Pregunta del supervisor: How many offers?" in c.value for c in self.app.caption))
            self.app.selectbox(key="ejecucion_elegida").set_value(otra.name).run()
            self.assertFalse(self.app.exception)
            self.assertFalse(any("Pregunta del supervisor:" in c.value for c in self.app.caption))
            consultar.assert_called_once()

    def test_informe_no_exporta_clasificacion_no_verificable(self):
        import json
        from test_panel_classifier import demo_clasificado
        from agents.reporter import resumen_clasificacion
        run, state = demo_clasificado(self.root)
        path = run / "informe.md"
        path.write_text(path.read_text(encoding="utf-8") + resumen_clasificacion(state["clasificacion"]), encoding="utf-8")
        c = run / "clasificacion.json"
        r = json.loads(c.read_text())
        r["resultados"][0]["categoria_profesional"] = "frontend"
        c.write_text(json.dumps(r))
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("se omite su sección" in m.value.casefold() for m in self.app.markdown))
        self.assertFalse(any("Ofertas clasificadas: 3/3" in m.value for m in self.app.markdown))

    def test_supervisor_estadisticas_visibles_sin_consultas_al_navegar(self):
        from agents.rag import cargar_captura
        from agents.analyzer import analyze_offers
        carpeta = crear_demo(self.root)
        ofertas, meta = cargar_captura(self.root, carpeta.name)
        meta["ofertas_consultables"] = meta.pop("ofertas_indexadas")
        d = analyze_offers([o for _, o in ofertas], "DEMO_FICTICIO")["resumen"]
        r = dict(meta, pregunta="How many offers?", modo="reglas", estado="completado", aviso=None,
                 resultados=[{"herramienta": "estadisticas", "argumentos": {}, "estado": "ok", "datos": d}],
                 traza=[], limitacion="Muestra demo")
        with patch("panel.consultar_supervisor", return_value=r) as consultar:
            self.app.run()
            consultar.assert_not_called()
            self.app.checkbox(key="sin_ia_supervisor").check()
            self.app.text_input(key="pregunta_supervisor").set_value("How many offers?")
            next(b for b in self.app.button if b.label == "Consultar supervisor").click().run()
            self.assertFalse(self.app.exception)
            self.assertTrue(any(m.label == "Ofertas consultables" and m.value == "3" for m in self.app.metric))
            consultar.assert_called_once()
