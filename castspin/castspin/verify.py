# -*- coding: utf-8 -*-
"""castspin.verify — Sprite-library self-verification suite (V1-V7) and inverse light solver.

Seven verification checks operating directly on exported RGBA sprite sequences:
  V1 File integrity           Frame indices 1..N continuous, no missing or out-of-range frames
  V2 Alpha integrity          No empty frames, uniform resolution and RGBA mode
  V3 Frame-angle consistency  First-harmonic elliptical centroid trajectory + ring k-NN continuity
  V4 Long/short subset check  Optional object_nocap subset of object with stable area ratio
  V5 Dual-illuminant symmetry LL/RL shadow area equality and bilateral centroid symmetry
  V6 Auxiliary UI assets      Optional Pic/ mask and instruction assets inventory
  V7 Endpoint render law      Frame 1 vs. Frame N coincidence (360/(N-1) deg/frame)

Also provides `solve_light()` for coarse-to-fine inverse estimation of directional
illuminant (elevation, azimuth) from an existing shadow sprite sequence.
"""
from __future__ import annotations

import csv
import json
import os

import numpy as np
from PIL import Image

from . import core
from .render_meta import predicted_duplicate_pairs


def _detect_n_frames(stim_root: str, sets: dict[str, str]) -> int:
    """Detect expected frame count from render_params.json or layer PNG counts."""
    rp = os.path.join(stim_root, 'render_params.json')
    if os.path.isfile(rp):
        try:
            with open(rp, encoding='utf-8') as fh:
                meta = json.load(fh)
            n = int(meta.get('params', {}).get('frames', 0))
            if n >= 2:
                return n
        except Exception:
            pass
    counts = []
    for d in sets.values():
        nums = [
            int(os.path.splitext(f)[0])
            for f in os.listdir(d)
            if f.lower().endswith('.png') and os.path.splitext(f)[0].isdigit()
        ]
        if nums:
            counts.append(max(nums))
    if counts:
        return max(counts)
    return core.N_FRAMES


