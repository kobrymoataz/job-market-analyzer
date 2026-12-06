"""Pruebas del contrato de herramientas, seguridad, cálculo y grafo del supervisor."""

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agents import rag, supervisor as s
from scripts.comprobar_supervisor import comprobar_resultado
from test_panel_data import crear_demo
from test_panel_classifier import demo_clasificado

HAS_GRAPH = importlib.util.find_spec("langgraph") is not None


def mensaje(*llamadas):
    return {"role": "assistant", "content": "Un texto que nunca se presenta al usuario.",
            "tool_calls": [{"type": "function", "function": {"name": n, "arguments": a}} for n, a in llamadas]}


class PlanTests(unittest.TestCase):
    def test_native_tool_calls(self):
        plan = s.validar_plan(mensaje(("estadisticas", {}), ("ranking", {"limite": 3})))
        self.assertEqual(plan, [{"herramienta": "estadisticas", "argumentos": {}},
                                {"herramienta": "ranking", "argumentos": {"limite": 3}}])

    def test_string_arguments_and_canonical_order(self):
        plan = s.validar_plan(mensaje(("buscar_competencias", '{"competencias":["sql","python"],"coincidencia":"todas"}')))
        self.assertEqual(plan[0]["argumentos"], {"competencias": ["Python", "SQL"], "coincidencia": "todas"})

    def test_text_without_tool_calls_not_executed(self):
        self.assertEqual(s.validar_plan({"role": "assistant", "content": '{"name":"estadisticas","arguments":{}}'}), [])

    def test_invalid_plans(self):
        for m in (None, {}, {"role":"user","tool_calls":[]}, {"role":"assistant","tool_calls":{}},
                  mensaje(("estadisticas", {}), ("ranking", {"limite":3}), ("clasificacion",{}), ("consulta_semantica",{})),
                  mensaje(("estadisticas", {}), ("estadisticas", {})),
                  mensaje(("ranking", {"limite":2}), ("os.system", {"cmd":"ls"})),
                  {"role":"assistant","tool_calls":[{"function":{"name":"ranking"}}]}):
            with self.subTest(m=m), self.assertRaises(s.SupervisorError):
                s.validar_plan(m)

    def test_invalid_arguments(self):
        for n, a in (("ranking", {"limite": True}), ("ranking", {"limite": 11}), ("ranking", {"limite": 0}),
                     ("ranking", {"limite": "3"}), ("ranking", '{"limite":3,"limite":4}'),
                     ("ranking", {"limite": 3, "url":"https://example.invalid"}),
                     ("estadisticas", {"ejecucion":"otra"}), ("consulta_semantica", {"pregunta":"otra"}),
                     ("buscar_competencias", {"competencias":["Python","python"],"coincidencia":"todas"}),
                     ("buscar_competencias", {"competencias":["desconocida"],"coincidencia":"todas"}),
                     ("buscar_competencias", {"competencias":[],"coincidencia":"todas"}),
                     ("buscar_competencias", {"competencias":["Python"],"coincidencia":"xor"}),
                     ("buscar_competencias", {"competencias":"Python","coincidencia":"todas"})):
            with self.subTest(n=n,a=a), self.assertRaises(s.SupervisorError):
                s.validar_llamada(n,a)

    def test_ollama_adapter_native_tools_not_json_router(self):
        with patch("agents.rag._post", return_value={"message":mensaje(("ranking",{"limite":3})), "done_reason":"stop"}) as post:
            self.assertEqual(s.elegir_con_ollama("What are the top 3 skills?", "llama3.2:3b"), s.plan_reglas("What are the top 3 skills?"))
        session, endpoint, payload, timeout = post.call_args.args
        self.assertFalse(session.trust_env)
        self.assertEqual(endpoint,"/api/chat")
        self.assertEqual(payload["tools"],s.TOOLS)
        self.assertNotIn("format",payload)
        self.assertFalse(payload["stream"])
        self.assertEqual(timeout,90)

    def test_adapter_rejects_truncation(self):
        with patch("agents.rag._post", return_value={"message":mensaje(("estadisticas",{})), "done_reason":"length"}):
            with self.assertRaises(s.SupervisorError):
                s.elegir_con_ollama("How many offers?", "llama3.2:3b")

    def test_rules_and_or(self):
        self.assertEqual(s.plan_reglas("Which offers mention Python and SQL?")[0]["argumentos"],
                         {"competencias":["Python","SQL"],"coincidencia":"todas"})
        self.assertEqual(s.plan_reglas("¿Qué ofertas mencionan Docker o k8s?")[0]["argumentos"],
                         {"competencias":["Docker","Kubernetes"],"coincidencia":"alguna"})
        self.assertFalse(s.plan_reglas("Which offers mention Python or SQL and Docker?"))
        self.assertFalse(s.plan_reglas("Which offers mention Python and desconocida?"))

    def test_rules_exact_stats_ranking_classification(self):
        self.assertEqual(s.plan_reglas("¿Cuántas ofertas hay?")[0]["herramienta"],"estadisticas")
        self.assertEqual(s.plan_reglas("What are the top 3 skills?")[0]["argumentos"],{"limite":3})
        self.assertEqual(s.plan_reglas("Distribución profesional")[0]["herramienta"],"clasificacion")
        self.assertFalse(s.plan_reglas("top 99 skills"))

    def test_no_ai_never_calls_model(self):
        with patch("agents.supervisor.elegir_con_ollama", side_effect=AssertionError("LLM no permitido")) as model:
            self.assertEqual(s.decidir("How many offers?","llama3.2:3b",True)[1],"reglas")
            self.assertEqual(s.decidir("Describe job duties","llama3.2:3b",True)[1],"sin_plan")
        model.assert_not_called()

    def test_wrong_native_plan_falls_back_transparently(self):
        with patch("agents.supervisor.elegir_con_ollama", return_value=s.validar_plan(mensaje(("consulta_semantica",{})))):
            plan, modo, aviso = s.decidir("Which offers mention Python and SQL?","llama3.2:3b")
        self.assertEqual(modo,"respaldo_reglas")
        self.assertEqual(plan,s.plan_reglas("Which offers mention Python and SQL?"))
        self.assertTrue(aviso)

    def test_reintento_nativo_corrige_operador_observado(self):
        for pregunta, incorrecto, correcto in (
                ("Which offers mention Python and SQL?", "alguna", "todas"),
                ("Which offers mention Python or SQL?", "todas", "alguna")):
            with self.subTest(pregunta=pregunta):
                respuestas = [{"message": mensaje(("buscar_competencias", {"competencias": ["Python", "SQL"], "coincidencia": op}))}
                              for op in (incorrecto, correcto)]
                with patch("agents.rag._post", side_effect=respuestas) as post:
                    plan, modo, aviso = s.decidir(pregunta, "llama3.2:3b")
                self.assertEqual(post.call_count, 2)
                self.assertEqual(modo, "tool_calling")
                self.assertEqual(plan, s.plan_reglas(pregunta))
                self.assertIn("reintento guiado", aviso)
                herramientas = post.call_args.args[2]["tools"]
                esquema = next(t for t in herramientas if t["function"]["name"] == "buscar_competencias")
                self.assertEqual(esquema["function"]["parameters"]["properties"]["coincidencia"]["enum"], [correcto])
                self.assertEqual(s.TOOLS[2]["function"]["parameters"]["properties"]["coincidencia"]["enum"], ["todas", "alguna"])

    def test_reintento_incorrecto_no_cuenta_como_tool_calling(self):
        pregunta = "Which offers mention Python and SQL?"
        err = {"message": mensaje(("buscar_competencias", {"competencias": ["Python", "SQL"], "coincidencia": "alguna"}))}
        with patch("agents.rag._post", return_value=err) as post:
            plan, modo, aviso = s.decidir(pregunta, "llama3.2:3b")
        self.assertEqual(post.call_count, 2)
        self.assertEqual((plan, modo), (s.plan_reglas(pregunta), "respaldo_reglas"))
        self.assertIn("siguió siendo incorrecta", aviso)

    def test_competencias_distintas_no_se_corrigen_silenciosamente(self):
        pregunta = "Which offers mention Python and SQL?"
        err = {"message": mensaje(("buscar_competencias", {"competencias": ["Python", "Docker"], "coincidencia": "alguna"}))}
        with patch("agents.rag._post", return_value=err) as post:
            plan, modo, _ = s.decidir(pregunta, "llama3.2:3b")
        post.assert_called_once()
        self.assertEqual((plan, modo), (s.plan_reglas(pregunta), "respaldo_reglas"))

    def test_model_unavailable_and_unknown_question(self):
        with patch("agents.supervisor.elegir_con_ollama", side_effect=s.SupervisorError("Ollama no disponible")):
            self.assertEqual(s.decidir("How many offers?","llama3.2:3b")[1],"respaldo_reglas")
            self.assertEqual(s.decidir("Describe job duties","llama3.2:3b")[:2],([],"sin_plan"))

    def test_unknown_explicit_skills_are_not_silently_removed(self):
        with patch("agents.supervisor.elegir_con_ollama") as elegir:
            self.assertEqual(s.decidir("Which offers mention Python and desconocida?","llama3.2:3b")[:2],([],"sin_plan"))
        elegir.assert_not_called()


class ToolTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.root=Path(temp.name); self.run=crear_demo(self.root)
        self.c=s._cargar(self.root,self.run.name,"How many offers?","llama3.2:3b")

    def tool(self,n,**args):
        return s.ejecutar_herramienta(self.c,{"herramienta":n,"argumentos":args})

    def test_exact_stats(self):
        self.assertEqual(self.tool("estadisticas")["datos"]["total_ofertas"],3)
        self.assertEqual(self.tool("estadisticas")["datos"]["competencias_distintas_detectadas"],7)

    def test_exact_ranking(self):
        self.assertEqual([x["competencia"] for x in self.tool("ranking",limite=3)["datos"]["competencias"]], ["Python","Docker","ETL"])

    def test_and_requires_same_offer_and_whole_words(self):
        d=self.tool("buscar_competencias",competencias=["Python","SQL"],coincidencia="todas")["datos"]
        self.assertEqual(d["total_coincidencias"],1)
        self.assertEqual(d["ofertas"][0]["oferta_id"],"demo-1")
        self.assertEqual({e["cita"] for e in d["ofertas"][0]["menciones"]},{"Python","SQL"})

    def test_or_and_zero(self):
        d=self.tool("buscar_competencias",competencias=["Python","SQL"],coincidencia="alguna")["datos"]
        self.assertEqual(d["total_coincidencias"],2)
        self.assertEqual(self.tool("buscar_competencias",competencias=["Kubernetes"],coincidencia="todas")["datos"]["total_coincidencias"],0)

    def test_real_failure_pattern_synthetic_full_description(self):
        # No se copia ni publica una oferta real. Reproduce evidencia dispersa en un texto largo.
        ofertas=[(1, {"id":"a","titulo":"AI Engineer","descripcion":"Contexto. "*1000+"Strong programming skills in Python. Experience with SQL.","url":"https://example.invalid/a"}),
                 (2, {"id":"b","titulo":"Data Engineer","descripcion":"Python and PostgreSQL","url":"https://example.invalid/b"})]
        d=s.buscar_menciones(ofertas,["Python","SQL"],"todas")
        self.assertEqual([o["oferta_id"] for o in d["ofertas"]],["a"])

    def test_classification_not_invented(self):
        self.assertEqual(self.tool("clasificacion")["estado"],"no_disponible")

    def test_verified_classification(self):
        with TemporaryDirectory() as temp:
            root=Path(temp); run,_=demo_clasificado(root)
            c=s._cargar(root,run.name,"Distribución profesional","llama3.2:3b")
            d=s.ejecutar_herramienta(c,{"herramienta":"clasificacion","argumentos":{}})
            self.assertEqual(d["estado"],"ok")
            self.assertEqual(d["datos"]["categorias"]["data"],1)
            self.assertIn("histórica",d["datos"]["alcance"])

    def test_tampered_capture_rejected_before_planning(self):
        p=self.run/"processed/intento_1/ofertas_clean.csv"; p.write_bytes(p.read_bytes()+b"\n")
        with patch("agents.supervisor.elegir_con_ollama") as elegir, self.assertRaises(s.SupervisorError):
            s.consultar_supervisor(self.root,self.run.name,"How many offers?")
        elegir.assert_not_called()

    def test_scope_and_path_checked_before_model(self):
        for name,q in (("../demo_prueba","Python"),(self.run.name,"Israel"),(self.run.name,""),(self.run.name,"x"*401)):
            with self.subTest(name=name,q=q),patch("agents.supervisor.elegir_con_ollama") as elegir, self.assertRaises(s.SupervisorError):
                s.consultar_supervisor(self.root,name,q)
            elegir.assert_not_called()

    def test_rag_delegation_and_abstention_visible(self):
        r={**self.c.meta,"modo":"sin_evidencia","respuesta":"","referencias":[],"aviso":None,"fuentes":[]}
        with patch("agents.rag.consultar",return_value=r) as consultar:
            out=self.tool("consulta_semantica")
        self.assertEqual(out["estado"],"sin_evidencia")
        self.assertEqual(out["datos"]["modo"],"sin_evidencia")
        consultar.assert_called_once_with(self.root,self.run.name,self.c.pregunta,modelo=self.c.modelo)

    def test_rag_rejects_cross_capture(self):
        r={**self.c.meta,"ejecucion":"demo_otra","modo":"rag"}
        with patch("agents.rag.consultar",return_value=r):
            out=self.tool("consulta_semantica")
        self.assertEqual(out["estado"],"error")
        self.assertNotIn("datos",out)

    def test_rag_unavailable_preserves_error(self):
        with patch("agents.rag.consultar",side_effect=rag.RagError("No disponible")):
            self.assertEqual(self.tool("consulta_semantica")["estado"],"error")


