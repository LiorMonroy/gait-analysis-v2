"""Step 6: run the analysis on every participant.

Only usual-walking trials (*_01.txt) are used. Other walk numbers are
different conditions (e.g. walking while counting backwards).

Output: tables/subject_metrics.csv, one row per participant, each value the
mean of that person's valid steps. The statistics step reads this table.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import style
style.apply()

from gait import DATA_DIR, G, all_steps, insole_body_weight, load_demographics, load_trial, subject_id

MIN_STEPS = 20          # participants with fewer valid steps are skipped
STEP_COLUMNS = ["stance_s", "swing_s", "stride_s",
                "peak1_pct_bw", "valley_pct_bw", "peak2_pct_bw", "dip_ratio",
                "cop_ap_travel_pct", "cop_ml_travel_pct", "initial_contact_pct",
                "heel_peak_pct_bw", "toe_peak_pct_bw", "heel_share_pct"]
DEMO_COLUMNS = ["age", "gender", "height", "weight", "hoehnyahr", "updrs", "updrsm", "tuag", "speed_01"]

demo = load_demographics()
files = sorted(p.name for p in DATA_DIR.glob("*_01.txt"))
print(f"{len(files)} usual-walking trials found\n")

rows, skipped = [], []
for file in files:
    sid = subject_id(file)
    try:
        trial = load_trial(file)
        bw = insole_body_weight(trial)
        steps = all_steps(trial, bw)
    except Exception as e:                      # unreadable file or no detectable steps
        skipped.append((file, repr(e)))
        continue
    good = steps[steps["valid"]]
    if len(good) < MIN_STEPS:
        skipped.append((file, f"only {len(good)} valid steps"))
        continue

    row = {
        "subject_id": sid,
        "study": sid[:2],
        "group": "Parkinson's" if sid[2:4] == "Pt" else "Control",
        "n_steps": len(good),
        "n_removed": int((~steps["valid"]).sum()),
        "insole_bw_n": bw,
    }
    row.update(good[STEP_COLUMNS].mean())

    by_side = good.groupby("side")
    row["stride_cv_pct"] = by_side["stride_s"].apply(lambda s: s.std() / s.mean() * 100).mean()
    row["stance_pct_of_stride"] = row["stance_s"] / row["stride_s"] * 100
    row["cadence_steps_min"] = 120 / row["stride_s"]
    stance_lr = by_side["stance_s"].mean()
    if len(stance_lr) == 2:                     # left-right difference as % of their average
        row["stance_asymmetry_pct"] = abs(stance_lr["Left"] - stance_lr["Right"]) / stance_lr.mean() * 100

    if sid in demo.index:
        d = demo.loc[sid]
        for col in DEMO_COLUMNS:
            if col in demo.columns:
                row[col] = d[col]
        if "weight" in demo.columns and d["weight"] > 0:
            row["insole_to_scale_ratio"] = bw / (d["weight"] * G)

    rows.append(row)
    print(f"  {file:16s} {row['group']:12s} {len(good):4d} steps")

table = pd.DataFrame(rows)
Path("tables").mkdir(exist_ok=True)
table.to_csv("tables/subject_metrics.csv", index=False)

print(f"\nAnalysed {len(table)} participants, skipped {len(skipped)}")
for file, reason in skipped:
    print(f"  skipped {file}: {reason}")
print("\nParticipants per study and group:")
print(table.groupby(["study", "group"]).size().unstack(fill_value=0).to_string())

preview = ["stance_pct_of_stride", "stride_cv_pct", "cadence_steps_min", "dip_ratio",
           "heel_peak_pct_bw", "initial_contact_pct", "stance_asymmetry_pct"]
print("\nGroup averages (no statistics yet):")
print(table.groupby("group")[preview].mean().T.round(2).to_string())

# --- figure: calibration check and one key metric across everyone ---
colors = {"Control": style.CONTROL, "Parkinson's": style.PD}
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5), gridspec_kw={"width_ratios": [2, 1]})

if "insole_to_scale_ratio" in table:
    t = table.dropna(subset=["insole_to_scale_ratio"]).sort_values("insole_to_scale_ratio").reset_index(drop=True)
    ax1.bar(t.index, t["insole_to_scale_ratio"], color=t["group"].map(colors), width=0.8)
    ax1.axhline(1, color="black", lw=1, ls="--")
    ax1.set_xlabel("Participants (sorted)")
    ax1.set_ylabel("Insole body weight / scale body weight")
    ax1.set_title("Insole calibration check: 1.0 = insoles agree with the scale", fontfamily=style.SERIF, fontsize=14)
    ax1.set_xticks([])

rng = np.random.default_rng(0)
for i, (group, color) in enumerate(colors.items()):
    values = table.loc[table["group"] == group, "stride_cv_pct"].dropna()
    ax2.scatter(i + rng.uniform(-0.15, 0.15, len(values)), values, s=16, color=color, alpha=0.8)
    ax2.plot([i - 0.25, i + 0.25], [values.median()] * 2, color="black", lw=2)
ax2.set_xticks([0, 1], list(colors))
ax2.set_xlim(-0.6, 1.6)
ax2.set_ylabel("Stride-time variability (CV %)")
ax2.set_title("One dot per participant (line = median)", fontfamily=style.SERIF, fontsize=14)

for group, color in colors.items():
    ax1.bar(0, 0, color=color, label=group)
ax1.legend()
fig.tight_layout()
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/05_all_participants.png", dpi=150)
plt.show()
