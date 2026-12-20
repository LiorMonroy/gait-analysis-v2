"""Side-view stick figure driven by the measured gait events.

Measured (from the insoles):
  - when each foot lands and lifts off, so stance/swing timing, rhythm and
    stride-to-stride variability are real
  - the vertical force under each foot (red arrows), placed at the measured
    centre of pressure
Modelled:
  - joint angles. The insoles do not measure hip, knee or ankle angles, so
    leg shape comes from a typical healthy-adult angle pattern, stretched in
    time to match each person's measured stance and swing.
"""
import numpy as np
from matplotlib.patches import Circle
from scipy.interpolate import CubicSpline

from gait import FS, detect_steps

TOE_OFF_PCT = 62.0      # % of the gait cycle where toe-off happens in the template

# typical sagittal joint angles over one gait cycle: (cycle %, degrees)
# hip: + = thigh forward; knee: + = bent; ankle: + = toes up
_HIP = [(0, 28), (10, 24), (30, 8), (50, -9), (56, -11), (62, -4), (75, 18), (87, 30), (100, 28)]
_KNEE = [(0, 4), (15, 18), (30, 9), (40, 5), (50, 9), (62, 38), (72, 62), (80, 52), (90, 18), (97, 4), (100, 4)]
_ANKLE = [(0, 0), (7, -6), (15, 1), (30, 7), (45, 11), (55, 2), (62, -17), (70, -10), (80, 0), (90, 1), (100, 0)]
HIP, KNEE, ANKLE = (CubicSpline(*np.array(p, float).T, bc_type="periodic") for p in (_HIP, _KNEE, _ANKLE))

# segment lengths as a fraction of body height
THIGH, SHANK = 0.245, 0.246
FOOT_FRONT, FOOT_BACK, ANKLE_HEIGHT = 0.115, 0.045, 0.039
TRUNK, NECK, HEAD_R = 0.29, 0.05, 0.062
UPPER_ARM, FOREARM = 0.186, 0.17


def contact_and_phase(force, fs=FS):
    """Contact mask and gait-cycle phase (0-100 %) for every sample of one foot.

    Stance (heel strike to toe-off) is stretched onto 0-62 % of the template
    cycle and swing (toe-off to next heel strike) onto 62-100 %, so each
    person's real stance/swing proportions are kept.
    """
    hs, to, _ = detect_steps(force, fs)
    n = len(force)
    contact = np.zeros(n, bool)
    phase = np.full(n, np.nan)
    for k in range(len(hs)):
        contact[hs[k]:to[k]] = True
        phase[hs[k]:to[k]] = np.linspace(0, TOE_OFF_PCT, to[k] - hs[k], endpoint=False)
        if k + 1 < len(hs):
            phase[to[k]:hs[k + 1]] = np.linspace(TOE_OFF_PCT, 100, hs[k + 1] - to[k], endpoint=False)
    known = np.isfinite(phase)
    phase = np.interp(np.arange(n), np.flatnonzero(known), phase[known])   # fills the trial edges
    return contact, phase


def leg_points(phase):
    """Knee, ankle, heel and toe positions relative to the hip (body height = 1)."""
    hip, knee, ankle = (np.deg2rad(f(phase)) for f in (HIP, KNEE, ANKLE))
    shank = hip - knee
    foot = shank + ankle
    knee_xy = THIGH * np.column_stack([np.sin(hip), -np.cos(hip)])
    ankle_xy = knee_xy + SHANK * np.column_stack([np.sin(shank), -np.cos(shank)])
    forward = np.column_stack([np.cos(foot), np.sin(foot)])
    down = np.column_stack([np.sin(foot), -np.cos(foot)])
    return {
        "knee": knee_xy,
        "ankle": ankle_xy,
        "heel": ankle_xy - FOOT_BACK * forward + ANKLE_HEIGHT * down,
        "toe": ankle_xy + FOOT_FRONT * forward + ANKLE_HEIGHT * down,
    }


