"""Interfaz Streamlit del sistema multiagente. Sin consultas durante la navegación."""

import json
from pathlib import Path

from agents.collector import KEYWORDS
from agents.reporter import MODELS
from graph import ROOT, WorkflowError, ejecutar_flujo
from panel_data import PanelError, cargar_resultados, csv_competencias, filtrar_competencias, historial
from main import VERSION
from agents.rag import RagError, cargar_captura, consultar, enlace_valido
from agents.supervisor import SupervisorError, consultar_supervisor


def render(output_dir: Path | None = None, raw_dir: Path | None = None):
    import streamlit as st

    output_dir = ROOT / "reports" / "runs" if output_dir is None else output_dir
    raw_dir = ROOT / "data" / "raw" if raw_dir is None else raw_dir
    st.set_page_config(page_title="Job Market Analyzer", page_icon="📊", layout="wide")
    st.title("Job Market Analyzer")
    st.caption(f"Sistemas Multiagentes · UCLM · v{VERSION}")
    st.markdown("Análisis de competencias en ofertas de empleo remoto accesibles desde España.")

    with st.expander("Guía rápida y evaluación", expanded=False):
        st.markdown("**1.** Ejecuta la demostración sin IA para verificar el flujo. "
                    "**2.** Activa Ollama y la clasificación si lo deseas. "
                    "**3.** Consulta una captura guardada desde Supervisor o RAG.")
        st.caption("Las pestañas de análisis muestran la captura histórica; las consultas omiten caducadas conocidas. "
                   "Una mención técnica no implica un requisito obligatorio. Cobertura y exactitud son métricas diferentes.")
        st.code("python -m scripts.evaluar_supervisor --sin-ia\npython -m scripts.evaluar_supervisor", language="bash")
        st.caption("Los evaluadores se ejecutan desde la terminal; abrir esta guía no llama a la API ni al modelo.")

    with st.sidebar:
        st.header("Nueva ejecución")
        origen = st.radio("Fuente de datos", ("Demostración", "Captura local", "Himalayas: nueva consulta"), key="origen")
        demo = origen == "Demostración"
        reutilizar = origen == "Captura local"
        nueva = not demo and not reutilizar
        if demo:
            st.caption("3 ofertas ficticias. Sin consultas a Himalayas.")
        elif reutilizar:
            st.caption("Reutiliza data/raw/ofertas_raw.csv. La vigencia actual no está garantizada.")
            if not (raw_dir / "ofertas_raw.csv").is_file():
                st.warning("No existe una captura real local. Elige una consulta nueva o ejecuta collect primero.")
        else:
            st.caption("Consulta la API pública de Himalayas. Solo al pulsar Ejecutar.")
        con_ia = st.checkbox("Usar IA local (Ollama)", value=False, key="con_ia")
        clasificar = st.checkbox("Clasificar áreas profesionales", value=False, disabled=not con_ia, key="clasificar_profesional")
        st.caption("Clasificación opcional; requiere Ollama y puede aumentar el tiempo de ejecución.")
        with st.form("configuracion"):
            keywords = st.text_input("Palabras clave", value=KEYWORDS, disabled=not nueva, max_chars=200)
            pages = st.slider("Páginas", 1, 5, 2, disabled=not nueva)
            per_page = st.slider("Ofertas por página (máximo)", 1, 20, 20, disabled=not nueva)
            modelo = st.selectbox("Modelo local", MODELS, disabled=not con_ia)
            submit = st.form_submit_button("Ejecutar sistema multiagente", type="primary", disabled=reutilizar and not (raw_dir / "ofertas_raw.csv").is_file())
        st.caption("Sin IA se usan reglas. Con IA, si Ollama falla, se informa del modo de respaldo real.")
        st.divider()
        st.markdown("Fuente real: [Himalayas](https://himalayas.app/)")
        st.caption("Uso académico local. No publicar las capturas de ofertas.")
        st.caption("Ámbito: España y exclusión geográfica adicional. Se descartan ofertas completas; el historial real anterior no se muestra.")

    if submit:
        # Una ejecución fallida no debe mostrar como nueva la selección anterior.
        st.session_state["ultimo_error"] = None
        st.session_state["ejecucion_elegida"] = None
        try:
            with st.spinner("Ejecutando el sistema multiagente..."):
                resultado = ejecutar_flujo(demo=demo, reutilizar=reutilizar, sin_ia=not con_ia,
                                           clasificar=bool(con_ia and clasificar), modelo=modelo, keywords=keywords if nueva else KEYWORDS,
                                           pages=pages if nueva else 2, per_page=per_page if nueva else 20,
                                           output_dir=output_dir, raw_dir=raw_dir)
            st.session_state["ejecucion_elegida"] = Path(resultado["directorio"]).name
        except (WorkflowError, OSError, ValueError) as exc:
            st.session_state["ultimo_error"] = str(exc)

    if st.session_state.get("ultimo_error"):
        st.error("No se pudo iniciar la ejecución: " + st.session_state["ultimo_error"])
        if not st.button("Volver al historial", key="volver_historial"):
            return
        st.session_state["ultimo_error"] = None

    try:
        runs = historial(output_dir)
    except OSError:
        st.error("No se puede leer el historial local.")
        return
    if submit and st.session_state.get("ejecucion_elegida") not in dict(runs):
        st.session_state["ultimo_error"] = "El manifiesto de la nueva ejecución no está disponible."
        st.error(st.session_state["ultimo_error"])
        return
    if not runs:
        st.info("Selecciona Demostración en la barra lateral y pulsa Ejecutar sistema multiagente para empezar.")
        st.markdown("**Flujo:** Recolector → Control de calidad → Analizador → Clasificador opcional → Reporter")
        return

    st.subheader("Historial de ejecuciones")
    estados = dict(runs)
    def etiqueta(nombre):
        estado = estados[nombre]
        origen_texto = "DEMO" if estado["demo"] else "REAL"
        fecha = estado["fecha_fin_utc"][:19].replace("T", " ")
        return f"{origen_texto} | {fecha} UTC | {estado['estado']} | {nombre[-8:]}"

    opciones = list(estados)
    if st.session_state.get("ejecucion_elegida") not in opciones:
        st.session_state["ejecucion_elegida"] = opciones[0]
    nombre = st.selectbox("Ejecución guardada", opciones, format_func=etiqueta, key="ejecucion_elegida")
    estado = estados[nombre]
    st.caption(f"Identificador: {nombre}")
    if estado["demo"]:
        st.warning("DEMO: datos ficticios. No son estadísticas del mercado laboral real.")
    else:
        st.info("Datos reales de Himalayas. Muestra de empleo remoto, no representativa de todo el mercado español.")
        if estado.get("reutilizar"):
            st.caption("Captura local reutilizada; comprueba la fecha de recopilación.")
    if estado["estado"] == "error":
        st.error("Ejecución fallida: " + str(estado.get("error") or "Error no especificado."))
        st.caption("No se muestran estadísticas ni informes de una ejecución fallida.")
        mostrar_eventos(st, estado)
        return
    try:
        datos = cargar_resultados(output_dir, nombre)
    except PanelError as exc:
        st.error(str(exc))
        mostrar_eventos(st, estado)
        return
    analisis, calidad = datos["analisis"], datos["calidad"]
    resumen = analisis["resumen"]
    meta = estado["informe"]
    st.success("Ejecución completada")
    if meta["modo"] == "ollama":
        st.caption(f"Informe: Ollama local ({meta.get('modelo') or 'modelo no registrado'}).")
    else:
        st.caption("Informe: reglas locales (sin decisión de IA aceptada).")
    if meta.get("aviso"):
        st.info(str(meta["aviso"]))
    if resumen["total_ofertas"] < 50:
        st.caption("Muestra pequeña; las frecuencias son descriptivas y no deben generalizarse.")
    columnas = st.columns(4)
    for col, label, value in zip(columnas, ("Ofertas analizadas", "Empresas conocidas", "Competencias", "Cobertura de competencias"),
                                 (resumen["total_ofertas"], resumen["empresas_distintas_conocidas"], resumen["competencias_distintas_detectadas"], f"{resumen['cobertura_competencias_porcentaje']:.2f} %")):
        col.metric(label, value)
    st.caption("Consulta: " + ", ".join(analisis.get("consultas") or ["No registrada"]))
    st.caption("Captura UTC: " + ", ".join(analisis.get("fechas_recopilacion_utc") or ["No registrada"]))
    st.caption("Análisis de la captura histórica completa. No equivale al número de ofertas disponibles hoy.")
    tabs = st.tabs(["Competencias", "Distribuciones", "Calidad", "Informe", "Agentes", "Clasificación profesional", "Consulta RAG", "Supervisor y herramientas"])
    with tabs[0]:
        st.subheader("Competencias más mencionadas")
        st.caption("Porcentaje de ofertas de la muestra completa que mencionan cada competencia. Las competencias pueden coexistir.")
        filtro = st.text_input("Filtrar competencia", key="filtro_competencia")
        limite = st.selectbox("Máximo de competencias visibles", (5, 10, 20, 53), index=1, key="limite_competencias")
        ranking = filtrar_competencias(analisis["competencias"], filtro, limite)
        if ranking:
            # Las barras conservan el orden del ranking y el porcentaje original.
            st.bar_chart({"Competencia": [r["competencia"] for r in ranking],
                          "Porcentaje": [r["porcentaje"] for r in ranking]},
                         x="Competencia", y="Porcentaje", horizontal=True, sort=False, color="#286F9D")
            st.dataframe(ranking, hide_index=True)
        else:
            st.info("No hay competencias que coincidan con el filtro.")
        st.download_button("Descargar ranking completo (CSV)", csv_competencias(analisis["competencias"]).encode("utf-8-sig"),
                           file_name=f"{nombre}_competencias.csv", mime="text/csv", key="descargar_ranking")
        st.caption("Una mención no equivale necesariamente a un requisito obligatorio. El filtro visual no recalcula los porcentajes.")
    with tabs[1]:
        st.subheader("Características de las ofertas")
        for titulo, key in (("Categorías", "categorias"), ("Tipos de contrato", "tipos_contrato"), ("Niveles de experiencia", "seniority")):
            st.markdown(f"**{titulo}**")
            filas = analisis[key]
            if filas:
                principales = filas[:10]
                st.bar_chart({"Nombre": [r["nombre"] for r in principales],
                              "Ofertas": [r["ofertas"] for r in principales]},
                             x="Nombre", y="Ofertas", horizontal=True, sort=False, color="#286F9D")
                st.dataframe(filas, hide_index=True)
            else:
                st.caption("Sin información disponible.")
        st.metric("Ofertas con salario informado", f"{resumen['ofertas_con_salario_informado']} / {resumen['total_ofertas']}")
        st.caption("No se calculan medias salariales mezclando monedas o periodos. Las categorías y niveles pueden coexistir.")
        with st.expander("Valores ausentes en el análisis"):
            st.json(analisis.get("valores_ausentes", {}))
    with tabs[2]:
        st.subheader("Control de calidad")
        cols = st.columns(4)
        for col, label, key in zip(cols, ("Entrada", "Válidas", "Duplicadas", "Inválidas"),
                                   ("registros_entrada", "registros_validos", "duplicados_eliminados", "registros_invalidos")):
            col.metric(label, calidad[key])
        st.caption(f"Datos del intento final ({estado['intentos']}). Los intentos anteriores se conservan localmente.")
        for label, key in (("Motivos de rechazo", "motivos_rechazo"), ("Correcciones", "correcciones"), ("Valores ausentes", "valores_ausentes_en_validos")):
            with st.expander(label):
                st.json(calidad.get(key, {}))
    with tabs[3]:
        st.subheader("Informe de empleo")
        informe_visible = datos["informe"]
        if datos["error_clasificacion"]:
            # El informe histórico puede contener una sección ya no verificable.
            informe_visible = informe_visible.split("\n## Clasificación profesional (experimental)", 1)[0]
            informe_visible += "\n\nClasificación no verificable en esta captura. Se omite su sección.\n"
            st.warning(datos["error_clasificacion"])
        st.markdown(informe_visible, unsafe_allow_html=False)
        st.download_button("Descargar informe (Markdown)", informe_visible, file_name=f"{nombre}_informe.md", mime="text/markdown")
        st.download_button("Descargar análisis (JSON)", json.dumps(analisis, ensure_ascii=False, indent=2), file_name=f"{nombre}_analisis.json", mime="application/json")
    with tabs[4]:
        mostrar_eventos(st, estado)
        st.caption("Los eventos reflejan decisiones observables del grafo, no razonamiento interno del modelo.")

    with tabs[5]:
        st.subheader("Clasificación profesional (experimental)")
        st.caption("Predicciones de Ollama, independientes de las categorías de Himalayas. Cobertura no equivale a exactitud.")
        c = datos["clasificacion"]
        if datos["error_clasificacion"]:
            st.warning(datos["error_clasificacion"])
        elif c is None:
            st.info("Clasificación no solicitada. Activa IA local y la opción de clasificación antes de ejecutar.")
        elif c["estado"] == "error":
            st.warning("La clasificación no está disponible. Se conserva el análisis de competencias.")
        else:
            st.caption(f"Estado de clasificación: {c['estado']} · Modelo: {c.get('modelo') or 'sin IA'}")
            if c["estado"] != "completada":
                st.warning("La clasificación no está completa; las ofertas sin clasificar se muestran por separado.")
            cols = st.columns(3)
            cols[0].metric("Ofertas clasificadas", c["clasificadas"])
            cols[1].metric("Sin clasificar", c["sin_clasificar"])
            cols[2].metric("Cobertura de clasificación", f"{100*c['clasificadas']/c['total_ofertas']:.2f} %")
            filas = [{"Categoría": k, "Ofertas": v, "Porcentaje": round(100*v/c["total_ofertas"], 2)}
                     for k, v in c["categorias"].items()]
            st.bar_chart({"Categoría": [r["Categoría"] for r in filas], "Ofertas": [r["Ofertas"] for r in filas]},
                         x="Categoría", y="Ofertas", horizontal=True, sort=False, color="#286F9D")
            st.dataframe(filas, hide_index=True)
            st.caption(f"Ofertas con texto recortado: {c['textos_recortados']}. Las categorías son mutuamente excluyentes.")
            st.download_button("Descargar clasificación agregada (JSON)", json.dumps(c, ensure_ascii=False, indent=2),
                               file_name=f"{nombre}_clasificacion.json", mime="application/json", key="descargar_clasificacion")

    with tabs[6]:
        st.subheader("Consulta RAG local")
        st.caption("Solo sobre la ejecución seleccionada. No consulta Himalayas ni mezcla capturas. "
                   "Requiere Ollama y nomic-embed-text:v1.5; las preguntas en inglés pueden funcionar mejor.")
        with st.form("consulta_rag"):
            pregunta = st.text_input("Pregunta sobre las ofertas", max_chars=400, key="pregunta_rag")
            modelo_rag = st.selectbox("Modelo para la respuesta", MODELS, key="modelo_rag")
            solo_busqueda = st.checkbox("Solo recuperar fragmentos (sin respuesta generada)", key="solo_busqueda_rag")
            enviar = st.form_submit_button("Consultar RAG")
        # No conservar respuestas de otra captura ni disparar consultas al navegar.
        if enviar:
            st.session_state.pop("resultado_rag", None)
            try:
                with st.spinner("Indexando temporalmente la captura y recuperando fragmentos..."):
                    r = consultar(output_dir, nombre, pregunta, modelo=modelo_rag, solo_busqueda=solo_busqueda)
                st.session_state["resultado_rag"] = r
            except RagError as exc:
                st.error(str(exc))
        r = st.session_state.get("resultado_rag")
        if r and (r["ejecucion"] != nombre or r["sha256_entrada"] != analisis.get("sha256_entrada")):
            st.session_state.pop("resultado_rag", None)
            r = None
        if r:
            try:
                _, actual = cargar_captura(output_dir, nombre)
                if (r["sha256_entrada"] != actual["sha256_entrada"]
                        or r["ofertas_indexadas"] != actual["ofertas_indexadas"]):
                    raise RagError("La captura o su vigencia ha cambiado.")
            except RagError:
                st.session_state.pop("resultado_rag", None)
                st.warning("Resultado RAG anterior descartado. Consulta de nuevo la captura.")
                r = None
        if r:
            st.caption(f"Pregunta procesada: {r['pregunta']}")
            st.caption(f"Modo: {r['modo']} · {r['ofertas_indexadas']} ofertas · {r['fragmentos_indexados']} fragmentos")
            st.caption(f"Caducadas omitidas: {r['caducadas_omitidas']} · Ofertas con recorte: {r['ofertas_recortadas']}")
            if r["modo"] == "rag":
                st.caption(f"Estrategia: {r.get('estrategia_respuesta') or 'no indicada'}")
                st.text(r["respuesta"])
                st.caption("Referencias y citas literales verificadas; la interpretación del modelo puede contener errores.")
                for cita in r["referencias"]:
                    st.text(f"[{cita['id']}] {cita['cita']}")
            elif r["modo"] == "sin_evidencia":
                st.info("El modelo no encontró evidencia suficiente para responder.")
            if r.get("aviso"):
                st.warning(r["aviso"])
            st.caption("Candidatos recuperados: proximidad vectorial, no probabilidad de relevancia.")
            for f in r["fuentes"]:
                with st.expander(f"[{f['referencia']}] {f['titulo']}"):
                    st.text(f["texto"])
                    st.caption(f"Fila {f['fila']} · Distancia coseno: {f['distancia_coseno']:.4f}")
                    if not estado["demo"] and enlace_valido(f["url"]):
                        st.link_button("Ver oferta original", f["url"])
            if not estado["demo"]:
                st.markdown("Fuente: [Himalayas](https://himalayas.app/). Uso local; no distribuir descripciones.")

    with tabs[7]:
        st.subheader("Agente supervisor y herramientas")
        st.caption("Selección nativa de herramientas con Ollama o gramática local. Solo lectura sobre la captura seleccionada; no inicia búsquedas ni clasificaciones nuevas.")
        st.caption("Ejemplos: How many offers are in the sample? · Which offers mention Python and SQL? · What are the top 3 skills?")
        with st.form("consulta_supervisor"):
            pregunta_sup = st.text_input("Pregunta para el supervisor", max_chars=400, key="pregunta_supervisor")
            modelo_sup = st.selectbox("Modelo del supervisor", MODELS, key="modelo_supervisor")
            sin_ia_sup = st.checkbox("Sin IA: solo consultas de la gramática local", key="sin_ia_supervisor")
            enviar_sup = st.form_submit_button("Consultar supervisor")
        if enviar_sup:
            st.session_state.pop("resultado_supervisor", None)
            try:
                with st.spinner("Seleccionando y ejecutando herramientas locales..."):
                    r_sup = consultar_supervisor(output_dir, nombre, pregunta_sup,
                                                 modelo=modelo_sup, sin_ia=sin_ia_sup)
                st.session_state["resultado_supervisor"] = r_sup
            except SupervisorError as exc:
                st.error(str(exc))
        r_sup = st.session_state.get("resultado_supervisor")
        if r_sup and (r_sup["ejecucion"] != nombre or r_sup["sha256_entrada"] != analisis.get("sha256_entrada")):
            st.session_state.pop("resultado_supervisor", None)
            r_sup = None
        if r_sup:
            try:
                _, actual = cargar_captura(output_dir, nombre)
                if (r_sup["sha256_entrada"] != actual["sha256_entrada"]
                        or r_sup["ofertas_consultables"] != actual["ofertas_indexadas"]):
                    raise RagError("La captura o su vigencia ha cambiado.")
                for item in r_sup["resultados"]:
                    if item["herramienta"] == "clasificacion" and item["estado"] == "ok":
                        vigente = datos.get("clasificacion") or {}
                        if any(vigente.get(k) != item["datos"][k] for k in
                               ("estado", "modelo", "total_ofertas", "clasificadas", "sin_clasificar", "categorias")):
                            raise RagError("La clasificación guardada ha cambiado.")
            except RagError:
                st.session_state.pop("resultado_supervisor", None)
                st.warning("Resultado del supervisor descartado. Consulta de nuevo la captura.")
                r_sup = None
        if r_sup:
            st.caption(f"Pregunta del supervisor: {r_sup['pregunta']}")
            st.caption(f"Modo: {r_sup['modo']} · Estado: {r_sup['estado']} · {r_sup['ofertas_consultables']} ofertas consultables")
            if r_sup["aviso"]:
                st.warning(r_sup["aviso"])
            st.caption(r_sup["limitacion"])
            for item in r_sup["resultados"]:
                st.markdown(f"**Herramienta: {item['herramienta']}**")
                st.caption(f"Estado de herramienta: {item['estado']}")
                if item.get("aviso"):
                    st.warning(item["aviso"])
                if item["herramienta"] == "buscar_competencias" and item["estado"] == "ok":
                    d = item["datos"]
                    st.metric("Ofertas coincidentes", f"{d['total_coincidencias']} / {r_sup['ofertas_consultables']}")
                    st.caption("Operador: " + ("AND (todas)" if item['argumentos']['coincidencia'] == 'todas' else "OR (alguna)"))
                    st.caption(d["limitacion"])
                    for oferta in d["ofertas"]:
                        st.text(f"Fila {oferta['fila']}: {oferta['titulo']}")
                        st.text(" · ".join(f"{m['competencia']}: {m['cita']}" for m in oferta["menciones"]))
                        if not estado["demo"] and oferta["url"]:
                            st.link_button(f"Ver oferta original (fila {oferta['fila']})", oferta["url"])
                elif item["herramienta"] == "consulta_semantica" and item.get("datos"):
                    d = item["datos"]
                    if d.get("estrategia_respuesta"):
                        st.caption(f"Estrategia RAG: {d['estrategia_respuesta']}")
                    if d.get("aviso") and not item.get("aviso"):
                        st.warning(d["aviso"])
                    if d["respuesta"]:
                        st.text(d["respuesta"])
                    for cita in d["referencias"]:
                        st.text(f"[{cita['id']}] {cita['cita']}")
                    for f in d["fuentes"]:
                        with st.expander(f"[{f['referencia']}] {f['titulo']}"):
                            st.text(f["texto"])
                            if not estado["demo"] and enlace_valido(f["url"]):
                                st.link_button(f"Ver oferta original (supervisor {f['referencia']})", f["url"])
                    st.caption("Las citas literales se verifican; la interpretación y la recuperación pueden ser incompletas.")
                elif item["herramienta"] == "estadisticas" and item["estado"] == "ok":
                    d = item["datos"]
                    cols = st.columns(3)
                    cols[0].metric("Ofertas consultables", d["total_ofertas"])
                    cols[1].metric("Empresas conocidas", d["empresas_distintas_conocidas"])
                    cols[2].metric("Competencias detectadas", d["competencias_distintas_detectadas"])
                    st.caption(f"Cobertura de menciones: {d['cobertura_competencias_porcentaje']:.2f} %")
                elif item["herramienta"] == "ranking" and item["estado"] == "ok":
                    st.dataframe(item["datos"]["competencias"], hide_index=True)
                    st.caption("Porcentajes calculados sobre todas las ofertas consultables.")
                elif item["herramienta"] == "clasificacion" and item["estado"] == "ok":
                    d = item["datos"]
                    st.caption(d["alcance"])
                    st.metric("Clasificadas en la captura histórica", f"{d['clasificadas']} / {d['total_ofertas']}")
                    st.dataframe([{"Categoría": k, "Ofertas": v} for k, v in d["categorias"].items()], hide_index=True)
                elif item.get("datos") is not None:
                    st.json(item["datos"])
            with st.expander("Traza de decisiones del supervisor", expanded=True):
                st.json(r_sup["traza"])
            st.caption("Exportación local para auditoría; no publicar textos ni enlaces de ofertas reales en Git.")
            st.download_button("Descargar consulta y traza (JSON)", json.dumps(r_sup, ensure_ascii=False, indent=2),
                               file_name=f"{nombre}_supervisor.json", mime="application/json", key="descargar_supervisor")


def mostrar_eventos(st, estado: dict):
    st.subheader("Decisiones de los agentes")
    if estado["eventos"]:
        st.dataframe(estado["eventos"], hide_index=True)
    else:
        st.caption("Sin eventos registrados.")
    st.caption(f"Intentos de recopilación: {estado.get('intentos', 0)}")
