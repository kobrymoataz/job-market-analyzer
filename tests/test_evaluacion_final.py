"""Pruebas deterministas del protocolo de evaluación y sus denominadores."""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agents import rag, supervisor
from agents.classifier import CRITERIOS, SIN_CLASIFICAR
from graph import clasificador
from panel_data import PanelError, cargar_resultados, ruta_local
from scripts import evaluar_reales as er, evaluar_supervisor as es
from test_panel_data import crear_demo
from test_panel_classifier import demo_clasificado


def predicciones(ofertas, categorias):
    filas = [{"fila": i, "id": o["id"], "categoria_profesional": c,
              "texto_recortado": i == 2, "motivo": None if c != SIN_CLASIFICAR else "respuesta_no_valida"}
             for i, (o, c) in enumerate(zip(ofertas, categorias), 1)]
    return {"modelo": "llama3.2:3b", "total_ofertas": len(ofertas),
            "clasificadas": len(ofertas) - categorias.count(SIN_CLASIFICAR),
            "sin_clasificar": categorias.count(SIN_CLASIFICAR),
            "categorias": {c: categorias.count(c) for c in (*CRITERIOS, SIN_CLASIFICAR)}, "resultados": filas}


def respuesta_demo(nombre, items, modo="tool_calling"):
    return {"ejecucion": nombre, "fuente": "DEMO_FICTICIO", "ofertas_consultables": 3,
            "modo": modo, "estado": "completado" if items else "sin_resultados",
            "resultados": items, "traza": [{"agente": a} for a in ["supervisor", *[i["herramienta"] for i in items], "finalizar"]]}


class EvaluacionRealTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ofertas = [{"id": "1"}, {"id": "2"}, {"id": "3"}, {"id": "4"}]
        self.etiquetas = {"1": "backend", "2": "data", "3": "frontend", "4": "dudosa"}
        self.p = predicciones(self.ofertas, ["backend", SIN_CLASIFICAR, "data", "devops"])

    def test_denominadores_matriz_y_metricas(self):
        m = er.calcular_metricas(self.ofertas, self.etiquetas, self.p)
        self.assertEqual((m["total"], m["evaluables"], m["dudosas"], m["aciertos"]), (4, 3, 1, 1))
        self.assertEqual(m["exactitud_porcentaje"], 33.33)
        self.assertEqual(m["cobertura_porcentaje"], 75.0)
        self.assertEqual(m["matriz_confusion"]["data"][SIN_CLASIFICAR], 1)
        self.assertEqual(m["matriz_confusion"]["frontend"]["data"], 1)
        self.assertEqual(m["por_categoria"]["backend"]["f1"], 1.0)
        self.assertEqual(m["por_categoria"]["data"]["recall"], 0.0)
        self.assertIsNone(m["por_categoria"]["devops"]["recall"])
        self.assertEqual(sum(sum(row.values()) for row in m["matriz_confusion"].values()), 3)

    def test_incompletas_o_todas_dudosas(self):
        for etiquetas in ({"1": "backend"}, {str(i): "dudosa" for i in range(1, 5)}):
            with self.subTest(etiquetas=etiquetas), self.assertRaises(ValueError):
                er.calcular_metricas(self.ofertas, etiquetas, self.p)

    def test_predicciones_desordenadas_o_resumen_incoherente(self):
        self.p["resultados"][0]["id"] = "otro"
        with self.assertRaisesRegex(ValueError, "vinculada"):
            er.calcular_metricas(self.ofertas, self.etiquetas, self.p)
        self.p["resultados"][0]["id"] = "1"
        self.p["sin_clasificar"] = 0
        with self.assertRaisesRegex(ValueError, "incoherente"):
            er.calcular_metricas(self.ofertas, self.etiquetas, self.p)

    def test_etiquetas_huella_y_protocolo(self):
        p = self.root / er.ETIQUETAS
        d = er.etiquetas_locales(p, self.ofertas, "huella")
        d["etiquetas"] = {"1": "backend"}
        er.guardar_json(p, d)
        self.assertEqual(er.etiquetas_locales(p, self.ofertas, "huella"), d)
        with self.assertRaises(ValueError):
            er.etiquetas_locales(p, self.ofertas, "otra")
        d["etiquetas"] = {"1": "1"}
        er.guardar_json(p, d)
        with self.assertRaises(ValueError):
            er.etiquetas_locales(p, self.ofertas, "huella")

    def test_etiquetar_por_nombre_y_reanudar(self):
        ofertas = [{"titulo": "Puesto", "descripcion": "Texto ficticio"} for _ in range(2)]
        with patch.object(er, "captura_local", return_value=(ofertas, {"sha256_entrada": "huella"})), \
             patch("builtins.input", side_effect=["1", "backend", "q"]), patch("builtins.print"), \
             patch.object(er, "clasificar_ofertas") as modelo:
            er.etiquetar(self.root)
            modelo.assert_not_called()
        p = self.root / er.ETIQUETAS
        self.assertEqual(json.loads(p.read_text())["etiquetas"], {"1": "backend"})
        with patch.object(er, "captura_local", return_value=(ofertas, {"sha256_entrada": "huella"})), \
             patch("builtins.input", return_value="data") as entrada, patch("builtins.print"):
            er.etiquetar(self.root)
            entrada.assert_called_once()
        self.assertEqual(json.loads(p.read_text())["etiquetas"], {"1": "backend", "2": "data"})

    def test_evaluar_no_infiere_sin_etiquetas(self):
        with patch.object(er, "captura_local", return_value=(self.ofertas, {"sha256_entrada": "huella"})), \
             patch.object(er, "clasificar_ofertas") as modelo, self.assertRaises(ValueError):
            er.evaluar(self.root)
        modelo.assert_not_called()

    def test_evaluar_conserva_resultados_y_no_recolecta(self):
        meta = {"sha256_entrada": "huella", "fuente": "Himalayas", "ejecucion": "real_prueba"}
        er.guardar_json(self.root / er.ETIQUETAS, {"protocolo": 1, "sha256_entrada": "huella", "etiquetas": self.etiquetas})
        original = (self.root / er.ETIQUETAS).read_bytes()
        with patch.object(er, "captura_local", return_value=(self.ofertas, meta)), \
             patch.object(er, "clasificar_ofertas", return_value=self.p) as modelo, patch("builtins.print"):
            er.evaluar(self.root)
            er.evaluar(self.root)
        self.assertEqual(modelo.call_count, 2)
        self.assertEqual(len(list((self.root / "evaluaciones_finales").glob("*/evaluacion_manual.json"))), 2)
        self.assertEqual((self.root / er.ETIQUETAS).read_bytes(), original)

    def test_evaluar_rechaza_captura_cambiada(self):
        er.guardar_json(self.root / er.ETIQUETAS, {"protocolo": 1, "sha256_entrada": "a", "etiquetas": self.etiquetas})
        with patch.object(er, "captura_local", side_effect=[(self.ofertas, {"sha256_entrada": "a"}), (self.ofertas, {"sha256_entrada": "b"})]), \
             patch.object(er, "clasificar_ofertas", return_value=self.p), patch("builtins.print"), self.assertRaisesRegex(ValueError, "cambiaron"):
            er.evaluar(self.root)
        self.assertFalse((self.root / "evaluaciones_finales").exists())


class EvaluacionSupervisorTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run = crear_demo(self.root)
        self.casos = {c["id"]: c for c in es.CASOS}

    def test_once_casos_comparables_con_referencias_fijas(self):
        comparables = [c for c in es.CASOS if not c["requiere_ia"]]
        self.assertEqual((len(es.CASOS), len(comparables)), (15, 11))
        with patch("agents.supervisor.elegir_con_ollama", side_effect=AssertionError("No LLM")):
            for c in comparables:
                with self.subTest(id=c["id"]):
                    captura = supervisor._cargar(self.root, self.run.name, c["pregunta"], "llama3.2:3b")
                    plan, modo, _ = supervisor.decidir(c["pregunta"], "llama3.2:3b", True)
                    items = [supervisor.ejecutar_herramienta(captura, llamada) for llamada in plan]
                    self.assertEqual(es.verificar_caso(c, respuesta_demo(self.run.name, items, modo), None), (True, True))

    def test_parametros_erroneos_no_cuentan_como_acierto(self):
        c = self.casos["E05"]
        captura = supervisor._cargar(self.root, self.run.name, c["pregunta"], "llama3.2:3b")
        item = supervisor.ejecutar_herramienta(captura, {"herramienta": "buscar_competencias", "argumentos": {"competencias": ["Python", "SQL"], "coincidencia": "alguna"}})
        self.assertEqual(es.verificar_caso(c, respuesta_demo(self.run.name, [item]), None), (True, False))

    def test_clasificacion_lectura_y_no_exactitud(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); run, _ = demo_clasificado(root)
            c = self.casos["E12"]
            captura = supervisor._cargar(root, run.name, c["pregunta"], "llama3.2:3b")
            item = supervisor.ejecutar_herramienta(captura, {"herramienta": "clasificacion", "argumentos": {}})
            guardada = cargar_resultados(root, run.name)["clasificacion"]
            r = respuesta_demo(run.name, [item])
            self.assertEqual(es.verificar_caso(c, r, guardada), (True, True))
            item["datos"]["clasificadas"] = 2
            self.assertEqual(es.verificar_caso(c, r, guardada), (True, False))

    def test_rag_cita_correcta_y_evidencia_insuficiente(self):
        c = self.casos["E13"]
        fuentes = [{"referencia": "F1", "oferta_id": "demo-2", "texto": "ETL, Python y PostgreSQL."}]
        d = {"modo": "rag", "respuesta": "ETL, Python y PostgreSQL. [F1]", "referencias": [{"id": "F1", "cita": fuentes[0]["texto"]}], "fuentes": fuentes}
        item = {"herramienta": "consulta_semantica", "argumentos": {}, "estado": "ok", "datos": d}
        r = respuesta_demo(self.run.name, [item])
        self.assertEqual(es.verificar_caso(c, r, None), (True, True))
        d.update(respuesta="Python y PostgreSQL. [F1]", referencias=[{"id": "F1", "cita": "Python y PostgreSQL."}])
        self.assertEqual(es.verificar_caso(c, r, None), (True, False))
        d.update(respuesta="ETL, Python y PostgreSQL. [F1]", referencias=[{"id": "F1", "cita": "ETL, Python y PostgreSQL."}])
        fuentes[0]["oferta_id"] = "demo-3"
        self.assertEqual(es.verificar_caso(c, r, None), (True, False))

    def test_recuento_distingue_respaldo_reintento_y_abstencion(self):
        base = {"esperadas": ["ranking"], "modo": "tool_calling", "correcto": True, "ruta_correcta": True, "reintento_and_or": False, "segundos": 1.0}
        r = es.resumir([base, dict(base, reintento_and_or=True), dict(base, modo="respaldo_reglas"), dict(base, modo="sin_plan", esperadas=[]), dict(base, modo="error", correcto=False, ruta_correcta=False)])
        self.assertEqual((r["casos"], r["resultados_correctos"], r["exitos_nativos"], r["respaldos"], r["abstenciones_correctas"]), (5, 4, 2, 1, 1))
        self.assertEqual((r["exitos_nativos_primer_intento"], r["exitos_nativos_con_reintento"]), (1, 1))

    @unittest.skipUnless(importlib.util.find_spec("langgraph"), "Instala LangGraph")
    def test_evaluacion_reglas_con_grafo_real_y_json(self):
        with patch.object(es, "ROOT", self.root), patch("agents.supervisor.elegir_con_ollama", side_effect=AssertionError("No LLM")), patch("builtins.print"):
            informe = es.ejecutar_evaluacion(sin_ia=True)
        self.assertEqual(informe["resumen"]["resultados_correctos"], 11)
        self.assertEqual(informe["resumen"]["exitos_nativos"], 0)
        paths = list((self.root / "reports/evaluaciones").glob("*/evaluacion_supervisor.json"))
        self.assertEqual(len(paths), 1)
        self.assertEqual(json.loads(paths[0].read_text()), informe)


class AuditoriaTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run = crear_demo(self.root)

    def test_historica_conserva_las_caducadas(self):
        filas, meta = rag.cargar_captura_historica(self.root, self.run.name)
        self.assertEqual((len(filas), meta["total_captura"]), (3, 3))
        with self.assertRaisesRegex(rag.RagError, "No quedan"):
            rag.cargar_captura(self.root, self.run.name, now=datetime(2100, 1, 1, tzinfo=timezone.utc))

    def test_rutas_fuera_de_la_captura(self):
        for p in ("../otro.csv", self.root / "otro.csv"):
            with self.assertRaises(PanelError):
                ruta_local(self.run, p)

    def test_no_se_siguen_enlaces_simbolicos(self):
        informe = self.run / "informe.md"
        externo = self.root / "externo.md"
        informe.rename(externo)
        try:
            informe.symlink_to(externo)
        except (OSError, NotImplementedError):
            self.skipTest("El entorno no permite enlaces simbólicos")
        with self.assertRaises(PanelError):
            cargar_resultados(self.root, self.run.name)

    def test_no_se_sigue_directorio_procesado_simbolico(self):
        p = self.run / "processed"
        fuera = self.root / "externo"
        p.rename(fuera)
        try:
            p.symlink_to(fuera, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("El entorno no permite enlaces simbólicos")
        with self.assertRaises(rag.RagError):
            rag.cargar_captura_historica(self.root, self.run.name)

    def test_clasificador_rechaza_csv_modificado_antes_de_inferir(self):
        state = json.loads((self.run / "estado.json").read_text())
        state.update(modelo="llama3.2:3b", sin_ia=False, analisis=json.loads((self.run / "analisis.json").read_text()),
                     calidad=json.loads((self.run / "processed/intento_1/calidad.json").read_text()))
        p = self.run / "processed/intento_1/ofertas_clean.csv"
        p.write_bytes(p.read_bytes().replace(b"PostgreSQL", b"MySQL"))
        with patch("graph.clasificar_ofertas") as modelo:
            out = clasificador(state)
        modelo.assert_not_called()
        self.assertEqual(out["clasificacion"]["estado"], "error")
