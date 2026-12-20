"""Part 4: per-step metrics for individual participants.

- strides far from a person's typical stride (turns, pauses) are removed
- forces are divided by body weight, so people of different sizes compare fairly
- stride-time variability (coefficient of variation) is calculated
- the average force curve through stance is plotted for each file
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import style
style.apply()

from gait import G, insole_body_weight, load_trial, load_weights, stance_curves, step_table, subject_id

FILES = ["GaCo01_01.txt", "GaPt03_01.txt"]
COLORS = [style.CONTROL, style.PD]

weights = load_weights()
fig, ax = plt.subplots(figsize=(8, 4.5))

for file, color in zip(FILES, COLORS):
    sid = subject_id(file)
    trial = load_trial(file)

        # forces normalised by insole-measured body weight; scale weight kept as a check
    bw = insole_body_weight(trial)
    if sid in weights:
        scale_bw = weights[sid] * G
        bw_note = (f"{bw:.0f} N from insoles; scale {weights[sid]:.0f} kg = {scale_bw:.0f} N "
                   f"(insoles read {bw / scale_bw:.2f}x)")
    else:
        bw_note = f"{bw:.0f} N from insoles (no scale weight listed)"
    tables, curves = [], []
    for side in ("Left", "Right"):
        steps = step_table(trial[side], bw)
        steps["side"] = side
        tables.append(steps)
        curves.append(stance_curves(trial[side], steps[steps["valid"]], bw))
    steps = pd.concat(tables, ignore_index=True)
    good = steps[steps["valid"]]

    print(f"\n=== {file} ===")
    print(f"Body weight: {bw_note}")
    print(f"Steps: {len(steps)} detected, {(~steps['valid']).sum()} removed as outliers")
    print(f"Stance SD before cleaning {steps['stance_s'].std():.3f} s, after {good['stance_s'].std():.3f} s\n")

    summary = good[["stance_s", "swing_s", "stride_s",
                    "peak1_pct_bw", "valley_pct_bw", "peak2_pct_bw"]].agg(["mean", "std"]).T
    print(summary.round(3).to_string())

    cv = good.groupby("side")["stride_s"].apply(lambda s: s.std() / s.mean() * 100).mean()
    print(f"\nStride-time variability (CV): {cv:.1f} %")

    all_curves = np.vstack(curves)
    x = np.linspace(0, 100, all_curves.shape[1])
    mean, sd = all_curves.mean(axis=0), all_curves.std(axis=0)
    ax.fill_between(x, mean - sd, mean + sd, color=color, alpha=0.2, lw=0)
    ax.plot(x, mean, color=color, lw=2, label=f"{sid} ({len(all_curves)} steps)")

ax.set_xlabel("Stance (%)")
ax.set_ylabel("Force (% body weight)")
ax.set_title("Average force under the foot during stance (shaded = ±1 SD)", fontfamily=style.SERIF, fontsize=14)
ax.set_xlim(0, 100)
ax.legend()
fig.tight_layout()
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/03_force_curves.png", dpi=150)
plt.show()