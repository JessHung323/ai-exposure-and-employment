"""Visualize C outputs and write a factual report; never fit a Python model."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "ai-employment-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"mean": "Training mean", "controls": "Pay + employment", "ai_linear": "+ AI exposure", "ai_quadratic": "+ AI exposure²"}
COLOR = "#176B87"

def run_sensitivity(d):
    """Refit the C program once per omitted industry, not just selected outliers."""
    results = []
    columns = ["industry_code", "ai_exposure", "log_pay_2022", "log_employment_2022", "employment_change_pct"]
    with tempfile.TemporaryDirectory(prefix="ai-employment-loo-") as tmp:
        tmp = Path(tmp)
        for i, row in d.iterrows():
            d.drop(index=i)[columns].to_csv(tmp / "input.csv", index=False, lineterminator="\n")
            subprocess.run([str(ROOT / "build/regression"), str(tmp / "input.csv"), str(tmp)], check=True, capture_output=True, text=True)
            c = pd.read_csv(tmp / "coefficients.csv")
            r = c.query("model == 'ai_linear' and term == 'ai_exposure'").iloc[0]
            results.append({"omitted_industry_code": row.industry_code, "omitted_industry_name": row.industry_name,
                            "ai_coefficient": r.estimate, "hc3_se": r.hc3_se})
    return pd.DataFrame(results)

def analyze(sensitivity=True):
    dest = ROOT / "results"
    figures = dest / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    d = pd.read_csv(ROOT / "data/processed/industries.csv", dtype={"industry_code": str})
    c = pd.read_csv(dest / "coefficients.csv")
    metrics = pd.read_csv(dest / "metrics.csv")
    p = pd.read_csv(dest / "predictions.csv", dtype={"industry_code": str})
    a = c.query("model == 'ai_linear' and term == 'ai_exposure'").iloc[0]
    n, df = int(a.n), int(a.n - a.p)
    c["ci_low"] = c.estimate - stats.t.ppf(.975, c.n-c.p) * c.hc3_se
    c["ci_high"] = c.estimate + stats.t.ppf(.975, c.n-c.p) * c.hc3_se
    c["p_value_approx"] = 2 * stats.t.sf(np.abs(c.estimate / c.hc3_se), c.n-c.p)
    c.to_csv(dest / "coefficient_intervals.csv", index=False)
    a = c.query("model == 'ai_linear' and term == 'ai_exposure'").iloc[0]
    main = p.query("model == 'ai_linear'").merge(d, on="industry_code", validate="one_to_one")
    main.sort_values("cooks_distance", ascending=False).to_csv(dest / "industry_diagnostics.csv", index=False)
    issues = pd.read_csv(ROOT / "data/source_issues.csv", dtype={"industry_code": str})
    restricted = d[~d.industry_code.isin(issues.industry_code)]
    # This separate scenario excludes ALL listed coverage/recoding concerns,
    # including counterpart industries, rather than a subset chosen for sign.
    scenario = dest / "source_issue_sensitivity"
    scenario.mkdir(exist_ok=True)
    columns = ["industry_code", "ai_exposure", "log_pay_2022", "log_employment_2022", "employment_change_pct"]
    restricted[columns].to_csv(scenario / "model_input.csv", index=False, lineterminator="\n")
    subprocess.run([str(ROOT / "build/regression"), str(scenario / "model_input.csv"), str(scenario)], check=True, capture_output=True, text=True)
    sc = pd.read_csv(scenario / "coefficients.csv")
    sr = sc.query("model == 'ai_linear' and term == 'ai_exposure'").iloc[0]
    sd = stats.t.ppf(.975, sr.n-sr.p) * sr.hc3_se
    source_sensitivity = {"n": int(sr.n), "listed_issue_codes": issues.industry_code.tolist(),
                          "excluded_industry_codes": sorted(set(d.industry_code) & set(issues.industry_code)),
                          "ai_coefficient": float(sr.estimate), "hc3_se": float(sr.hc3_se),
                          "approx_95_ci": [float(sr.estimate-sd), float(sr.estimate+sd)],
                          "selection": "all documented coverage/recoding concerns in data/source_issues.csv; exploratory"}
    (scenario / "summary.json").write_text(json.dumps(source_sensitivity, indent=2)+"\n")
    if sensitivity:
        loo = run_sensitivity(d)
        loo.to_csv(dest / "leave_one_out.csv", index=False)
    else:
        loo = None  # Never reuse sensitivity results from a different sample.
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold", "figure.facecolor": "white",
                         "axes.labelcolor": "#243444", "text.color": "#243444", "savefig.facecolor": "white"})
    def save(fig, name):
        fig.savefig(figures / f"{name}.png", dpi=180, bbox_inches="tight")
        fig.savefig(figures / f"{name}.pdf", bbox_inches="tight")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5.2), layout="constrained")
    ax.scatter(d.ai_exposure, d.employment_change_pct, alpha=.65, s=28, c=COLOR, edgecolors="none")
    taxi = d[d.industry_code == "4853"]
    if len(taxi):
        r = taxi.iloc[0]
        ax.annotate("Taxi/limousine: BLS source concern", xy=(r.ai_exposure, r.employment_change_pct),
                    xytext=(-.3, 155), fontsize=9, arrowprops={"arrowstyle": "->", "color": "#87939D"})
    # Display predictions from C coefficients, holding both controls at their
    # sample means. This is an adjusted curve, not a raw bivariate regression.
    grid = np.linspace(d.ai_exposure.min(), d.ai_exposure.max(), 160)
    beta = c.query("model == 'ai_linear'").set_index("term").estimate
    curve = beta["intercept"] + beta["log_pay_2022"]*d.log_pay_2022.mean() + beta["log_employment_2022"]*d.log_employment_2022.mean() + beta["ai_exposure"]*grid
    ax.plot(grid, curve, c="#D56B35", lw=2.5, label="Adjusted line: pay and size held at sample means")
    ax.axhline(0, c="#87939D", lw=.8, ls="--")
    ax.set(xlabel="Language-model AI exposure (source index units)", ylabel="Employment change, 2022–2025 (%)",
           title=f"AI exposure and employment change across {n} industries")
    ax.legend(loc="upper left", fontsize=9, frameon=False)
    save(fig, "exposure_vs_employment")

    fig, ax = plt.subplots(figsize=(9, 4.6), layout="constrained")
    rmse = metrics.cv_rmse.to_numpy()
    bars = ax.barh([LABELS[m] for m in metrics.model], rmse, color=["#B7C3CD", "#879BAA", COLOR, "#6DA5A1"])
    for bar, value in zip(bars, rmse):
        ax.text(value+.15, bar.get_y()+bar.get_height()/2, f"{value:.2f}", va="center")
    ax.set(xlabel="Five-fold out-of-fold RMSE (percentage points; lower is better)",
           title="AI exposure adds little predictive accuracy", xlim=(0, max(rmse)*1.16))
    ax.invert_yaxis()
    save(fig, "model_comparison")

    fig, ax = plt.subplots(figsize=(8, 3.6), layout="constrained")
    ax.errorbar(a.estimate, 0, xerr=[[a.estimate-a.ci_low], [a.ci_high-a.estimate]], fmt="o", markersize=9, capsize=8, c=COLOR, lw=3)
    ax.axvline(0, c="#87939D", ls="--")
    ax.set(yticks=[], xlabel="Percentage-point employment change per one exposure-index unit",
           title="Adjusted AI association: estimate and approximate 95% HC3 interval")
    ax.text(.5, .82, f"Estimate {a.estimate:+.2f}; interval [{a.ci_low:+.2f}, {a.ci_high:+.2f}]", transform=ax.transAxes, ha="center")
    save(fig, "ai_coefficient")

    fig, axs = plt.subplots(1, 3, figsize=(13.5, 4), layout="constrained")
    axs[0].scatter(main.fitted, main.residual, c=COLOR, alpha=.65, s=20)
    axs[0].axhline(0, c="#87939D", ls="--")
    axs[0].set(title="Residuals vs fitted", xlabel="Fitted change (%)", ylabel="Residual (percentage points)")
    (theoretical, observed), (slope, intercept, _) = stats.probplot(main.residual)
    axs[1].scatter(theoretical, observed, c=COLOR, alpha=.65, s=20)
    axs[1].plot(theoretical, slope*theoretical+intercept, c="#D56B35")
    axs[1].set(title="Residual normal Q–Q plot", xlabel="Normal quantile", ylabel="Ordered residual")
    axs[2].scatter(main.actual, main.oof_prediction, c=COLOR, alpha=.65, s=20)
    lim = [min(main.actual.min(), main.oof_prediction.min()), max(main.actual.max(), main.oof_prediction.max())]
    axs[2].plot(lim, lim, c="#D56B35", ls="--")
    axs[2].set(title="Out-of-fold predictions", xlabel="Actual change (%)", ylabel="Predicted change (%)")
    save(fig, "diagnostics")

    linear = metrics.query("model == 'ai_linear'").iloc[0]
    control = metrics.query("model == 'controls'").iloc[0]
    baseline = metrics.query("model == 'mean'").iloc[0]
    improvement = 100*(control.cv_rmse-linear.cv_rmse)/control.cv_rmse
    summary = {"n": n, "ai_coefficient": float(a.estimate), "hc3_se": float(a.hc3_se),
               "approx_95_ci": [float(a.ci_low), float(a.ci_high)], "approx_p_value": float(a.p_value_approx),
               "linear_training_r2": float(linear.train_r2), "linear_cv_rmse_pp": float(linear.cv_rmse),
               "controls_cv_rmse_pp": float(control.cv_rmse), "mean_cv_rmse_pp": float(baseline.cv_rmse),
               "cv_rmse_reduction_vs_controls_pct": float(improvement),
               "ai_exposure_sample_sd": float(d.ai_exposure.std()),
               "ai_coefficient_per_sample_sd": float(a.estimate*d.ai_exposure.std()),
               "industries_with_negative_employment_change": int((d.employment_change_pct < 0).sum()),
               "high_influence_count_cook_4_over_n": int((main.cooks_distance > 4/n).sum())}
    summary["source_issue_sensitivity"] = source_sensitivity
    if loo is not None:
        summary["leave_one_out_ai_coefficient_range"] = [float(loo.ai_coefficient.min()), float(loo.ai_coefficient.max())]
    (dest / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    table = "\n".join(f"| {LABELS[r.model]} | {r.train_r2:.3f} | {r.cv_rmse:.3f} | {r.cv_mae:.3f} | {r.cv_r2:.3f} |" for r in metrics.itertuples())
    influence = main.sort_values("cooks_distance", ascending=False).head(5)
    influence_text = "\n".join(f"- {r.industry_name} ({r.industry_code}): change {r.employment_change_pct:+.1f}%; Cook’s distance {r.cooks_distance:.3f}." for r in influence.itertuples())
    loo_text = "Not run."
    if loo is not None:
        loo_text = f"Omitting each industry in turn gives adjusted AI coefficients from {loo.ai_coefficient.min():+.3f} to {loo.ai_coefficient.max():+.3f}. This checks sensitivity to individual observations; it does not address omitted confounding."
    report = f"""# AI exposure and industry employment, 2022–2025

