# Is the tech hiring slowdown hitting younger workers harder?

**A focused STATS 202A follow-up, implemented in C and runnable in Google Colab.** The original AI-exposure analysis remains intact in the parent repo.

The predefined sample covers software publishing (5132), hosting/data processing (5182), and computer systems design/IT services (5415). It compares ages **22–24** with ages **35–54**, using Census QWI new hires excluding recalls, full calendar years **2022 and 2024**. Baseline regression variables also use 2019 data.

**Result:** 35 states have complete, usable data. Equal-state average new hiring fell **38.5% for younger workers** and **28.9% for older workers**. Younger growth was weaker in **34 of 35 states**. Read [the generated findings](docs/findings.md) for the log-growth contrast, confidence interval, all-hires comparison, and limitations. This does not establish that AI caused the difference or that all states are represented.

## Google Colab

Upload `notebooks/tech_hiring_colab.ipynb` to [Colab](https://colab.research.google.com/), use a Python CPU runtime, and choose **Runtime → Run all**. The notebook bundles the original Census extract and authoritative C/Python source files. No API key, GitHub push, or Drive mount is needed. GCC trains the models in C; Python prepares data and figures. A GPU will not accelerate the GCC-compiled C code.

## Local run

Use the parent repo's Python environment (`pip install -r requirements.txt` from its root), then:

```sh
python tech_hiring/scripts/run.py
python -m unittest discover -s tech_hiring/tests -v
```

To rebuild the standalone notebook after editing source files:

```sh
python tech_hiring/scripts/make_notebook.py
```

## Files

- `data/raw/qwi_extract.zip`: original, unmodified Census extract.
- `data/raw/extract_request.json`: exact public LED Extraction Tool filters.
- `data/raw/source.json`: provenance, download URL, retrieval date, and SHA-256.
- `data/processed/state_audit.csv`: inclusion/exclusion reasons for all 50 states.
- `data/processed/states.csv`: one observation per eligible state; counts, transformations, and controls.
- `src/regression.c`: C11 QR regression, training-only centering, HC3 inference inputs, five-fold CV and influence diagnostics.
- `results/`: numerical C output, figures, intervals, and leave-one-state-out checks.
- `docs/findings.md`: report of all planned models and sensitivities.
- `docs/presentation_notes.md`: five-minute talk and quick-question preparation.

The response is a young-minus-older **log hiring growth gap**. Three baseline predictors are log tech employment, log younger-worker earnings, and the prior hiring growth gap. Mean-only and baseline-only models provide comparisons. The full model uses all three predictors, satisfying the assignment's regression-data requirement. A clear mean gap does not imply strong prediction across states; both results are reported.

Predictors are centered using training rows inside C. The full-sample intercept consequently equals the sample mean gap; that equality across specifications is an algebraic property, not a separate robustness finding. Inference is approximate and assumes state independence. See the parent `docs/tech_hiring_design.md`, recorded before inspecting hiring outcomes. The pivot, sample exclusions, and uncertainty are disclosed.

## Sources

[Census QWI and public downloads](https://lehd.ces.census.gov/data/#qwi), [LED Extraction Tool](https://ledextract.ces.census.gov/qwi/all), [measure definitions](https://lehd.ces.census.gov/doc/QWI_101.pdf), and [categories/status flags](https://lehd.ces.census.gov/data/schema/latest/lehd_public_use_schema.html).

Source data retain their original attribution and terms. QWI administrative records are disclosure-protected and subject to nonsampling error. AI assisted coding and drafting; review the methods and personalize the motivation before presenting.
