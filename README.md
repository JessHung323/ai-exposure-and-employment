# AI exposure and employment

**New focused follow-up:** [Tech hiring by age](tech_hiring/README.md) compares new hiring for ages 22–24 and 35–54 across 35 complete states. Its C implementation, standalone Colab notebook, source extract, report, and figures are in `tech_hiring/`. It answers a different descriptive question; the original analysis below remains intact.

STATS 202A final project. **All regression fitting and prediction are implemented in C11.** Google Colab provides the Python notebook interface, GCC compiler, data preparation, and plots. A CPU runtime is sufficient; no GPU or paid service is needed.

**Question:** Do U.S. industries more exposed to language-model AI experience slower employment growth between 2022 and 2025?

**Current result:** Among 204 comparable private-sector industries, the adjusted AI coefficient is +2.90 percentage points per exposure-index unit (approximate 95% HC3 interval −0.24 to +6.04). Adding AI exposure improves cross-validated RMSE by only 0.47% relative to pay-and-size controls. This specification does not provide clear evidence of a negative association. It cannot establish causation or count AI-caused layoffs.

## Run in Google Colab

1. Open [Google Colab](https://colab.research.google.com/).
2. Choose **Upload notebook** and select `notebooks/ai_employment_colab.ipynb` from this repo.
3. Use a **Python 3 CPU** runtime and choose **Runtime → Run all**.
4. Read the displayed results and figures. The last cell offers a ZIP download of results and the report.

The notebook contains a compressed snapshot of the C source, Python preparation/report scripts, and original public datasets. **No GitHub push, public repository, Google Drive mount, API key, or separate ZIP upload is required.** The local snapshot is unpacked into `/content/ai-exposure-and-employment` in Colab. Setup installs only missing Python dependencies. Training compiles and runs `src/regression.c` using GCC.

The embedded snapshot is generated from repo files, not a second hand-maintained implementation. After editing code/data, regenerate it with `python scripts/make_notebook.py`. The notebook includes the snapshot SHA-256 digest. It uses cached data by default, so BLS access restrictions do not prevent the analysis.

## Run locally

Requires Python 3.10+ and a C11 compiler (`gcc`, `clang`, or `cc`).

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/run_project.py
python -m unittest discover -s tests -v
```

To compile/run just the C analysis against the checked-in prepared CSV:

```sh
make run
```

To intentionally replace cached source data with current releases:

```sh
python scripts/run_project.py --refresh
```

Refresh can change results. Original snapshots, source URLs, retrieval dates, and SHA-256 checksums are in `data/raw/`. A failed refresh raises an error with manual-download instructions; it never substitutes simulated observations or different years.

## What is in the repo

- `notebooks/ai_employment_colab.ipynb`: self-contained, guided Colab workflow.
- `src/regression.c`: QR least squares, HC3 standard errors, deterministic five-fold CV, leverage, and Cook’s distance.
- `scripts/prepare_data.py`: audited source cleaning and conservative industry-code matching.
- `scripts/analyze.py`: plots, approximate confidence intervals, and leave-one-industry-out sensitivity; no Python model fitting.
- `data/processed/industries.csv`: the 204-industry analytic dataset, with source labels and original quantities.
- `data/processed/sample_audit.csv`: all 250 exposure groups and their inclusion/exclusion decisions.
- `data/source_issues.csv`: documented BLS coverage/recoding concerns; results for the exploratory restricted scenario are in `results/source_issue_sensitivity/`.
- `results/`: coefficients, metrics, predictions, diagnostics, sensitivity results, and PNG/PDF figures.
- [Findings](docs/findings.md): actual numerical results and limitations.
- [Methodology](docs/methodology.md): model equations, data definitions, matching, and evaluation.
- [Presentation notes](docs/presentation_notes.md): five-minute speaking plan and one-question preparation.
- `tests/test_regression.py`: independent numerical checks against NumPy, including HC3 and held-out predictions, plus invalid-input checks.

## Model and scope

One observation is a national four-digit **private-sector industry**, not a company, person, or month. The response is percentage employment change, and the three predictors are language-model AI exposure, log baseline annual pay, and log baseline employment. This meets the assignment's 30–5000 observation and 2–3 explanatory-variable requirements.

The primary model is ordinary least squares. Comparisons are a training-mean baseline, controls only, and an exploratory quadratic AI model. Models are compared on identical five-fold partitions. Each industry receives equal weight. Final reported coefficients use all observations, while evaluation uses out-of-fold predictions.

**Employment change is not layoffs, and exposure is not adoption.** No individual-level or causal conclusion is justified. Birth rates are intentionally outside the analysis: this dataset cannot test an AI → job cuts → fertility pathway. These limits and potential confounders belong in the presentation.

## Sources and attribution

1. Felten, Raj, and Seamans, [AIOE data repository](https://github.com/AIOE-Data/AIOE), `Language Modeling AIOE and AIIE.xlsx`, worksheet `LM AIIE`; [language-model exposure paper](https://arxiv.org/abs/2303.01157) (2023). Underlying framework: Felten E, Raj M, Seamans R (2021), *Occupational, industry, and geographic exposure to artificial intelligence: A novel dataset and its potential uses*, Strategic Management Journal 42(12):2195–2217.
2. [BLS QCEW annual CSV slices](https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm), national private-sector employment and pay for 2022/2025.
3. [Census NAICS concordances](https://www.census.gov/naics/concordances/concordances.html), 2012↔2017 and 2017↔2022; [QCEW classification implementation](https://www.bls.gov/cew/classifications/industry/naics-2022.htm).

Source data retain their original attribution and terms; no ownership of third-party data is claimed. Original snapshots are included for academic reproducibility. AI assisted coding and documentation; review the methods and interpretation before presenting.