## Finding

In this sample of **{n} U.S. industries**, the adjusted association between language-model AI exposure and employment change is **{a.estimate:+.2f} percentage points per exposure-index unit**, with an approximate 95% HC3 interval of **[{a.ci_low:+.2f}, {a.ci_high:+.2f}]** (approximate two-sided p={a.p_value_approx:.3f}). The interval includes zero. The point estimate is positive; these data do not provide clear evidence of the proposed negative association under this specification. This is not proof that AI has no employment effects.

Adding AI exposure reduces cross-validated RMSE versus pay-and-size controls by **{improvement:.2f}%**, from {control.cv_rmse:.3f} to {linear.cv_rmse:.3f} percentage points. Prediction remains weak. Do not call a tiny numerical improvement practically important or statistically established.

## Data and method

The response is `100 × (2025 employment / 2022 employment − 1)`. Observations are national **private-sector four-digit industries**, equally weighted. Controls are natural-log 2022 average annual pay and natural-log 2022 employment. AI exposure is a capability-overlap index, not adoption. One unit is a source-index unit, not necessarily one sample standard deviation (sample SD={d.ai_exposure.std():.3f}). The adjusted coefficient per sample SD is {a.estimate*d.ai_exposure.std():+.2f} percentage points.

The exposure workbook has 250 groups; the audited sample retains {n}. Custom composite groups and ambiguous industry mappings are excluded. Both QCEW years use NAICS 2022. We require stable whole four-digit groups across the 2012/2017 concordance as a conservative vintage safeguard and bijective whole-group mappings into 2022; pure one-to-one code changes are permitted. See `data/processed/sample_audit.csv` for every decision. Names retain source exposure labels, which can differ from current titles.

