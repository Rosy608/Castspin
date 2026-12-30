# Preliminary 2AFC Feasibility Study (`01_stick_7subj`, N = 7)

Preliminary 2AFC illuminant-direction discrimination test archived in Supplementary Material Section S1.

- `data/` — Anonymized participant `.mat` session files (`01`–`07`, 7,056 raw trials).
- `program/` — MATLAB (R2021b) / Psychtoolbox-3 experiment scripts (`launcher.m`, `static_pra.m`, `dynamic_pra.m`, `Exp_static_80.m`, `Exp_dynamic_80.m`, `Exp_dynamic_200.m`).
- `analysis/` — Python audit and reanalysis script (`analyze_stick.py`).
- `results/` — Derived summary files (`stem_by_subject.csv`, `trials_filtered.csv`, `stick_summary.md`).

## Reproduce Analysis

```bash
cd data/01_stick_7subj/analysis
python analyze_stick.py
```
