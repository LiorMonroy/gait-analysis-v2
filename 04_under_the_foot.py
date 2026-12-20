"""Step 5: what happens under the foot.

- centre of pressure (COP) path, as % of the insole (sensor units are arbitrary, not mm)
- where the foot first lands, heel and toe loading
- dip ratio: mid-stance dip / average peak (near 1 = flat, shuffling step)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import style
style.apply()

from gait import (SENSOR_X, SENSOR_Y, add_pressure_metrics, cop_curves,
                  insole_body_weight, load_trial, step_table, subject_id)

FILES = ["GaCo01_01.txt", "GaPt03_01.txt"]
COLORS = [style.CONTROL, style.PD]
COLUMNS = ["cop_ap_travel_pct", "cop_ml_travel_pct", "initial_contact_pct",
           "heel_peak_pct_bw", "toe_peak_pct_bw", "heel_share_pct", "dip_ratio"]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 5), gridspec_kw={"width_ratios": [1.6, 1]})
summaries = {}

for file, color in zip(FILES, COLORS):
    sid = subject_id(file)
    trial = load_trial(file)
    bw = insole_body_weight(trial)

    tables, ap_all = [], []
    for side, sensors in (("Left", trial["left_sensors"]), ("Right", trial["right_sensors"])):
        steps = step_table(trial[side], bw)
        steps = steps[steps["valid"]]
        steps = add_pressure_metrics(steps, sensors, side, bw)
        steps["side"] = side
        tables.append(steps)
        ap, ml = cop_curves(sensors, side, steps)
        ap_all.append(ap)
        if side == "Left":
            left_ap, left_ml = ap, ml
    steps = pd.concat(tables, ignore_index=True)
    summaries[sid] = steps[COLUMNS].mean()

    # left: COP heel-to-toe progression through stance (both feet)
    ap_all = np.vstack(ap_all)
    x = np.linspace(0, 100, ap_all.shape[1])
    mean, sd = np.nanmean(ap_all, axis=0), np.nanstd(ap_all, axis=0)
    ax1.fill_between(x, mean - sd, mean + sd, color=color, alpha=0.2, lw=0)
    ax1.plot(x, mean, color=color, lw=2, label=sid)

    # right: average COP path drawn on the left insole layout
    path_y = np.nanmean(left_ap, axis=0) / 100 * 1600 - 800
    path_x = -(700 - np.nanmean(left_ml, axis=0) / 100 * 400)
    ax2.plot(path_x, path_y, color=color, lw=2.5, label=sid)
    ax2.plot(path_x[0], path_y[0], "o", color=color, ms=7)          # landing point

print("\nAverage per step (valid steps, both feet):\n")
print(pd.DataFrame(summaries).round(2).to_string())

ax1.set_xlabel("Stance (%)")
ax1.set_ylabel("COP position (% of insole, 0 = heel sensor)")
ax1.set_title("Centre of pressure: heel to toe (shaded = ±1 SD)", fontfamily=style.SERIF, fontsize=14)
ax1.set_xlim(0, 100)
ax1.legend()

ax2.scatter(SENSOR_X["Left"], SENSOR_Y, s=120, facecolor="white", edgecolor="gray", zorder=0)
for i, (sx, sy) in enumerate(zip(SENSOR_X["Left"], SENSOR_Y)):
    ax2.annotate(str(i + 1), (sx, sy), ha="center", va="center", fontsize=7, color="gray")
ax2.set_aspect("equal")
ax2.set_xlim(-900, -100)
ax2.set_ylim(-1000, 1000)
ax2.set_xlabel("Sensor X (arbitrary units)")
ax2.set_ylabel("Sensor Y (arbitrary units)")
ax2.set_title("Average COP path, left foot\n(dot = landing point)", fontfamily=style.SERIF, fontsize=14, pad=14)

fig.tight_layout()
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/04_centre_of_pressure.png", dpi=150)
plt.show()
