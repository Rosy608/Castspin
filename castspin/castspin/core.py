# -*- coding: utf-8 -*-
"""castspin.core — Stimulus I/O, constants, and frame-level geometric metrics.

Conventions:
  - 360 frames span a full 360° axial rotation (frame index f in 1..N_FRAMES)
  - 540x540 RGBA transparent-background sprites (white object, black shadow)
  - Phase offset delta implemented via frame indexing: g = ((f - 1 - delta) % N) + 1
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
from PIL import Image

CANVAS = 540
N_FRAMES = 360
DEG_PER_FRAME = 1.0
BG_GRAY = (194, 192, 194)
STIM_AREA_PX = 400
ALPHA_THRESHOLD = 8

LAYERS = (
    ('object', 'object', 'Full object silhouette/shading'),
    ('object_nocap', 'object_nocap', 'Shortened/morphed object variant'),
    ('shadow_LL', 'shadow/LL', 'Cast shadow (left illuminant)'),
    ('shadow_RL', 'shadow/RL', 'Cast shadow (right illuminant)'),
)


def layer_dir(stim_root: str, key: str) -> str:
    for k, sub, _ in LAYERS:
        if k == key:
            return os.path.join(stim_root, sub)
    if key.startswith('object_'):
        return os.path.join(stim_root, key)
    raise KeyError(key)


@dataclass
class FrameStat:
    layer: str
    frame: int
    area: int
    cx: float
    cy: float
    x0: int
    x1: int
    y0: int
    y1: int
    mean_gray: float

    def as_row(self) -> dict:
        return dict(
            layer=self.layer,
            frame=self.frame,
            area_px=self.area,
            centroid_x=round(self.cx, 3),
            centroid_y=round(self.cy, 3),
            bbox_x0=self.x0,
            bbox_x1=self.x1,
            bbox_y0=self.y0,
            bbox_y1=self.y1,
            bbox_w=self.x1 - self.x0 + 1,
            bbox_h=self.y1 - self.y0 + 1,
            mean_gray=round(self.mean_gray, 2),
        )


def frame_path(d: str, f: int) -> str:
    return os.path.join(d, '%04d.png' % f)


def load_rgba(path: str) -> Image.Image:
    return Image.open(path).convert('RGBA')


def alpha_mask(path: str, thr: int = ALPHA_THRESHOLD) -> np.ndarray:
    return np.asarray(load_rgba(path))[:, :, 3] > thr


def frame_stat(layer: str, d: str, f: int) -> FrameStat:
    im = load_rgba(frame_path(d, f))
    a = np.asarray(im)
    m = a[:, :, 3] > ALPHA_THRESHOLD
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return FrameStat(layer, f, 0, np.nan, np.nan, 0, 0, 0, 0, np.nan)
    gray = a[:, :, :3][m].mean()
    return FrameStat(
        layer, f, int(m.sum()), float(xs.mean()), float(ys.mean()),
        int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()),
        float(gray),
    )


def io_stats(sets: dict[str, str], n_frames: int = N_FRAMES) -> dict:
    """File count and frame-index continuity per layer."""
    out = {}
    for key, d in sets.items():
        fs = [f for f in os.listdir(d) if f.lower().endswith('.png')]
        nums = sorted(
            int(os.path.splitext(f)[0])
            for f in fs
            if os.path.splitext(f)[0].isdigit()
        )
        out[key] = dict(
            dir=d,
            n_files=len(fs),
            n_numeric=len(nums),
            first=nums[0] if nums else None,
            last=nums[-1] if nums else None,
            missing=[n for n in range(1, n_frames + 1) if n not in set(nums)],
            extra=[n for n in nums if n < 1 or n > n_frames],
        )
    return out


def rot_iou(mask_a: np.ndarray, mask_b: np.ndarray, deg: float) -> float:
    """2D in-plane rotation IoU helper (diagnostic baseline)."""
    im = Image.fromarray((mask_a * 255).astype(np.uint8))
    r = np.asarray(im.rotate(deg, resample=Image.BILINEAR)) > 127
    inter = np.logical_and(r, mask_b).sum()
    union = np.logical_or(r, mask_b).sum()
    return float(inter / union) if union else np.nan
