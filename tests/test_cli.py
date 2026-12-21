from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPILER = ROOT / "compiler" / "silex.py"


class SilexCliTests(unittest.TestCase):
    def test_compile_hello_to_c(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output = Path(temporary_directory) / "hello.c"
            result = subprocess.run(
                [
                    sys.executable,
                    str(COMPILER),
                    str(ROOT / "examples" / "hello.sx"),
                    "-o",
                    str(output),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.stderr, "")
            generated = output.read_text(encoding="utf-8")
            self.assertIn("int main(void)", generated)
            self.assertIn("Bonjour depuis Silex!", generated)

    def test_cli_reports_syntax_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            source = directory / "broken.sx"
            output = directory / "broken.c"
            source.write_text("fn int main( {", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(COMPILER), str(source), "-o", str(output)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("broken.sx:1:", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
