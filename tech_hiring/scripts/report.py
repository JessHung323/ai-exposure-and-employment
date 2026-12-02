"""Summarize and plot C estimates for the fixed tech-hiring design."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir())/"ai-employment-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"mean":"Training mean", "baseline":"Tech size + earnings", "with_pretrend":"+ prior hiring gap"}

def interval(row):
    critical = stats.t.ppf(.975, row.n-row.p)
    return [float(row.estimate-critical*row.hc3_se), float(row.estimate+critical*row.hc3_se)]

def analyze():
    data = pd.read_csv(ROOT/"data/processed/states.csv", dtype={"state_fips":str})
    all_data = pd.read_csv(ROOT/"data/processed/states_all_hires.csv", dtype={"state_fips":str})
    results, figures = ROOT/"results", ROOT/"results/figures"
    figures.mkdir(parents=True, exist_ok=True)
    summaries = {}
    for scenario, frame in [("new_hires",data),("all_hires",all_data)]:
        folder = results/scenario
        coef = pd.read_csv(folder/"coefficients.csv")
        coef["ci_low"] = [interval(r)[0] for r in coef.itertuples()]
        coef["ci_high"] = [interval(r)[1] for r in coef.itertuples()]
        coef["approx_p_value"] = 2*stats.t.sf(np.abs(coef.estimate/coef.hc3_se),coef.n-coef.p)
        coef.to_csv(folder/"coefficient_intervals.csv", index=False)
        mean = coef.query("model=='mean'").iloc[0]
        pooled = {g:100*(frame[f"{g}_2024"].sum()/frame[f"{g}_2022"].sum()-1) for g in ["young","older"]}
        summaries[scenario] = {"n_states":len(frame),"equal_state_mean_gap_logpoints":float(mean.estimate),
                               "approx_95_ci":interval(mean),"approx_two_sided_p":float(mean.approx_p_value),
                               "median_gap_logpoints":float(frame.hiring_growth_gap_logpoints.median()),
                               "states_with_negative_gap":int((frame.hiring_growth_gap_logpoints<0).sum()),
                               "mean_young_growth_pct":float(frame.young_growth_pct.mean()),
                               "mean_older_growth_pct":float(frame.older_growth_pct.mean()),
                               "mean_ordinary_growth_gap_pp":float((frame.young_growth_pct-frame.older_growth_pct).mean()),
                               "pooled_included_state_growth_pct":pooled,
                               "relative_growth_factor_pct":float(100*np.expm1(mean.estimate/100))}
        if scenario == "new_hires":
            main_coef = coef
    # Leave each eligible state out once, re-estimating and centering in C.
    cols = ["state_fips","log_tech_employment_2022","log_young_earnings_2022","pretrend_gap_logpoints","hiring_growth_gap_logpoints"]
    leave_out = []
    with tempfile.TemporaryDirectory(prefix="tech-hiring-loo-") as tmp:
        tmp = Path(tmp)
        for i,row in data.iterrows():
            data.drop(index=i)[cols].to_csv(tmp/"input.csv", index=False, lineterminator="\n")
            subprocess.run([str(ROOT/"build/regression"), str(tmp/"input.csv"), str(tmp)],check=True,capture_output=True)
            c = pd.read_csv(tmp/"coefficients.csv").query("model=='mean'").iloc[0]
            low,high = interval(c)
            leave_out.append({"omitted_state":row.state,"mean_gap_logpoints":c.estimate,"ci_low":low,"ci_high":high})
    loo = pd.DataFrame(leave_out)
    loo.to_csv(results/"leave_one_state_out.csv",index=False)
    summaries["leave_one_state_out"] = {"mean_gap_range":[float(loo.mean_gap_logpoints.min()),float(loo.mean_gap_logpoints.max())],
                                       "largest_upper_95_limit":float(loo.ci_high.max())}
    (results/"summary.json").write_text(json.dumps(summaries,indent=2)+"\n")
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.titleweight":"bold","text.color":"#243444","axes.labelcolor":"#243444"})
    color, orange = "#176B87", "#D56B35"
    def save(fig,name):
        fig.savefig(figures/f"{name}.png",dpi=180,bbox_inches="tight",facecolor="white")
        fig.savefig(figures/f"{name}.pdf",bbox_inches="tight",facecolor="white")
        plt.close(fig)
    s = summaries["new_hires"]
    fig,ax = plt.subplots(figsize=(8.8,4.8),layout="constrained")
    means=[s["mean_young_growth_pct"],s["mean_older_growth_pct"]]
    bars=ax.barh(["Ages 22–24","Ages 35–54"],means,color=[orange,color],height=.55)
    for bar,v in zip(bars,means):
        ax.text(v+1,bar.get_y()+bar.get_height()/2,f"{v:.1f}%",va="center",color="white",weight="bold",fontsize=14)
    ax.axvline(0,color="#87939D",lw=.8)
    ax.set(xlim=(-50,2),xlabel="New-hire count growth, 2022–2024 (%) · equal-state averages",
           title=f"Young-worker tech hiring fell more across {len(data)} states")
    ax.invert_yaxis()
    save(fig,"age_group_growth")
    fig,ax=plt.subplots(figsize=(7.4,6),layout="constrained")
    ax.scatter(data.older_growth_pct,data.young_growth_pct,s=44,alpha=.8,c=color)
    limits=[min(data.older_growth_pct.min(),data.young_growth_pct.min())-5,
            max(data.older_growth_pct.max(),data.young_growth_pct.max())+5]
    ax.plot(limits,limits,ls="--",c="#87939D",label="Equal growth")
    ax.set(xlim=limits,ylim=limits,xlabel="Ages 35–54: new-hire growth (%)",ylabel="Ages 22–24: new-hire growth (%)",
           title=f"Younger growth was weaker in {s['states_with_negative_gap']} of {len(data)} states")
    ax.legend(frameon=False)
    save(fig,"state_comparison")
    fig,ax=plt.subplots(figsize=(9,4.2),layout="constrained")
    for y,(scenario,label) in enumerate([("new_hires","New hires excluding recalls"),("all_hires","All hires, including recalls")]):
        x=summaries[scenario];v=x["equal_state_mean_gap_logpoints"]; low,high=x["approx_95_ci"]
        ax.errorbar(v,y,xerr=[[v-low],[high-v]],fmt="o",capsize=7,c=color,lw=2.5,ms=8)
        ax.text(high+.5,y,f"{v:.1f} [{low:.1f}, {high:.1f}]",va="center",fontsize=10)
    ax.axvline(0,ls="--",c="#87939D")
    ax.set(yticks=[0,1],yticklabels=["New hires","All hires"],ylim=(-.65,1.65),xlim=(-22,2),
           xlabel="Young minus older hiring growth (log points)",title="Negative age gap holds under both hiring definitions")
    save(fig,"gap_intervals")
    metrics=pd.read_csv(results/"new_hires/metrics.csv")
    fig,ax=plt.subplots(figsize=(8.5,4.5),layout="constrained")
    values=metrics.cv_rmse.to_numpy()
    bars=ax.barh([LABELS[m] for m in metrics.model],values,color=["#AABAC5",color,"#6DA5A1"])
    for bar,v in zip(bars,values):
        ax.text(v+.1,bar.get_y()+bar.get_height()/2,f"{v:.2f}",va="center")
    ax.set(xlim=(0,max(values)*1.15),xlabel="Five-fold out-of-fold RMSE (log points; lower is better)",
           title="A clear average gap does not imply strong state-level prediction")
    ax.invert_yaxis()
    save(fig,"model_comparison")
    pred=pd.read_csv(results/"new_hires/predictions.csv")
    pred=pred.query("model=='with_pretrend'")
    fig,axs=plt.subplots(1,2,figsize=(10,4),layout="constrained")
    axs[0].scatter(pred.fitted,pred.residual,c=color)
    axs[0].axhline(0,c="#87939D",ls="--")
    axs[0].set(title="Residuals vs fitted",xlabel="Fitted growth gap (log points)",ylabel="Residual (log points)")
    (theoretical,observed),(slope,intercept,_)=stats.probplot(pred.residual)
    axs[1].scatter(theoretical,observed,c=color)
    axs[1].plot(theoretical,slope*theoretical+intercept,c=orange)
    axs[1].set(title="Residual normal Q–Q plot",xlabel="Normal quantile",ylabel="Ordered residual")
    save(fig,"diagnostics")
    table="\n".join(f"| {LABELS[r.model]} | {r.train_r2:.3f} | {r.cv_rmse:.2f} | {r.cv_mae:.2f} | {r.cv_r2:.3f} |" for r in metrics.itertuples())
    coeff_table="\n".join(f"| {r.term} | {r.estimate:.3f} | [{r.ci_low:.3f}, {r.ci_high:.3f}] | {r.approx_p_value:.3g} |" for r in main_coef.query("model=='with_pretrend'").itertuples())
    a=summaries["all_hires"]
    ptext=f"{s['approx_two_sided_p']:.3g}"
    report=f"""# Is the tech hiring slowdown hitting younger workers harder?

