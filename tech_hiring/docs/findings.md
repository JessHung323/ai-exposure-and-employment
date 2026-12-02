# Is the tech hiring slowdown hitting younger workers harder?

## Finding

**Yes, in the 35 states eligible under the predefined rules:** new hiring in software publishing, hosting/data processing, and IT services fell more for ages 22–24 than for ages 35–54 from 2022 to 2024. Younger growth was weaker in **34 of 35 states**. This is a descriptive age-group difference, not evidence that AI caused the difference.

Equal-state average new-hire growth was **-38.5% for ages 22–24**, versus **-28.9% for ages 35–54**: an average ordinary-growth gap of **-9.6 percentage points**.

The primary regression response is the difference in **log growth**, not ordinary percentage growth. Its equal-state mean is **-14.70 log points**, with approximate 95% HC3 interval **[-18.44, -10.95]** and a two-sided model-based p-value of **2.71e-09**. The interval excludes zero under the state-independence approximation. This corresponds to a geometric-average young/older hiring growth-factor ratio of **0.863**, about **13.7% lower** for younger workers. It is not a 14.7-percentage-point difference in ordinary growth.

## Data and selection

The original Census LED Extraction Tool ZIP contains 6,960 quarterly records. The fixed design requests 50 states, three industries (NAICS 5132, 5182, 5415), four nonoverlapping age categories (A00 used only for baseline size; A03/A05/A06 for comparisons), 2019/2022/2024, private ownership, all sexes, and all four quarters. Thirty-five states have all required cells and acceptable disclosure flags. Fifteen states are excluded for incomplete coverage or suppressed/unreliable cells; see `data/processed/state_audit.csv`. Do not generalize this selected sample to all states without qualification.

Hiring counts are summed across quarters and industries. Older-worker counts sum ages 35–44 and 45–54. Baseline tech employment is the mean across four quarterly all-age employment counts. Younger-worker baseline monthly earnings are weighted by stable employment (`EmpS`) across industries and quarters. Only source flags 1 and 6 are accepted; suppressed cells are never zero-filled. The unmodified ZIP, exact request JSON, release metadata, URL, and checksum are saved under `data/raw/`.

## Regression in C

The primary descriptive mean is an intercept-only regression of the state log-growth gaps. To satisfy the multiple-regression requirement, also fit:

`gap = intercept + b1 log(2022 tech employment) + b2 log(2022 young earnings) + b3 prior age-gap growth (2019–2022) + error`.

Predictors are centered at training-sample means **inside C**; validation folds use training-only centers. In the full sample, the centered intercept equals the sample mean gap by OLS construction. Its equality across models is not independent evidence that covariates cannot explain the gap. Covariate slopes describe differences between states, not a causal AI or age effect.

Coefficients, HC3 standard errors, predictions, Cook’s distances, and cross-validation are computed in C11 using reorthogonalized QR. Python handles cleaning, approximate Student-t reference inference, and plots. Five balanced random state-level folds use seed 20261113. No rows are treated as independent quarters or individual hires.

| Full model term | Estimate | Approx. 95% HC3 interval | Approx. p |
|---|---:|---:|---:|
| intercept_at_training_means | -14.698 | [-18.475, -10.921] | 5.84e-09 |
| log_tech_employment_2022 | 2.995 | [-2.443, 8.433] | 0.27 |
| log_young_earnings_2022 | -28.914 | [-56.441, -1.386] | 0.0401 |
| pretrend_gap_logpoints | 0.168 | [-0.246, 0.583] | 0.414 |

## Prediction

| Model | Training R² | CV RMSE (log points) | CV MAE | Pooled CV R² |
|---|---:|---:|---:|---:|
| Training mean | 0.000 | 10.82 | 7.72 | -0.044 |
| Tech size + earnings | 0.147 | 10.69 | 7.77 | -0.020 |
| + prior hiring gap | 0.161 | 10.85 | 7.74 | -0.050 |

Baseline state characteristics explain relatively little variation in the size of the gap across states. Adding the pretrend does not improve held-out prediction in this fold allocation. A statistically clear average age gap can coexist with weak prediction of which states have the largest gaps. No model was selected using significance; the planned full specification is reported alongside simpler comparisons.

## Sensitivity

- **All hires including recalls:** same 35 states; mean log-growth gap **-13.60**, approximate 95% HC3 interval **[-17.09, -10.11]**.
- **Ordinary percent growth:** the equal-state mean young-minus-older gap is **-9.62 percentage points**. This uses the same data and is a scale comparison, not an independent replication.
- **Leave one state out:** C refits give mean gaps from **-15.74 to -13.91 log points**; the largest upper confidence limit is **-10.43**, still below zero under the same inference assumptions. No state is removed from the primary result based on influence.
- **Pooling hiring counts instead of averaging states:** among these included states, young hires changed **-38.7%**, versus **-29.0%** for older workers. This answers a different weighting question and is not a national estimate.

## Interpretation and limitations

1. This tests younger-versus-older **hiring growth within tech**, not a causal AI effect. No AI-adoption treatment is observed, and there is no non-tech control group.
2. Age 22–24 is a proxy for early career, not measured experience or a longitudinal cohort. The bins contain different people in different years. Migration, education, labor supply, outsourcing, and composition changes can matter.
3. Hires are accessions to jobs, not unique people, job vacancies, layoffs, unemployment risk, or the probability an applicant gets an offer.
4. The 2022 baseline was a hiring boom; the comparison cannot separate its reversal from later technological or economic changes. The pretrend shares the 2022 endpoint with the response, creating regression-to-the-mean/measurement-noise concerns.
5. HC3 and approximate t inference treat states as independent. Shared national/regional shocks and disclosure-protected administrative data can undermine that approximation. P-values are model-based, not design-based randomization evidence. Sensitivity checks share the same source and assumptions.
6. Complete-cell selection favors larger labor markets and excludes 15 states. Suppression/coverage selection may be informative. Results apply to the included 35 states and these three industries, not all tech workers or states.
7. This pivot followed a different, weak AI-exposure analysis. The new scope, measures, ages, and years were documented before inspecting these hiring outcomes. The two projects answer different questions; present this as a new descriptive study, not confirmation of the original AI hypothesis.

## Sources

- [Census QWI data](https://lehd.ces.census.gov/data/#qwi) and [LED Extraction Tool](https://ledextract.ces.census.gov/qwi/all).
- [QWI definitions and aggregation](https://lehd.ces.census.gov/doc/QWI_101.pdf).
- [QWI schema, age groups, NAICS, and status flags](https://lehd.ces.census.gov/data/schema/latest/lehd_public_use_schema.html).

See the design in the parent repo at `docs/tech_hiring_design.md` and the original download manifest for provenance. The analysis does not rely on a Census API key or paid data. AI assisted coding and drafting; review the methods and personalize the presentation.
