"""Run preparation -> C compilation/training/evaluation -> plots/report."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="redownload public sources rather than use checked-in snapshots")
    parser.add_argument("--skip-sensitivity", action="store_true")
    args = parser.parse_args()
    def run(command):
        print("+", " ".join(map(str, command)), flush=True)
        subprocess.run(list(map(str, command)), cwd=ROOT, check=True)
    run([sys.executable, ROOT / "scripts/prepare_data.py"] + (["--refresh"] if args.refresh else []))
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("cc")
    if not compiler:
        raise RuntimeError("Install GCC/Clang, or run the Colab notebook using a CPU runtime.")
    run([compiler, "-O2", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", ROOT / "src/regression.c", "-lm", "-o", ROOT / "build/regression"])
    run([ROOT / "build/regression", ROOT / "data/processed/model_input.csv", ROOT / "results"])
    run([sys.executable, ROOT / "scripts/analyze.py"] + (["--skip-sensitivity"] if args.skip_sensitivity else []))

if __name__ == "__main__":
    main()
