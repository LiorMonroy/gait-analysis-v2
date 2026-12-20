# Gait Analysis in Parkinson's Disease (v2)

Python rebuild of my BME100 project comparing walking patterns of people with Parkinson's disease and healthy controls, using foot-pressure insole data from the PhysioNet *Gait in Parkinson's Disease* database (8 force sensors under each foot, sampled at 100 Hz during ~2 minutes of walking).

v1 was written in MATLAB and used 12 participants. v2 rebuilds the analysis step by step to fix its limitations.

## What changed from v1

| | v1 (MATLAB) | v2 (Python) |
|---|---|---|
| Participants | 12 | All usual-walking trials: [165] participants |
| Stance time | Total contact time over the whole walk (~77 s) | Detected per step (~0.6–1.1 s) |
| Force units | Raw newtons | % body weight |
| COP units | Labelled mm (sensor coordinates are actually arbitrary units) | % of insole length |
| Outliers | None removed | Turns and pauses removed (median ± 3 MAD) |
| Statistics | Group means only | In progress |

## How it works

| Script | What it does |
|---|---|
| `01_look_at_one_walk.py` | Loads one trial and plots raw force under each foot and each sensor |
| `02_detect_steps.py` | Detects heel strikes and toe-offs; stance, swing and stride time per step |
| `03_one_person_metrics.py` | Removes outlier strides, normalises force by body weight, average force curve |
| `04_under_the_foot.py` | Centre of pressure path, heel/toe loading, landing point, dip ratio |
| `05_all_participants.py` | Runs everything on every participant → `tables/subject_metrics.csv` |
| `gait.py` | Shared functions used by all scripts |

## Findings so far

**The insoles overestimate body weight.** Averaged over a walk, total vertical force must equal body weight. Across all participants, the insoles read between ~0.8× and ~1.9× the scale weight (most between 1.1× and 1.5×). Because the error differs from person to person, forces are normalised to the body weight the insoles themselves measure, which cancels each pair's calibration error.

![Insole calibration and stride variability](figures/05_all_participants.png) 

**Two example participants (GaCo01 vs GaPt03).** The Parkinson's participant spent more of each stride on the ground (71% vs 62%), had a much weaker heel strike (heel peak 12% vs 36% body weight), landed further forward on the foot, and had an almost flat force curve with no clear "double hump" (dip ratio 0.96 vs 0.90).

![Force curves](figures/03_force_curves.png)
![Centre of pressure](figures/04_centre_of_pressure.png)

**Across everyone (before statistical testing).** Compared with controls,the Parkinson's group on average had higher stride-time variability (2.8% vs 2.1%), a weaker heel strike (heel peak 28% vs 39% body weight), landed further forward on the foot (8.6% vs 4.3% of insole length), had a flatter force curve (dip ratio 0.85 vs 0.79), and more left-right stance asymmetry (2.9% vs 1.3%). Whether these differences are statistically significant is the next step.

## Status
- [x] Project setup
- [x] Load and plot one walking trial
- [x] Detect individual steps (heel strike, toe-off) and compute stance, swing and stride time
- [x] Shared functions in `gait.py`; remove outlier strides (turns, pauses) using median ± 3 MAD
- [x] Found insoles overestimate body weight vs scale weight; forces normalised to insole-measured body weight
- [x] Centre of pressure as % of insole (sensor coordinates are arbitrary units, not mm); heel/toe loading; dip ratio
- [x] Run on all participants (72 Control, 93 Parkinson's)
- [x] Statistical tests (Control vs Parkinson's)
- [x] Summary figures
- [x] Foot-shaped pressure heatmap
- [x] Side-view walking animation

## Running it

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python download_data.py      # ~290 MB into data/gaitpdb/
python run_all.py            # runs every step; figures/ and tables/ are updated
```
Each script can also be run on its own, e.g. `python 04_under_the_foot.py`.