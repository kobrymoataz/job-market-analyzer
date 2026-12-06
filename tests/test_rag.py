"""Pruebas de RAG sin red: evidencia, aislamiento, ámbito y adaptador vectorial."""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

from agents import rag
from test_panel_data import crear_demo


def fuente(id_="F1", texto="ETL, Python y PostgreSQL."):
    return {"referencia": id_, "texto": texto, "titulo": "Ingeniero de datos",
            "fila": 2, "id": "2-0", "oferta_id": "demo-2", "url": "https://example.invalid/demo/2",
            "inicio": 0, "fin": len(texto), "distancia_coseno": 0.1}


class CapturaTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)
        self.carpeta = crear_demo(self.raiz)

    def test_captura_y_huella(self):
        ofertas, meta = rag.cargar_captura(self.raiz, self.carpeta.name)
        self.assertEqual(len(ofertas), 3)
        self.assertEqual(meta["fuente"], "DEMO_FICTICIO")
        self.assertEqual(meta["ofertas_indexadas"], 3)
        self.assertEqual(len(meta["sha256_entrada"]), 64)

    def test_modificacion_rechazada(self):
        p = self.carpeta / "processed/intento_1/ofertas_clean.csv"
        p.write_bytes(p.read_bytes().replace(b"PostgreSQL", b"Otro"))
        with patch("agents.rag.recuperar") as recuperar, self.assertRaises(rag.RagError):
            rag.consultar(self.raiz, self.carpeta.name, "Python")
        recuperar.assert_not_called()

    def test_ejecucion_invalida_o_ambito_rechazado(self):
        with patch("agents.rag.recuperar") as recuperar:
            for nombre, pregunta in (("../demo_prueba", "Python"), (self.carpeta.name, "Israel"),
                                     (self.carpeta.name, ""), (self.carpeta.name, "x"*401)):
                with self.subTest(nombre=nombre, pregunta=pregunta), self.assertRaises(rag.RagError):
                    rag.consultar(self.raiz, nombre, pregunta)
            recuperar.assert_not_called()

    def test_caducadas_no_indexadas(self):
        with self.assertRaisesRegex(rag.RagError, "No quedan"):
            rag.cargar_captura(self.raiz, self.carpeta.name, now=datetime(2100, 1, 1, tzinfo=timezone.utc))

    def test_fuente_fuera_de_ambito_aun_con_hash(self):
        from hashlib import sha256
        p = self.carpeta / "processed/intento_1/ofertas_clean.csv"
        p.write_bytes(p.read_bytes().replace(b"PostgreSQL", b"Israel"))
        a = self.carpeta / "analisis.json"
        d = json.loads(a.read_text())
        d["sha256_entrada"] = sha256(p.read_bytes()).hexdigest()
        a.write_text(json.dumps(d))
        with self.assertRaisesRegex(rag.RagError, "no admitidos"):
            rag.cargar_captura(self.raiz, self.carpeta.name)

    def test_consulta_con_respuesta_simulada(self):
        with patch("agents.rag.recuperar", return_value=[fuente()]), patch("agents.rag.generar", return_value=("Python [F1]", [{"id":"F1","cita":"ETL, Python"}])):
            r = rag.consultar(self.raiz, self.carpeta.name, "Data engineering")
        self.assertEqual(r["modo"], "rag")
        self.assertEqual(r["ejecucion"], self.carpeta.name)
        self.assertEqual(r["fragmentos_indexados"], 3)
        self.assertFalse((self.carpeta / "rag.json").exists())

    def test_reintento_extractivo_del_error_observado(self):
        malo = {"respuesta": "Un ingeniero de datos es responsable de la extracción, transformación y carga de datos, utilizando tecnologías como Python y PostgreSQL.",
                "referencias": [{"id": "F1", "cita": "ETL"}]}
        respuestas = [{"message": {"content": json.dumps(malo)}},
                      {"message": {"content": '{"seleccion": ["E1"]}'}}]
        with patch("agents.rag.recuperar", return_value=[fuente()]), patch("agents.rag._post", side_effect=respuestas) as post:
            r = rag.consultar(self.raiz, self.carpeta.name, "Describe the technical profile of the data engineer in the sample.")
        self.assertEqual(post.call_count, 2)
        self.assertEqual((r["modo"], r["estrategia_respuesta"]), ("rag", "extractiva"))
        self.assertEqual(r["respuesta"], "ETL, Python y PostgreSQL. [F1]")
        self.assertEqual(r["referencias"], [{"id": "F1", "cita": "ETL, Python y PostgreSQL."}])
        self.assertIn("Síntesis rechazada", r["aviso"])
        self.assertEqual(rag.validar_respuesta({"respuesta": r["respuesta"], "referencias": r["referencias"]}, r["fuentes"]), (r["respuesta"], r["referencias"]))

    def test_reintento_extractivo_fallido_conserva_respaldo(self):
        with patch("agents.rag.recuperar", return_value=[fuente()]), \
             patch("agents.rag.generar", side_effect=rag.RagRespuestaError("Cita inválida")), \
             patch("agents.rag.generar_extractivo", side_effect=rag.RagError("Selección inválida")) as segundo:
            r = rag.consultar(self.raiz, self.carpeta.name, "Data engineering")
        segundo.assert_called_once()
        self.assertEqual((r["modo"], r["respuesta"], r["referencias"], r["estrategia_respuesta"]), ("respaldo", "", [], None))
        self.assertIn("Selección inválida", r["aviso"])

    def test_solo_recuperacion_no_llama_generador(self):
        with patch("agents.rag.recuperar", return_value=[fuente()]), patch("agents.rag.generar") as generar:
            r = rag.consultar(self.raiz, self.carpeta.name, "Data engineering", solo_busqueda=True)
        generar.assert_not_called()
        self.assertEqual(r["modo"], "solo_busqueda")
        self.assertIsNone(r["modelo_respuesta"])

    def test_respaldo_no_inventa_respuesta(self):
        with patch("agents.rag.recuperar", return_value=[fuente()]), patch("agents.rag.generar", side_effect=rag.RagError("Fallo")):
            r = rag.consultar(self.raiz, self.carpeta.name, "Data engineering")
        self.assertEqual((r["modo"], r["respuesta"], r["referencias"]), ("respaldo", "", []))
        self.assertEqual(len(r["fuentes"]), 1)
        self.assertIn("Motivo: Fallo", r["aviso"])


