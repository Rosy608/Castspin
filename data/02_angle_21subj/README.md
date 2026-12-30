# Pilot Study (`02_angle_21subj`, N = 21 primary / N = 22 sensitivity)

Continuous orientation-adjustment pilot study crossing 5 shadow-object angular offsets (0-60 deg) with 4 rotation speeds (`speedStep` 0-3); full breakdown in Supplementary Material Section S2 (Table S1).

- `data/` — Anonymized participant `.mat` files (`00`–`21`; `00` is the 2026-09-10 pre-study test session retained for N = 22 sensitivity checks) and extracted trial table (`exp1_long_1011.csv`).
- `program/` — MATLAB (R2021b) / Psychtoolbox-3 experiment scripts (`Exp1_Demo.m`, `Exp1_Practice.m`).
- `analysis/` — Python extraction, frequentist ANOVA, interaction, and Bayesian analysis scripts (`extract_1011.py`, `analyze_1011.py`, `interaction_1011.py`, `bayes_1011.py`).
- `results/` — Derived statistical and QC logs (`_analysis_1011.txt`, `_bayes_1011.txt`, `_interaction_1011.txt`, `_qc_1011.txt`).

## Reproduce Analysis

```bash
cd data/02_angle_21subj/analysis
python analyze_1011.py
python bayes_1011.py
python interaction_1011.py
```
