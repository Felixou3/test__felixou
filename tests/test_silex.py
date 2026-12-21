from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "compiler"))

from silex import CompileError, compile_source


class SilexTests(unittest.TestCase):
    def compile_and_run(self, source: str) -> str:
        with tempfile.TemporaryDirectory() as temporary_directory:
            directory = Path(temporary_directory)
            c_path = directory / "program.c"
            executable_path = directory / "program"
            c_path.write_text(compile_source(source, "test.sx"), encoding="utf-8")
            subprocess.run(
                [
                    "gcc",
                    "-std=c11",
                    "-Wall",
                    "-Wextra",
                    "-pedantic",
                    str(c_path),
                    "-lm",
                    "-o",
                    str(executable_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            result = subprocess.run(
                [str(executable_path)],
                check=True,
                capture_output=True,
                text=True,
            )
            return result.stdout

    def test_control_flow_structs_and_arrays(self) -> None:
        source = """
            struct Pair {
                float x;
                float y;
            };

            fn float twice(float value) {
                return value * 2.0;
            }

            fn int main() {
                let float values[2];
                values[0] = 1.5;
                values[1] = 2.5;
                let float total = 0.0;
                for (let int i = 0; i < 2; i = i + 1) {
                    total = total + values[i];
                }
                let bool positive = total > 0.0;
                if (total < 0.0) {
                    sx_print("negative\\n");
                } else if (positive) {
                    sx_print("positive\\n");
                } else {
                    sx_print("zero\\n");
                }
                let int n = 0;
                while (n < 3) {
                    n = n + 1;
                    if (n == 2) {
                        continue;
                    }
                    sx_print_int(n);
                }
                sx_print("\\n");
                sx_print_float(twice(total));
                sx_print("\\n");
                return 0;
            }
        """
        self.assertEqual(self.compile_and_run(source), "positive\n13\n8.000\n")

    def test_comments_and_boolean_literals(self) -> None:
        source = """
            // line comment
            fn int main() {
                /* block comment */
                let bool enabled = true;
                if (enabled) {
                    sx_print("ok\\n");
                }
                return 0;
            }
        """
        self.assertEqual(self.compile_and_run(source), "ok\n")

    def test_syntax_error_contains_location(self) -> None:
        with self.assertRaises(CompileError) as context:
            compile_source("fn int main( {", "broken.sx")
        self.assertIn("broken.sx:1:", context.exception.format())

    def test_physics_engine_compiles(self) -> None:
        source = (ROOT / "engine" / "physics.sx").read_text(encoding="utf-8")
        generated = compile_source(source, "physics.sx")
        self.assertIn("typedef struct Body", generated)
        self.assertIn("int main(void)", generated)
        self.assertIn("sx_window_create", generated)
        self.assertIn("water_velocity", generated)
        self.assertIn("sand_height", generated)
        self.assertIn("draw_toolbar", generated)
        self.assertIn("cube_x", generated)
        self.assertIn("spring_x", generated)
        self.assertIn("block_material", generated)
        self.assertIn("wind_direction", generated)
        self.assertIn("sx_mouse_released", generated)
        self.assertNotIn("/* SILEX_RUNTIME */", generated)

    def test_console_engine_compiles(self) -> None:
        source = (ROOT / "engine" / "console_physics.sx").read_text(encoding="utf-8")
        generated = compile_source(source, "console_physics.sx")
        self.assertIn("print_body", generated)
        self.assertIn("int main(void)", generated)

    def test_water_engine_runs_headless(self) -> None:
        source = (ROOT / "engine" / "physics.sx").read_text(encoding="utf-8")
        output = self.compile_and_run(source)
        self.assertIn("Simulation terminated.", output)
        self.assertIn("Water height at column 60:", output)


if __name__ == "__main__":
    unittest.main()
