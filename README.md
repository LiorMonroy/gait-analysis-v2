# Gait Analysis in Parkinson's Disease (v2)

![Walking animation: Control vs Parkinson's](figures/08_walking_animation.gif)

Python rebuild of my BME100 project comparing walking patterns of people with
Parkinson's disease and healthy controls, using foot-pressure insole data from
the PhysioNet *Gait in Parkinson's Disease* database (8 force sensors under each
foot, sampled at 100 Hz during ~2 minutes of walking).

v1 was written in MATLAB with 12 participants. v2 rebuilds the analysis step by
step, fixes its errors, and runs on all 165 participants.

## Key findings

Across 72 controls and 93 people with Parkinson's, **9 of 17 gait metrics
differed significantly** after correcting for multiple comparisons, and almost
all pointed the same direction in each of the database's three studies.

The biggest differences were in **how the foot meets the ground**, not in walking pace:

| Metric | Control | Parkinson's | Effect size (g) | p (Holm) |
|---|---|---|---|---|
| Heel sensor peak (% body weight) | 39.5 | 28.8 | −1.17 | < 0.001 |
| Landing point (% from heel) | 4.4 | 8.0 | 1.05 | < 0.001 |
| Left-right stance asymmetry (%) | 0.9 | 2.6 | 0.85 | < 0.001 |
| Stance (% of stride) | 62.1 | 63.5 | 0.82 | < 0.001 |
| Heel share of load (%) | 19.0 | 12.4 | −0.80 | < 0.001 |
| Stride-time variability (CV %) | 2.1 | 2.5 | 0.71 | < 0.001 |
| Dip ratio (1 = flat step) | 0.80 | 0.85 | 0.56 | 0.009 |
| Loading peak (% body weight) | 108 | 104 | −0.46 | 0.046 |
| COP heel-to-toe travel (% insole) | 82.9 | 81.0 | −0.48 | 0.050 |

*Values are group medians; g = Hedges' g (|g| ≈ 0.2 small, 0.5 medium, 0.8 large).*

In short, people with Parkinson's landed with a **much weaker heel strike**,
came down **flatter and further forward on the foot**, had a **flatter force
curve**, and walked with **more asymmetry and step-to-step variability**.
Stride time, cadence, swing time and push-off force did **not** differ significantly.

![Average foot pressure through a step](figures/07_pressure_heatmap.png)

The bottom row shows the difference between groups: the sage-green heel at
heel strike and loading is the weaker heel strike in Parkinson's.

![Effect sizes for every metric](figures/06_effect_sizes.png)

### Data-quality finding: the insoles overestimate body weight
Averaged over a walk, total vertical force must equal body weight. Across all
participants, the insoles read between ~0.8× and ~1.9× the scale weight (most
1.1×–1.5×), and the error differs from person to person. Forces are therefore
normalised to the body weight the insoles themselves measure, which cancels
each pair's calibration error. The error did not differ between groups (p = 0.34).

![Insole calibration and stride variability](figures/05_all_participants.png)

## What changed from v1

| | v1 (MATLAB) | v2 (Python) |
|---|---|---|
| Participants | 12 | 165 (72 Control, 93 Parkinson's) |
| Stance time | Total contact time over the whole walk (~77 s) | Detected per step (~0.6–1.1 s) |
| Force units | Raw newtons | % body weight (insole-calibrated) |
| COP units | Labelled mm (coordinates are actually arbitrary units) | % of insole length |
| Outliers | None removed | Turns and pauses removed (median ± 3 MAD) |
| Statistics | Group means only | Mann-Whitney U, Hedges' g, Holm correction, per-study consistency check |
| Pressure map | 16 coloured dots | Foot-shaped heatmap through the whole step |
| Walking view | None | Side-view animation driven by measured step timing |

## How it works

| Script | What it does |
|---|---|
| `01_look_at_one_walk.py` | Loads one trial; plots raw force under each foot and each sensor |
| `02_detect_steps.py` | Detects heel strikes and toe-offs; stance, swing and stride time per step |
| `03_one_person_metrics.py` | Removes outlier strides, normalises force by body weight, average force curve |
| `04_under_the_foot.py` | Centre of pressure path, heel/toe loading, landing point, dip ratio |
| `05_all_participants.py` | Runs everything on every participant → `tables/subject_metrics.csv` |
| `06_statistics.py` | Group comparison → `tables/group_comparison.csv` and effect-size figure |
| `07_pressure_heatmap.py` | Group-average foot pressure maps through a step, plus difference map |
| `08_walking_animation.py` | Animated Control vs Parkinson's comparison |
| `gait.py` | Shared analysis functions |
| `footmap.py`, `walker.py`, `style.py` | Foot heatmap drawing, stick figure, shared visual style |
| `run_all.py`, `download_data.py` | Run every step in order; download the dataset |

### Notes on the visuals
- **Heatmaps:** only 8 sensors are measured per foot. Colour between sensors
  is a smooth estimate for readability, not extra measurement.
- **Animation:** foot pressures, force arrows and the timing of every heel
  strike and toe-off are measured. Joint angles are not (the insoles don't
  record them), so leg shape follows a typical healthy walking pattern, timed
  to each person's real steps.

## Limitations
- The Parkinson's group was slightly older (median 68 vs 64 years, p = 0.04),
  which could contribute to small gait differences.
- One usual-walking trial per person; medication state at recording was not controlled for.
- Insoles measure vertical force only (no shear forces or joint angles), with
  8 sensors per foot.
- Data come from three studies with different protocols; differences were
  checked for consistency across studies, but study effects are not fully modelled.
- Cross-sectional data: these are associations, not causes.

## Running it

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python download_data.py      # ~290 MB into data/gaitpdb/
python run_all.py            # runs every step; figures/ and tables/ are updated
```
Each script can also be run on its own, e.g. `python 04_under_the_foot.py`.

## Data source
Hausdorff, J. (2008). *Gait in Parkinson's Disease* (version 1.0.0). PhysioNet.
https://doi.org/10.13026/C24H3N

Goldberger, A. et al. (2000). PhysioBank, PhysioToolkit, and PhysioNet.
*Circulation*, 101(23), e215–e220.