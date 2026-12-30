# Validation Experiment (`03_partD_30subj`, N = 30)

Main behavioral validation experiment: dynamic orientation extrapolation under degraded object-shape cues (long vs. short rod morph) paired with static and dynamic mismatch-detection calibration (12,756 formal main trials, 2,400 static detection trials, 2,400 dynamic detection trials). In the manuscript, `COH1` (n = 17) is reported as Cohort 1 and the three identically orthogonalized recruitment batches (`COH2`–`COH4`, n = 13) are reported jointly as Cohort 2.

- `data/` — Anonymized participant CSV trial logs (`partD/`, `partD_detect/`, `partD_detect_dyn/`, `partD_practice/`) and `subject_roster.csv`.
- `docs/` — Statistical methodology documentation (`analysis_methods.md`).
- `program/` — MATLAB (R2021b) / Psychtoolbox-3 experiment package (`run_exp2.m`, `run_detect_only.m`, `run_detect_dyn_only.m`, `experiment_config.m`, `start_matlab.bat`, `DESIGN_partD.md`, `README.md`, `README_program_package.md`, plus `core/`, `partD/`, `analysis/`, and `tools/`).
- `analysis/` — Self-contained Python statistical pipeline (`core.py`, `run_analysis.py`).
- `results/` — Complete derived CSV tables (`abs_by_condition.csv`, `abs_by_delta.csv`, `abs_interaction.csv`, `abs_ratio.csv`, `abs_slope.csv`, `balance.csv`, `composition.csv`, `detection.csv`, `detection_500ms_n26.csv`, `sd_ratio.csv`, `sequence_duplication.csv`, `w.csv`, `w_per_subject.csv`, `w_robustness.csv`), English `report.txt`, and diagnostic plots (`fig_main.png`, `fig_abs.png`).

## Reproduce Analysis

```bash
cd data/03_partD_30subj/analysis
python run_analysis.py
```
