# AI exposure and industry employment, 2022–2025

## Finding

In this sample of **204 U.S. industries**, the adjusted association between language-model AI exposure and employment change is **+2.90 percentage points per exposure-index unit**, with an approximate 95% HC3 interval of **[-0.24, +6.04]** (approximate two-sided p=0.070). The interval includes zero. The point estimate is positive; these data do not provide clear evidence of the proposed negative association under this specification. This is not proof that AI has no employment effects.

Adding AI exposure reduces cross-validated RMSE versus pay-and-size controls by **0.47%**, from 16.859 to 16.780 percentage points. Prediction remains weak. Do not call a tiny numerical improvement practically important or statistically established.

## Data and method

The response is `100 × (2025 employment / 2022 employment − 1)`. Observations are national **private-sector four-digit industries**, equally weighted. Controls are natural-log 2022 average annual pay and natural-log 2022 employment. AI exposure is a capability-overlap index, not adoption. One unit is a source-index unit, not necessarily one sample standard deviation (sample SD=1.042). The adjusted coefficient per sample SD is +3.03 percentage points.

The exposure workbook has 250 groups; the audited sample retains 204. Custom composite groups and ambiguous industry mappings are excluded. Both QCEW years use NAICS 2022. We require stable whole four-digit groups across the 2012/2017 concordance as a conservative vintage safeguard and bijective whole-group mappings into 2022; pure one-to-one code changes are permitted. See `data/processed/sample_audit.csv` for every decision. Names retain source exposure labels, which can differ from current titles.

All coefficients, predictions, HC3 standard errors, leverage, and Cook’s distances are computed in C using QR decomposition. Python handles preparation, approximate Student-t inference from C estimates, and plots. The primary specification is the linear AI model; the quadratic is an exploratory comparison. Approximate t reference intervals do not imply exact finite-sample validity for HC3.

Five shuffled folds use seed 20261113. Each prediction comes from a C model fitted without that fold. No response information is used to choose folds. CV R² is `1 − pooled out-of-fold SSE / full-sample TSS`; it can be negative. These are predictions for held-out industries within the same historical period, **not forecasts of future employment**. No tuned model is selected and no untouched final test set is claimed.

## Model performance

| Model | Training R² | CV RMSE (pp) | CV MAE (pp) | Pooled CV R² |
|---|---:|---:|---:|---:|
| Training mean | -0.000 | 16.862 | 8.794 | -0.004 |
| Pay + employment | 0.006 | 16.859 | 8.662 | -0.003 |
| + AI exposure | 0.033 | 16.780 | 8.766 | 0.006 |
| + AI exposure² | 0.038 | 16.758 | 8.618 | 0.009 |

## Diagnostics and sensitivity

6 industries exceed the descriptive Cook’s-distance threshold `4/n`. These observations remain in the primary analysis. The threshold is a diagnostic flag, not a reason to delete data. Largest influences:

- Taxi and Limousine Service (4853): change +191.1%; Cook’s distance 0.557.
- Rail Transportation (4821): change +43.8%; Cook’s distance 0.135.
- Computer and Peripheral Equipment Manufacturing (3341): change -37.6%; Cook’s distance 0.073.
- Insurance and Employee Benefit Funds (5251): change +31.8%; Cook’s distance 0.027.
- Apparel Knitting Mills (3151): change -23.6%; Cook’s distance 0.021.

Omitting each industry in turn gives adjusted AI coefficients from +1.504 to +3.189. This checks sensitivity to individual observations; it does not address omitted confounding.

### Documented source concerns

QCEW coverage and administrative recodings also matter. A separate exploratory scenario excludes all six industries listed in `data/source_issues.csv`, including counterpart industries of documented recodings. Sources: [QCEW coverage](https://www.bls.gov/cew/overview.htm) and [BLS benchmark notes](https://www.bls.gov/ces/publications/benchmark/ces-benchmark-revision-2025.pdf). The full 204-industry result remains the primary analysis; exclusions are not chosen to obtain a desired coefficient sign.

The restricted scenario retains **199 industries** and gives an AI coefficient of **+1.60**, with approximate HC3 interval **[+0.06, +3.14]**. See `results/source_issue_sensitivity/` for all C model outputs. This scenario is a data-quality check, not a causal correction or a prespecified confirmatory analysis. In particular, the large taxi-industry change must not be described as verified economic job growth.

Inspect `results/figures/diagnostics.png` for tail behavior, unequal residual spread, and poor predictive calibration. HC3 allows heteroskedasticity under independence, but does not correct industry dependence or common sector shocks. Outliers can dominate RMSE; MAE is also reported. No observations are removed based on outcome or significance.

## Interpretation limits

- Employment change combines hiring, separations, firm openings, and closures; it is not a layoff count.
- Exposure measures potential task overlap, not actual AI adoption, development spending, or replacement.
- The exposure index was published in 2023, so this is retrospective association, not a strict ex-ante 2022 forecast.
- Pay and size are limited controls. Demand, pandemic recovery, outsourcing, capital intensity, and sector shocks may confound the association. Aggregate industry results can hide losses among particular occupations or age groups.
- Industries share economic shocks. HC3 assumes independent observations, and random-fold CV can be optimistic when related industries appear in both training and validation.
- Exclusions improve comparability but limit generalizability, especially for reorganized retail/information groups. Private-only employment excludes public-school/government jobs even when the exposure title describes an industry with public employment.
- The data cannot identify an AI → layoffs → birth-rate causal chain. Birth rates are outside this project’s scope.

## Sources

- [Felten, Raj, and Seamans data repository](https://github.com/AIOE-Data/AIOE), worksheet `LM AIIE` in `Language Modeling AIOE and AIIE.xlsx`.
- [Language-model exposure paper (2023)](https://arxiv.org/abs/2303.01157).
- [BLS QCEW open-data documentation](https://www.bls.gov/cew/additional-resources/open-data/csv-data-slices.htm), national annual slices 2022/2025, private ownership code 5.
- [BLS NAICS 2022 implementation](https://www.bls.gov/cew/classifications/industry/naics-2022.htm).
- [Census concordances](https://www.census.gov/naics/concordances/concordances.html); exact URLs and SHA-256 hashes are recorded in `data/raw/sources.json`.

Source snapshots are cached in the repo for offline reproducibility. Refreshing can change results as sources are revised.