## Finding

**Yes, in the 35 states eligible under the predefined rules:** new hiring in software publishing, hosting/data processing, and IT services fell more for ages 22–24 than for ages 35–54 from 2022 to 2024. Younger growth was weaker in **{s['states_with_negative_gap']} of {s['n_states']} states**. This is a descriptive age-group difference, not evidence that AI caused the difference.

Equal-state average new-hire growth was **{s['mean_young_growth_pct']:.1f}% for ages 22–24**, versus **{s['mean_older_growth_pct']:.1f}% for ages 35–54**: an average ordinary-growth gap of **{s['mean_ordinary_growth_gap_pp']:.1f} percentage points**.

The primary regression response is the difference in **log growth**, not ordinary percentage growth. Its equal-state mean is **{s['equal_state_mean_gap_logpoints']:.2f} log points**, with approximate 95% HC3 interval **[{s['approx_95_ci'][0]:.2f}, {s['approx_95_ci'][1]:.2f}]** and a two-sided model-based p-value of **{ptext}**. The interval excludes zero under the state-independence approximation. This corresponds to a geometric-average young/older hiring growth-factor ratio of **{np.exp(s['equal_state_mean_gap_logpoints']/100):.3f}**, about **{abs(s['relative_growth_factor_pct']):.1f}% lower** for younger workers. It is not a 14.7-percentage-point difference in ordinary growth.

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
{coeff_table}

