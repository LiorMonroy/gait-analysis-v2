"""Shared functions for the gait analysis scripts."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path("data/gaitpdb")
FS = 100                # samples per second
G = 9.81                # m/s^2, converts body mass (kg) to body weight (N)
MIN_CONTACT_S = 0.25    # shorter contacts are noise, not steps
TRIM_S = 5              # first/last 5 s excluded (starting and stopping)
OUTLIER_MADS = 3        # strides further than this from the median are removed


def subject_id(file):
    """'GaCo01_01.txt' -> 'GaCo01'"""
    return file.split("_")[0]


def load_trial(file):
    """One walking trial as a dict of arrays (forces in newtons)."""
    data = np.loadtxt(DATA_DIR / file)
    return {
        "time": data[:, 0],
        "left_sensors": data[:, 1:9],
        "right_sensors": data[:, 9:17],
        "Left": data[:, 17],
        "Right": data[:, 18],
    }


def load_weights():
    """Body mass (kg) for each subject ID, from demographics.txt.

    Some rows in the file have extra fields at the end, which pandas.read_csv
    rejects, so each line is split by hand instead.
    """
    lines = (DATA_DIR / "demographics.txt").read_text(errors="replace").splitlines()
    header = [h.strip().lstrip("\ufeff").lower() for h in lines[0].split("\t")]
    id_col, weight_col = header.index("id"), header.index("weight")
    weights = {}
    for line in lines[1:]:
        fields = line.split("\t")
        if len(fields) <= weight_col:
            continue
        try:
            kg = float(fields[weight_col])
        except ValueError:
            continue
        if kg > 0:                       # also skips NaN
            weights[fields[id_col].strip()] = kg
    return weights


def detect_steps(force, fs=FS):
    """Heel-strike and toe-off sample indices for one foot."""
    threshold = max(20, 0.05 * np.percentile(force, 95))
    on_ground = force > threshold

    change = np.diff(on_ground.astype(int))          # +1 = foot lands, -1 = foot lifts
    heel_strikes = np.where(change == 1)[0] + 1
    toe_offs = np.where(change == -1)[0] + 1

    if len(toe_offs) and len(heel_strikes) and toe_offs[0] < heel_strikes[0]:
        toe_offs = toe_offs[1:]                      # recording started mid-step
    n = min(len(heel_strikes), len(toe_offs))
    heel_strikes, toe_offs = heel_strikes[:n], toe_offs[:n]

    long_enough = (toe_offs - heel_strikes) / fs >= MIN_CONTACT_S
    inside = (heel_strikes >= TRIM_S * fs) & (toe_offs <= len(force) - TRIM_S * fs)
    keep = long_enough & inside
    return heel_strikes[keep], toe_offs[keep], threshold


def step_table(force, body_weight_n, fs=FS):
    """One row per step: timing, force peaks (% body weight), and an outlier flag.

    Each step needs the next heel strike for its swing and stride time,
    so the final step of the walk is not included.
    """
    hs, to, _ = detect_steps(force, fs)
    rows = []
    for i in range(len(hs) - 1):
        a, b, next_hs = hs[i], to[i], hs[i + 1]
        f = force[a:b] / body_weight_n * 100          # % body weight
        half = len(f) // 2
        i1 = int(np.argmax(f[:half]))                  # loading peak (heel strike)
        i2 = half + int(np.argmax(f[half:]))           # push-off peak (toes)
        rows.append({
            "heel_strike": a,
            "toe_off": b,
            "stance_s": (b - a) / fs,
            "swing_s": (next_hs - b) / fs,
            "stride_s": (next_hs - a) / fs,
            "peak1_pct_bw": f[i1],
            "valley_pct_bw": f[i1:i2 + 1].min(),
            "peak2_pct_bw": f[i2],
        })
    steps = pd.DataFrame(rows)

    # median absolute deviation, scaled to match a standard deviation
    median = steps["stride_s"].median()
    mad = 1.4826 * (steps["stride_s"] - median).abs().median()
    steps["valid"] = (steps["stride_s"] - median).abs() <= OUTLIER_MADS * mad
    return steps


def stance_curves(force, steps, body_weight_n, n_points=101):
    """Force during each stance, stretched to 0-100 % of stance (% body weight)."""
    curves = []
    for a, b in zip(steps["heel_strike"], steps["toe_off"]):
        f = force[a:b] / body_weight_n * 100
        curves.append(np.interp(np.linspace(0, 100, n_points), np.linspace(0, 100, len(f)), f))
    return np.array(curves)

def insole_body_weight(trial, fs=FS):
    """Body weight (N) as measured by the insoles themselves.

    Averaged over a whole walk, total vertical force under both feet equals
    body weight. Dividing forces by this value cancels calibration error
    in the insoles, which can differ from person to person.
    """
    trim = int(TRIM_S * fs)
    total = trial["Left"] + trial["Right"]
    return float(np.mean(total[trim:-trim]))

# --- sensor layout (PhysioNet format.txt) ---
# Coordinates are in ARBITRARY units, not mm. Sensor 1 sits at the heel end
# (Y = -800) and sensor 8 at the toe end (Y = +800). Left foot has negative X.
SENSOR_X = {"Left": np.array([-500, -700, -300, -700, -300, -700, -300, -500], float)}
SENSOR_X["Right"] = -SENSOR_X["Left"]
SENSOR_Y = np.array([-800, -400, -400, 0, 0, 400, 400, 800], float)
AP_SPAN = 1600.0        # heel sensor to toe sensor
ML_SPAN = 400.0         # outer sensor column to inner sensor column
HEEL, TOE = 0, 7        # column indices of sensor 1 and sensor 8


def centre_of_pressure(sensors, side):
    """COP position for every sample, as % of the insole.

    ap: 0 % = heel sensor, 100 % = toe sensor
    ml: 0 % = outer (lateral) sensor column, 100 % = inner (medial) column
    NaN when the foot carries no load.
    """
    total = sensors.sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        x = (sensors * SENSOR_X[side]).sum(axis=1) / total
        y = (sensors * SENSOR_Y).sum(axis=1) / total
    x[total <= 0] = np.nan
    y[total <= 0] = np.nan
    ap = (y - SENSOR_Y.min()) / AP_SPAN * 100
    ml = (np.abs(x) - 700) / -ML_SPAN * 100     # |x| = 700 outer, 300 inner
    return ap, ml


def add_pressure_metrics(steps, sensors, side, body_weight_n):
    """Add COP and heel/toe columns to a step table (returns a new table)."""
    ap, ml = centre_of_pressure(sensors, side)
    rows = []
    for a, b in zip(steps["heel_strike"], steps["toe_off"]):
        s = sensors[a:b]
        rows.append({
            "cop_ap_travel_pct": np.nanmax(ap[a:b]) - np.nanmin(ap[a:b]),
            "cop_ml_travel_pct": np.nanmax(ml[a:b]) - np.nanmin(ml[a:b]),
            "initial_contact_pct": np.nanmean(ap[a:a + 3]),       # where the foot lands
            "heel_peak_pct_bw": s[:, HEEL].max() / body_weight_n * 100,
            "toe_peak_pct_bw": s[:, TOE].max() / body_weight_n * 100,
            "heel_share_pct": s[:, HEEL].sum() / s.sum() * 100,
        })
    out = pd.concat([steps.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    out["dip_ratio"] = out["valley_pct_bw"] / ((out["peak1_pct_bw"] + out["peak2_pct_bw"]) / 2)
    return out


def cop_curves(sensors, side, steps, n_points=101):
    """COP (ap and ml, % of insole) during each stance, stretched to 0-100 % of stance."""
    ap, ml = centre_of_pressure(sensors, side)
    x_new = np.linspace(0, 100, n_points)
    ap_curves, ml_curves = [], []
    for a, b in zip(steps["heel_strike"], steps["toe_off"]):
        x_old = np.linspace(0, 100, b - a)
        ap_curves.append(np.interp(x_new, x_old, ap[a:b]))
        ml_curves.append(np.interp(x_new, x_old, ml[a:b]))
    return np.array(ap_curves), np.array(ml_curves)

# --- whole-dataset helpers (step 6) ---
def load_demographics():
    """Demographics table indexed by subject ID, read line by line.

    Column names are lower-cased (e.g. 'weight', 'age', 'hoehnyahr', 'updrs').
    Rows with extra trailing fields are trimmed to the header length.
    """
    lines = (DATA_DIR / "demographics.txt").read_text(errors="replace").splitlines()
    header = [h.strip().lstrip("\ufeff").lower() for h in lines[0].split("\t")]
    keep = [i for i, h in enumerate(header) if h]           # drop blank header cells
    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        fields = [f.strip() for f in line.split("\t")]
        fields += [""] * (len(header) - len(fields))
        rows.append([fields[i] for i in keep])
    demo = pd.DataFrame(rows, columns=[header[i] for i in keep])
    for col in demo.columns:
        if col not in ("id", "study", "group", "gender"):
            demo[col] = pd.to_numeric(demo[col], errors="coerce")
    demo = demo.set_index("id")
    return demo[~demo.index.duplicated()]


def all_steps(trial, body_weight_n):
    """Step table for both feet with timing, force and pressure metrics.

    Includes the 'valid' column; outlier strides are still in the table.
    """
    tables = []
    for side, sensors in (("Left", trial["left_sensors"]), ("Right", trial["right_sensors"])):
        steps = step_table(trial[side], body_weight_n)
        steps = add_pressure_metrics(steps, sensors, side, body_weight_n)
        steps["side"] = side
        tables.append(steps)
    return pd.concat(tables, ignore_index=True)


def sensor_curves(sensors, steps, body_weight_n, n_points=101):
    """Each sensor's force during each stance, stretched to 0-100 % of stance.

    Values in % body weight. Shape: (number of steps, n_points, 8 sensors).
    """
    x_new = np.linspace(0, 100, n_points)
    curves = []
    for a, b in zip(steps["heel_strike"], steps["toe_off"]):
        x_old = np.linspace(0, 100, b - a)
        s = sensors[a:b] / body_weight_n * 100
        curves.append(np.column_stack([np.interp(x_new, x_old, s[:, k]) for k in range(8)]))
    return np.array(curves)
