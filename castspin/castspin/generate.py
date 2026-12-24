# -*- coding: utf-8 -*-
"""castspin.generate — Batch 360-frame stimulus export from any 3D mesh or built-in model."""
from __future__ import annotations

import json
import os

import numpy as np

from . import render3d
from .render3d import BG_GRAY
from .mesh import Mesh, load

DEFAULTS = dict(
    frames=360,
    res=540,
    init_offset=45.0,
    fov_deg=39.6,
    cam_elev_deg=47.7,
    cam_azim_deg=0.0,
    fill=0.38,
    light_elev_deg=48.0,
    light_azim_deg=dict(LL=-132.5, RL=132.5),
    up_axis='z',
    lift=0.5,
    obj_size=1.0,
    pivot='volume',
    off_x=0.0,
    off_y=0.0,
    attached='none',
    follow=False,
    ambient=0.22,
    ss=2,
    penumbra_px=1.2,
    grid=False,
    grid_gap=0.25,
    grid_extent=6.0,
)


def make_camera(mesh: Mesh, p):
    if p.get('cam_dist'):
        d = float(p['cam_dist'])
    else:
        d = render3d.fit_distance(mesh, p['fov_deg'], p['res'], p['fill'])
    if p.get('cam_target_z') is not None:
        tz = float(p['cam_target_z'])
    elif p.get('follow'):
        lo, hi = mesh.bounds()
        tz = float((lo[2] + hi[2]) / 2.0)
    else:
        tz = 0.0
    return render3d.Camera.from_orbit(
        d, p['cam_elev_deg'], p['cam_azim_deg'],
        target=(0, 0, tz), fov_deg=p['fov_deg'], res=p['res'],
    )


def orbit_wobble(mesh_src, p: dict, n=36) -> dict:
    """Mean 2D centroid orbit radius (px) across 36 yaw angles for three pivot modes."""
    out = {}
    for mode in ('bbox', 'mean', 'volume'):
        q = dict(p, pivot=mode)
        m, _ = prepare(mesh_src, q)
        cam = make_camera(m, q)
        cs = []
        for k in range(n):
            cov = render3d.silhouette(m.rotate_z(360.0 * k / n), cam, 1)
            ys, xs = np.nonzero(cov > 0.5)
            if len(xs):
                cs.append((xs.mean(), ys.mean()))
        if not cs:
            out[mode] = float('nan')
            continue
        c = np.array(cs)
        out[mode] = round(float(np.hypot(c[:, 0] - c[:, 0].mean(), c[:, 1] - c[:, 1].mean()).mean()), 3)
    out['best'] = min(('bbox', 'mean', 'volume'), key=lambda k: out[k])
    return out


def place(m: Mesh, p: dict) -> Mesh:
    """Apply up-axis rotation, pivot recentering, scaling, ground lift, and XY nudge."""
    m = m.orient_up(p.get('up_axis', 'z'))
    m = m.recenter(p.get('pivot', 'volume'))
    if p.get('obj_size'):
        lo, hi = m.bounds()
        ext = hi - lo
        m = Mesh(m.verts * (p['obj_size'] / max(1e-12, float(ext.max()))), m.tris.copy(), m.name)
    m = m.drop_to(p['lift'])
    if p.get('off_x') or p.get('off_y'):
        m = m.translate(dx=p.get('off_x', 0.0), dy=p.get('off_y', 0.0))
    return m


def _as_mesh(src):
    if isinstance(src, Mesh):
        return src, (src.name or 'in-memory')
    return load(src), os.path.abspath(src)


def prepare(src, p: dict):
    m, _ = _as_mesh(src)
    issues = m.issues()
    if p.get('pivot') == 'auto':
        p = dict(p, pivot=orbit_wobble(src, dict(p, pivot='bbox'))['best'])
    return place(m, p), issues


