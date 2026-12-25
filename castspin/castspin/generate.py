# -*- coding: utf-8 -*-
"""castspin.generate — Batch 360-frame stimulus export from any 3D mesh or built-in model."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
import json
import os

import numpy as np

from . import compose as comp_mod, render3d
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


def _render_single_frame_task(task):
    """Top-level picklable worker rendering one frame index across object/shadow/composite layers."""
    (i, n, verts, tris, cam_args, lt_vecs, lights, out_dir, p,
     per_light_obj, export_composite, delta_f, bg_rgb, grid_path) = task
    mesh = Mesh(verts, tris)
    cam = render3d.Camera(*cam_args)
    yaw = p['init_offset'] + (i - 1) * 360.0 / max(1, n - 1)
    m = mesh.rotate_z(yaw)

    grid_img = None
    if export_composite and grid_path and os.path.isfile(grid_path):
        from PIL import Image
        with Image.open(grid_path) as gim:
            grid_img = gim.convert('RGB')

    obj_imgs = {}
    if per_light_obj:
        for idx_lt, lt in enumerate(lights):
            lum, cover = render3d.object_layer(
                m, cam, attached=p['attached'], light=lt_vecs[lt],
                ambient=p['ambient'], ss=p['ss'],
            )
            img_obj = render3d.rgba_from_cover(cover, render3d.OBJ_RGB, lum)
            img_obj.save(os.path.join(out_dir, 'object_' + lt, '%04d.png' % i))
            obj_imgs[lt] = img_obj
            if idx_lt == 0:
                img_obj.save(os.path.join(out_dir, 'object', '%04d.png' % i))
    else:
        lum, cover = render3d.object_layer(
            m, cam, attached=p['attached'], light=lt_vecs[lights[0]],
            ambient=p['ambient'], ss=p['ss'],
        )
        img_obj = render3d.rgba_from_cover(
            cover, render3d.OBJ_RGB, None if p['attached'] == 'none' else lum
        )
        img_obj.save(os.path.join(out_dir, 'object', '%04d.png' % i))
        for lt in lights:
            obj_imgs[lt] = img_obj

    m_shd_comp = m if delta_f == 0.0 else mesh.rotate_z(yaw - delta_f)
    for lt in lights:
        shd = render3d.ground_shadow(
            m, cam, lt_vecs[lt], ground_z=0.0,
            ss=p['ss'], penumbra_px=p['penumbra_px'],
        )
        shd_img = render3d.rgba_from_cover(shd, render3d.SHD_RGB)
        shd_img.save(os.path.join(out_dir, 'shadow', lt, '%04d.png' % i))
        if export_composite:
            if delta_f == 0.0:
                shd_for_comp = shd_img
            else:
                shd_c = render3d.ground_shadow(
                    m_shd_comp, cam, lt_vecs[lt], ground_z=0.0,
                    ss=p['ss'], penumbra_px=p['penumbra_px'],
                )
                shd_for_comp = render3d.rgba_from_cover(shd_c, render3d.SHD_RGB)
            comp = render3d.compose_preview(
                obj_imgs[lt], shd_for_comp, bg=bg_rgb, grid=grid_img
            )
            comp.save(os.path.join(out_dir, 'composite', lt, '%04d.png' % i))
    return i


def generate(src, out_dir: str, frames=None, res=None,
             lights=('LL', 'RL'), progress=None,
             frame_start: int = 1, frame_end: int | None = None,
             export_composite: bool = False, delta_deg: int = 0,
             bg=BG_GRAY, export_gif: bool = False, gif_fps: int = 30,
             workers: int = 1, cancel_event=None, **over):
    """Export a complete or partial multi-layer RGBA sprite library and render_params.json."""
    p = dict(DEFAULTS)
    p.update(over)
    if frames:
        p['frames'] = int(frames)
    if res:
        p['res'] = int(res)
    bg_rgb = comp_mod.parse_bg(bg)
    if export_gif:
        export_composite = True

    n = int(p['frames'])
    f_start = max(1, min(n, int(frame_start)))
    f_end = n if frame_end is None else max(1, min(n, int(frame_end)))
    if f_start > f_end:
        raise ValueError('frame_start (%d) must be <= frame_end (%d)' % (f_start, f_end))
    total = f_end - f_start + 1

    mesh, issues = prepare(src, p)
    source = (src.name or 'in-memory') if isinstance(src, Mesh) else os.path.abspath(src)
    cam = make_camera(mesh, p)
    os.makedirs(os.path.join(out_dir, 'object'), exist_ok=True)
    grid_img = None
    grid_path = None
    if p.get('grid'):
        os.makedirs(os.path.join(out_dir, 'bg'), exist_ok=True)
        grid_img = render3d.ground_grid(
            cam, gap=p['grid_gap'], extent=p['grid_extent'], bg=bg_rgb
        )
        grid_path = os.path.join(out_dir, 'bg', '0001.png')
        grid_img.save(grid_path)
    for lt in lights:
        os.makedirs(os.path.join(out_dir, 'shadow', lt), exist_ok=True)
        if export_composite:
            os.makedirs(os.path.join(out_dir, 'composite', lt), exist_ok=True)
    per_light_obj = (p['attached'] != 'none' and len(lights) > 1)
    if per_light_obj:
        for lt in lights:
            os.makedirs(os.path.join(out_dir, 'object_' + lt), exist_ok=True)

    lt_vecs = {
        lt: render3d.light_vector(p['light_elev_deg'], p['light_azim_deg'][lt])
        for lt in lights
    }
    prog_step = 1 if total <= 60 else 5
    delta_f = float(delta_deg)

    if workers == 0:
        n_workers = min(8, os.cpu_count() or 1) if total >= 16 else 1
    else:
        n_workers = max(1, int(workers))
    if total < 8:
        n_workers = 1

    cancelled = False
    if n_workers > 1:
        cam_args = (cam.pos, cam.target, cam.fov, cam.res)
        tasks = [
            (i, n, mesh.verts, mesh.tris, cam_args, lt_vecs, list(lights),
             out_dir, p, per_light_obj, export_composite, delta_f, bg_rgb, grid_path)
            for i in range(f_start, f_end + 1)
        ]
        done = 0
        with ProcessPoolExecutor(max_workers=n_workers) as pool:
            futs = [pool.submit(_render_single_frame_task, t) for t in tasks]
            for fut in as_completed(futs):
                if cancel_event is not None and cancel_event.is_set():
                    cancelled = True
                    for pending in futs:
                        pending.cancel()
                    break
                fut.result()
                done += 1
                if progress and (done == 1 or done % prog_step == 0 or done == total):
                    progress(done, total)
    else:
        for idx, i in enumerate(range(f_start, f_end + 1), 1):
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                break
            yaw = p['init_offset'] + (i - 1) * 360.0 / max(1, n - 1)
            m = mesh.rotate_z(yaw)
            obj_imgs = {}
            if per_light_obj:
                for idx_lt, lt in enumerate(lights):
                    lum, cover = render3d.object_layer(
                        m, cam, attached=p['attached'], light=lt_vecs[lt],
                        ambient=p['ambient'], ss=p['ss'],
                    )
                    img_obj = render3d.rgba_from_cover(cover, render3d.OBJ_RGB, lum)
                    img_obj.save(os.path.join(out_dir, 'object_' + lt, '%04d.png' % i))
                    obj_imgs[lt] = img_obj
                    if idx_lt == 0:
                        img_obj.save(os.path.join(out_dir, 'object', '%04d.png' % i))
            else:
                lum, cover = render3d.object_layer(
                    m, cam, attached=p['attached'], light=lt_vecs[lights[0]],
                    ambient=p['ambient'], ss=p['ss'],
                )
                img_obj = render3d.rgba_from_cover(
                    cover, render3d.OBJ_RGB, None if p['attached'] == 'none' else lum
                )
                img_obj.save(os.path.join(out_dir, 'object', '%04d.png' % i))
                for lt in lights:
                    obj_imgs[lt] = img_obj

            m_shd_comp = m if delta_f == 0.0 else mesh.rotate_z(yaw - delta_f)
            for lt in lights:
                shd = render3d.ground_shadow(
                    m, cam, lt_vecs[lt], ground_z=0.0,
                    ss=p['ss'], penumbra_px=p['penumbra_px'],
                )
                shd_img = render3d.rgba_from_cover(shd, render3d.SHD_RGB)
                shd_img.save(os.path.join(out_dir, 'shadow', lt, '%04d.png' % i))
                if export_composite:
                    if delta_f == 0.0:
                        shd_for_comp = shd_img
                    else:
                        shd_c = render3d.ground_shadow(
                            m_shd_comp, cam, lt_vecs[lt], ground_z=0.0,
                            ss=p['ss'], penumbra_px=p['penumbra_px'],
                        )
                        shd_for_comp = render3d.rgba_from_cover(shd_c, render3d.SHD_RGB)
                    comp = render3d.compose_preview(
                        obj_imgs[lt], shd_for_comp, bg=bg_rgb, grid=grid_img
                    )
                    comp.save(os.path.join(out_dir, 'composite', lt, '%04d.png' % i))
            if progress and (idx == 1 or idx % prog_step == 0 or idx == total):
                progress(idx, total)

    if cancelled:
        return dict(cancelled=True, mesh=dict(verts=mesh.n_verts, tris=mesh.n_tris))

    gifs = {}
    if export_gif and total >= 2:
        for lt in lights:
            gif_p = os.path.join(out_dir, 'preview_%s.gif' % lt)
            n_g = comp_mod.save_gif_from_dir(
                os.path.join(out_dir, 'composite', lt), gif_p, fps=gif_fps
            )
            if n_g:
                gifs[lt] = os.path.basename(gif_p)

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
    if f_start != 1 or f_end != n:
        meta['frame_range'] = [f_start, f_end]
    if export_composite:
        meta['composite'] = dict(
            delta_deg=int(round(delta_f)),
            bg=list(bg_rgb),
            layers={lt: 'composite/' + lt for lt in lights},
        )
    if gifs:
        meta['gifs'] = gifs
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
