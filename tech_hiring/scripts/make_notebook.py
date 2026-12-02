"""Build a self-contained Colab notebook from this follow-up's source snapshot."""
from pathlib import Path
import base64
import hashlib
import io
import json
import textwrap
import zipfile

ROOT=Path(__file__).resolve().parents[1]

def main():
    files={p.relative_to(ROOT).as_posix():p for folder in ["src","scripts","tests","data/raw","docs"]
           for p in (ROOT/folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts
           and p.name not in ["make_notebook.py","findings.md"]}
    files["requirements.txt"]=ROOT.parent/"requirements.txt"
    files["README.md"]=ROOT/"README.md"
    files["docs/design.md"]=ROOT.parent/"docs/tech_hiring_design.md"
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,path in sorted(files.items()):
            entry=zipfile.ZipInfo(name,date_time=(2026,11,13,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,path.read_bytes())
    payload=buffer.getvalue()
    digest=hashlib.sha256(payload).hexdigest()
    cells=[]
    def md(s):
        cells.append({"cell_type":"markdown","metadata":{},"source":textwrap.dedent(s).strip()+"\n"})
    def code(s,hidden=False):
        cells.append({"cell_type":"code","metadata":{"cellView":"form"} if hidden else {},
                      "source":textwrap.dedent(s).strip()+"\n","execution_count":None,"outputs":[]})
    md("""
    # Is the tech hiring slowdown hitting younger workers harder?
    **STATS 202A · Census QWI · regression in C · 35 complete states**

    Compare new hiring for ages **22–24** versus **35–54** in software publishing, hosting/data processing, and IT services, from **2022 to 2024**. The ages, industries, years, indicators, and completeness rules were recorded before inspecting these hiring outcomes. This is a descriptive study, not an estimate of AI's effect.

    Upload this notebook to Google Colab, use a **Python CPU runtime**, and select **Runtime → Run all**. The notebook contains a compressed copy of the actual public Census extract and the authoritative C/Python code. No API key, GitHub push, Drive mount, or GPU is needed. All model fitting and prediction occur in C; Python handles preparation and figures.
    """)
    code('''
#@title 1. Unpack source code and the original Census extract
from pathlib import Path
import base64, hashlib, importlib.util, io, os, subprocess, sys, tempfile, zipfile
try:
    import google.colab
    IN_COLAB=True
except ImportError:
    IN_COLAB=False
ROOT=next((p for p in [Path.cwd()/"tech_hiring",Path.cwd(),Path.cwd().parent]
           if (p/"data/raw/qwi_extract.zip").is_file()),None)
if ROOT is None:
    ROOT=Path("/content/tech_hiring") if IN_COLAB else Path(tempfile.mkdtemp(prefix="tech-hiring-notebook-"))
    ROOT.mkdir(parents=True,exist_ok=True)
    payload=base64.b64decode("__PAYLOAD__")
    assert hashlib.sha256(payload).hexdigest()=="__HASH__", "Snapshot checksum failed"
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for name in z.namelist():
            if not (ROOT/name).resolve().is_relative_to(ROOT.resolve()):
                raise ValueError("Invalid bundled path")
        z.extractall(ROOT)
os.chdir(ROOT)
print("Project:",ROOT)
print("Bundled snapshot SHA-256: __HASH__")
'''.replace("__PAYLOAD__",base64.b64encode(payload).decode()).replace("__HASH__",digest),hidden=True)
    code('''
    #@title 2. Check Python dependencies
    packages={"numpy":"numpy>=1.26,<3","pandas":"pandas>=2.2,<3","openpyxl":"openpyxl>=3.1,<4",
              "scipy":"scipy>=1.12,<2","matplotlib":"matplotlib>=3.8,<4"}
    missing=[p for m,p in packages.items() if importlib.util.find_spec(m) is None]
    if missing:
        subprocess.run([sys.executable,"-m","pip","install","-q",*missing],check=True)
    import json
    import pandas as pd
    from IPython.display import display, Image, Markdown
    print("Dependencies ready. GCC will run the C regressions on CPU.")
    ''')
    md("""
    ## Prepare the fixed sample

    The original ZIP contains 6,960 quarterly records. We request 50 states and retain only those with complete, acceptable cells for the defined measures and covariates. Source flags 1 and 6 are usable; suppression is never filled with zero. We sum new hires across industries and quarters, and pool ages 35–44 and 45–54 for the older group.

    The response is `100 × [log(young 2024 / young 2022) − log(older 2024 / older 2022)]`.
    It is measured in **log points**, not ordinary percentage points. One analytic row is a state.
    """)
    code('''
    #@title 3. Validate, prepare, and audit the data
    subprocess.run([sys.executable,"scripts/prepare.py"],check=True)
    data=pd.read_csv("data/processed/states.csv",dtype={"state_fips":str})
    audit=pd.read_csv("data/processed/state_audit.csv",dtype={"state_fips":str})
    display(data.head())
    display(audit.loc[~audit.included,["state","reason"]])
    print("Eligible states:",len(data),"of",len(audit))
    ''')
    md("""
    ## Compile and train in C

    Report the mean age gap and a multiple regression with three baseline predictors:

    `gap = intercept + b1 log(2022 tech employment) + b2 log(2022 young earnings) + b3 prior age-gap growth + error`.

    The C program centers predictors using training-only means, solves least squares with reorthogonalized QR, computes HC3 standard errors, and evaluates identical five-fold state partitions. Full-sample centered intercepts equal the sample mean by construction; their equality is not an independent robustness test.
    """)
    code('''
    #@title 4. Compile and train the models in C
    import shutil
    compiler=shutil.which("gcc") or shutil.which("cc")
    assert compiler,"Use a runtime with a C11 compiler; standard Colab CPU runtimes provide GCC."
    Path("build").mkdir(exist_ok=True)
    subprocess.run([compiler,"-O2","-std=c11","-Wall","-Wextra","-Wpedantic","src/regression.c","-lm","-o","build/regression"],check=True)
    for scenario,file in [("new_hires","model_input.csv"),("all_hires","model_input_all_hires.csv")]:
        out=Path("results")/scenario
        out.mkdir(parents=True,exist_ok=True)
        subprocess.run(["./build/regression",str(Path("data/processed")/file),str(out)],check=True)
    display(pd.read_csv("results/new_hires/metrics.csv").round(4))
    ''')
    code('''
    #@title 5. Generate inference, figures, and leave-one-state-out checks
    subprocess.run([sys.executable,"scripts/report.py"],check=True)
    summary=json.loads(Path("results/summary.json").read_text())
    display(pd.DataFrame([summary["new_hires"],summary["all_hires"]],index=["New hires","All hires"]))
    for name in ["age_group_growth","state_comparison","gap_intervals","model_comparison","diagnostics"]:
        display(Image(filename=f"results/figures/{name}.png",width=950))
    ''')
    md("""
    ## Interpret both the clear mean gap and the weak prediction

    In this snapshot, equal-state average new hiring fell **38.5% for ages 22–24** and **28.9% for ages 35–54**. Younger growth was weaker in **34 of 35 states**. The mean log-growth gap is approximately **−14.70 log points**, with approximate 95% HC3 interval **−18.44 to −10.95**. This is statistically clear under the state-independence approximation.

    Baseline state predictors still explain relatively little variation in the size of the gap. Do not confuse significance of the mean with strong predictive performance or with an AI effect. Age is not measured experience; hires are not layoffs; 15 states are excluded; states share economic shocks; 2022 was a hiring-boom baseline; no non-tech comparison or AI-adoption treatment is observed. Sensitivity comparisons share the same data and assumptions.
    """)
    code('''
    #@title 6. Read the findings and full regression results
    display(Markdown(Path("docs/findings.md").read_text()))
    display(pd.read_csv("results/new_hires/coefficient_intervals.csv").round(4))
    ''')
    code('''
    #@title 7. Verify C calculations and suppression handling
    # NumPy reference fitting is only for tests, not the project's training.
    subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-v"],check=True)
    ''')
    code('''
    #@title 8. Download results, figures, speaking notes, and source code
    archive=Path(tempfile.gettempdir())/"tech-hiring-results.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
        for folder in ["results","data/processed","docs","src"]:
            for file in sorted(Path(folder).rglob("*")):
                if file.is_file():
                    z.write(file,file.as_posix())
        for name in ["source.json","extract_request.json"]:
            z.write(Path("data/raw")/name,"data/raw/"+name)
    print("Results ZIP:",archive)
    if IN_COLAB:
        from google.colab import files
        files.download(str(archive))
    ''')
    md("""
    ## Sources and presentation

    [Census QWI](https://lehd.ces.census.gov/data/#qwi), [LED Extraction Tool](https://ledextract.ces.census.gov/qwi/all), [definitions](https://lehd.ces.census.gov/doc/QWI_101.pdf), and [schema/status flags](https://lehd.ces.census.gov/data/schema/latest/lehd_public_use_schema.html).

    Original source hashes and request settings are saved with the data. Review `docs/presentation_notes.md` for a five-minute speaking plan, and personalize the motivation. These notes are preparation material, not completed PDF/PPT slides. The original broad AI-exposure study remains separate in the parent repo.
    """)
    nb={"cells":cells,"metadata":{"colab":{"name":"Tech hiring by age — regression in C.ipynb","provenance":[]},
        "kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},
        "language_info":{"name":"python","version":"3.12"},"project_snapshot_sha256":digest},"nbformat":4,"nbformat_minor":4}
    dest=ROOT/"notebooks/tech_hiring_colab.ipynb"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+"\n")
    print(f"Notebook generated: {len(cells)} cells; snapshot {len(payload):,} bytes; SHA-256 {digest}")

if __name__=="__main__":
    main()
