from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NativeCompilerTests(unittest.TestCase):
    def test_native_compiler_builds_sandcastle_engine(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            compiler = directory / "silex_compiler"
            c_path = directory / "physics.c"
            executable = directory / "physics"
            subprocess.run(
                [
                    "gcc",
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-pedantic",
                    "-I",
                    str(ROOT / "compiler"),
                    str(ROOT / "compiler" / "native_compiler.c"),
                    "-o",
                    str(compiler),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [str(compiler), str(ROOT / "engine" / "physics.sx"), "-o", str(c_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                [
                    "gcc",
                    "-std=c11",
                    "-O2",
                    "-Wall",
                    "-Wextra",
                    "-pedantic",
                    str(c_path),
                    "-lm",
                    "-o",
                    str(executable),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            result = subprocess.run(
                [str(executable)],
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            )
            self.assertIn("Silex Sandcastle 2D started.", result.stdout)
            self.assertIn("Simulation terminated.", result.stdout)


if __name__ == "__main__":
    unittest.main()
