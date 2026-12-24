# -*- coding: utf-8 -*-
"""castspin.builtin — Procedural parametric bent-rod benchmark meshes (zero external assets)."""
from __future__ import annotations

import os
import numpy as np

from .mesh import Mesh

ROD = dict(
    arm1=9.0588,
    arm2=6.3041,
    elev1=1.1571,
    elev2=-90.0,
    azim1=0.0,
    azim2=0.0,
    radius=0.4923,
    fillet=0.42,
    joint_z=3.2254,
    n_ring=20,
    n_arc=4,
    n_arm=2,
    cap_rings=4,
)
SHORT_ARM_OVERRIDE = dict(arm1=1.7410)
SCENE = dict(dist=44.911988, fov_deg=39.6, elev_deg=47.7, azim_deg=0.0)


def _unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def _dir(a, b):
    return _unit(np.asarray(b, float) - np.asarray(a, float))


def _perpendicular(t, ref):
    t = _unit(t)
    r = np.asarray(ref, float)
    r = r - t * float(np.dot(r, t))
    n = np.linalg.norm(r)
    if n < 1e-6:
        axis = np.array([0.0, 0.0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        r = np.cross(t, axis)
        n = np.linalg.norm(r)
    return r / (n + 1e-12)


def _rotate(v, axis, ang):
    axis = _unit(axis)
    c, s = np.cos(ang), np.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * float(np.dot(axis, v)) * (1 - c)


def _fillet_tangent(d0, d1, fillet, seg_len):
    beta = np.arccos(float(np.clip(np.dot(d0, d1), -1.0, 1.0)))
    if beta < 1e-6 or np.pi - beta < 1e-6:
        return 0.0
    t = fillet * np.tan((np.pi - beta) / 2.0)
    return float(min(t, 0.45 * seg_len))


def _arc_points(pa, pb, pc, fillet, n_arc, ref):
    d0, d1 = _dir(pa, pb), _dir(pb, pc)
    beta = np.arccos(float(np.clip(np.dot(d0, d1), -1.0, 1.0)))
    if beta < 1e-6 or np.pi - beta < 1e-6:
        return []
    t = fillet * np.tan((np.pi - beta) / 2.0)
    A = np.asarray(pb, float) - d0 * t
    B = np.asarray(pb, float) + d1 * t
    u = d1 - d0 * float(np.dot(d1, d0))
    u = _unit(u) if np.linalg.norm(u) > 1e-9 else _perpendicular(d0, ref)
    C = A + u * fillet
    r0, r1 = A - C, B - C
    axis = np.cross(d0, d1)
    if np.linalg.norm(axis) < 1e-9:
        return []
    ang = np.arccos(float(np.clip(np.dot(_unit(r0), _unit(r1)), -1.0, 1.0)))
    out = []
    for k in range(1, n_arc):
        a = ang * k / float(n_arc)
        radial = _rotate(_unit(r0), axis, a)
        p = C + radial * fillet
        tang = _unit(np.cross(_unit(axis), radial))
        if float(np.dot(tang, d1)) < 0:
            tang = -tang
        out.append((p, tang))
    return out


def _path(pts, fillet, n_arc, n_arm):
    P = [np.asarray(p, float) for p in pts]
    segs = [(P[i], P[i + 1]) for i in range(len(P) - 1)]
    dirs = [_dir(a, b) for a, b in segs]
    lens = [float(np.linalg.norm(b - a)) for a, b in segs]
    t_in = [0.0] * len(segs)
    t_out = [0.0] * len(segs)
    for i in range(len(segs)):
        if i > 0:
            t_in[i] = _fillet_tangent(dirs[i - 1], dirs[i], fillet, lens[i])
        if i < len(segs) - 1:
            t_out[i] = _fillet_tangent(dirs[i], dirs[i + 1], fillet, lens[i])
    out_p, out_t = [], []
    for i, (a, b) in enumerate(segs):
        A = a + dirs[i] * t_in[i]
        B = b - dirs[i] * t_out[i]
        for k in range(n_arm + 1):
            f = k / float(n_arm)
            out_p.append(A + (B - A) * f)
            out_t.append(dirs[i])
        if i < len(segs) - 1:
            for q, dq in _arc_points(P[i], P[i + 1], P[i + 2], fillet, n_arc, dirs[i]):
                out_p.append(q)
                out_t.append(dq)
    keep_p, keep_t = [out_p[0]], [out_t[0]]
    for q, dq in zip(out_p[1:], out_t[1:]):
        if np.linalg.norm(q - keep_p[-1]) > 1e-9:
            keep_p.append(q)
            keep_t.append(dq)
    return np.array(keep_p), np.array(keep_t)


def _rings(path_p, path_t, radius, n_ring, cap_rings):
    verts, ring_idx = [], []
    ref = _perpendicular(path_t[0], np.array([0.0, 0.0, 1.0]))

    def add_ring(center, tang, r_k):
        nonlocal ref
        t = _unit(tang)
        e1 = _perpendicular(t, ref)
        ref = e1
        e2 = np.cross(t, e1)
        idx = []
        for j in range(n_ring):
            a = 2 * np.pi * j / n_ring
            verts.append(center + r_k * (np.cos(a) * e1 + np.sin(a) * e2))
            idx.append(len(verts) - 1)
        ring_idx.append(idx)

    t0 = _unit(path_t[0])
    for k in range(cap_rings - 1, 0, -1):
        u = (np.pi / 2.0) * k / cap_rings
        add_ring(path_p[0] - t0 * (radius * np.sin(u)), t0, radius * np.cos(u))
    pole0 = len(verts)
    verts.append(path_p[0] - t0 * radius)

    for p, t in zip(path_p, path_t):
        add_ring(p, t, radius)

    t1 = _unit(path_t[-1])
    for k in range(1, cap_rings):
        u = (np.pi / 2.0) * k / cap_rings
        add_ring(path_p[-1] + t1 * (radius * np.sin(u)), t1, radius * np.cos(u))
    pole1 = len(verts)
    verts.append(path_p[-1] + t1 * radius)
    return np.array(verts, dtype=float), ring_idx, pole0, pole1


def _triangulate(ring_idx, pole0, pole1):
    tris = []
    n = len(ring_idx[0])
    for a, b in zip(ring_idx[:-1], ring_idx[1:]):
        for j in range(n):
            j2 = (j + 1) % n
            tris.append((a[j], b[j], b[j2]))
            tris.append((a[j], b[j2], a[j2]))
    for j in range(n):
        j2 = (j + 1) % n
        tris.append((pole0, ring_idx[0][j2], ring_idx[0][j]))
        tris.append((pole1, ring_idx[-1][j], ring_idx[-1][j2]))
    return np.array(tris, dtype=np.int64)


def params(long=True, **over):
    p = dict(ROD)
    if not long:
        p.update(SHORT_ARM_OVERRIDE)
    p.update({k: v for k, v in over.items() if k in p})
    return p


def rod(long=True, **over):
    p = params(long, **over)
    L1, L2, r = float(p['arm1']), float(p['arm2']), float(p['radius'])
    jz = float(p['joint_z'])
    e1, e2 = np.radians(float(p['elev1'])), np.radians(float(p['elev2']))
    a1, a2 = np.radians(float(p['azim1'])), np.radians(float(p['azim2']))
    joint = np.array([0.0, 0.0, jz])
    d1 = np.array([np.cos(e1) * np.cos(a1), np.cos(e1) * np.sin(a1), np.sin(e1)])
    d2 = np.array([np.cos(e2) * np.cos(a2), np.cos(e2) * np.sin(a2), np.sin(e2)])
    pts = [joint + d2 * L2, joint, joint + d1 * L1]
    path_p, path_t = _path(pts, float(p['fillet']), int(p['n_arc']), int(p['n_arm']))
    verts, ring_idx, pole0, pole1 = _rings(path_p, path_t, r, int(p['n_ring']), int(p['cap_rings']))
    m = Mesh(verts, _triangulate(ring_idx, pole0, pole1), 'rod_long' if long else 'rod_short')
    return m.orient_outward()


def describe(long=True):
    p = params(long)
    return (
        'Built-in bent rod (%s): arm1 %.2f@%.0f deg, arm2 %.2f@%.0f deg, r=%.3f, joint_z=%.2f'
        % ('long' if long else 'short', p['arm1'], p['elev1'],
           p['arm2'], p['elev2'], p['radius'], p['joint_z'])
    )


ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')


def asset_path(long=True):
    return os.path.join(ASSET_DIR, 'rod_long.obj' if long else 'rod_short.obj')


def save_assets(out_dir=None, **over):
    from .mesh import save_obj
    d = out_dir or ASSET_DIR
    os.makedirs(d, exist_ok=True)
    out = {}
    for long, name in ((True, 'rod_long'), (False, 'rod_short')):
        m = rod(long, **over)
        p = os.path.join(d, name + '.obj')
        pp = params(long)
        hdr = (
            'CastSpin builtin rod_%s | arm1 %.4f arm2 %.4f radius %.4f '
            'joint_z %.4f | z up, rotation axis = z'
            % ('long' if long else 'short', pp['arm1'], pp['arm2'],
               pp['radius'], pp['joint_z'])
        )
        save_obj(m, p, header=hdr)
        out[name] = p
    return out


def load_asset(long=True):
    from .mesh import load
    p = asset_path(long)
    if os.path.isfile(p):
        return load(p)
    return rod(long)


def recipe(long=True, obj_size=1.0, **over):
    m = rod(long, **over)
    lo, hi = m.bounds()
    s = float(obj_size) / max(1e-12, float((hi - lo).max()))
    return dict(
        pivot='keep',
        up_axis='z',
        obj_size=float(obj_size),
        lift=0.0,
        off_x=0.0,
        off_y=0.0,
        init_offset=0.0,
        fov_deg=SCENE['fov_deg'],
        cam_elev_deg=SCENE['elev_deg'],
        cam_azim_deg=SCENE['azim_deg'],
        cam_dist=SCENE['dist'] * s,
        cam_target_z=(-float(lo[2])) * s,
    )


def mesh_and_recipe(long=True, **over):
    return rod(long), recipe(long, **over)
