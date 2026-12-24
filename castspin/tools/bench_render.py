# -*- coding: utf-8 -*-
"""tools/bench_render.py — Per-stage pure-CPU rendering timing benchmark."""
from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from castspin import builtin, render3d                      # noqa: E402
from castspin.generate import DEFAULTS, make_camera, prepare  # noqa: E402


def bench(mesh, cam, lt, ss: int, n: int = 5) -> dict:
    ts = {'silhouette': [], 'shadow': [], 'object_layer': []}
    for k in range(n):
        m = mesh.rotate_z(20.0 * k)
        t0 = time.perf_counter()
        render3d.silhouette(m, cam, ss)
        ts['silhouette'].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        render3d.ground_shadow(m, cam, lt, ss=ss)
        ts['shadow'].append(time.perf_counter() - t0)
        t0 = time.perf_counter()
        render3d.object_layer(m, cam, attached='true', light=lt, ss=ss)
        ts['object_layer'].append(time.perf_counter() - t0)
    return {k: 1000.0 * float(np.median(v)) for k, v in ts.items()}


def main():
    ap = argparse.ArgumentParser(description='Benchmark CastSpin pure-CPU rasterizer')
    ap.add_argument('--mesh', action='append', default=[], help='Additional 3D mesh file(s) to benchmark')
    ap.add_argument('--repeats', type=int, default=5, help='Frames per timing run (default: 5)')
    a = ap.parse_args()

    targets = [
        ('builtin_rod_long', builtin.rod(True), dict(DEFAULTS, **builtin.recipe(True))),
    ]
    demo = os.path.join(builtin.ASSET_DIR, 'demo_chair.obj')
    if os.path.isfile(demo):
        targets.append(('castspin/assets/demo_chair.obj', demo, dict(DEFAULTS, up_axis='y')))
    for mp in a.mesh:
        if os.path.isfile(mp):
            targets.append((os.path.basename(mp), mp, dict(DEFAULTS)))
        else:
            print('Skipping missing mesh:', mp)

    print('%-26s %6s %9s %10s %10s %12s' % (
        'Model', 'Tris', 'Obj+Shd', 'silhouette', 'shadow', 'object_layer'
    ))
    for tag, src, prm in targets:
        mesh, _ = prepare(src, prm)
        cam = make_camera(mesh, prm)
        lt = render3d.light_vector(prm['light_elev_deg'], prm['light_azim_deg']['LL'])
        for ss in (2, 1):
            b = bench(mesh, cam, lt, ss, n=a.repeats)
            tot = b['object_layer'] + b['shadow']
            print('%-26s %6d %6.1f ms %7.1f ms %7.1f ms %9.1f ms   (ss=%d)'
                  % (tag, mesh.n_tris, tot, b['silhouette'], b['shadow'], b['object_layer'], ss))


if __name__ == '__main__':
    main()
