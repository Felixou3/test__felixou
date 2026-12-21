#!/usr/bin/env python3

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "compiler"))

from silex import CompileError, compile_source


def run(command: list[str]) -> None:
    print("+", " ".join(command))
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the Silex physics engine")
    parser.add_argument("--source", type=Path, default=ROOT / "engine" / "physics.sx")
    parser.add_argument("--skip-linux", action="store_true")
    parser.add_argument("--skip-windows", action="store_true")
    args = parser.parse_args()

    source_path = args.source.resolve()
    generated_dir = ROOT / "generated"
    output_dir = ROOT / "dist"
    generated_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    c_path = generated_dir / f"{source_path.stem}.c"

    try:
        c_path.write_text(
            compile_source(source_path.read_text(encoding="utf-8"), str(source_path)),
            encoding="utf-8",
        )
    except (OSError, CompileError) as error:
        if isinstance(error, CompileError):
            print(error.format(), file=sys.stderr)
        else:
            print(f"build: {error}", file=sys.stderr)
        return 1

    common_flags = ["-std=c11", "-O2", "-Wall", "-Wextra", "-pedantic"]
    artifact_stem = f"silex_{source_path.stem}"
    try:
        if not args.skip_linux:
            gcc = shutil.which("gcc")
            if gcc is None:
                raise RuntimeError("gcc is required for the Linux build")
            linux_output = output_dir / f"{artifact_stem}_linux"
            run([gcc, *common_flags, str(c_path), "-lm", "-o", str(linux_output)])

        if not args.skip_windows:
            mingw = shutil.which("x86_64-w64-mingw32-gcc")
            if mingw is None:
                raise RuntimeError(
                    "x86_64-w64-mingw32-gcc is required; install gcc-mingw-w64-x86-64"
                )
            windows_output = output_dir / f"{artifact_stem}.exe"
            run([mingw, *common_flags, str(c_path), "-lgdi32", "-luser32", "-o", str(windows_output)])
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"build: {error}", file=sys.stderr)
        return 1

    print(f"C source: {c_path}")
    if not args.skip_linux:
        print(f"Linux binary: {output_dir / (artifact_stem + '_linux')}")
    if not args.skip_windows:
        print(f"Windows binary: {output_dir / (artifact_stem + '.exe')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
