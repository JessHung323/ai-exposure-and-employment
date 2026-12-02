"""Run source validation, preparation, C regression, sensitivities and report."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main():
    def run(args):
        print("+", " ".join(map(str,args)),flush=True)
        subprocess.run(list(map(str,args)),cwd=ROOT,check=True)
    run([sys.executable, ROOT/"scripts/prepare.py"])
    (ROOT/"build").mkdir(exist_ok=True)
    cc=os.environ.get("CC") or shutil.which("gcc") or shutil.which("cc")
    if not cc:
        raise RuntimeError("A C11 compiler is needed; a Colab CPU runtime provides GCC")
    run([cc,"-O2","-std=c11","-Wall","-Wextra","-Wpedantic",ROOT/"src/regression.c","-lm","-o",ROOT/"build/regression"])
    for scenario,file in [("new_hires","model_input.csv"),("all_hires","model_input_all_hires.csv")]:
        out=ROOT/"results"/scenario
        out.mkdir(parents=True,exist_ok=True)
        run([ROOT/"build/regression",ROOT/"data/processed"/file,out])
    run([sys.executable,ROOT/"scripts/report.py"])

if __name__ == "__main__":
    main()
