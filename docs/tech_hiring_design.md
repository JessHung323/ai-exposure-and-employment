# Tech hiring follow-up: design fixed before outcome analysis

This follow-up preserves the original AI-exposure project and investigates a new descriptive question: **Did younger workers experience weaker hiring growth than established-age workers in digital-tech industries?** It does not estimate an AI effect. This design was recorded before inspecting the requested hiring outcomes. Any changes prompted by coverage or data definitions will be documented, rather than chosen using p-values.

## Proposed sample and measures

- Geography: 50 U.S. states; exclude DC and territories. One analytic observation per state, not one observation per quarter or age group.
- Private-sector digital-tech industries: software publishers (NAICS 5132), computing infrastructure/data processing (5182), and computer systems design/related services (5415), using the QWI release's harmonized NAICS definitions. Sum counts across these nonoverlapping industries.
- Younger workers: ages 22–24 (QWI A03). Comparison: ages 35–54 (A05 and A06 summed). Age is a proxy for career stage; it is not observed work experience.
- Primary indicator: new hires excluding recalls (HirN). All accessions (HirA) provide a separately labeled sensitivity comparison.
- Compare full calendar year 2022 with full calendar year 2024, using all four quarters in each year. Sum hiring counts; these are job accessions, not unique people or job advertisements.
- Primary response: the young-minus-older difference in hiring growth, measured as `100 × [ln(young hires 2024 / young hires 2022) − ln(older hires 2024 / older hires 2022)]`. These are log points, not ordinary percentage-point growth differences. Negative values indicate weaker young-worker hiring growth.
- Require complete valid cells and positive annual totals for each required group, industry, year, and indicator. Never turn suppressed/missing records into zeros. Preserve source status flags and an exclusion audit. Accept at least 30 complete states; otherwise report a feasibility limitation and reconsider the design before outcome testing.

## Analysis

First report actual annual hires and ordinary growth percentages by age, equal-state mean/median log-growth gaps, an approximate HC3 confidence interval for the mean gap, and the fraction of states with negative gaps. Also show national totals for the included states, clearly distinguished from an equal-state average.

For the assignment's multiple-regression requirement, regress the state growth gap on three baseline predictors: log tech employment, log younger-worker monthly earnings, and the young-minus-older hiring growth gap from 2019 to 2022. Center predictors at their sample means for interpretation. The pretrend control shares the 2022 endpoint with the response, so its association may reflect regression to the mean or measurement noise and must not receive a causal interpretation. If baseline earnings or 2019 coverage fails, report that limitation rather than silently changing the model.

Fit/evaluate in C, with QR least squares, HC3 standard errors, and five-fold state-level cross-validation. Transformations and imputation, if any, must not use validation outcomes. Use the same folds for all comparison models. No search across ages, years, industries, or subsets for statistical significance. The unadjusted mean gap and multivariable findings must both be reported even if they differ in significance.

## Planned sensitivity and limitations

Use all hires instead of new hires; compare log-growth gaps with ordinary percentage-growth gaps; inspect influence and leave-one-state-out stability. Retain all eligible states in the main result. Clearly distinguish any exploratory subgroup analyses.

Limitations: age is not experience; hiring is not layoffs; fixed age bins are not a longitudinal cohort; migration and changing workforce composition matter; the 2022 hiring boom affects interpretation; state observations share economic shocks; QWI administrative data are disclosure-protected and subject to nonsampling error. A difference after 2022 cannot establish that AI caused it. Statistical significance is neither promised nor the criterion for choosing the final story.

## Sources being assessed

- Census QWI: https://www.census.gov/data/developers/data-sets/qwi.html
- QWI data and bulk files: https://lehd.ces.census.gov/data/#qwi
- Definitions and aggregation: https://lehd.ces.census.gov/doc/QWI_101.pdf
- Status flags and categories: https://lehd.ces.census.gov/data/schema/latest/lehd_public_use_schema.html

## Access notes

The public Census API currently requires a key. A keyless request returned a Missing Key page, not data. The official LED Extraction Tool and public bulk-download files are being assessed as alternatives; no fabricated data or substituted outcomes will be used.
