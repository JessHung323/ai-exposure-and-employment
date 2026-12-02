# Five-minute presentation plan

Aim for **4:40**, allowing 20 seconds for transitions. Check `findings.md` after any changes; this script reflects the included source snapshot.

## 1. Question — 0:00–0:35

**Is the tech hiring slowdown hitting younger workers harder?**

“As a computer science student, I wanted to understand whether the slowdown in tech hiring has affected younger workers more. I compare new-hire growth for ages 22–24 and 35–54 across states, rather than treating industry employment changes as layoffs.”

Personalize the motivation. AI is part of the background, but the study does not identify its effect.

## 2. Data and design — 0:35–1:25

- Census QWI, private software publishing, hosting/data processing, and IT services.
- Full years 2022 and 2024; four quarters summed.
- Younger: 22–24. Older: 35–54. Hires exclude recalls.
- 35 states with complete, usable cells; 15 excluded for coverage or suppression.
- One row per state. Three predictors: baseline tech employment, younger earnings, and prior age-gap hiring growth.

“I fixed the ages, industries, years, and eligibility rules before inspecting these hiring outcomes. Suppressed values were not filled with zeros. Ages are a proxy for career stage, and the bins contain different people over time.”

## 3. Main result — 1:25–2:35

Show `age_group_growth.png`, with `state_comparison.png` available as a supporting figure.

“Across the 35 included states, new hiring fell by an average of **38.5% among ages 22–24**, compared with **28.9% among ages 35–54**. That is about **9.6 percentage points** weaker ordinary growth for younger workers. Younger growth was weaker in **34 of 35 states**.”

“For inference, my response is the difference in log growth, which handles relative changes. The mean gap and approximate robust interval are shown in the generated findings. This is statistically clear under the state-independence approximation, but it does not establish that AI caused the gap.”

Use the exact mean and interval from `results/summary.json`; do not call log points ordinary percentage points.

## 4. Regression and checks — 2:35–3:45

Show `gap_intervals.png` and briefly reference `model_comparison.png`.

“I implemented the regressions in C, using QR decomposition and HC3 standard errors. A multiple regression models the state-level gap using baseline tech employment, young-worker earnings, and earlier hiring trends. Predictors are centered within training folds, and five-fold validation holds out entire states.”

“The state predictors explain limited variation and do not predict the size of the gap very well. That differs from the question of whether the average gap is negative. The negative mean gap persists when I include recall hires and when I omit each state in turn. I retain all eligible states in the main result.”

The centered intercept equals the sample mean by construction; do not say that its equality across models independently proves robustness to controls.

## 5. Interpretation — 3:45–4:40

“The main finding is a larger decline in new hiring for younger workers in these tech industries and included states. It is about hiring, not layoffs or an individual applicant’s job prospects. Age is not observed experience. The 2022 hiring boom, demographics, migration, outsourcing, and economic conditions can all matter. States also share shocks, weakening the independence assumption behind the intervals. A non-tech comparison and direct AI-adoption measures would be needed to investigate an AI explanation.”

“My conclusion is that the hiring slowdown was uneven across age groups in this sample. The data do not tell us why.”

## One quick question

**Does this prove AI hurt new graduates?** No: there is no AI treatment, no direct education/experience measure, and no non-tech control group. It identifies an age-group hiring pattern.

**Why only 35 states?** Complete-cell coverage and disclosure rules excluded 15. The full audit is saved, and all eligible states were retained regardless of their results.

**Why can a significant mean gap coexist with poor prediction?** The average can be consistently below zero even if baseline state characteristics do not explain which states have the largest gaps.

**Did you search for a significant subset?** The earlier industry AI study was weak and answered a different question. This new design was recorded before inspecting these hiring outcomes. All planned models and sensitivities are reported.

**Why use C and Colab?** Colab compiles and runs the C regression program on CPU; Python handles preparation and visualization. Numerical and disclosure-handling checks are included.

## Submission

Attend December 1 and December 3. Email PDF/PPT slides by **10 p.m. the night before your assigned presentation**. Confirm your assigned day before selecting the deadline. These are speaking notes, not completed slides.