class FragmentosTests(unittest.TestCase):
    def test_solape_recorte_y_posiciones(self):
        texto = "abcd" * 2500
        fs, n = rag.fragmentar([(4, {"id":"a","titulo":"Datos","url":"https://example.invalid/a","descripcion":texto})])
        self.assertEqual(n, 1)
        self.assertEqual(fs[1]["inicio"], rag.TAM_FRAGMENTO-rag.SOLAPE)
        self.assertEqual(fs[-1]["fin"], rag.MAX_TEXTO)
        self.assertEqual(len({f["id"] for f in fs}), len(fs))
        for f in fs:
            self.assertEqual(f["texto"], texto[f["inicio"]:f["fin"]])


class RespuestaTests(unittest.TestCase):
    def test_cita_literal_y_abstencion(self):
        d = {"respuesta":"Menciona Python [F1].", "referencias":[{"id":"F1","cita":"ETL, Python"}]}
        self.assertEqual(rag.validar_respuesta(d, [fuente()]), (d["respuesta"], d["referencias"]))
        self.assertEqual(rag.validar_respuesta({"respuesta":"", "referencias":[]}, [fuente()]), ("", []))

    def test_citas_inventadas_o_fuentes_incorrectas(self):
        for texto, id_, cita in [("SQL [F1]", "F1", "MongoDB y SQL"), ("SQL [F2]", "F2", "ETL, Python"),
                                 ("Python", "F1", "ETL, Python"), ("Python [F2]", "F1", "ETL, Python"),
                                 ("Israel [F1]", "F1", "ETL, Python"), ("http://externo [F1]", "F1", "ETL, Python")]:
            with self.subTest(texto=texto), self.assertRaises(rag.RagError):
                rag.validar_respuesta({"respuesta":texto,"referencias":[{"id":id_,"cita":cita}]}, [fuente()])

    def test_generacion_extractiva_sin_marca_observada(self):
        d = {"respuesta": "ETL, Python y PostgreSQL",
             "referencias": [{"id": "F1", "cita": "ETL, Python y PostgreSQL."}]}
        with patch("agents.rag._post", return_value={"message": {"content": json.dumps(d)}}):
            texto, citas = rag.generar(None, "llama3.2:3b", "Tecnologias", [fuente()])
        self.assertEqual(texto, "ETL, Python y PostgreSQL [F1]")
        self.assertEqual(citas, d["referencias"])
        self.assertEqual(rag.validar_respuesta({"respuesta": texto, "referencias": citas}, [fuente()]), (texto, citas))
        self.assertEqual(d["respuesta"], "ETL, Python y PostgreSQL")

    def test_formato_extractivo_no_admite_citas_falsas(self):
        for id_, cita in [("F2", "ETL, Python y PostgreSQL."), ("F1", "ETL, Python y MongoDB.")]:
            d = {"respuesta": cita.removesuffix("."), "referencias": [{"id": id_, "cita": cita}]}
            with self.subTest(id=id_, cita=cita), patch("agents.rag._post", return_value={"message": {"content": json.dumps(d)}}):
                with self.assertRaises(rag.RagError):
                    rag.generar(None, "llama3.2:3b", "Tecnologias", [fuente()])

    def test_formato_extractivo_no_repara_afirmaciones_o_marcas_incorrectas(self):
        cita = {"id": "F1", "cita": "ETL, Python y PostgreSQL."}
        for texto, referencias in [("Python es obligatorio", [cita]),
                                    ("ETL, Python y PostgreSQL [F2]", [cita]),
                                    ("ETL, Python y PostgreSQL", [cita, {"id": "F2", "cita": "JavaScript y React."}]),
                                    ("ETL, Python y PostgreSQL", []),
                                    ("ETL, Python y PostgreSQL", [None])]:
            d = {"respuesta": texto, "referencias": referencias}
            with self.subTest(texto=texto, referencias=referencias), patch("agents.rag._post", return_value={"message": {"content": json.dumps(d)}}):
                with self.assertRaises(rag.RagError):
                    rag.generar(None, "llama3.2:3b", "Tecnologias", [fuente(), fuente("F2", "JavaScript y React.")])

    def test_extractivo_rechaza_ids_falsos_duplicados_y_formato(self):
        for seleccion in (["E99"], ["E1", "E1"], ["F1"], [1], "E1", ["E1", "E2", "E3", "E4"]):
            with self.subTest(seleccion=seleccion), patch("agents.rag._post", return_value={"message": {"content": json.dumps({"seleccion": seleccion})}}):
                with self.assertRaises(rag.RagError):
                    rag.generar_extractivo(None, "llama3.2:3b", "Tecnologias", [fuente()])

    def test_extractivo_abstencion_no_inventa_respuesta(self):
        with patch("agents.rag._post", return_value={"message": {"content": '{"seleccion": []}'}}):
            self.assertEqual(rag.generar_extractivo(None, "llama3.2:3b", "Tecnologias", [fuente()]), ("", []))

    def test_candidatos_extractivos_conservan_texto_y_limites(self):
        f = fuente(texto="Tecnologías Python y SQL. " * 40)
        candidatos = rag._candidatos_extractivos([f])
        self.assertGreater(len(candidatos), 1)
        for c in candidatos.values():
            self.assertTrue(8 <= len(c["cita"]) <= 220)
            self.assertIn(c["cita"], f["texto"])
            self.assertEqual(c["id"], f["referencia"])
        self.assertFalse(rag._candidatos_extractivos([fuente(texto="ETL")]))
        self.assertFalse(rag._candidatos_extractivos([fuente(texto="https://example.invalid/no")]))

    def test_extractivo_rechaza_dos_segmentos_de_misma_fuente(self):
        with patch("agents.rag._post", return_value={"message": {"content": '{"seleccion": ["E1", "E2"]}'}}):
            with self.assertRaises(rag.RagError):
                rag.generar_extractivo(None, "llama3.2:3b", "Tecnologias", [fuente(texto="Python y SQL. " * 40)])

    def test_ollama_local_y_sin_redireccion(self):
        session = MagicMock()
        session.post.return_value.status_code = 302
        with self.assertRaises(rag.RagError):
            rag._post(session, "/api/embed", {}, 5)
        self.assertFalse(session.post.call_args.kwargs["allow_redirects"])
        with patch.dict("os.environ", {"OLLAMA_BASE_URL":"https://example.com"}):
            session.reset_mock()
            with self.assertRaises(rag.RagError):
                rag._post(session, "/api/embed", {}, 5)
            session.post.assert_not_called()

    def test_embed_404_diagnostico(self):
        session = MagicMock()
        session.post.return_value.status_code = 404
        with self.assertRaisesRegex(rag.RagError, "ollama pull nomic-embed-text:v1.5"):
            rag._embeddings(session, ["Python"])
        session.post.assert_called_once()

    def test_dimensiones_y_valores_embeddings(self):
        v = [0.0]*768
        v[0] = 1.0
        with patch("agents.rag._post", return_value={"embeddings":[v]}) as post:
            self.assertEqual(rag._embeddings(None,["hola"]), [v])
            self.assertFalse(post.call_args.args[2]["truncate"])
        for bad in ([[]], [[float("nan")]*768], [[0]*768], [[True]*768], []):
            with patch("agents.rag._post", return_value={"embeddings":bad}), self.assertRaises(rag.RagError):
                rag._embeddings(None,["hola"])

    def test_generacion_valida_schema(self):
        d = {"respuesta":"Python [F1]", "referencias":[{"id":"F1","cita":"ETL, Python"}]}
        with patch("agents.rag._post", return_value={"message":{"content":json.dumps(d)}}) as post:
            self.assertEqual(rag.generar(None,"llama3.2:3b","Python",[fuente()])[0], d["respuesta"])
            self.assertEqual(post.call_args.args[1], "/api/chat")
            self.assertEqual(post.call_args.args[2]["format"]["required"], ["respuesta","referencias"])
            self.assertNotIn("example.invalid", json.dumps(post.call_args.args[2]))


