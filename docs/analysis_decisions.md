# Analysis decisions

A running log of judgement calls that affect the results. Each entry states the
decision, the reason, and how it is applied in code.

## Outliers in the population profile

### Grindavíkurbær (2300): profile frozen at 1 January 2023

**Decision.** For clustering on population composition, Grindavík is described by
its population profile on 1 January 2023, not by the post-evacuation figures.

**Reason.** The town was evacuated on 10 November 2023 because of volcanic
activity. Registered population was still 3,579 on 1 January 2024 (registrations
lagged), then fell to 1,246 (2025) and 819 (2026), with median age jumping from
about 35 to 47. Those later values describe a natural disaster, not the
demographic structure the research question is about. 1 January 2023 is the last
measurement taken before the event. The 2024 profile is almost identical
(e.g. median age 34.6 vs 35.0) but the registry no longer matched where people
actually lived.

**Caveat.** Grindavík will remain an outlier in the debt analysis regardless:
municipal finances from 2023 onwards are affected by the evacuation and the state
buyout of residential property. This must be stated wherever Grindavík appears.

**Code.** `PROFILE_OVERRIDES` / `apply_profile_overrides` in
`src/build_population_features.py` write `population_features_adjusted.csv`,
where all 2024–2026 features for 2300 are its 2023 values
(`profile_override_year = 2023`, real count in `population_observed`).

**Growth columns.** For the overridden years `growth_1y`, `growth_5y_annualised`
and `foreign_share_change_5y_pp` are set to NaN, not carried forward: a profile
held fixed has no meaningful growth, and copying 2023's +2.4% would contradict
the constant population in the same row. Any method using these columns must
handle the missing values (e.g. use a pre-2024 reference year for Grindavík).

### Mýrdalshreppur (8508): kept unchanged

**Decision.** No special treatment.

**Reason.** Its high share of foreign citizens (up to 63% in 2026) is a real and
persistent feature of a small tourism-driven economy, which is exactly the kind of
composition the clustering is meant to capture. Scaling choices (e.g. robust
scaling) apply to it like any other municipality.

### Árneshreppur (4901) and Fljótsdalshreppur (7505): kept, robust scaling, sensitivity check

**Decision (2026-12-07, by the project owner).** Both stay in the clustering;
there is no minimum population threshold. Features are scaled with
a robust scaler (median and interquartile range, e.g. scikit-learn
`RobustScaler`) instead of mean/standard deviation. As a sensitivity check the
clustering is rerun without these two municipalities and the assignments of
the remaining municipalities are compared (e.g. adjusted Rand index).

**Reason.** Árneshreppur has about 40 residents, so its shares are extreme and
jump from year to year (e.g. share 67+ up to 0.49, median age up to 66).
Fljótsdalshreppur peaks at about 221 men per 100 women (2021); with a
population of this size a handful of people moves the ratio a lot. Both are real municipalities with real
accounts, so dropping them by a size threshold would make the analysis cover
fewer than all municipalities. Robust scaling stops a single extreme value from
compressing everyone else's scale. If the clusters change materially without
them, that is reported as a finding rather than hidden.

**Code.** Not yet implemented: to be applied in the clustering step.

## Debt definition

### A-hluti as the main measure, A+B as sensitivity analysis

**Decision (2026-12-07, by the project owner).** All main results use A-hluti
(`part == "A"` in `finance_panel.csv`). Every main analysis is rerun on A+B
(`part == "AB"`) and differences are reported, e.g. in an appendix.

**Reason.** A-hluti is the tax-financed core (schools, social services,
administration), which is what population structure plausibly drives. B-hluti
mostly reflects whether a municipality happens to own utilities, harbours or
housing companies: it changes total liabilities by −54% to +256% between
municipalities (2024), and in Reykjavík it is dominated by Orkuveita
Reykjavíkur. Some small municipalities have no B-hluti at all. The trade-off
is that the statutory 150% ceiling (art. 64, Act 138/2011) is defined on A+B,
so A-hluti results must not be read as compliance with that rule.

**Code.** Filter on `part`; both parts are built by `src/build_finance_panel.py`.
