# -*- coding: utf-8 -*-
"""tools/fit_rod.py — Coordinate-descent inverse geometry fitter for the bent-rod benchmark.

Recovers 8 geometric parameters (arm1, arm2, elev1, elev2, azim2, radius, joint_z, theta0)
by maximizing mean silhouette IoU against an existing 360-frame reference sprite directory.

Usage:
    python tools/fit_rod.py --stim <path_to_reference_stimuli>
    python tools/fit_rod.py --stim <path> --write
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from castspin import builtin, render3d                      # noqa: E402

RES_FIT = 270
RES_CHECK = 540
THRESH = 8
CAM_DIST = 44.911988
FOV = 39.6
ELEV = 47.7
DEG_PER_FRAME = 360.0 / 359.0

FREE = ('arm1', 'arm2', 'elev1', 'elev2', 'azim2', 'radius', 'joint_z', 'theta0')
LIMITS = dict(
    arm1=(0.5, 26.0), arm2=(0.5, 22.0), elev1=(-90.0, 90.0),
    elev2=(-180.0, 180.0), azim2=(-120.0, 120.0), radius=(0.05, 2.0),
    joint_z=(-8.0, 20.0), theta0=(-180.0, 180.0),
)


def load_masks(stim_root: str, layer: str, frames, res: int):
    out = {}
    for fr in frames:
        p = os.path.join(stim_root, layer, '%04d.png' % fr)
        a = np.asarray(Image.open(p).convert('RGBA'))[..., 3]
        m = Image.fromarray((a > THRESH).astype(np.uint8) * 255).resize(
            (res, res), Image.BILINEAR
        )
        out[fr] = np.asarray(m) > 127
    return out


def render_mask(long: bool, geom: dict, frame: int, res: int):
    g = {k: v for k, v in geom.items() if k in builtin.ROD}
    m = builtin.rod(long, **g).rotate_z(
        float(geom.get('theta0', 0.0)) + (frame - 1) * DEG_PER_FRAME
    )
    cam = render3d.Camera.from_orbit(
        CAM_DIST, ELEV, 0.0, target=(0, 0, 0), fov_deg=FOV, res=res
    )
    return render3d.silhouette(m, cam, ss=1) > 0.5


def iou(a, b) -> float:
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum()) / u if u else 0.0


def score(long: bool, geom: dict, masks: dict, res: int) -> float:
    return 1.0 - float(np.mean([
        iou(render_mask(long, geom, fr, res), mk) for fr, mk in masks.items()
    ]))


def _fmt(g: dict) -> str:
    return '{' + ', '.join('%s=%.3f' % (k, g[k]) for k in FREE if k in g) + '}'


def fit(stim_root: str, long: bool, frames, rounds: int = 8,
        seed=None, verbose: bool = True, res: int = RES_FIT):
    layer = 'object' if long else 'object_nocap'
    masks = load_masks(stim_root, layer, frames, res)
    geom = dict(seed or {})
    geom.setdefault('theta0', 45.0)
    best = score(long, geom, masks, res)
    if verbose:
        print('  init loss=%.4f %s' % (best, _fmt(geom)))
    steps = dict(
        arm1=2.0, arm2=1.4, elev1=20.0, elev2=20.0,
        azim2=30.0, radius=0.30, joint_z=1.6, theta0=30.0,
    )
    for r in range(rounds):
        for k in FREE:
            for sgn in (+1, -1):
                while True:
                    cand = dict(geom)
                    lo, hi = LIMITS[k]
                    cand[k] = float(np.clip(geom[k] + sgn * steps[k], lo, hi))
                    if abs(cand[k] - geom[k]) < 1e-9:
                        break
                    v = score(long, cand, masks, res)
                    if v < best - 2e-5:
                        geom, best = cand, v
                    else:
                        break
            steps[k] *= 0.6
        if verbose:
            print('  round %d loss=%.4f %s' % (r + 1, best, _fmt(geom)))
    return geom, 1.0 - best


def check(stim_root: str, long: bool, geom: dict, step: int = 10,
          res: int = RES_CHECK, quiet: bool = False):
    frames = list(range(1, 361, step))
    masks = load_masks(stim_root, 'object' if long else 'object_nocap', frames, res)
    vals = np.array([
        iou(render_mask(long, geom, fr, res), masks[fr]) for fr in frames
    ])
    if not quiet:
        print('  Full check (%d frames @%dpx): mean %.4f | median %.4f | min %.4f @f%d'
              % (len(vals), res, vals.mean(), np.median(vals), vals.min(),
                 frames[int(vals.argmin())]))
    return float(vals.mean()), float(vals.min())


def write_params(path: str, long_geom: dict, short_geom: dict):
    src = open(path, encoding='utf-8').read()
    a = src.index('ROD = dict(')
    b = src.index('\n)\n', a)
    block = ['ROD = dict(']
    order = ['arm1', 'arm2', 'elev1', 'elev2', 'azim1', 'azim2', 'radius', 'fillet', 'joint_z']
    cur = builtin.ROD
    for k in order:
        v = long_geom.get(k, cur[k])
        block.append('    %-8s= %s,' % (k, round(float(v), 4)))
    block.append('    n_ring=20,')
    block.append('    n_arc=4,')
    block.append('    n_arm=2,')
    block.append('    cap_rings=4,')
    new = '\n'.join(block) + '\n)\n'
    src = src[:a] + new + src[b + 3:]
    ratio = float(long_geom['arm1']) / float(short_geom['arm1'])
    src = re.sub(
        r'SHORT_ARM_OVERRIDE = dict\(arm1=[0-9.]+\)',
        'SHORT_ARM_OVERRIDE = dict(arm1=%.4f)' % (float(long_geom['arm1']) / ratio),
        src,
    )
    open(path, 'w', encoding='utf-8').write(src)
    print('Updated %s (long/short arm1 ratio %.3f)' % (path, ratio))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Inverse-fit bent-rod geometry to reference sprites')
    ap.add_argument('--stim', required=True, help='Reference stimulus directory containing object/ and object_nocap/')
    ap.add_argument('--step', type=int, default=15)
    ap.add_argument('--rounds', type=int, default=8)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'fit_rod.json'))
    a = ap.parse_args()

    if not os.path.isdir(os.path.join(a.stim, 'object')):
        sys.exit('Error: %s does not contain object/' % a.stim)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    frames = list(range(1, 361, a.step))

    seeds = [
        dict(arm1=8.70, arm2=5.70, elev1=0.0, elev2=-90.0, azim2=0.0, radius=0.55, joint_z=3.30, theta0=0.0),
        dict(arm1=10.0, arm2=5.00, elev1=8.0, elev2=-80.0, azim2=10.0, radius=0.55, joint_z=4.00, theta0=0.0),
        dict(arm1=8.00, arm2=6.50, elev1=-8.0, elev2=-100.0, azim2=-10.0, radius=0.60, joint_z=2.50, theta0=180.0),
        dict(arm1=9.50, arm2=4.50, elev1=0.0, elev2=-90.0, azim2=0.0, radius=0.50, joint_z=5.00, theta0=0.0),
    ]

    result = {}
    for long in (True, False):
        layer = 'object' if long else 'object_nocap'
        if not os.path.isdir(os.path.join(a.stim, layer)):
            continue
        print('=' * 72)
        print('Fitting %s (%d frames @%dpx)' % (layer, len(frames), RES_FIT))
        best = None
        for i, sd in enumerate(seeds):
            g, q = fit(a.stim, long, frames, rounds=a.rounds, seed=sd, verbose=False)
            print('  seed %d -> IoU %.4f  %s' % (i, q, _fmt(g)))
            if best is None or q > best[1]:
                best = (g, q)
        geom, q = best
        print('  Best: IoU %.4f  %s' % (q, _fmt(geom)))
        check(a.stim, long, geom, step=10)
        result['long' if long else 'short'] = geom

    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print('Saved -> %s' % a.out)
    if a.write and {'long', 'short'} <= set(result):
        write_params(os.path.join(ROOT, 'castspin', 'builtin.py'), result['long'], result['short'])