class ChromaTests(unittest.TestCase):
    def fragmentos(self):
        return [dict(fuente(), id="1-0", fila=1, titulo="Web", texto="JavaScript React"),
                dict(fuente(), id="2-0", fila=2)]

    def test_recuperacion_y_limpieza(self):
        cliente = MagicMock()
        coleccion = cliente.create_collection.return_value
        coleccion.count.return_value = 2
        coleccion.query.return_value = {"ids":[["2-0","1-0"]], "distances":[[0.1,0.8]]}
        with patch("agents.rag._cliente_chroma", return_value=cliente), patch("agents.rag._embeddings", side_effect=[[[1,0],[0,1]],[[0,1]]]):
            resultado = rag.recuperar(None, self.fragmentos(), "Data", 2)
        self.assertEqual(resultado[0]["id"], "2-0")
        self.assertEqual(resultado[0]["referencia"], "F1")
        self.assertEqual(coleccion.add.call_args.kwargs["ids"], ["1-0","2-0"])
        cliente.delete_collection.assert_called_once()

    def test_limpia_si_falla_indexacion(self):
        cliente = MagicMock()
        with patch("agents.rag._cliente_chroma", return_value=cliente), patch("agents.rag._embeddings", side_effect=rag.RagError("Fallo")):
            with self.assertRaises(rag.RagError):
                rag.recuperar(None,self.fragmentos(),"Data",1)
        cliente.delete_collection.assert_called_once()

    @unittest.skipUnless(importlib.util.find_spec("chromadb"), "Instala ChromaDB para la prueba vectorial real")
    def test_chroma_real_con_vectores_conocidos(self):
        with patch("agents.rag._embeddings", side_effect=[[[1.0,0.0],[0.0,1.0]],[[0.0,1.0]]]):
            r = rag.recuperar(None,self.fragmentos(),"Data",1)
        self.assertEqual(r[0]["id"], "2-0")
        self.assertAlmostEqual(r[0]["distancia_coseno"],0.0, places=5)


class ComprobadorTests(unittest.TestCase):
    def test_comprobador_exige_fuente_y_modo(self):
        from scripts.comprobar_rag import comprobar_resultado
        r = {"modo":"rag", "fuente":"DEMO_FICTICIO", "ofertas_indexadas":3,
             "fragmentos_indexados":3, "fuentes":[fuente()], "respuesta":"Python [F1]",
             "referencias":[{"id":"F1","cita":"ETL, Python"}]}
        comprobar_resultado(r, False)
        with self.assertRaises(RuntimeError):
            comprobar_resultado(dict(r, modo="respaldo"), False)
        with self.assertRaises(RuntimeError):
            comprobar_resultado(dict(r, fuentes=[dict(fuente(), oferta_id="demo-1")]), False)


if __name__ == "__main__":
    unittest.main()