## Prediction

| Model | Training R² | CV RMSE (log points) | CV MAE | Pooled CV R² |
|---|---:|---:|---:|---:|
{table}

Baseline state characteristics explain relatively little variation in the size of the gap across states. Adding the pretrend does not improve held-out prediction in this fold allocation. A statistically clear average age gap can coexist with weak prediction of which states have the largest gaps. No model was selected using significance; the planned full specification is reported alongside simpler comparisons.

## Sensitivity

- **All hires including recalls:** same 35 states; mean log-growth gap **{a['equal_state_mean_gap_logpoints']:.2f}**, approximate 95% HC3 interval **[{a['approx_95_ci'][0]:.2f}, {a['approx_95_ci'][1]:.2f}]**.
- **Ordinary percent growth:** the equal-state mean young-minus-older gap is **{s['mean_ordinary_growth_gap_pp']:.2f} percentage points**. This uses the same data and is a scale comparison, not an independent replication.
- **Leave one state out:** C refits give mean gaps from **{loo.mean_gap_logpoints.min():.2f} to {loo.mean_gap_logpoints.max():.2f} log points**; the largest upper confidence limit is **{loo.ci_high.max():.2f}**, still below zero under the same inference assumptions. No state is removed from the primary result based on influence.
- **Pooling hiring counts instead of averaging states:** among these included states, young hires changed **{s['pooled_included_state_growth_pct']['young']:.1f}%**, versus **{s['pooled_included_state_growth_pct']['older']:.1f}%** for older workers. This answers a different weighting question and is not a national estimate.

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
"""
    (ROOT/"docs").mkdir(exist_ok=True)
    (ROOT/"docs/findings.md").write_text(report)
    print(json.dumps(summaries,indent=2))
    return summaries

if __name__ == "__main__":
    analyze()
