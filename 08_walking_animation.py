"""Step 9: animated comparison of one Control and one Parkinson's participant.

Each row shows, for the same few seconds of walking:
- left and right foot pressure maps, with the centre of pressure (white dot)
- a side-view stick figure whose step timing and force arrows come from the data
- the force under each foot over time

Output: figures/08_walking_animation.gif (and .mp4 if ffmpeg is installed).
"""
import shutil
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter, FuncAnimation, PillowWriter

import style
from footmap import FootMap
from style import PRESSURE_CMAP
from gait import centre_of_pressure, insole_body_weight, load_trial
from walker import Walker, simulate

FILES = ["GaCo01_01.txt", "GaPt03_01.txt"]
LABELS = ["Control", "Parkinson's"]
COLORS = [style.CONTROL, style.PD]
style.apply()
START_S, SECONDS = 30, 6        # which part of the walk to show
FPS = 20
STEP = 100 // FPS               # data samples per animation frame (data is 100 Hz)

subjects = []
for file in FILES:
    trial = load_trial(file)
    bw = insole_body_weight(trial)
    cop, xy = {}, {}
    for side, sensors in (("Left", trial["left_sensors"]), ("Right", trial["right_sensors"])):
        ap, ml = centre_of_pressure(sensors, side)
        cop[side] = ap / 100                                          # 0 = heel, 1 = toe
        x_abs = 700 - ml / 100 * 400                                  # back to sensor-table units
        xy[side] = (x_abs if side == "Right" else -x_abs, ap / 100 * 1600 - 800)
    frames = np.arange(START_S * 100, (START_S + SECONDS) * 100, STEP)
    subjects.append(dict(file=file, trial=trial, bw=bw, cop=cop, xy=xy, sim=simulate(trial), frames=frames))

vmax = max(np.percentile(np.vstack([s["trial"]["left_sensors"], s["trial"]["right_sensors"]]) / s["bw"] * 100, 99.5)
           for s in subjects)

fig = plt.figure(figsize=(13, 8))
grid = fig.add_gridspec(4, 5, height_ratios=[3, 1, 3, 1], width_ratios=[1, 1, 0.15, 1.7, 1.7],
                        left=0.02, right=0.98, top=0.87, bottom=0.15, hspace=0.75, wspace=0.08)
rows = []
for r, (s, label, color) in enumerate(zip(subjects, LABELS, COLORS)):
    ax_l = fig.add_subplot(grid[2 * r:2 * r + 2, 0])
    ax_r = fig.add_subplot(grid[2 * r:2 * r + 2, 1])
    ax_w = fig.add_subplot(grid[2 * r, 3:5])
    ax_f = fig.add_subplot(grid[2 * r + 1, 3:5])
    feet = {"Left": FootMap(ax_l, "Left", vmax=vmax, title="Left"),
            "Right": FootMap(ax_r, "Right", vmax=vmax, title="Right")}
    dots = {side: ax.plot([], [], "o", ms=7, mfc="#fdf7f5", mec=style.INK, mew=1.5)[0]
            for side, ax in (("Left", ax_l), ("Right", ax_r))}
    ax_l.text(0, 1.14, f"{label}  ·  {s['file'][:6]}", transform=ax_l.transAxes,
              fontsize=16, fontfamily=style.SERIF, color=color)

    t = s["trial"]
    for side, c in (("Left", Walker.FAR), ("Right", Walker.NEAR)):
        ax_f.plot(t["time"], t[side] / s["bw"] * 100, color=c, lw=1.3, label=side)
    cursor = ax_f.axvline(0, color=style.ACCENT, lw=1.2)
    ax_f.set_ylabel("% BW", fontsize=8)
    ax_f.set_ylim(0, 150)
    ax_f.tick_params(labelsize=8)
    ax_f.legend(loc="upper left", fontsize=7, ncol=2)
    ax_f.grid(axis="x", visible=False)
    clock = ax_w.text(1, 0.95, "", transform=ax_w.transAxes, ha="right", fontsize=9, color=style.MUTED)
    rows.append(dict(s=s, feet=feet, dots=dots, walker=Walker(ax_w, s["sim"], s["bw"]),
                     ax_f=ax_f, cursor=cursor, clock=clock))

cax = fig.add_axes([0.03, 0.08, 0.2, 0.015])
fig.colorbar(plt.cm.ScalarMappable(cmap=PRESSURE_CMAP, norm=plt.Normalize(0, vmax)), cax=cax,
             orientation="horizontal", label="Sensor force (% body weight)")
fig.text(0.28, 0.06,
         "Measured: foot pressures, force arrows (at the centre of pressure), and the timing of every heel strike\n"
         "and toe-off. Modelled: joint angles; leg shape is a typical healthy pattern timed to each person's steps.",
         fontsize=8, color=style.MUTED)
style.title(fig, "Walking with Parkinson's disease vs a healthy control", fontsize=19, y=0.985)


def draw(frame):
    for row in rows:
        s = row["s"]
        i = s["frames"][frame]
        t = s["trial"]
        force = {side: t[side][i] for side in ("Left", "Right")}
        for side, sensors in (("Left", t["left_sensors"]), ("Right", t["right_sensors"])):
            row["feet"][side].update(sensors[i] / s["bw"] * 100)
            x, y = s["xy"][side][0][i], s["xy"][side][1][i]
            loaded = force[side] / s["bw"] > 0.03                     # dot hidden while the foot is in the air
            row["dots"][side].set_data([x] if loaded else [], [y] if loaded else [])
        row["walker"].update(i, force, {side: s["cop"][side][i] for side in force})
        now = t["time"][i]
        row["ax_f"].set_xlim(now - 2.25, now + 0.75)
        row["cursor"].set_xdata([now, now])
        row["clock"].set_text(f"t = {now:5.2f} s")


n_frames = min(len(s["frames"]) for s in subjects)
anim = FuncAnimation(fig, draw, frames=n_frames, interval=1000 / FPS)
Path("figures").mkdir(exist_ok=True)
print(f"Rendering {n_frames} frames...")
anim.save("figures/08_walking_animation.gif", writer=PillowWriter(fps=FPS), dpi=70)
print("Saved figures/08_walking_animation.gif")
if shutil.which("ffmpeg"):
    anim.save("figures/08_walking_animation.mp4", writer=FFMpegWriter(fps=FPS, bitrate=2400), dpi=110)
    print("Saved figures/08_walking_animation.mp4")
draw(0)
fig.savefig("figures/08_walking_animation_still.png", dpi=110)