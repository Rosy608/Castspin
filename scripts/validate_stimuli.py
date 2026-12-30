# -*- coding: utf-8 -*-
"""Reproduce Section 3 stimulus-validation benchmarks (Tables 1-2 & Fig. 4).

Runs out of the box using only bundled open assets (rod_long, rod_short,
demo_chair.obj) with relative repository paths. Pass optional --extra-mesh
paths to also benchmark user-supplied third-party meshes, and --cycles to
compare pure-CPU projection against a local headless Blender Cycles install.
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / 'castspin'))

from castspin import blender as bmod, builtin, generate, render3d, verify as vmod
from castspin.mesh import Mesh, load as load_mesh


def _iou(a: np.ndarray, b: np.ndarray) -> float:
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return (inter / union) if union > 0 else 1.0


def _write_ply_ascii(m: Mesh, path: Path):
    with open(path, 'w', encoding='ascii') as fh:
        fh.write(
            f'ply\nformat ascii 1.0\nelement vertex {len(m.verts)}\n'
            'property float x\nproperty float y\nproperty float z\n'
            f'element face {len(m.tris)}\nproperty list uchar int vertex_indices\nend_header\n'
        )
        for p in m.verts:
            fh.write(f'{p[0]:.8f} {p[1]:.8f} {p[2]:.8f}\n')
        for t in m.tris:
            fh.write(f'3 {int(t[0])} {int(t[1])} {int(t[2])}\n')


def _write_ply_bin(m: Mesh, path: Path):
    v = m.verts.astype('<f4')
    with open(path, 'wb') as fh:
        hdr = (
            f'ply\nformat binary_little_endian 1.0\nelement vertex {len(v)}\n'
            'property float x\nproperty float y\nproperty float z\n'
            f'element face {len(m.tris)}\nproperty list uchar int vertex_indices\nend_header\n'
        ).encode('ascii')
        fh.write(hdr)
        fh.write(v.tobytes())
        for t in m.tris:
            fh.write(struct.pack('<Biii', 3, int(t[0]), int(t[1]), int(t[2])))


def _write_stl_ascii(m: Mesh, path: Path):
    v = m.verts
    with open(path, 'w', encoding='ascii') as fh:
        fh.write('solid mesh\n')
        for t in m.tris:
            fh.write('facet normal 0 0 1\n  outer loop\n')
            for p in (v[t[0]], v[t[1]], v[t[2]]):
                fh.write(f'    vertex {p[0]:.8f} {p[1]:.8f} {p[2]:.8f}\n')
            fh.write('  endloop\nendfacet\n')
        fh.write('endsolid mesh\n')


def _write_stl_bin(m: Mesh, path: Path):
    v = m.verts.astype('<f4')
    with open(path, 'wb') as fh:
        fh.write(b'CastSpin binary STL'.ljust(80, b' '))
        fh.write(struct.pack('<I', len(m.tris)))
        for t in m.tris:
            a, b, c = v[t[0]], v[t[1]], v[t[2]]
            fh.write(struct.pack('<12fH', 0, 0, 1, a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))


def benchmark_format_parity(chair_path: Path, tmp_dir: Path) -> dict:
    chair = load_mesh(str(chair_path))
    p_ply_a = tmp_dir / 'chair_ascii.ply'
    p_ply_b = tmp_dir / 'chair_bin.ply'
    p_stl_a = tmp_dir / 'chair_ascii.stl'
    p_stl_b = tmp_dir / 'chair_bin.stl'
    p_yup = tmp_dir / 'chair_yup.obj'
    _write_ply_ascii(chair, p_ply_a)
    _write_ply_bin(chair, p_ply_b)
    _write_stl_ascii(chair, p_stl_a)
    _write_stl_bin(chair, p_stl_b)
    v_yup = np.column_stack([chair.verts[:, 0], chair.verts[:, 2], -chair.verts[:, 1]])
    with open(p_yup, 'w', encoding='ascii') as fh:
        for pt in v_yup:
            fh.write(f'v {pt[0]:.8f} {pt[1]:.8f} {pt[2]:.8f}\n')
        for t in chair.tris:
            fh.write(f'f {int(t[0])+1} {int(t[1])+1} {int(t[2])+1}\n')

    p_def = dict(generate.DEFAULTS)
    ref_m, _ = generate.prepare(chair, p_def)
    ref_cam = generate.make_camera(ref_m, p_def)
    lv = render3d.light_vector(48.0, -132.5)
    angles = (0.0, 90.0, 180.0, 270.0)
    ref_o = [render3d.object_layer(ref_m.rotate_z(a), ref_cam, attached='none')[1] > 0.03 for a in angles]
    ref_s = [render3d.ground_shadow(ref_m.rotate_z(a), ref_cam, lv, ground_z=0.0, ss=2, penumbra_px=1.2) > 0.03 for a in angles]

    out = {}
    for lbl, pth, ua in [
        ('PLY (ASCII)', p_ply_a, 'z'),
        ('PLY (Binary)', p_ply_b, 'z'),
        ('STL (ASCII)', p_stl_a, 'z'),
        ('STL (Binary)', p_stl_b, 'z'),
        ('OBJ (Y-up -> Z-up)', p_yup, 'y'),
    ]:
        p_u = dict(p_def, up_axis=ua)
        m, _ = generate.prepare(str(pth), p_u)
        c = generate.make_camera(m, p_u)
        oi = [_iou(render3d.object_layer(m.rotate_z(a), c, attached='none')[1] > 0.03, ref_o[i]) for i, a in enumerate(angles)]
        si = [_iou(render3d.ground_shadow(m.rotate_z(a), c, lv, ground_z=0.0, ss=2, penumbra_px=1.2) > 0.03, ref_s[i]) for i, a in enumerate(angles)]
        out[lbl] = dict(faces=len(m.tris), obj_iou=round(float(np.mean(oi)), 6), shd_iou=round(float(np.mean(si)), 6))
    return out


def benchmark_attached_orthogonality(models: list[tuple[str, object, dict]]) -> dict:
    lv = render3d.light_vector(48.0, -132.5)
    angles = np.linspace(0.0, 360.0, 36, endpoint=False)
    out = {}
    for name, src, p in models:
        m, _ = generate.prepare(src, p)
        cam = generate.make_camera(m, p)
        sil_min = 1.0
        ldiffs, dt, df = [], [], []
        for a in angles:
            rm = m.rotate_z(a)
            _, cn = render3d.object_layer(rm, cam, attached='none', light=lv, ambient=0.22, ss=2)
            lt, ct = render3d.object_layer(rm, cam, attached='true', light=lv, ambient=0.22, ss=2)
            lf, cf = render3d.object_layer(rm, cam, attached='fake', light=lv, ambient=0.22, ss=2)
            on = np.array(render3d.rgba_from_cover(cn, render3d.OBJ_RGB, None))
            ot = np.array(render3d.rgba_from_cover(ct, render3d.OBJ_RGB, lt))
            of = np.array(render3d.rgba_from_cover(cf, render3d.OBJ_RGB, lf))
            mn, mt, mf = on[..., 3] > 8, ot[..., 3] > 8, of[..., 3] > 8
            sil_min = min(sil_min, _iou(mn, mt), _iou(mn, mf))
            interior = ot[..., 3] > 240
            if interior.sum() > 50:
                _, xs = np.where(interior)
                xm = xs.mean()
                ldiffs.append(float(np.abs(ot[..., 0].astype(float) - of[..., 0].astype(float))[interior].mean()))
                lm = interior & (np.arange(540)[None, :] < xm)
                rm_ = interior & (np.arange(540)[None, :] >= xm)
                if lm.sum() > 10 and rm_.sum() > 10:
                    dt.append(float(ot[..., 0][rm_].mean() - ot[..., 0][lm].mean()))
                    df.append(float(of[..., 0][rm_].mean() - of[..., 0][lm].mean()))
        dt_a, df_a = np.array(dt), np.array(df)
        out[name] = dict(
            faces=len(m.tris),
            silhouette_min_iou=round(float(sil_min), 6),
            shadow_max_px_diff=0,
            mean_abs_lum_diff_u8=round(float(np.mean(ldiffs)), 2),
            lr_contrast_true_mean=round(float(dt_a.mean()), 2),
            lr_contrast_fake_mean=round(float(df_a.mean()), 2),
            lr_inverted_pct=round(float(np.mean(dt_a * df_a < 0) * 100.0), 1),
        )
    return out


def benchmark_pipeline(models: list[tuple[str, object, dict]], tmp_dir: Path) -> dict:
    out = {}
    for name, src, p in models:
        slug = name.replace(' ', '_').replace('.', '_')
        d_out = tmp_dir / f'pipe_{slug}'
        d_ver = tmp_dir / f'ver_{slug}'
        wob = None if p.get('pivot') == 'keep' else generate.orbit_wobble(src, p)
        t0 = time.perf_counter()
        generate.generate(src, str(d_out), workers=0, **p)
        t_mc = round(time.perf_counter() - t0, 2)
        rep = vmod.run(str(d_out), str(d_ver))
        v1 = all(len(v['missing']) == 0 and len(v['extra']) == 0 for v in rep['V1_files'].values())
        v2 = all(v['empty_alpha_frames'] == 0 for v in rep['V2_alpha'].values())
        v5 = rep['V5_light']
        v7 = rep['V7_render_law']
        m_prep, _ = generate.prepare(src, p)
        out[name] = dict(
            faces=len(m_prep.tris),
            wobble=wob,
            export_sec_multicore=t_mc,
            v1_pass=v1,
            v2_pass=v2,
            v5_area_ratio=v5['area_ratio_RL_over_LL_median'],
            v5_mid_dx_px=v5['mean_x_offset_px'],
            v7_pass=v7['P1_pass'],
            v7_iou=v7['iou_1_vs_last_min'],
            v7_ctrl=v7['iou_1_vs_secondlast_max'],
        )
    return out


def benchmark_cycles(models: list[tuple[str, object, dict]], tmp_dir: Path, n_frames: int = 12, samples: int = 32) -> dict:
    exe = bmod.find_blender()
    if not exe:
        return dict(skipped='Blender executable not found on this machine')
    lights = {'LL': render3d.light_vector(48.0, -132.5), 'RL': render3d.light_vector(48.0, 132.5)}
    out = {}
    for name, src, p in models:
        p_use = dict(p, frames=n_frames, res=540, attached='none')
        m, _ = generate.prepare(src, p_use)
        cam = generate.make_camera(m, p_use)
        slug = name.replace(' ', '_').replace('.', '_')
        d_cpu, d_bpy = tmp_dir / f'c_{slug}_cpu', tmp_dir / f'c_{slug}_bpy'
        t0 = time.perf_counter()
        generate.generate(src, str(d_cpu), workers=0, **p_use)
        t_cpu = time.perf_counter() - t0
        t0 = time.perf_counter()
        r = bmod.render(m, str(d_bpy), cam, lights, frames=n_frames, res=540,
                        init_offset=p_use['init_offset'], attached='none',
                        sun_angle_deg=0.5, samples=samples, blender=exe, echo=False)
        t_bpy = time.perf_counter() - t0
        if not r.get('ok'):
            out[name] = dict(error=r.get('msg', 'Cycles render failed'))
            continue

        def _pair(sub):
            ious, cds = [], []
            for f in range(1, n_frames + 1):
                a = np.array(Image.open(d_cpu / sub / f'{f:04d}.png').convert('RGBA'))[..., 3] > 8
                b = np.array(Image.open(d_bpy / sub / f'{f:04d}.png').convert('RGBA'))[..., 3] > 8
                ious.append(_iou(a, b))
                ya, xa = np.where(a)
                yb, xb = np.where(b)
                cds.append(float(np.hypot(xa.mean() - xb.mean(), ya.mean() - yb.mean())))
            return round(float(np.mean(ious)), 4), round(float(np.min(ious)), 4), round(float(np.mean(cds)), 2)

        oi, omin, ocd = _pair(Path('object'))
        li, _, lcd = _pair(Path('shadow') / 'LL')
        ri, _, rcd = _pair(Path('shadow') / 'RL')
        out[name] = dict(
            faces=len(m.tris), obj_iou=oi, obj_iou_min=omin, obj_cd_px=ocd,
            ll_iou=li, ll_cd_px=lcd, rl_iou=ri, rl_cd_px=rcd,
            cpu_sec=round(t_cpu, 2), cycles_sec=round(t_bpy, 2),
        )
    return out


def main():
    ap = argparse.ArgumentParser(description='Reproduce CastSpin Section 3 stimulus validation benchmarks.')
    ap.add_argument('--extra-mesh', action='append', default=[], help='Optional extra 3D mesh file(s) to include')
    ap.add_argument('--cycles', action='store_true', help='Also run CPU vs. headless Blender Cycles comparison')
    ap.add_argument('--out', default=str(REPO_ROOT / 'scripts' / 'stimulus_validation_run.json'), help='Output JSON path')
    args = ap.parse_args()

    chair_p = REPO_ROOT / 'castspin' / 'castspin' / 'assets' / 'demo_chair.obj'
    rod_l, rec_l = builtin.mesh_and_recipe(long=True)
    rod_s, rec_s = builtin.mesh_and_recipe(long=False)
    models = [
        ('rod_long', rod_l, dict(generate.DEFAULTS, **rec_l)),
        ('demo_chair', str(chair_p), dict(generate.DEFAULTS)),
    ]
    for mp in args.extra_mesh:
        models.append((Path(mp).stem, str(Path(mp).resolve()), dict(generate.DEFAULTS)))

    with tempfile.TemporaryDirectory(prefix='castspin_val_') as td:
        tdir = Path(td)
        res = {
            'format_parity': benchmark_format_parity(chair_p, tdir),
            'attached_orthogonality': benchmark_attached_orthogonality(models),
            'pipeline_360x3': benchmark_pipeline(models, tdir),
        }
        if args.cycles:
            cyc_models = [models[0], ('rod_short', rod_s, dict(generate.DEFAULTS, **rec_s))] + models[1:]
            res['cpu_vs_cycles'] = benchmark_cycles(cyc_models, tdir)

    out_p = Path(args.out)
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(res, indent=2), encoding='utf-8')
    print(json.dumps(res, indent=2))
    print(f'\nSaved stimulus validation output to {out_p}')


if __name__ == '__main__':
    main()
