# CastSpin Tools & Regression Suite

Standalone diagnostic, regression, and benchmarking scripts (not required for routine stimulus generation):

- `gui_builtin.py`: Verifies GUI startup in 3D mode, long/short built-in rod switching, camera/light presets, ground grid toggle, up-axis switching, and zero Tk callback errors.
- `gui_light.py`: Verifies all 9 illuminant presets, bilateral LL/RL shadow mirroring, elevation-to-length monotonicity, slider interaction, and export light-pair symmetry.
- `gui_smoke.py`: End-to-end GUI smoke test loading a bundled `.obj` mesh (`castspin/assets/demo_chair.obj`), toggling view modes, frames, and $\Delta$ offsets.
- `gui_realpath.py`: Real-path GUI regression invoking `load_model()` (with mocked file dialog), placement sliders, pivot switching, attached shading modes, up-axis switching, and follow-camera toggling.
- `blender_path_test.py`: Unit test for Blender executable discovery, config persistence, stale-path recovery, and `blender-launcher.exe` normalization (no dialogs).
- `bench_render.py`: Per-stage CPU timing benchmark (`silhouette`, `ground_shadow`, `object_layer`) across bundled or user-specified meshes.
- `fit_rod.py`: Coordinate-descent inverse geometry fitter that recovers the parametric bent-rod parameters from reference object sprites.
