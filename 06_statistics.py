"""Step 7: statistical comparison of Control vs Parkinson's.

Reads tables/subject_metrics.csv (one row per participant) and, for every metric:
- Mann-Whitney U test: compares the two groups without assuming normal data
- Hedges' g effect size: how big the difference is, in standard deviations
- Holm correction: adjusts p-values because many metrics are tested at once
- direction in each study (Ga, Ju, Si): checks the difference is not driven by one lab

Output: tables/group_comparison.csv and figures/06_effect_sizes.png
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

import style

style.apply()

METRICS = {
    "stride_s": "Stride time (s)",
    "stance_s": "Stance time (s)",
    "swing_s": "Swing time (s)",
    "stance_pct_of_stride": "Stance (% of stride)",
    "cadence_steps_min": "Cadence (steps/min)",
    "stride_cv_pct": "Stride-time variability (CV %)",
    "stance_asymmetry_pct": "Left-right stance asymmetry (%)",
    "peak1_pct_bw": "Loading peak (% BW)",
    "valley_pct_bw": "Mid-stance dip (% BW)",
    "peak2_pct_bw": "Push-off peak (% BW)",
    "dip_ratio": "Dip ratio (1 = flat step)",
    "heel_peak_pct_bw": "Heel sensor peak (% BW)",
    "toe_peak_pct_bw": "Toe sensor peak (% BW)",
    "heel_share_pct": "Heel share of load (%)",
    "initial_contact_pct": "Landing point (% from heel)",
    "cop_ap_travel_pct": "COP heel-to-toe travel (% insole)",
    "cop_ml_travel_pct": "COP side-to-side travel (% insole)",
}
CONTROL, PD = "Control", "Parkinson's"


def hedges_g(control, pd_values):
    """Standardised mean difference (PD - Control), corrected for small samples."""
    n1, n2 = len(control), len(pd_values)
    pooled_sd = np.sqrt(((n1 - 1) * control.var(ddof=1) + (n2 - 1) * pd_values.var(ddof=1)) / (n1 + n2 - 2))
    d = (pd_values.mean() - control.mean()) / pooled_sd
    g = d * (1 - 3 / (4 * (n1 + n2) - 9))
    se = np.sqrt((n1 + n2) / (n1 * n2) + g ** 2 / (2 * (n1 + n2)))
    return g, g - 1.96 * se, g + 1.96 * se


def holm(p_values):
    """Holm-Bonferroni adjusted p-values.

    Smallest p is multiplied by the number of tests, the next by one fewer,
    and so on; adjusted values never decrease down the sorted list.
    """
    p = np.asarray(p_values, float)
    order = np.argsort(p)
    m = len(p)
    adjusted = np.empty(m)
    running_max = 0.0
    for rank, i in enumerate(order):
        running_max = max(running_max, (m - rank) * p[i])
        adjusted[i] = min(running_max, 1.0)
    return adjusted


table = pd.read_csv("tables/subject_metrics.csv")
studies = sorted(table["study"].unique())

# --- are the groups comparable? (possible confounds) ---
print("Group check (median):")
for col, label in (("age", "Age (years)"), ("insole_to_scale_ratio", "Insole / scale weight")):
    if col in table:
        c = table.loc[table["group"] == CONTROL, col].dropna()
        p = table.loc[table["group"] == PD, col].dropna()
        if len(c) > 2 and len(p) > 2:
            print(f"  {label:24s} Control {c.median():6.2f}   Parkinson's {p.median():6.2f}   "
                  f"p = {stats.mannwhitneyu(c, p).pvalue:.3f}")

# --- one test per metric ---
rows = []
for col, label in METRICS.items():
    if col not in table:
        continue
    c = table.loc[table["group"] == CONTROL, col].dropna()
    p = table.loc[table["group"] == PD, col].dropna()
    g, g_low, g_high = hedges_g(c, p)
    direction = np.sign(p.median() - c.median())
    same_in = 0
    for s in studies:
        in_s = table[table["study"] == s]
        diff = in_s.loc[in_s["group"] == PD, col].median() - in_s.loc[in_s["group"] == CONTROL, col].median()
        same_in += int(np.sign(diff) == direction)
    rows.append({
        "metric": col, "label": label,
        "n_control": len(c), "n_pd": len(p),
        "control_median": c.median(), "pd_median": p.median(),
        "p_value": stats.mannwhitneyu(c, p, alternative="two-sided").pvalue,
        "hedges_g": g, "g_ci_low": g_low, "g_ci_high": g_high,
        "same_direction_in_studies": f"{same_in}/{len(studies)}",
    })

results = pd.DataFrame(rows)
results["p_holm"] = holm(results["p_value"])
results["significant"] = results["p_holm"] < 0.05
results = results.sort_values("p_holm").reset_index(drop=True)
Path("tables").mkdir(exist_ok=True)
results.to_csv("tables/group_comparison.csv", index=False)

show = results[["label", "control_median", "pd_median", "hedges_g", "p_value", "p_holm",
                "significant", "same_direction_in_studies"]]
with pd.option_context("display.width", 200, "display.max_colwidth", 36):
    print(f"\nControl vs Parkinson's ({results['n_control'].max()} vs {results['n_pd'].max()} participants), "
          "sorted by corrected p-value:\n")
    print(show.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
print(f"\n{results['significant'].sum()} of {len(results)} metrics differ significantly after Holm correction.")

# --- figure: effect size for every metric ---
r = results.sort_values("hedges_g").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(8.5, 0.38 * len(r) + 1.5))
y = np.arange(len(r))
ax.hlines(y, r["g_ci_low"], r["g_ci_high"], color=style.LINE, lw=2.5)
sig = r["significant"].values
ax.scatter(r.loc[sig, "hedges_g"], y[sig], s=60, color=style.PD, zorder=3, label="Significant (Holm p < 0.05)")
ax.scatter(r.loc[~sig, "hedges_g"], y[~sig], s=60, facecolor=style.BACKGROUND, edgecolor=style.MUTED, lw=1.5, zorder=3,
           label="Not significant")
ax.axvline(0, color=style.MUTED, lw=1)
ax.set_yticks(y, r["label"])
ax.set_xlabel("Hedges' g with 95% CI\n← lower in Parkinson's    |    higher in Parkinson's →")
ax.set_title("How much each metric differs between groups", fontfamily=style.SERIF, fontsize=16, loc="left")
ax.legend(loc="lower right", fontsize=8)
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/06_effect_sizes.png", dpi=150)
plt.show()

