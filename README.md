# Gait Analysis in Parkinson's Disease (v2)

Python rebuild of my BME100 project comparing walking patterns of people with Parkinson's disease and healthy controls, using foot-pressure insole data from the PhysioNet Gait in Parkinson's Disease database.

v1 was in MATLAB with 12 participants. v2 aims to fix its limitations:
- use all participants in the database
- normalise forces by body weight
- detect individual steps
- run real statistical tests
- show a foot-shaped pressure heatmap

## Status
- [x] Project setup
- [x] Load and plot one walking trial
- [x] Detect individual steps (heel strike, toe-off) and compute stance, swing and stride time
- [x] Shared functions in `gait.py`; remove outlier strides (turns, pauses) using median ± 3 MAD
- [x] Found insoles overestimate body weight vs scale weight (by 33–45% in the first two participants checked); forces now normalised to insole-measured body weight
- [x] Centre of pressure as % of insole (sensor coordinates are arbitrary units, not mm); heel/toe loading; dip ratio
- [ ] Run on all participants
- [ ] Statistical tests (Control vs Parkinson's)
- [ ] Summary figures
- [ ] Foot-shaped pressure heatmap
- [ ] Side-view walking animation