def generate(src, out_dir: str, frames=None, res=None,
             lights=('LL', 'RL'), progress=None, **over):
    """Export a complete multi-layer RGBA sprite library and render_params.json."""
    p = dict(DEFAULTS)
    p.update(over)
    if frames:
        p['frames'] = int(frames)
    if res:
        p['res'] = int(res)

    mesh, issues = prepare(src, p)
    source = (src.name or 'in-memory') if isinstance(src, Mesh) else os.path.abspath(src)
    cam = make_camera(mesh, p)
    os.makedirs(os.path.join(out_dir, 'object'), exist_ok=True)
    if p.get('grid'):
        os.makedirs(os.path.join(out_dir, 'bg'), exist_ok=True)
        render3d.ground_grid(
            cam, gap=p['grid_gap'], extent=p['grid_extent'], bg=BG_GRAY
        ).save(os.path.join(out_dir, 'bg', '0001.png'))
    for lt in lights:
        os.makedirs(os.path.join(out_dir, 'shadow', lt), exist_ok=True)
    per_light_obj = (p['attached'] != 'none' and len(lights) > 1)
    if per_light_obj:
        for lt in lights:
            os.makedirs(os.path.join(out_dir, 'object_' + lt), exist_ok=True)

    n = p['frames']
    lt_vecs = {
        lt: render3d.light_vector(p['light_elev_deg'], p['light_azim_deg'][lt])
        for lt in lights
    }
    for i in range(1, n + 1):
        yaw = p['init_offset'] + (i - 1) * 360.0 / max(1, n - 1)
        m = mesh.rotate_z(yaw)
        if per_light_obj:
            for idx_lt, lt in enumerate(lights):
                lum, cover = render3d.object_layer(
                    m, cam, attached=p['attached'], light=lt_vecs[lt],
                    ambient=p['ambient'], ss=p['ss'],
                )
                img_obj = render3d.rgba_from_cover(cover, render3d.OBJ_RGB, lum)
                img_obj.save(os.path.join(out_dir, 'object_' + lt, '%04d.png' % i))
                if idx_lt == 0:
                    img_obj.save(os.path.join(out_dir, 'object', '%04d.png' % i))
        else:
            lum, cover = render3d.object_layer(
                m, cam, attached=p['attached'], light=lt_vecs[lights[0]],
                ambient=p['ambient'], ss=p['ss'],
            )
            render3d.rgba_from_cover(
                cover, render3d.OBJ_RGB, None if p['attached'] == 'none' else lum
            ).save(os.path.join(out_dir, 'object', '%04d.png' % i))
        for lt in lights:
            shd = render3d.ground_shadow(
                m, cam, lt_vecs[lt], ground_z=0.0,
                ss=p['ss'], penumbra_px=p['penumbra_px'],
            )
            render3d.rgba_from_cover(shd, render3d.SHD_RGB).save(
                os.path.join(out_dir, 'shadow', lt, '%04d.png' % i)
            )
        if progress and (i % 30 == 0 or i == n):
            progress(i, n)

    meta = dict(
        source=source,
        mesh=dict(
            verts=mesh.n_verts,
            tris=mesh.n_tris,
            issues=issues,
            bbox=[
                [round(v, 6) for v in mesh.bounds()[0]],
                [round(v, 6) for v in mesh.bounds()[1]],
            ],
        ),
        params=p,
        lights=list(lights),
        angle_law='theta(f) = init_offset + (f-1)*360/(frames-1)',
    )
    if per_light_obj:
        meta['object_layers'] = {lt: 'object_' + lt for lt in lights}
    with open(os.path.join(out_dir, 'render_params.json'), 'w', encoding='utf-8') as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2, default=str)
    return meta


def preview(src, out_png: str, n=12, res=540, **over):
    """Render a quick multi-angle contact sheet (default 12 yaw angles)."""
    p = dict(DEFAULTS)
    p.update(over)
    p['res'] = int(res)
    mesh, issues = prepare(src, p)
    cam = make_camera(mesh, p)
    lt = render3d.light_vector(p['light_elev_deg'], p['light_azim_deg']['LL'])
    grid = (
        render3d.ground_grid(cam, gap=p['grid_gap'], extent=p['grid_extent'], bg=BG_GRAY)
        if p.get('grid') else None
    )

    tiles = []
    for k in range(n):
        yaw = 360.0 * k / n
        m = mesh.rotate_z(yaw)
        obj, shd = render3d.render_frame(
            m, 0.0, cam, lt, ss=p['ss'], penumbra_px=p['penumbra_px'], attached=p['attached']
        )
        tiles.append(render3d.compose_preview(obj, shd, grid=grid).resize((res, res), 1))
    cols = min(n, 6)
    rows = (n + cols - 1) // cols
    from PIL import Image
    sheet = Image.new('RGB', (cols * res, rows * res), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * res, (i // cols) * res))
    sheet.save(out_png)
    return out_png, issues
