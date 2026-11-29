"""Pruebas de arranque de la configuración inicial del proyecto."""

from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectSetupTests(unittest.TestCase):
    def run_app(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / "main.py"), *args],
            capture_output=True,
            text=True,
            check=True,
        )

    def test_application_starts(self) -> None:
        result = self.run_app()
        self.assertIn("Job Market Analyzer", result.stdout)
        self.assertIn("La configuración inicial está lista.", result.stdout)

    def test_version(self) -> None:
        result = self.run_app("--version")
        self.assertIn("0.1.0", result.stdout)


if __name__ == "__main__":
    unittest.main()
