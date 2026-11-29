"""Punto de entrada de Job Market Analyzer."""

import argparse

VERSION = "0.1.0"


def main() -> None:
    """Muestra el estado actual del proyecto o su versión."""
    parser = argparse.ArgumentParser(description="Job Market Analyzer")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.parse_args()

    print("Job Market Analyzer")
    print(f"Versión: {VERSION}")
    print("La configuración inicial está lista.")
    print("Próximo hito: Recopilación de datos (v0.2.0)")


if __name__ == "__main__":
    main()
