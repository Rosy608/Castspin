# -*- coding: utf-8 -*-
"""castspin.render_meta — Reference render-law constants recovered from archival scripts."""
TOTAL = 360
AXIS = 2                 # Z (vertical rotation axis)
INIT_OFFSET = 45.0       # Reference orientation at Frame 1
ROT_DIR = +1             # +1 = counter-clockwise
RES = 540
CYCLES_SAMPLES = 64
CAM_Y = -30.0
CAM_Z = 33.0
CAM_ELEVATION_DEG = 47.7

# Keyframes placed at Frame 1 and Frame TOTAL -> 360 deg across (TOTAL - 1) intervals
DEG_PER_FRAME = 360.0 / (TOTAL - 1)


def angle_deg(frame: int, phase_deg: float = 0.0, total: int = TOTAL) -> float:
    """Rotation angle (deg) at 1-based frame index."""
    step = 360.0 / max(1, total - 1)
    return INIT_OFFSET + ROT_DIR * (frame - 1) * step + phase_deg


def predicted_duplicate_pairs(total: int = TOTAL):
    """Frame 1 and Frame total differ by 360 deg and should coincide."""
    return (1, total)
