# Methodology

## Research design

Retrospective, observational regression across national U.S. industries. The hypothesis is that higher language-model AI exposure is associated with lower employment growth from 2022 to 2025. A negative coefficient is not assumed. The primary specification is fixed as the linear AI model; the exploratory quadratic does not replace it based on a small CV advantage.

## Variables

| Field | Definition | Role |
|---|---|---|
| `industry_code` | NAICS 2022 four-digit industry | Identifier; never a numeric predictor |
| `ai_exposure` | Source language-model AI industry exposure (AIIE) | Main predictor; higher means more potential capability overlap |
| `employment_2022`, `employment_2025` | QCEW annual average national private employment | Original quantities |
| `pay_2022` | QCEW average annual pay, 2022 dollars | Original baseline quantity |
| `log_pay_2022` | Natural logarithm of baseline average annual pay | Control |
| `log_employment_2022` | Natural logarithm of baseline employment | Control |
| `employment_change_pct` | `100 × (employment_2025 / employment_2022 − 1)` | Response, in percent |

A one-unit increase in exposure is not a one-percentage-point increase in AI adoption and is not automatically one standard deviation in the selected sample. Log controls reduce numerical scale differences and allow multiplicative differences in pay/industry size. The response is a total three-year change, not an annualized growth rate.

QCEW uses `area_fips=US000`, `own_code=5`, `size_code=0`, `qtr=A`, and exact four-digit industries. Combining sectors, subsectors, and industries would double-count employment, so those other aggregation levels are excluded. Public-sector employment is excluded consistently in both years. Source exposure weights may describe broader industry task composition; this mismatch limits interpretation for industries with substantial government employment.

## Industry matching

The workbook's industry identifiers are OEWS-style six-character groups. Many are a four-digit industry followed by `00`; others are composite groups (`A1`, `A2`, etc.) or padded three-digit groups. Simply taking every first four characters would be incorrect.

1. Require exactly four digits followed by `00`.
2. Parse every valid six-digit pair in the official 2012↔2017 concordance, reduce pairs to four-digit group relationships, and require a bijective unchanged group. This is a conservative safeguard against uncertain original score-code vintage.
3. Require a bijective whole-group relationship from 2017 to 2022. Allow pure one-to-one relabelings, such as software publishing; exclude splits, mergers, and cross-group redefinitions. No exposure averaging or arbitrary allocation is used.
4. Require one positive, disclosed private employment record for each year and positive baseline pay; reject duplicate final identifiers and nonfinite values.
5. Sort on the final industry identifier and save all included and excluded source groups to the audit.

This retains 204 of 250 groups in the included snapshot. It loses some reclassified industries; conclusions apply to this comparable subset, not all industries. Classification history is traced, not inferred from similar names. Both 2022 and 2025 QCEW observations use NAICS 2022.

## Models

For industry i, with response y, exposure a, baseline pay w, and baseline employment e:

```text
Mean:       y_i = b0 + error_i
Controls:   y_i = b0 + b1 ln(w_i) + b2 ln(e_i) + error_i
Primary:    y_i = b0 + b1 ln(w_i) + b2 ln(e_i) + b3 a_i + error_i
Quadratic:  y_i = b0 + b1 ln(w_i) + b2 ln(e_i) + b3 a_i + b4 a_i² + error_i
```

The primary b3 is an adjusted association in percentage points per exposure-index unit. The quadratic b3 alone is not a constant marginal association: its slope is `b3 + 2*b4*a`. Every industry receives equal weight, so the estimand describes industries rather than workers.

No regularization, tuning, automated feature selection, or significance-driven exclusions are used. This deliberately small regression is suitable for 204 observations and a five-minute presentation. Controls help describe comparability but do not identify a causal effect.

The main sample retains every group passing the matching and disclosure rules. A separate **exploratory source-quality scenario** excludes all six industries listed in `data/source_issues.csv`: rail transportation (4821), taxi/limousine (4853), computer manufacturing and its recoding counterpart (3341/5511), and central banks and their recoding counterpart (5211/5221). This follows [QCEW coverage documentation](https://www.bls.gov/cew/overview.htm) and [BLS benchmark notes](https://www.bls.gov/ces/publications/benchmark/ces-benchmark-revision-2025.pdf). QCEW omits railroad-unemployment-insurance workers, and CES withheld a large taxi-industry addition pending research. These concerns were investigated during diagnostics, so the restricted scenario is explicitly post hoc, with every listed concern included irrespective of coefficient sign. No unsupported correction to original employment counts is made.

## C implementation

The design matrix is factored using two-pass modified Gram–Schmidt QR. Coefficients solve the triangular system `R b = Q' y`. A relative rank check rejects singular designs. The inverse cross-product needed for inference is computed from `R⁻¹(R⁻¹)'`, not used to solve the least-squares fit.

For leverage `h_i = x_i' (X'X)⁻¹ x_i` and residual `r_i`, the HC3 covariance is:

```text
(X'X)⁻¹ [ Σ x_i x_i' r_i² / (1 − h_i)² ] (X'X)⁻¹
```

The C program emits its diagonal standard errors. Python combines these with an approximate Student-t reference using `n−p` degrees of freedom to display 95% intervals and two-sided p-values. HC3 does not make these exact finite-sample intervals. The independence assumption is questionable when industries share sector shocks.

Cook’s distance is `r_i² / (p × MSE) × h_i/(1−h_i)²`, with `MSE=SSE/(n−p)`. A flag above `4/n` is descriptive. All observations remain in the main analysis. Leave-one-out sensitivity refits the C program for every possible single-industry deletion and reports the entire AI-coefficient range.

## Evaluation

A fixed-width uint32 linear congruential generator and Fisher–Yates shuffle (seed 20261113) partition sorted industry rows into five balanced folds. All models use identical folds. Each fold's models fit only the other four folds. No means or standardization are estimated from the validation fold; the only transformations are fixed natural logs and squaring. The baseline is the training fold's response mean.

Report pooled out-of-fold RMSE and MAE in percentage points. CV R² is `1 − Σ(y−OOF prediction)² / Σ(y−full sample mean)²`; negative values are allowed. Report full-sample training R² separately. CV results describe unseen industries for the observed 2022–2025 period, not future-year forecasting. No final untouched test set is claimed. Comparing four models on one fold allocation does not establish significant differences in predictive performance; the primary model is prespecified for interpretation. Related industries across folds can make random-fold evaluation optimistic.

## Reproducibility and verification

The repo caches the original source files and their SHA-256 hashes, exports processed data/audit files, fixes the fold seed, and preserves full-precision numeric C output. `tests/test_regression.py` checks coefficients against NumPy least squares, independently computes HC3 standard errors, checks leverage and Cook’s distance, reconstructs every held-out prediction, verifies pooled RMSE, and checks malformed-data rejection. Synthetic data are confined to tests; project results use only downloaded public records.

Google Colab compiles the same checked-in C source. The notebook's compressed source/data bundle is regenerated by `scripts/make_notebook.py`. Python handles I/O and graphics, not training. No large-language-model API or GPU is involved: “training” here means estimating regression coefficients.
