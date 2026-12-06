"""Validación de los resultados opcionales y del comprobador Docker."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from graph import clasificador
from panel_data import cargar_resultados
from scripts.comprobar_docker import comprobar_resultado
from test_panel_data import crear_demo


def demo_clasificado(root, sin_ia=False):
    run = crear_demo(root)
    state = json.loads((run/'estado.json').read_text())
    state.update(directorio=str(run), modelo='llama3.2:3b', sin_ia=sin_ia,
                 analisis=json.loads((run/'analisis.json').read_text()),
                 calidad=json.loads((run/'processed/intento_1/calidad.json').read_text()))
    with patch('agents.classifier._predecir', side_effect=['backend','data','frontend']):
        state.update(clasificador(state))
    state['estado'] = 'completado'
    (run/'estado.json').write_text(json.dumps(state))
    return run, state


class PanelClassifierTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run, self.state = demo_clasificado(self.root)

    def cargar(self):
        return cargar_resultados(self.root, self.run.name)

    def test_aggregates_verified(self):
        data = self.cargar()
        c = data['clasificacion']
        self.assertIsNone(data['error_clasificacion'])
        self.assertEqual(c['clasificadas'],3)
        self.assertEqual(c['categorias']['backend'],1)
        self.assertNotIn('resultados',c)
        self.assertEqual(c['textos_recortados'],0)

    def test_hash_mismatch_preserves_analysis(self):
        p = self.run/'processed/intento_1/ofertas_clean.csv'
        p.write_bytes(p.read_bytes()+b'\n')
        data = self.cargar()
        self.assertIsNone(data['clasificacion'])
        self.assertIsNotNone(data['error_clasificacion'])
        self.assertEqual(data['analisis']['resumen']['total_ofertas'],3)

    def test_bad_rows_not_displayed(self):
        p = self.run/'clasificacion.json'
        r = json.loads(p.read_text())
        r['resultados'][0]['categoria_profesional'] = 'frontend'
        p.write_text(json.dumps(r))
        self.assertIsNotNone(self.cargar()['error_clasificacion'])

    def test_missing_file_not_displayed(self):
        (self.run/'clasificacion.json').unlink()
        self.assertIsNotNone(self.cargar()['error_clasificacion'])

    def test_strict_docker_accepts_skip_with_no_ia(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            _, state = demo_clasificado(root, sin_ia=True)
            comprobar_resultado(root,state,False,'llama3.2:3b',clasificar=True)

    def test_strict_docker_rejects_missing_classification(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            run=crear_demo(root)
            state=json.loads((run/'estado.json').read_text())
            with self.assertRaisesRegex(RuntimeError,'Clasificación demo'):
                comprobar_resultado(root,state,False,'llama3.2:3b',clasificar=True)
