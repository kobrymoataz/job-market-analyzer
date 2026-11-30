"""Pruebas del panel sin navegador ni dependencias de interfaz."""

import csv
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from graph import ROOT, recolector, calidad, analizador, reporter
from panel_data import PanelError, cargar_resultados, csv_competencias, filtrar_competencias, historial


def crear_demo(raiz: Path, nombre="demo_prueba") -> Path:
    """Produce archivos reales con los nodos, sin simular la interfaz ni usar red."""
    carpeta = raiz / nombre
    state = {"demo": True, "reutilizar": False, "sin_ia": True,
             "modelo": "llama3.2:3b", "keywords": "software engineer",
             "pages": 1, "per_page": 20, "directorio": str(carpeta),
             "raw_dir": str(raiz / "raw"), "fixture": str(ROOT / "tests" / "fixtures" / "ofertas_demo.json"),
             "fuente": "DEMO_FICTICIO", "intentos": 0, "eventos": []}
    for node in (recolector, calidad, analizador, reporter):
        state.update(node(state))
    estado = {key: state.get(key) for key in ("estado", "fuente", "directorio", "demo", "reutilizar", "intentos", "error", "informe", "eventos")}
    estado["fecha_fin_utc"] = datetime.now(timezone.utc).isoformat()
    (carpeta / "estado.json").write_text(json.dumps(estado, ensure_ascii=False), encoding="utf-8")
    return carpeta


class PanelDataTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)
        self.carpeta = crear_demo(self.raiz)

    def modificar(self, relative, fn):
        path = self.carpeta / relative
        data = json.loads(path.read_text(encoding="utf-8"))
        fn(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def cargar(self):
        return cargar_resultados(self.raiz, self.carpeta.name)

    def test_carga_demo_exacta(self):
        datos = self.cargar()
        self.assertEqual(datos["estado"]["fuente"], "DEMO_FICTICIO")
        self.assertEqual(datos["analisis"]["resumen"]["total_ofertas"], 3)
        self.assertEqual(datos["calidad"]["registros_validos"], 3)
        self.assertEqual(datos["analisis"]["competencias"][0], {"competencia": "Python", "ofertas": 2, "porcentaje": 66.67})
        self.assertIn("Datos ficticios", datos["informe"])
        self.assertEqual(len(datos["estado"]["eventos"]), 4)

    def test_historial_ignora_incompletos_y_orden(self):
        (self.raiz / "demo_sin_estado").mkdir()
        (self.raiz / "otro_directorio").mkdir()
        otra = crear_demo(self.raiz, "demo_nueva")
        estado = json.loads((otra / "estado.json").read_text(encoding="utf-8"))
        estado["fecha_fin_utc"] = "2099-01-01T00:00:00+00:00"
        (otra / "estado.json").write_text(json.dumps(estado), encoding="utf-8")
        self.assertEqual([nombre for nombre, _ in historial(self.raiz)], [otra.name, self.carpeta.name])

    def test_ignora_ruta_absoluta_del_manifiesto(self):
        self.modificar("estado.json", lambda d: d.update(directorio="C:/otro/equipo"))
        self.assertEqual(self.cargar()["calidad"]["registros_validos"], 3)
        with self.assertRaises(PanelError):
            cargar_resultados(self.raiz, "../demo_prueba")

    def test_error_no_muestra_resultados_anteriores(self):
        self.modificar("estado.json", lambda d: d.update(estado="error", error="Fallo de prueba"))
        self.assertEqual(historial(self.raiz)[0][1]["estado"], "error")
        with self.assertRaises(PanelError):
            self.cargar()

    def test_rechaza_fuentes_mezcladas(self):
        self.modificar("analisis.json", lambda d: d.update(fuente="Himalayas"))
        with self.assertRaises(PanelError):
            self.cargar()

    def test_rechaza_totales_y_porcentajes_incoherentes(self):
        self.modificar("analisis.json", lambda d: d["competencias"][0].update(porcentaje=99))
        with self.assertRaises(PanelError):
            self.cargar()
        self.modificar("analisis.json", lambda d: d["competencias"][0].update(porcentaje=66.67))
        self.modificar("processed/intento_1/calidad.json", lambda d: d.update(registros_validos=2))
        with self.assertRaises(PanelError):
            self.cargar()

    def test_rechaza_metadatos_mal_formados(self):
        self.modificar("analisis.json", lambda d: d.update(consultas=42))
        with self.assertRaises(PanelError):
            self.cargar()

    def test_falta_archivo_final(self):
        (self.carpeta / "informe.md").unlink()
        with self.assertRaises(PanelError):
            self.cargar()

    def test_filtros_no_recalculan_porcentaje(self):
        ranking = self.cargar()["analisis"]["competencias"]
        resultado = filtrar_competencias(ranking, "  PYTHON ", 1)
        self.assertEqual(resultado, [ranking[0]])
        self.assertEqual(resultado[0]["porcentaje"], 66.67)
        self.assertEqual(filtrar_competencias(ranking, "inexistente"), [])
        self.assertEqual(len(ranking), 7)
        resultado[0]["ofertas"] = 0
        self.assertEqual(ranking[0]["ofertas"], 2)

    def test_exportacion_csv_agregada(self):
        ranking = self.cargar()["analisis"]["competencias"]
        filas = list(csv.DictReader(io.StringIO(csv_competencias(ranking))))
        self.assertEqual(len(filas), 7)
        self.assertEqual(filas[0], {"competencia": "Python", "ofertas": "2", "porcentaje": "66.67"})
        self.assertNotIn("descripcion", filas[0])
