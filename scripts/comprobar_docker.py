"""Prueba de extremo a extremo desde el contenedor, sin consultar Himalayas."""

import argparse
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import build_opener, ProxyHandler

from agents.reporter import DEFAULT_MODEL, MODELS
from graph import ROOT, ejecutar_flujo
from panel_data import cargar_resultados, historial

HEALTH_URL = "http://127.0.0.1:8501/_stcore/health"


def comprobar_http() -> None:
    """Verifica que el servidor web local responde, sin usar proxies externos."""
    with build_opener(ProxyHandler({})).open(HEALTH_URL, timeout=5) as respuesta:
        if respuesta.status != 200 or respuesta.read().strip() != b"ok":
            raise RuntimeError("El servidor Streamlit no está saludable.")


def comprobar_resultado(raiz: Path, resultado: dict, con_ia: bool, modelo: str, clasificar: bool = False) -> None:
    """Comprueba los resultados conocidos y el modo real de generación."""
    if resultado.get("estado") != "completado":
        raise RuntimeError(f"El flujo demo falló: {resultado.get('error')}")
    nombre = Path(resultado["directorio"]).name
    if nombre not in dict(historial(raiz)):
        raise RuntimeError("La ejecución no aparece en el historial.")
    datos = cargar_resultados(raiz, nombre)
    resumen = datos["analisis"]["resumen"]
    if (datos["estado"]["fuente"] != "DEMO_FICTICIO"
            or resumen["total_ofertas"] != 3
            or resumen["empresas_distintas_conocidas"] != 3
            or resumen["competencias_distintas_detectadas"] != 7
            or resumen["cobertura_competencias_porcentaje"] != 100.0):
        raise RuntimeError("Las estadísticas demo no coinciden con los valores esperados.")
    meta = datos["estado"]["informe"]
    modo_esperado = "ollama" if con_ia else "reglas"
    if meta["modo"] != modo_esperado:
        raise RuntimeError(f"Modo esperado: {modo_esperado}; obtenido: {meta['modo']}. {meta.get('aviso') or ''}")
    if con_ia and meta.get("modelo") != modelo:
        raise RuntimeError("El modelo indicado no coincide con el solicitado.")
    if clasificar:
        c = datos.get("clasificacion")
        esperado = "completada" if con_ia else "omitida"
        cantidad = 3 if con_ia else 0
        if not c or c.get("estado") != esperado or c.get("clasificadas") != cantidad:
            raise RuntimeError("Clasificación demo no válida o incompleta.")
        print(f"Clasificación: {esperado}, {cantidad}/3 ofertas clasificadas.")
    print(f"Flujo demo: 3 ofertas, 3 empresas, 7 competencias. Modo: {meta['modo']}.")


def verificar(*, con_ia: bool = False, modelo: str = DEFAULT_MODEL, clasificar: bool = False) -> None:
    comprobar_http()
    print("Servidor Streamlit: OK")
    # Probar escritura en ambos montajes sin tocar capturas ni historiales existentes.
    for nombre in ("data/raw", "reports"):
        (ROOT / nombre).mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="prueba_docker_", dir=ROOT / "data" / "raw") as carpeta_datos:
        marca = Path(carpeta_datos) / "escritura.txt"
        marca.write_text("OK", encoding="utf-8")
        if marca.read_text(encoding="utf-8") != "OK":
            raise RuntimeError("No se puede escribir y leer en data.")
        with TemporaryDirectory(prefix="prueba_docker_", dir=ROOT / "reports") as carpeta_informes:
            raiz = Path(carpeta_informes)
            resultado = ejecutar_flujo(demo=True, sin_ia=not con_ia, modelo=modelo, clasificar=clasificar,
                                        output_dir=raiz, raw_dir=Path(carpeta_datos))
            comprobar_resultado(raiz, resultado, con_ia, modelo, clasificar)
    print("Montajes y lectura de informes: OK")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--con-ia", action="store_true", help="Exigir una respuesta válida de Ollama")
    parser.add_argument("--clasificar", action="store_true", help="Verificar también el clasificador profesional")
    parser.add_argument("--modelo", choices=MODELS, default=DEFAULT_MODEL)
    args = parser.parse_args()
    try:
        verificar(con_ia=args.con_ia, modelo=args.modelo, clasificar=args.clasificar)
    except Exception as exc:
        print(f"Comprobación fallida: {exc}", file=sys.stderr)
        return 1
    print("Comprobación del despliegue: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
