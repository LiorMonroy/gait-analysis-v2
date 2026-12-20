"""Step 8: foot-shaped pressure maps through a step, Control vs Parkinson's.

For every participant, each sensor's force is averaged over all valid steps
(left and right feet together; sensor numbers mean the same spot on both feet).
Participants are then averaged within each group, so each person counts once.

Rows of the figure: Control, Parkinson's, and the difference (Parkinson's - Control).
Pressure maps are drawn on a left foot.
"""
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt

import style
from footmap import FootMap
from style import DIFF_CMAP, PRESSURE_CMAP
from gait import DATA_DIR, insole_body_weight, load_trial, sensor_curves, step_table, subject_id

style.apply()

PHASES = [5, 15, 35, 55, 75, 90]        # moments of stance to show (%)
PHASE_NAMES = ["Heel strike", "Loading", "Mid-stance", "Mid-stance", "Push-off", "Toe-off"]

# --- average sensor curves per participant ---
per_subject = {"Control": [], "Parkinson's": []}
files = sorted(p.name for p in DATA_DIR.glob("*_01.txt"))
for n, file in enumerate(files, 1):
    sid = subject_id(file)
    group = "Parkinson's" if sid[2:4] == "Pt" else "Control"
    try:
        trial = load_trial(file)
        bw = insole_body_weight(trial)
        curves = []
        for side, sensors in (("Left", trial["left_sensors"]), ("Right", trial["right_sensors"])):
            steps = step_table(trial[side], bw)
            curves.append(sensor_curves(sensors, steps[steps["valid"]], bw))
        per_subject[group].append(np.concatenate(curves).mean(axis=0))      # (101, 8)
    except Exception as e:
        print(f"\n  skipped {file}: {e!r}")
    print(f"\r  processed {n}/{len(files)}", end="")
print()

group_mean = {g: np.mean(v, axis=0) for g, v in per_subject.items()}     # (101, 8) each
difference = group_mean["Parkinson's"] - group_mean["Control"]

# --- print the heel sensor at heel strike as a quick check ---
for g, m in group_mean.items():
    print(f"{g:12s} n={len(per_subject[g]):3d}   heel sensor at 15% stance: {m[15, 0]:.1f} % BW")

# --- figure ---
vmax = max(m.max() for m in group_mean.values())
dmax = np.abs(difference).max()
fig, axes = plt.subplots(3, len(PHASES), figsize=(1.8 * len(PHASES) + 1.6, 11))
rows = [("Control", group_mean["Control"], PRESSURE_CMAP, 0, vmax),
        ("Parkinson's", group_mean["Parkinson's"], PRESSURE_CMAP, 0, vmax),
        ("Difference\n(PD − Control)", difference, DIFF_CMAP, -dmax, dmax)]
for r, (name, values, cmap, lo, hi) in enumerate(rows):
    for c, phase in enumerate(PHASES):
        title = f"{PHASE_NAMES[c]}\n{phase}% stance" if r == 0 else None
        FootMap(axes[r, c], "Left", vmin=lo, vmax=hi, cmap=cmap, title=title).update(values[phase])
    axes[r, 0].text(-0.22, 0.5, name, transform=axes[r, 0].transAxes, rotation=90,
                    ha="center", va="center", fontsize=14, fontfamily=style.SERIF)

fig.subplots_adjust(left=0.09, right=0.86, top=0.85, bottom=0.03, wspace=0.05, hspace=0.12)
cax1 = fig.add_axes([0.88, 0.40, 0.015, 0.48])
fig.colorbar(plt.cm.ScalarMappable(cmap=PRESSURE_CMAP, norm=plt.Normalize(0, vmax)), cax=cax1,
             label="Sensor force (% body weight)")
cax2 = fig.add_axes([0.88, 0.05, 0.015, 0.26])
fig.colorbar(plt.cm.ScalarMappable(cmap=DIFF_CMAP, norm=plt.Normalize(-dmax, dmax)), cax=cax2,
             label="Parkinson's − Control (% BW)\nsage = less, rose = more")
n_c, n_p = len(per_subject["Control"]), len(per_subject["Parkinson's"])
style.title(fig, f"Average foot pressure through a step", y=0.985)
fig.text(0.5, 0.925, f"Control (n={n_c}) vs Parkinson's (n={n_p})  ·  smoothed between 8 sensors per foot  ·  left foot",
         ha="center", fontsize=10, color=style.MUTED)
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/07_pressure_heatmap.png", dpi=150)
plt.show()