All coefficients, predictions, HC3 standard errors, leverage, and Cook’s distances are computed in C using QR decomposition. Python handles preparation, approximate Student-t inference from C estimates, and plots. The primary specification is the linear AI model; the quadratic is an exploratory comparison. Approximate t reference intervals do not imply exact finite-sample validity for HC3.

Five shuffled folds use seed 20261113. Each prediction comes from a C model fitted without that fold. No response information is used to choose folds. CV R² is `1 − pooled out-of-fold SSE / full-sample TSS`; it can be negative. These are predictions for held-out industries within the same historical period, **not forecasts of future employment**. No tuned model is selected and no untouched final test set is claimed.

## Model performance

| Model | Training R² | CV RMSE (pp) | CV MAE (pp) | Pooled CV R² |
|---|---:|---:|---:|---:|
{table}

## Diagnostics and sensitivity

{summary['high_influence_count_cook_4_over_n']} industries exceed the descriptive Cook’s-distance threshold `4/n`. These observations remain in the primary analysis. The threshold is a diagnostic flag, not a reason to delete data. Largest influences:

{influence_text}

{loo_text}

### Documented source concerns

QCEW coverage and administrative recodings also matter. A separate exploratory scenario excludes all six industries listed in `data/source_issues.csv`, including counterpart industries of documented recodings. Sources: [QCEW coverage](https://www.bls.gov/cew/overview.htm) and [BLS benchmark notes](https://www.bls.gov/ces/publications/benchmark/ces-benchmark-revision-2025.pdf). The full 204-industry result remains the primary analysis; exclusions are not chosen to obtain a desired coefficient sign.

The restricted scenario retains **{int(sr.n)} industries** and gives an AI coefficient of **{sr.estimate:+.2f}**, with approximate HC3 interval **[{sr.estimate-sd:+.2f}, {sr.estimate+sd:+.2f}]**. See `results/source_issue_sensitivity/` for all C model outputs. This scenario is a data-quality check, not a causal correction or a prespecified confirmatory analysis. In particular, the large taxi-industry change must not be described as verified economic job growth.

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
"""
    (ROOT / "docs/findings.md").write_text(report)
    print(json.dumps(summary, indent=2))
    return summary

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-sensitivity", action="store_true")
    analyze(not parser.parse_args().skip_sensitivity)
