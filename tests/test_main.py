"""Pruebas de arranque y ejecución de la interfaz de comandos."""

import csv
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectTests(unittest.TestCase):
    def run_app(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "main.py"), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=True,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )

    def test_application_starts(self) -> None:
        result = self.run_app()
        self.assertIn("Job Market Analyzer", result.stdout)
        self.assertIn("Recopilación y calidad de datos implementadas.", result.stdout)

    def test_version(self) -> None:
        self.assertIn("0.3.0", self.run_app("--version").stdout)

    def test_demo_from_command_line(self) -> None:
        with TemporaryDirectory() as directory:
            result = self.run_app("collect", "--demo", "--output-dir", directory)
            self.assertIn("Ofertas guardadas: 3", result.stdout)
            demo = Path(directory) / "ofertas_demo.csv"
            self.assertTrue(demo.exists())
            self.assertFalse((Path(directory) / "ofertas_raw.csv").exists())
            with demo.open(encoding="utf-8", newline="") as file:
                self.assertTrue(all(row["fuente"] == "DEMO_FICTICIO"
                                    for row in csv.DictReader(file)))

    def test_clean_demo_from_command_line(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            processed = root / "processed"
            self.run_app("collect", "--demo", "--output-dir", str(raw))
            result = self.run_app("clean", "--demo", "--input-dir", str(raw),
                                  "--output-dir", str(processed))
            self.assertIn("Ofertas válidas: 3", result.stdout)
            self.assertTrue((processed / "ofertas_demo_clean.csv").exists())
            self.assertTrue((processed / "calidad_demo.json").exists())
            self.assertFalse((processed / "ofertas_clean.csv").exists())
            self.assertFalse((processed / "calidad.json").exists())


if __name__ == "__main__":
    unittest.main()
