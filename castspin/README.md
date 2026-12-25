# CastSpin

**CastSpin** is an open-source, lightweight Python toolbox for generating, inspecting, and verifying dynamic 3D object–cast-shadow stimuli **without needing to learn Blender or external 3D rendering software**.

Researchers can load any arbitrary 3D triangle mesh (`.obj`, `.ply`, `.stl`, or `.3ds`) or use the built-in parametric bent-rod benchmarks, interactively adjust viewpoint, directional illumination, vertical up-axis, rotation pivot, ground clearance, attached surface shading (`none` / `true` / `fake`), and shadow–object phase mismatch ($\Delta$), and batch-export verified 360-frame RGBA sprite libraries (`object/`, `shadow/LL/`, `shadow/RL/`, plus machine-readable `render_params.json`).

---

## Key Features

- **Pure-CPU Default Renderer (NumPy + Pillow only)**: Vectorized pinhole perspective camera, supersampled scanline rasterizer, analytical ray-to-ground shadow projection, and optional Lambertian attached shading — zero GPU, OpenGL, or external 3D DCC software required.
- **Arbitrary 3D Mesh Support**: Built-in pure-Python parsers for `.obj`, ASCII/binary `.ply`, ASCII/binary `.stl`, and binary `.3ds` meshes, with automatic geometry diagnostics, interactive `Up Axis` (`Z / Y / X / -Z / -Y / -X`) re-orientation, and centroid-wobble pivot optimization (`volume`, `bbox`, `mean`, `keep`, `auto`).
- **Interactive Desktop Studio (GUI) + Scriptable CLI**: Full real-time preview with drag-time LOD decimation, mask-alignment diagnostic view, dual-illuminant export, and batch phase-mismatch composition (`g = ((f - 1 - delta) % N) + 1`).
- **Automated Verification Suite (V1–V7) & Inverse Illuminant Solver**: Verifies file/alpha integrity, oblique 3D elliptical centroid harmonics, ring k-NN continuity, subset geometry, bilateral LL/RL shadow symmetry, and endpoint rotation law (`360/(N-1)` deg/frame), plus `solve-light` for coarse-to-fine illuminant recovery from existing shadow sprites.
- **Optional Headless Blender Cycles Backend**: Passes vertex-exact placed meshes via NPZ (`from_pydata`) to a local Blender installation when ray-traced self-shadowing or physical soft penumbras are desired.

---

## Installation

Requires Python 3.9+ with `numpy` and `pillow` (and standard-library `tkinter` for the GUI).

```bash
pip install -e .
```

Or run directly from this repository directory without installing:

```bash
python -m castspin gui
```

On Windows, double-click `launch_castspin.bat` to open the desktop GUI directly.

---

## Quick Start

### 1. Interactive Desktop GUI

```bash
python -m castspin gui
```

- Opens directly with the built-in parametric bent-rod benchmark (Long / Short toggle).
- Click **Load 3D Mesh...** to import any `.obj`, `.ply`, `.stl`, or `.3ds` file (bundled demo assets live in `castspin/assets/`).
- Adjust **Up Axis**, **Pivot**, **Lift**, **X/Y**, **Camera**, **Light**, **Shading**, **Object Frame**, and **Delta ($\Delta$)** in real time.
- Click **Export 360 Frames...** for the pure-CPU RGBA sprite library or **Run V1-V7** for an instant verification check.

### 2. Command-Line Workflows

```bash
# Export 360-frame RGBA object + dual-illuminant (LL/RL) shadow sprites from any 3D mesh
python -m castspin make --mesh castspin/assets/demo_chair.obj --up-axis y --pivot auto --cam-elev 35 --light-elev 45 --light-azim -60 --out out/chair

# Export only a single frame (e.g., Frame 90) or a custom sub-range with composite RGB + GIF preview
python -m castspin make --builtin --start-frame 90 --end-frame 90 --composite --bg black --out out/rod_f90
python -m castspin make --builtin --start-frame 60 --end-frame 120 --composite --gif --workers 0 --out out/rod_60_120

# Export built-in bent-rod benchmark (long or --short)
python -m castspin make --builtin --frames 360 --out out/rod_long

# Render a 12-angle contact sheet preview
python -m castspin preview3d --mesh castspin/assets/demo_chair.obj --up-axis y --out out/chair

# Batch-compose RGB frames at a fixed shadow-object phase mismatch (e.g., Delta = -10 deg)
python -m castspin compose --stim out/rod_long --delta -10 --light LL --out out/rod_comp_m10

# Run the V1-V7 automated verification suite -> VERIFY.md, verify.json, frames.csv
python -m castspin verify --stim out/rod_long --out out/report

# Inverse-solve directional illuminant (elevation, azimuth) from an existing shadow library
python -m castspin solve-light --stim out/rod_long --builtin --out out/solved

# Optional: photorealistic headless Blender Cycles rendering
python -m castspin blender --mesh castspin/assets/demo_chair.obj --up-axis y --samples 48 --sun-angle 14 --out out/chair_cycles
```

---

## Output Directory Layout

```text
out/my_stim/
├── composite/
│   ├── LL/            # Optional ready-to-view RGB composite frames (when --composite or GUI "Save Composite")
│   └── RL/            # Optional right-illuminant RGB composite frames
├── object/            # 0001.png .. 0360.png (540x540 RGBA object sprites; LL when attached != none)
├── object_LL/         # Written alongside object_RL/ when --attached true|fake and dual lights are exported
├── object_RL/         # Right-illuminant matched attached-shading object sprites
├── shadow/
│   ├── LL/            # 0001.png .. 0360.png (540x540 RGBA left-illuminant cast shadows)
│   └── RL/            # 0001.png .. 0360.png (540x540 RGBA right-illuminant cast shadows)
├── bg/                # Optional 0001.png perspective ground grid (when --grid is enabled)
└── render_params.json # Complete machine-readable geometric & rendering recipe
```

---

## Automated Tests & Benchmarks

Run the regression and benchmark scripts in `tools/`:

```bash
python tools/gui_builtin.py
python tools/gui_light.py
python tools/gui_smoke.py
python tools/gui_realpath.py
python tools/blender_path_test.py
python tools/bench_render.py
```

---

## License

MIT License — see [LICENSE](LICENSE).
