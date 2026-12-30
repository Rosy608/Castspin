# CastSpin: Dynamic 3D Object-Shadow Stimulus Toolbox and Empirical Validation Data

**Authors:** Zhiyang Qian¹, Haojiang Ying¹*  
¹ Department of Psychology, Soochow University, Suzhou, China  
\* Correspondence: `hjying@suda.edu.cn`  
**License:** MIT (see `castspin/LICENSE`)

---

## Overview

**CastSpin** is an open-source, dependency-light Python toolbox (`numpy`, `pillow`, and standard-library `tkinter`) for generating, manipulating, and verifying dynamic 3D object–cast-shadow stimuli **without external 3D modeling or rendering software**. Researchers can import any arbitrary 3D triangle mesh (`.obj`, `.ply`, `.stl`, `.3ds`) or start immediately with built-in parametric bent-rod benchmarks, adjust up-axis orientation, rotation pivot, camera viewpoint, directional illumination, attached surface shading (`none` / `true` / `fake`), and continuous shadow–object phase mismatch (Delta), and batch-export verified 360-frame RGBA sprite libraries (with an optional headless Blender Cycles backend).

This repository contains the complete `CastSpin` Python package, stimulus-validation reproduction scripts, anonymized trial-level behavioral data, MATLAB/Psychtoolbox-3 experimental programs, Python statistical reproduction scripts, and Supplementary Material (Sections S1–S3) accompanying our *Behavior Research Methods* manuscript (modeled on the toolbox-validation framework of Goetz & Neider, 2025, <https://doi.org/10.3758/s13428-025-02856-3>).

---

## Repository Structure

```text
.
├── README.md                     # This file
├── Supplementary_Material.md     # Supplementary Material (Sections S1-S3; Tables S1-S2, Fig. S1)
├── figures/
│   ├── figS1_pilot_stick.png     # Supplementary Figure S1 (300 DPI)
│   └── source_panels/            # Rendered source strips for Fig. 3 (mesh, shading, Cycles)
├── scripts/
│   ├── generate_figures.py       # Reproduces all 8 publication figures (fig1-fig7, figS1) at 300 DPI
│   ├── validate_stimuli.py       # Reproduces Section 3 stimulus validation (CPU/Cycles, formats, shading, V1-V7)
│   └── stimulus_validation.json  # Reference stimulus validation summary (Tables 1-2 & Fig. 4)
├── castspin/                     # Pip-installable CastSpin Python toolbox
│   ├── castspin/                 # 13 core modules + bundled assets/*.obj
│   ├── tools/                    # 7 regression, benchmark, and fitting scripts
│   ├── pyproject.toml
│   ├── LICENSE
│   ├── README.md
│   └── launch_castspin.bat
└── data/
    ├── 01_stick_7subj/           # Preliminary 2AFC feasibility study (N = 7; Supplementary Section S1)
    ├── 02_angle_21subj/          # Pilot study (N = 21 primary / N = 22 sensitivity; Table S1)
    └── 03_partD_30subj/          # Validation experiment (N = 30; Cohort 1 = COH1, Cohort 2 = COH2-COH4)
```

---

## Quick Start

### 1. Install and Run `CastSpin`

Requires Python 3.9+ with `numpy` and `pillow` (and standard-library `tkinter` for the GUI).

```bash
pip install -e ./castspin

# Launch interactive desktop GUI (or double-click castspin/launch_castspin.bat on Windows)
python -m castspin gui

# Export a verified 360-frame RGBA stimulus set from any 3D mesh (or --builtin)
python -m castspin make --mesh castspin/castspin/assets/demo_chair.obj --up-axis y --pivot auto --out out/chair
python -m castspin verify --stim out/chair --out out/chair_report

# Batch-compose RGB frames at a fixed shadow-object phase mismatch (Delta = -10 deg)
python -m castspin compose --stim out/chair --delta -10 --light LL --out out/chair_m10
```

### 2. Reproduce Behavioral Analyses

Install analysis dependencies (`numpy`, `pandas`, `scipy`, `matplotlib`) and run:

```bash
# Preliminary 2AFC feasibility study (N = 7, Supplementary Section S1)
cd data/01_stick_7subj/analysis && python analyze_stick.py

# Pilot study (N = 21 primary / N = 22 sensitivity; Supplementary Section S2)
cd data/02_angle_21subj/analysis && python analyze_1011.py && python bayes_1011.py

# Validation experiment (N = 30, main task + static/dynamic detection; Supplementary Section S3)
cd data/03_partD_30subj/analysis && python run_analysis.py
```

### 3. Reproduce Stimulus Validation & Publication Figures

From the repository root:

```bash
# Reproduce stimulus validation on bundled open assets (add --cycles if Blender is installed)
python scripts/validate_stimuli.py

# Reproduce all 8 publication figures at 300 DPI
python scripts/generate_figures.py
```

---

## Verification & Hygiene Audit

- All participant files are fully anonymized (no names, student IDs, or personal identifiers).
- All analysis and figure scripts use relative repository paths (zero personal or local workspace paths; only standard system install paths appear in optional Blender/MATLAB/font auto-discovery helpers and CLI usage examples), and no external proprietary stimulus archives or third-party copyrighted manuscripts are redistributed.
