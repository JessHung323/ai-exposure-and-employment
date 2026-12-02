"""Generate the standalone Colab notebook from the authoritative repo files."""
from pathlib import Path
import base64
import hashlib
import io
import json
import textwrap
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    files = [ROOT / "src/regression.c", ROOT / "requirements.txt", ROOT / "Makefile",
             ROOT / "scripts/prepare_data.py", ROOT / "scripts/analyze.py", ROOT / "scripts/run_project.py",
             ROOT / "tests/test_regression.py", ROOT / "docs/methodology.md", ROOT / "docs/presentation_notes.md", ROOT / "data/source_issues.csv"]
    files += sorted((ROOT / "data/raw").glob("*"))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in files:
            if path.is_file():
                entry = zipfile.ZipInfo(path.relative_to(ROOT).as_posix(), date_time=(2026, 11, 13, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(entry, path.read_bytes())
    payload = buffer.getvalue()
    digest = hashlib.sha256(payload).hexdigest()
    cells = []
    def md(s):
        cells.append({"cell_type": "markdown", "metadata": {}, "source": textwrap.dedent(s).strip()+"\n"})
    def code(s, hidden=False):
        cells.append({"cell_type": "code", "metadata": {"cellView": "form"} if hidden else {},
                      "execution_count": None, "outputs": [], "source": textwrap.dedent(s).strip()+"\n"})
    md("""
    # AI exposure and employment — regression in C

    **STATS 202A final project · 204 U.S. industries · 2022–2025**

    **Question:** Do industries more exposed to language-model AI experience weaker employment growth?

    All regression fitting, predictions, HC3 standard errors, five-fold cross-validation, and influence statistics are computed by the **C11 program**. Python prepares real public data and plots the C outputs. CPU is sufficient; no GPU, API key, Drive access, or GitHub push is required.

    Choose **Runtime → Run all**. The notebook embeds a compressed snapshot of source code and public input data, so source-site access restrictions do not prevent training. It compiles the same C source as the repository. The source snapshot is reproducible with `scripts/make_notebook.py`.

    This is an observational analysis of employment change, not an estimate of AI-caused layoffs. Birth rates are outside scope.
    """)
    bootstrap = '''
#@title 1. Unpack the bundled source code and original public data
from pathlib import Path
import base64, hashlib, importlib.util, io, os, subprocess, sys, tempfile, zipfile

try:
    import google.colab
    IN_COLAB = True
except ImportError:
    IN_COLAB = False

# If run from the checkout, use the current files; otherwise use the snapshot.
ROOT = next((p for p in [Path.cwd(), Path.cwd().parent]
             if (p / "src/regression.c").is_file()), None)
if ROOT is None:
    ROOT = Path("/content/ai-exposure-and-employment") if IN_COLAB else Path(tempfile.mkdtemp(prefix="ai-employment-notebook-"))
    ROOT.mkdir(parents=True, exist_ok=True)
    payload = base64.b64decode("__PAYLOAD__")
    assert hashlib.sha256(payload).hexdigest() == "__DIGEST__", "Snapshot checksum failed"
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for member in archive.namelist():
            target = (ROOT / member).resolve()
            if not target.is_relative_to(ROOT.resolve()):
                raise ValueError("Invalid bundled path")
        archive.extractall(ROOT)
os.chdir(ROOT)
(ROOT / "docs").mkdir(exist_ok=True)
print("Project:", ROOT)
print("Bundled snapshot SHA-256: __DIGEST__")
print("Data: Felten–Raj–Seamans LM AIIE; BLS QCEW 2022/2025; Census NAICS concordances.")
'''.replace("__PAYLOAD__", base64.b64encode(payload).decode()).replace("__DIGEST__", digest)
    code(bootstrap, hidden=True)
    code('''
    #@title 2. Check Python dependencies (C training needs no external libraries)
    modules = {"numpy": "numpy>=1.26,<3", "pandas": "pandas>=2.2,<3", "openpyxl": "openpyxl>=3.1,<4",
               "matplotlib": "matplotlib>=3.8,<4", "scipy": "scipy>=1.12,<2"}
    missing = [package for module, package in modules.items() if importlib.util.find_spec(module) is None]
    if missing:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", *missing], check=True)
    import pandas as pd
    from IPython.display import display, Markdown, Image, Code
    print("Ready. GCC will train the models on CPU.")
    ''')
    md("""
    ## Build the dataset

    Each row is a national private-sector four-digit industry. The response is
    **100 × (2025 employment / 2022 employment − 1)**.

    Three predictors: language-model AI exposure, natural-log 2022 pay, and natural-log 2022 employment.
    We exclude composite exposure groups and ambiguous NAICS matches, preserving an audit of all 250 source groups.
    The baseline controls use only 2022 quantities. The exposure index was published in 2023, so this is retrospective analysis.
    """)
    code('''
    #@title 3. Prepare and audit the real data
    subprocess.run([sys.executable, "scripts/prepare_data.py"], check=True)
    data = pd.read_csv("data/processed/industries.csv", dtype={"industry_code": str})
    audit = pd.read_csv("data/processed/sample_audit.csv", dtype=str)
    display(data.head())
    display(audit.groupby(["status", "reason"]).size().rename("groups").to_frame())
    print("Observations:", len(data), "| Unique industries:", data.industry_code.nunique())
    ''')
    md("""
    ## Compile and train the C models

    The primary model is:

    `employment change = intercept + b1 log(pay) + b2 log(employment) + b3 AI exposure + error`.

    Comparisons: training-mean baseline, controls only, and an exploratory quadratic AI term. The C program uses QR least squares and HC3 robust standard errors. All four models use identical five-fold partitions with seed 20261113. Each held-out prediction comes from a model that did not train on that industry. Final interpretation uses the primary linear model fitted on all industries.
    """)
    code('''
    #@title 4. Compile the C source (no Python model training)
    import shutil
    compiler = shutil.which("gcc") or shutil.which("cc")
    assert compiler, "A C compiler is required; standard Colab CPU runtimes provide GCC."
    Path("build").mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    command = [compiler, "-O2", "-std=c11", "-Wall", "-Wextra", "-Wpedantic", "src/regression.c", "-lm", "-o", "build/regression"]
    print(" ".join(command))
    subprocess.run(command, check=True)
    print("C source:", len(Path("src/regression.c").read_text().splitlines()), "lines")
    ''')
    code('''
    #@title 5. Train and evaluate in C
    subprocess.run(["./build/regression", "data/processed/model_input.csv", "results"], check=True)
    metrics = pd.read_csv("results/metrics.csv")
    display(metrics.round(4))
    print("RMSE/MAE are percentage points. Negative CV R² is possible.")
    print("These are held-out-industry predictions for 2022–2025, not future forecasts.")
    ''')
    code('''
    #@title 6. Generate figures, confidence intervals, and sensitivity analysis
    # Every leave-one-industry-out refit also runs the C executable.
    subprocess.run([sys.executable, "scripts/analyze.py"], check=True)
    intervals = pd.read_csv("results/coefficient_intervals.csv")
    display(intervals.query("model == 'ai_linear'").round(4))
    for name in ["ai_coefficient", "model_comparison", "exposure_vs_employment", "diagnostics"]:
        display(Image(filename=f"results/figures/{name}.png", width=1000))
    ''')
    md("""
    ## Interpret the result without assuming the hypothesis is true

    The checked-in snapshot yields an adjusted coefficient near **+2.90**, with an approximate 95% HC3 interval **−0.24 to +6.04**. The interval includes zero. AI exposure reduces cross-validated RMSE by about **0.47%** relative to controls alone. This is little predictive improvement, and does not clearly support a negative association in this specification.

    **Limits:** employment change is not layoffs; exposure is not adoption; pay and size do not remove all confounding; related industries share shocks; classification exclusions limit coverage; private-sector data omit public employment. A positive association cannot establish that AI creates jobs. An interval containing zero does not prove no effect. Results do not identify an AI → layoffs → fertility pathway.

    A separately reported **exploratory source-quality scenario** excludes the documented BLS coverage/recoding concerns listed in `data/source_issues.csv`. It retains 199 industries in this snapshot. Read the generated report for both scenarios; the large taxi-industry increase should not be described as verified economic job growth.
    """)
    code('''
    #@title 7. Read the generated findings and inspect influential observations
    display(Markdown(Path("docs/findings.md").read_text()))
    influence = pd.read_csv("results/industry_diagnostics.csv", dtype={"industry_code": str})
    display(influence[["industry_code", "industry_name", "employment_change_pct", "cooks_distance"]].head(8))
    ''')
    code('''
    #@title 8. Independently verify the C numerical implementation
    # NumPy reference fitting is used only in these tests, never for project training.
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], check=True)
    ''')
    code('''
    #@title 9. Download your results, figures, report, and C source
    archive_path = Path(tempfile.gettempdir()) / "ai-employment-results.zip"
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder in ["results", "data/processed", "docs", "src"]:
            for file in sorted(Path(folder).rglob("*")):
                if file.is_file():
                    z.write(file, file.as_posix())
        z.write("data/raw/sources.json", "data/raw/sources.json")
        z.write("data/source_issues.csv", "data/source_issues.csv")
    print("Results ZIP:", archive_path)
    if IN_COLAB:
        from google.colab import files
        files.download(str(archive_path))
    else:
        print("Local run: the same results are already in this checkout.")
    ''')
    md("""
    ## Sources and next steps

    - [Felten–Raj–Seamans exposure data](https://github.com/AIOE-Data/AIOE) and [2023 language-model exposure paper](https://arxiv.org/abs/2303.01157).
    - [BLS QCEW CSV documentation](https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm).
    - [Census NAICS concordances](https://www.census.gov/naics/concordances/concordances.html).

    Original URLs, snapshot hashes, and retrieval dates are saved in `data/raw/sources.json`.
    Read `docs/presentation_notes.md` for a five-minute talk plan and quick-question preparation. Review the methods and personalize the motivation before presenting.
    """)
    nb = {"cells": cells, "metadata": {"colab": {"name": "AI exposure and employment — C regression.ipynb", "provenance": []},
          "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
          "language_info": {"name": "python", "version": "3.12"}, "project_snapshot_sha256": digest}, "nbformat": 4, "nbformat_minor": 4}
    dest = ROOT / "notebooks/ai_employment_colab.ipynb"
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(json.dumps(nb, indent=1, ensure_ascii=False)+"\n")
    print(f"Wrote {dest.name}: {len(cells)} cells; {len(payload):,} bundled bytes; SHA-256 {digest}")

if __name__ == "__main__":
    main()