def simulate(trial, fs=FS):
    """Stick-figure positions for every sample of a trial.

    The body moves forward so the loaded foot stays planted on the ground
    (no sliding), and rises/falls so that foot touches the ground.
    """
    contact, phase, legs = {}, {}, {}
    for side in ("Left", "Right"):
        contact[side], phase[side] = contact_and_phase(trial[side], fs)
        legs[side] = leg_points(phase[side])

    n = len(trial["Left"])
    hip = np.zeros((n, 2))
    vx = 0.0

    def lowest(leg, i):
        return "heel" if leg["heel"][i, 1] < leg["toe"][i, 1] else "toe"

    for i in range(n):
        loaded = [s for s in ("Left", "Right") if contact[s][i]]
        if i > 0:
            if loaded:
                side = max(loaded, key=lambda s: trial[s][i])        # foot carrying more force
                point = lowest(legs[side], i)
                vx = -(legs[side][point][i, 0] - legs[side][point][i - 1, 0])
            hip[i, 0] = hip[i - 1, 0] + vx
        support = loaded or ["Left", "Right"]
        hip[i, 1] = -min(legs[s][lowest(legs[s], i)][i, 1] for s in support)

    k = 5                                                    # smooth the vertical bob
    hip[:, 1] = np.convolve(np.pad(hip[:, 1], k // 2, mode="edge"), np.ones(k) / k, mode="valid")

    world = {}
    for side in ("Left", "Right"):
        world[side] = {j: p + hip for j, p in legs[side].items()}
        for j in ("heel", "toe"):
            world[side][j][:, 1] = np.maximum(world[side][j][:, 1], 0.0)   # feet never below the floor

    shoulder = hip + np.array([0.02, TRUNK])
    arms = {}
    for side, other in (("Left", "Right"), ("Right", "Left")):   # each arm swings with the opposite leg
        swing = HIP(phase[other]) - 9
        upper = np.deg2rad(0.55 * swing)
        lower = upper + np.deg2rad(12 + 0.25 * np.clip(swing, 0, None))
        elbow = shoulder + UPPER_ARM * np.column_stack([np.sin(upper), -np.cos(upper)])
        hand = elbow + FOREARM * np.column_stack([np.sin(lower), -np.cos(lower)])
        arms[side] = {"elbow": elbow, "hand": hand}

    return {"hip": hip, "shoulder": shoulder, "head": shoulder + np.array([0, NECK + HEAD_R]),
            "legs": world, "arms": arms}


class Walker:
    """Draws the stick figure on an Axes; the camera follows the hips."""

    NEAR = "#4a2c3d"        # right side, nearer the camera
    FAR = "#c4adb6"         # left side

    def __init__(self, ax, sim, body_weight_n, force_scale=0.32):
        self.ax, self.sim, self.bw, self.force_scale = ax, sim, body_weight_n, force_scale
        line = dict(solid_capstyle="round", solid_joinstyle="round")
        self.far_arm, = ax.plot([], [], lw=2.6, color=self.FAR, **line)
        self.far_leg, = ax.plot([], [], lw=3.2, color=self.FAR, **line)
        self.trunk, = ax.plot([], [], lw=4.2, color=self.NEAR, **line)
        self.near_leg, = ax.plot([], [], lw=3.2, color=self.NEAR, **line)
        self.near_arm, = ax.plot([], [], lw=2.6, color=self.NEAR, **line)
        self.head = Circle((0, 0), HEAD_R, fc="#fdf7f5", ec=self.NEAR, lw=2.2)
        ax.add_patch(self.head)
        self.ground, = ax.plot([], [], color="#d9c5c3", lw=1.2)
        self.ticks = ax.vlines([], [], [], color="#eadbd8", lw=1)
        self.arrows = {s: ax.annotate("", (0, 0), (0, 0), arrowprops=dict(
            arrowstyle="-|>", lw=2.4, color="#b8325e", mutation_scale=12)) for s in ("Left", "Right")}
        ax.axis("off")
        y_low, y_high = -0.1, 1.12
        ax.set_ylim(y_low, y_high)
        box = ax.get_position()
        fig_w, fig_h = ax.figure.get_size_inches()
        self.view_w = (box.width * fig_w) / (box.height * fig_h) * (y_high - y_low)   # equal x/y scale

    def update(self, i, force, cop):
        """Redraw for sample i. force / cop: dicts by side (N, and 0-1 heel-to-toe)."""
        s = self.sim
        cx = s["hip"][i, 0]
        self.ax.set_xlim(cx - self.view_w / 2, cx + self.view_w / 2)

        def leg_xy(leg):
            return np.array([s["hip"][i], leg["knee"][i], leg["ankle"][i],
                             leg["heel"][i], leg["toe"][i], leg["ankle"][i]]).T

        self.far_leg.set_data(*leg_xy(s["legs"]["Left"]))
        self.near_leg.set_data(*leg_xy(s["legs"]["Right"]))
        for line, side in ((self.far_arm, "Left"), (self.near_arm, "Right")):
            a = s["arms"][side]
            line.set_data(*np.array([s["shoulder"][i], a["elbow"][i], a["hand"][i]]).T)
        self.trunk.set_data(*np.array([s["hip"][i], s["shoulder"][i] + [0, 0.04]]).T)
        self.head.center = tuple(s["head"][i])

        x0, x1 = cx - self.view_w, cx + self.view_w
        self.ground.set_data([x0, x1], [0, 0])
        self.ticks.set_segments([[[t, 0], [t - 0.05, -0.06]] for t in np.arange(np.floor(x0 / 0.25) * 0.25, x1, 0.25)])

        for side, arrow in self.arrows.items():
            f, c = force[side], cop[side]
            if not np.isfinite(f) or f / self.bw < 0.03:
                arrow.set_visible(False)
                continue
            heel, toe = s["legs"][side]["heel"][i], s["legs"][side]["toe"][i]
            x = heel[0] + np.clip(c if np.isfinite(c) else 0.5, 0, 1) * (toe[0] - heel[0])
            arrow.set_visible(True)
            arrow.xy = (x, f / self.bw * self.force_scale)
            arrow.set_position((x, 0.0))
            