def _moments(mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    if len(xs) < 10:
        return None
    x = xs.astype(float)
    y = ys.astype(float)
    cx, cy = x.mean(), y.mean()
    dx, dy = x - cx, y - cy
    m20, m02, m11 = (dx * dx).mean(), (dy * dy).mean(), (dx * dy).mean()
    beta = 0.5 * np.degrees(np.arctan2(2 * m11, m20 - m02))
    lam = np.sqrt(0.5 * ((m20 - m02) ** 2 + 4 * m11 ** 2))
    mean_r = 0.5 * (m20 + m02)
    return cx, cy, float(beta) % 180.0, float(lam / max(1e-9, mean_r))


def _mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else float('nan')


def v3_frame_angle(sets: dict, n_frames: int = core.N_FRAMES, step: int = 1) -> dict:
    """Verify angular consistency of an oblique 3D axial-rotation sequence.

    Because sprites represent oblique 3D projections, naive 2D in-plane rotation
    of Frame 1 fails due to foreshortening. Instead, we test two exact invariants:
      (a) First-harmonic elliptical centroid trajectory: cx, cy ~ c0 + c1*cos(th) + c2*sin(th)
      (b) Ring nearest-neighbor continuity in standardized (cx, cy, area, elongation) space.
    """
    d = sets['object']
    frames, cx, cy, beta, elong, area = [], [], [], [], [], []
    for f in range(1, n_frames + 1, step):
        p = core.frame_path(d, f)
        if not os.path.isfile(p):
            continue
        m = core.alpha_mask(p)
        r = _moments(m)
        if r is None:
            continue
        frames.append(f)
        cx.append(r[0])
        cy.append(r[1])
        beta.append(r[2])
        elong.append(r[3])
        area.append(int(m.sum()))

    frames = np.array(frames, float)
    cx = np.array(cx)
    cy = np.array(cy)
    beta = np.array(beta)
    area = np.array(area)
    elong = np.array(elong)

    deg_step = 360.0 / max(1, n_frames - 1)
    th = np.radians((frames - 1.0) * deg_step)
    X = np.column_stack([np.ones_like(th), np.cos(th), np.sin(th)])
    fit = {}
    for name, y in (('cx', cx), ('cy', cy)):
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ b
        ss = float(((y - y.mean()) ** 2).sum())
        r2 = float(1.0 - ((y - pred) ** 2).sum() / ss) if ss > 1e-12 else 1.0
        fit[name] = dict(
            coef=[round(float(v), 4) for v in b],
            r2=round(r2, 6),
            resid_rms_px=round(float(np.sqrt(((y - pred) ** 2).mean())), 3),
            amp=round(float(np.hypot(b[1], b[2])), 3),
        )

    # Ring nearest-neighbor continuity (exclude duplicate endpoint frame N when checking ring)
    n = len(frames)
    use_n = n - 1 if (step == 1 and n == n_frames and n > 3) else n
    feat = np.column_stack([cx[:use_n], cy[:use_n], area[:use_n].astype(float), elong[:use_n]])
    mu, sd = feat.mean(0), feat.std(0) + 1e-9
    Z = (feat - mu) / sd
    D = np.sqrt(((Z[:, None, :] - Z[None, :, :]) ** 2).sum(-1))
    np.fill_diagonal(D, np.inf)
    nn = D.argmin(1)
    adj = np.array([
        min((int(v) - i) % use_n, (i - int(v)) % use_n) == 1
        for i, v in enumerate(nn)
    ])
    dmin = float(D.min()) if use_n > 1 else 0.0
    dnn = float(np.median(D.min(1))) if use_n > 1 else 0.0

    return dict(
        n_frames=len(frames),
        step=step,
        centroid_fit=fit,
        neighbour=dict(
            nn_is_adjacent_frac=round(float(adj.mean()), 4) if use_n else 0.0,
            min_pairwise_dist=round(dmin, 4),
            median_nn_dist=round(dnn, 4),
            bad_frames=[int(frames[i]) for i in range(use_n) if not adj[i]][:12],
            elongation_median=round(float(np.median(elong)), 4),
        ),
        area_min=int(area.min()),
        area_max=int(area.max()),
        area_step_max=int(np.abs(np.diff(area)).max()) if len(area) > 1 else 0,
        area_step_median=round(float(np.median(np.abs(np.diff(area)))), 1) if len(area) > 1 else 0.0,
    )


def v4_nocap(sets: dict, n_frames: int = core.N_FRAMES, step: int = 5) -> dict:
    """Verify object_nocap is a strict subset of object with stable area ratio."""
    do, dn = sets['object'], sets['object_nocap']
    step = max(1, min(step, max(1, n_frames // 12)))
    ratios, outside, dxy = [], [], []
    for f in range(1, n_frames + 1, step):
        po, pn = core.frame_path(do, f), core.frame_path(dn, f)
        if not (os.path.isfile(po) and os.path.isfile(pn)):
            continue
        mo = core.alpha_mask(po)
        mn = core.alpha_mask(pn)
        so, sn = mo.sum(), mn.sum()
        if sn == 0 or so == 0:
            continue
        ratios.append(sn / so)
        outside.append(float(np.logical_and(mn, ~mo).sum()) / sn)
        ys_o, xs_o = np.nonzero(mo)
        ys_n, xs_n = np.nonzero(mn)
        dxy.append((xs_n.mean() - xs_o.mean(), ys_n.mean() - ys_o.mean()))
    dxy = np.array(dxy)
    return dict(
        n_frames=len(ratios),
        area_ratio_median=round(float(np.median(ratios)), 4),
        area_ratio_min=round(float(np.min(ratios)), 4),
        area_ratio_max=round(float(np.max(ratios)), 4),
        outside_object_frac_mean=round(float(np.mean(outside)), 5),
        outside_object_frac_max=round(float(np.max(outside)), 5),
        centroid_shift_px=[round(float(dxy[:, 0].mean()), 2),
                           round(float(dxy[:, 1].mean()), 2)],
    )


def v5_light_symmetry(sets: dict, n_frames: int = core.N_FRAMES, step: int = 5) -> dict:
    """Verify bilateral area equality and centroid symmetry across LL and RL shadows."""
    do, dl, dr = sets['object'], sets['shadow_LL'], sets['shadow_RL']
    step = max(1, min(step, max(1, n_frames // 12)))
    ar, midx, midy = [], [], []
    for f in range(1, n_frames + 1, step):
        po, pl, pr = core.frame_path(do, f), core.frame_path(dl, f), core.frame_path(dr, f)
        if not (os.path.isfile(po) and os.path.isfile(pl) and os.path.isfile(pr)):
            continue
        mo = core.alpha_mask(po)
        ml = core.alpha_mask(pl)
        mr = core.alpha_mask(pr)
        if ml.sum() == 0 or mr.sum() == 0 or mo.sum() == 0:
            continue
        ar.append(mr.sum() / ml.sum())
        ys_o, xs_o = np.nonzero(mo)
        ys_l, xs_l = np.nonzero(ml)
        ys_r, xs_r = np.nonzero(mr)
        midx.append((xs_l.mean() + xs_r.mean()) / 2.0 - xs_o.mean())
        midy.append((ys_l.mean() + ys_r.mean()) / 2.0 - ys_o.mean())
    ar = np.array(ar)
    midx = np.array(midx)
    midy = np.array(midy)
    return dict(
        n_frames=len(ar),
        area_ratio_RL_over_LL_median=round(float(np.median(ar)), 4),
        area_ratio_min=round(float(np.min(ar)), 4),
        area_ratio_max=round(float(np.max(ar)), 4),
        mean_x_offset_px=round(float(midx.mean()), 2),
        mean_x_offset_absmax=round(float(np.abs(midx).max()), 2),
        mean_y_offset_px=round(float(midy.mean()), 2),
    )


def v6_ui(stim_root: str) -> dict:
    """Inspect optional auxiliary UI assets in Pic/."""
    pic = os.path.join(stim_root, 'Pic')
    out = {}
    for f in sorted(os.listdir(pic)) if os.path.isdir(pic) else []:
        p = os.path.join(pic, f)
        if not os.path.isfile(p):
            continue
        try:
            with Image.open(p) as im:
                out[f] = dict(
                    size=list(im.size),
                    mode=im.mode,
                    kb=round(os.path.getsize(p) / 1024.0, 1),
                )
        except Exception:
            continue
    return out


def v7_render_law(sets: dict, n_frames: int = core.N_FRAMES) -> dict:
    """Verify the endpoint-duplicated rotation law: Frame 1 == Frame N (360/(N-1) deg/frame)."""
    f_a, f_b = predicted_duplicate_pairs(n_frames)
    deg_per_frame = 360.0 / max(1, n_frames - 1)
    res = {
        'n_frames': n_frames,
        'deg_per_frame': round(deg_per_frame, 6),
        'pair': [f_a, f_b],
        'layers': {},
    }
    for key, d in sets.items():
        pa = core.frame_path(d, f_a)
        pb = core.frame_path(d, f_b)
        pc = core.frame_path(d, max(1, f_b - 1))
        if not (os.path.isfile(pa) and os.path.isfile(pb) and os.path.isfile(pc)):
            continue
        a = core.alpha_mask(pa)
        b = core.alpha_mask(pb)
        c = core.alpha_mask(pc)
        res['layers'][key] = dict(
            iou_1_vs_last=round(_mask_iou(a, b), 6),
            iou_1_vs_secondlast=round(_mask_iou(a, c), 6),
            pixels_differ_1_vs_last=int(np.logical_xor(a, b).sum()),
        )
    ious = [v['iou_1_vs_last'] for v in res['layers'].values()]
    ctrl = [v['iou_1_vs_secondlast'] for v in res['layers'].values()]
    res['P1_pass'] = bool(ious and min(ious) >= 0.999)
    res['iou_1_vs_last_min'] = round(float(min(ious)), 6) if ious else float('nan')
    res['iou_1_vs_secondlast_max'] = round(float(max(ctrl)), 6) if ctrl else float('nan')
    return res


def run(stim_root: str, out_dir: str, sample_step: int = 15) -> dict:
    """Execute the full V1-V7 verification suite and export frames.csv."""
    sets = {k: core.layer_dir(stim_root, k) for k, _, _ in core.LAYERS}
    sets = {k: v for k, v in sets.items() if os.path.isdir(v)}
    if not sets:
        raise FileNotFoundError('No CastSpin sprite layers found under: %s' % stim_root)
    n_frames = _detect_n_frames(stim_root, sets)
    res = {'stim_root': stim_root, 'n_frames': n_frames, 'sets': sets}

    # V1
    res['V1_files'] = core.io_stats(sets, n_frames=n_frames)

    # V2: per-frame statistics + frames.csv
    rows = []
    v2 = {}
    for key, d in sets.items():
        sizes, modes, empties, areas = set(), set(), 0, []
        for f in range(1, n_frames + 1):
            p = core.frame_path(d, f)
            if not os.path.exists(p):
                continue
            im = core.load_rgba(p)
            sizes.add(im.size)
            modes.add(im.mode)
            st = core.frame_stat(key, d, f)
            if st.area == 0:
                empties += 1
            areas.append(st.area)
            rows.append(st.as_row())
        v2[key] = dict(
            sizes=sorted(sizes),
            modes=sorted(modes),
            empty_alpha_frames=empties,
            area_min=int(min(areas)) if areas else None,
            area_max=int(max(areas)) if areas else None,
            area_ratio_max_over_min=round(max(areas) / max(1, min(areas)), 3)
            if areas else None,
        )
    res['V2_alpha'] = v2
    os.makedirs(out_dir, exist_ok=True)
    if rows:
        with open(os.path.join(out_dir, 'frames.csv'), 'w', encoding='utf-8-sig',
                  newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    # V3-V7
    res['V3_frame_angle'] = v3_frame_angle(sets, n_frames=n_frames, step=1)
    res['V4_nocap'] = (
        v4_nocap(sets, n_frames=n_frames)
        if {'object', 'object_nocap'} <= set(sets)
        else dict(skipped='No object_nocap layer present in this directory')
    )
    res['V5_light'] = (
        v5_light_symmetry(sets, n_frames=n_frames)
        if {'object', 'shadow_LL', 'shadow_RL'} <= set(sets)
        else dict(skipped='One or both dual-illuminant shadow layers missing')
    )
    res['V6_ui'] = v6_ui(stim_root)
    res['V7_render_law'] = v7_render_law(sets, n_frames=n_frames)
    return res


def solve_light(stim_root: str, mesh_src=None, short: bool = False,
                n_samples: int = 12, res: int = 270, params: dict | None = None) -> dict:
    """Inverse-solve directional illuminant (elevation, azimuth) from shadow sprites.

    Uses a three-stage coarse-to-fine grid search maximizing mean shadow-contour IoU
    against `shadow/LL/` (and verifies bilateral symmetry against `shadow/RL/` if present).
    Automatically loads camera and placement metadata from `render_params.json` when available.
    """
    from . import builtin, generate, render3d

    ll_dir = core.layer_dir(stim_root, 'shadow_LL')
    if not os.path.isdir(ll_dir):
        raise FileNotFoundError('Missing shadow/LL directory under: %s' % stim_root)
    rl_dir = core.layer_dir(stim_root, 'shadow_RL')

    sets = {'shadow_LL': ll_dir}
    if os.path.isdir(rl_dir):
        sets['shadow_RL'] = rl_dir
    n_frames = _detect_n_frames(stim_root, sets)

    # Assemble rendering parameters from render_params.json or builtin recipe
    prm = dict(generate.DEFAULTS)
    rp_path = os.path.join(stim_root, 'render_params.json')
    rp_meta = {}
    if os.path.isfile(rp_path):
        try:
            with open(rp_path, encoding='utf-8') as fh:
                rp_meta = json.load(fh)
            prm.update(rp_meta.get('params', {}))
        except Exception:
            pass
    if mesh_src is None:
        src_hint = rp_meta.get('source', '')
        if src_hint and os.path.isfile(src_hint):
            mesh_src = src_hint
        else:
            mesh_src = builtin.rod(not short)
            if not rp_meta:
                prm.update(builtin.recipe(not short))
    if params:
        prm.update(params)

    mesh, _ = generate.prepare(mesh_src, prm)

    # Sample evenly spaced frames across the rotation cycle
    k_use = max(3, min(int(n_samples), n_frames))
    frame_ids = sorted(set(
        int(round(1 + i * (n_frames - 1) / max(1, k_use - 1)))
        for i in range(k_use)
    ))
    init_offset = float(prm.get('init_offset', 45.0))
    deg_step = 360.0 / max(1, n_frames - 1)
    yaws = [init_offset + (f - 1) * deg_step for f in frame_ids]
    rot_meshes = [mesh.rotate_z(y) for y in yaws]

    def load_targets(layer_dir_path: str, size: int) -> list[np.ndarray]:
        masks = []
        for f in frame_ids:
            im = core.load_rgba(core.frame_path(layer_dir_path, f))
            if im.size != (size, size):
                im = im.resize((size, size), Image.BILINEAR)
            masks.append(np.asarray(im)[:, :, 3] > core.ALPHA_THRESHOLD)
        return masks

    pen_ref = float(prm.get('penumbra_px', 0.0))
    res_ref = float(prm.get('res', 540))

    def eval_candidate(elev_deg: float, azim_deg: float, cam, targets, ss: int = 1) -> float:
        lv = render3d.light_vector(elev_deg, azim_deg)
        pen = pen_ref * (cam.res / max(1.0, res_ref))
        ious = []
        for rm, tgt in zip(rot_meshes, targets):
            cov = render3d.ground_shadow(rm, cam, lv, ground_z=0.0, ss=ss, penumbra_px=pen)
            ious.append(_mask_iou(cov > 0.25, tgt))
        return float(np.nanmean(ious))

    # Stage 1: Coarse search at 135 px
    r1 = min(135, int(res))
    cam1 = generate.make_camera(mesh, dict(prm, res=r1))
    tgt1 = load_targets(ll_dir, r1)
    coarse = []
    for el in range(15, 81, 5):
        for az in range(-175, 181, 10):
            score = eval_candidate(float(el), float(az), cam1, tgt1, ss=1)
            coarse.append((score, float(el), float(az)))
    coarse.sort(key=lambda x: x[0], reverse=True)
    _, el0, az0 = coarse[0]

    # Stage 2: Medium refinement at target resolution
    r2 = int(res)
    cam2 = generate.make_camera(mesh, dict(prm, res=r2))
    tgt2 = load_targets(ll_dir, r2)
    med = []
    for el in np.arange(max(5.0, el0 - 6.0), min(88.0, el0 + 6.01), 1.5):
        for az in np.arange(az0 - 12.0, az0 + 12.01, 2.0):
            az_wrap = ((az + 180.0) % 360.0) - 180.0
            score = eval_candidate(float(el), float(az_wrap), cam2, tgt2, ss=1)
            med.append((score, float(el), float(az_wrap)))
    med.sort(key=lambda x: x[0], reverse=True)
    _, el1, az1 = med[0]

    # Stage 3: Fine refinement (0.5 deg step)
    fine = []
    for el in np.arange(max(5.0, el1 - 2.0), min(88.5, el1 + 2.01), 0.5):
        for az in np.arange(az1 - 2.5, az1 + 2.51, 0.5):
            az_wrap = ((az + 180.0) % 360.0) - 180.0
            score = eval_candidate(float(el), float(az_wrap), cam2, tgt2, ss=1)
            fine.append((score, float(el), float(az_wrap)))
    fine.sort(key=lambda x: x[0], reverse=True)
    best_iou_ll, best_el, best_az = fine[0]

    result = dict(
        stim_root=os.path.abspath(stim_root),
        n_frames_total=n_frames,
        n_frames_sampled=len(frame_ids),
        res=r2,
        best_elev_deg=round(best_el, 2),
        best_azim_LL_deg=round(best_az, 2),
        best_azim_RL_deg=round(-best_az, 2),
        iou_LL=round(best_iou_ll, 4),
    )
    if os.path.isdir(rl_dir):
        tgt_rl = load_targets(rl_dir, r2)
        result['iou_RL'] = round(eval_candidate(best_el, -best_az, cam2, tgt_rl, ss=1), 4)
    return result


def to_markdown(res: dict) -> str:
    """Format the V1-V7 verification results as an English Markdown report."""
    L = []
    a = L.append
    a('# CastSpin Stimulus Verification Report\n')
    a('Stimulus root: `%s` (%d frames)\n' % (res['stim_root'], res.get('n_frames', core.N_FRAMES)))
    desc_of = {k: d for k, _, d in core.LAYERS}
    for k, v in res['sets'].items():
        a('- `%s` -> %s (%s)' % (k, v, desc_of.get(k, '')))
    a('')

    a('## V1 File Integrity\n')
    a('| Layer | Files | Numeric | Range | Missing | Out-of-range |')
    a('|---|---|---|---|---|---|')
    for k, v in res['V1_files'].items():
        a('| %s | %d | %d | %s-%s | %s | %s |' % (
            k, v['n_files'], v['n_numeric'], v['first'], v['last'],
            ('None' if not v['missing'] else '%d missing' % len(v['missing'])),
            ('None' if not v['extra'] else str(v['extra'])),
        ))
    a('')

    a('## V2 Alpha Integrity\n')
    a('| Layer | Resolution | Mode | Empty frames | Area range (px) | Max/Min ratio |')
    a('|---|---|---|---|---|---|')
    for k, v in res['V2_alpha'].items():
        ratio = '%.2f' % v['area_ratio_max_over_min'] if v['area_ratio_max_over_min'] is not None else 'N/A'
        a('| %s | %s | %s | %d | %s-%s | %s |' % (
            k, v['sizes'], v['modes'], v['empty_alpha_frames'],
            v['area_min'], v['area_max'], ratio,
        ))
    a('')

    v3 = res['V3_frame_angle']
    a('## V3 Frame-Angle Consistency\n')
    a('> Sprites are **oblique 3D projections** of an axially rotating object, so naive '
      '2D in-plane rotation matching is invalid due to foreshortening. Two exact '
      'geometric invariants are tested instead.\n')
    a('- Frames analyzed: %d (step = %d)\n' % (v3['n_frames'], v3['step']))
    a('**(a) Centroid trajectory = first-harmonic ellipse** (necessary condition for uniform axial rotation)\n')
    a('| Axis | Amplitude | R^2 | Residual RMS |')
    a('|---|---|---|---|')
    for k2 in ('cx', 'cy'):
        f2 = v3['centroid_fit'][k2]
        a('| %s | %.2f px | **%.6f** | %.3f px |' % (k2, f2['amp'], f2['r2'], f2['resid_rms_px']))
    a('')
    b = v3['neighbour']
    a('**(b) Ring nearest-neighbor continuity** (standardized centroid, area, and elongation)\n')
    a('- Adjacent-frame nearest-neighbor rate: **%.1f%%**' % (100.0 * b['nn_is_adjacent_frac']))
    a('- Minimum pairwise feature distance: **%.4f** (>0 confirms distinct frames)' % b['min_pairwise_dist'])
    a('- Median nearest-neighbor distance: %.4f' % b['median_nn_dist'])
    if b['bad_frames']:
        a('- Non-adjacent nearest-neighbor frames (first 12): %s' % b['bad_frames'])
    a('- Median elongation: %.3f' % b['elongation_median'])
    a('')
    a('**(c) Frame-to-frame area continuity**: range %d-%d px, max step %d px (median %.1f px)'
      % (v3['area_min'], v3['area_max'], v3['area_step_max'], v3['area_step_median']))
    a('')

    v4 = res['V4_nocap']
    a('## V4 Long/Short Geometric Subset Relationship\n')
    if 'skipped' in v4:
        a('- Skipped: %s\n' % v4['skipped'])
    else:
        a('- Area ratio `object_nocap / object`: median **%.3f**, range %.3f-%.3f (%d frames)'
          % (v4['area_ratio_median'], v4['area_ratio_min'], v4['area_ratio_max'],
             v4['n_frames']))
        a('- Fraction of `object_nocap` pixels outside `object`: mean %.5f, max %.5f (expected 0)'
          % (v4['outside_object_frac_mean'], v4['outside_object_frac_max']))
        a('- Centroid shift (`nocap - object`): x %+.2f px, y %+.2f px'
          % tuple(v4['centroid_shift_px']))
        a('')

    v5 = res['V5_light']
    a('## V5 Dual-Illuminant Symmetry\n')
    if 'skipped' in v5:
        a('- Skipped: %s\n' % v5['skipped'])
    else:
        a('- Shadow area ratio `RL / LL`: median **%.3f**, range %.3f-%.3f (%d frames)'
          % (v5['area_ratio_RL_over_LL_median'], v5['area_ratio_min'],
             v5['area_ratio_max'], v5['n_frames']))
        a('- Shadow midpoint horizontal offset relative to object centroid: mean **%+.2f px**, max |offset| %.2f px'
          % (v5['mean_x_offset_px'], v5['mean_x_offset_absmax']))
        a('- Shadow midpoint vertical offset: mean %+.2f px' % v5['mean_y_offset_px'])
        a('')

    v7 = res['V7_render_law']
    a('## V7 Endpoint Render-Law Verification\n')
    a('Linear axial interpolation across frames 1..%d yields two falsifiable predictions:\n'
      % v7['pair'][1])
    a('- **(P1) Frame 1 and Frame %d must coincide** (separated by exactly 360 deg)' % v7['pair'][1])
    a('- **(P2) Angular step = 360 / (%d - 1) = %.6f deg/frame**\n'
      % (v7['pair'][1], v7['deg_per_frame']))
    a('| Layer | IoU(Frame 1, Frame %d) | Differing px | Control IoU(Frame 1, Frame %d) |'
      % (v7['pair'][1], max(1, v7['pair'][1] - 1)))
    a('|---|---|---|---|')
    for k, v in v7['layers'].items():
        a('| %s | **%.6f** | %d | %.4f |' % (
            k, v['iou_1_vs_last'], v['pixels_differ_1_vs_last'], v['iou_1_vs_secondlast']))
    a('')
    a('- P1 Verdict: **%s** (min endpoint IoU = %.6f; control IoU <= %.4f confirms adjacent frames differ)\n'
      % ('PASS' if v7['P1_pass'] else 'FAIL', v7['iou_1_vs_last_min'],
         v7['iou_1_vs_secondlast_max']))

    a('## V6 Auxiliary UI Assets\n')
    if not res['V6_ui']:
        a('- None (`Pic/` directory not present).\n')
    else:
        a('| File | Resolution | Mode | Size |')
        a('|---|---|---|---|')
        for k, v in res['V6_ui'].items():
            a('| %s | %s | %s | %.0f KB |' % (k, v['size'], v['mode'], v['kb']))
        a('')
    return '\n'.join(L)