@unittest.skipUnless(HAS_GRAPH,"Instala LangGraph para probar rutas dinámicas")
class GraphTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name); self.run=crear_demo(self.root)

    def query(self,q,**kwargs):
        return s.consultar_supervisor(self.root,self.run.name,q,**kwargs)

    def test_three_rule_routes_and_strict_checker(self):
        from scripts.comprobar_supervisor import CASOS
        with patch("agents.supervisor.elegir_con_ollama",side_effect=AssertionError("No LLM")),patch("agents.rag.consultar",side_effect=AssertionError("No RAG")):
            for q,n in CASOS:
                with self.subTest(n=n):
                    comprobar_resultado(self.query(q,sin_ia=True),n,True)

    def test_native_plan_multiple_tools_and_trace(self):
        plan=s.validar_plan(mensaje(("ranking",{"limite":2}),("estadisticas",{})))
        with patch("agents.supervisor.elegir_con_ollama",return_value=plan),patch("agents.rag.consultar") as rag_call:
            r=self.query("Show counts and top two skills together")
        self.assertEqual(r["modo"],"tool_calling")
        self.assertEqual(r["estado"],"completado")
        self.assertEqual([x["agente"] for x in r["traza"]],["supervisor","ranking","estadisticas","finalizar"])
        rag_call.assert_not_called()

    def test_partial_and_no_classification(self):
        plan=s.validar_plan(mensaje(("estadisticas",{}),("clasificacion",{})))
        with patch("agents.supervisor.elegir_con_ollama",return_value=plan):
            r=self.query("Counts and category distribution")
        self.assertEqual(r["estado"],"parcial")
        self.assertEqual([x["estado"] for x in r["resultados"]],["ok","no_disponible"])

    def test_no_plan_does_not_run_tools(self):
        with patch("agents.supervisor.ejecutar_herramienta",side_effect=AssertionError("No tool")):
            r=self.query("Pregunta no reconocida",sin_ia=True)
        self.assertEqual((r["modo"],r["estado"],r["resultados"]),("sin_plan","sin_resultados",[]))

    def test_checker_rejects_fallback_even_if_correct(self):
        with patch("agents.supervisor.elegir_con_ollama",return_value=[]):
            r=self.query("How many offers?")
        self.assertEqual(r["modo"],"respaldo_reglas")
        with self.assertRaises(RuntimeError):
            comprobar_resultado(r,"estadisticas")

    def test_cli_supervisor_demo(self):
        import subprocess,sys
        p=subprocess.run([sys.executable,"main.py","supervisor",self.run.name,"--pregunta","How many offers?","--sin-ia","--output-dir",str(self.root)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["resultados"][0]["datos"]["total_ofertas"],3)

    def test_rag_route_returns_only_verified_data(self):
        c=s._cargar(self.root,self.run.name,"Describe technical profile","llama3.2:3b")
        fragmentos,_=rag.fragmentar(c.ofertas)
        fuente={**next(f for f in fragmentos if f["oferta_id"]=="demo-2"),"referencia":"F1","distancia_coseno":0.1}
        decision={"respuesta":"ETL, Python y PostgreSQL. [F1]","referencias":[{"id":"F1","cita":"ETL, Python y PostgreSQL."}]}
        with patch("agents.supervisor.elegir_con_ollama",return_value=s.validar_plan(mensaje(("consulta_semantica",{})))), \
             patch("agents.rag.recuperar",return_value=[fuente]), \
             patch("agents.rag._post",return_value={"message":{"content":json.dumps(decision)}}):
            out=self.query(c.pregunta)
        self.assertEqual(out["estado"],"completado")
        self.assertEqual(out["resultados"][0]["datos"]["respuesta"],decision["respuesta"])
