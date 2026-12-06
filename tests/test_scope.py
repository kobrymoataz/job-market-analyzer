"""Exclusión geográfica y conservación de las capturas anteriores."""

import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agents.scope import POLITICA_AMBITO, fuera_ambito, referencia_excluida
from agents.collector import collect_demo, collect_offers, CollectionError, export_csv
from agents.quality import clean_offers, process_csv, read_csv
from agents.analyzer import analyze_offers, AnalysisError
from agents.classifier import clasificar_ofertas
from graph import ejecutar_flujo, WorkflowError
from panel_data import cargar_resultados, historial, PanelError
from scripts.evaluar_reales import captura_local
from test_collector import response, FIXTURE
from test_panel_data import crear_demo


class ScopeTests(unittest.TestCase):
    def test_country_names_and_html(self):
        for text in ('Countries: Spain, Israel, France', 'ISRAEL', 'Israël', 'إسرائيل', 'ישראל',
                     'Isr&#97;el', '<p>Israel</p><p>France</p>', 'Isr<b>ae</b>l', 'https://example.invalid/Israel', 'https://empresa.co.il/jobs'):
            with self.subTest(text=text):
                self.assertTrue(referencia_excluida(text))
        for text in ('Build IL compiler and ISR handlers', 'HTML', 'Spain', 'Basil', 'Israelite history'):
            self.assertFalse(referencia_excluida(text), text)

    def test_codes_only_in_geography(self):
        for code in ('IL', 'ISR', 'ES | IL', 'il'):
            self.assertTrue(fuera_ambito({'restricciones_pais': code}))
        self.assertTrue(fuera_ambito({'locationRestrictions': [{'alpha2': 'IL'}]}))
        self.assertFalse(fuera_ambito({'descripcion': 'Python, IL, ISR'}))
        self.assertFalse(fuera_ambito({'locationRestrictions': [{'alpha2': 'ES'}]}))

    def test_query_blocked_before_network(self):
        with patch('agents.collector.requests.Session') as session:
            with self.assertRaises(CollectionError):
                collect_offers('developer Israel')
            session.assert_not_called()
        with patch('graph.construir_grafo') as graph:
            with self.assertRaises(WorkflowError):
                ejecutar_flujo(keywords='Israel')
            graph.assert_not_called()

    def test_collect_excludes_complete_offer_and_keeps_source(self):
        items = json.loads(FIXTURE.read_text())['jobs']
        items[0]['description'] += ' Work from Spain, Israel, France.'
        items[1]['locationRestrictions'] = [{'alpha2':'ES'}, {'alpha2':'IL'}]
        original = copy.deepcopy(items)
        stats = {}
        with patch('agents.collector.requests.Session') as session:
            session.return_value.__enter__.return_value.get.return_value = response({'jobs':items})
            rows = collect_offers(pages=1, estadisticas=stats)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], items[2]['guid'])
        self.assertEqual(rows[0]['descripcion'], items[2]['description'])
        self.assertEqual(items, original)
        self.assertEqual(stats, {'revisadas':3, 'descartadas_ambito':2})

    def test_quality_filters_legacy_without_editing_raw(self):
        rows = collect_demo(FIXTURE)
        rows[0]['descripcion'] += ' Countries: Israel and Spain.'
        rows[1]['restricciones_pais'] = 'ES | IL'
        with TemporaryDirectory() as d:
            root = Path(d)
            raw, clean, report = root/'raw.csv', root/'clean.csv', root/'quality.json'
            export_csv(rows, raw)
            original = raw.read_bytes()
            result = process_csv(raw, clean, report, 'DEMO_FICTICIO')
            self.assertEqual(raw.read_bytes(), original)
            self.assertEqual(result['registros_validos'], 1)
            self.assertEqual(result['motivos_rechazo']['fuera_ambito_geografico'], 2)
            self.assertEqual(result['politica_ambito'], POLITICA_AMBITO)
            self.assertFalse(fuera_ambito(read_csv(clean)[0]))
            self.assertEqual(analyze_offers(read_csv(clean)[0], 'DEMO_FICTICIO')['resumen']['total_ofertas'],1)

    def test_analyzer_refuses_unfiltered_input(self):
        rows, _ = clean_offers(collect_demo(FIXTURE), 'DEMO_FICTICIO')
        rows[0]['descripcion'] += ' Remote in Israel.'
        with self.assertRaises(AnalysisError):
            analyze_offers(rows, 'DEMO_FICTICIO')

    def test_classifier_does_not_send_excluded_text(self):
        rows = [{'id':'a','titulo':'Backend','descripcion':'Remote in Israel'}]
        with patch('agents.classifier._predecir') as call:
            result = clasificar_ofertas(rows)
            call.assert_not_called()
        self.assertEqual(result['resultados'][0]['motivo'], 'fuera_ambito_geografico')
        self.assertEqual(result['sin_clasificar'], 1)

    def test_legacy_real_history_not_visible_or_labelled(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            run = crear_demo(root, 'real_antigua')
            state = json.loads((run/'estado.json').read_text())
            state.update(demo=False, fuente='Himalayas')
            (run/'estado.json').write_text(json.dumps(state))
            self.assertEqual(historial(root), [])
            with self.assertRaisesRegex(PanelError,'Captura anterior'):
                cargar_resultados(root, run.name)
            with self.assertRaisesRegex(ValueError,'Captura anterior'):
                captura_local(run)
