# -*- coding: utf-8 -*-
"""CastSpin Command-Line Interface (CLI).

Examples:
    python -m castspin gui
    python -m castspin make --mesh model.obj --up-axis y --pivot volume --out out/my_stim
    python -m castspin make --builtin --frames 360 --out out/rod_long
    python -m castspin compose --stim out/rod_long --delta -10 --light LL --out out/comp_m10
    python -m castspin verify --stim out/rod_long --out out/report
    python -m castspin solve-light --stim out/rod_long --builtin
    python -m castspin blender --mesh model.obj --samples 48 --out out/cycles
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.abspath(os.path.join(HERE, '..', 'out'))


def _collect_overrides(args) -> dict:
    over = {}
    simple = (
        ('up_axis', 'up_axis'),
        ('pivot', 'pivot'),
        ('lift', 'lift'),
        ('off_x', 'off_x'),
        ('off_y', 'off_y'),
        ('attached', 'attached'),
        ('res', 'res'),
        ('init_offset', 'init_offset'),
        ('cam_elev', 'cam_elev_deg'),
        ('cam_azim', 'cam_azim_deg'),
        ('fov', 'fov_deg'),
        ('light_elev', 'light_elev_deg'),
    )
    for attr, key in simple:
        val = getattr(args, attr, None)
        if val is not None:
            over[key] = val
    if getattr(args, 'light_azim', None) is not None:
        az = float(args.light_azim)
        over['light_azim_deg'] = {'LL': az, 'RL': -az}
    if getattr(args, 'grid', False):
        over['grid'] = True
    return over


def cmd_manifest(args, out: str):
    from . import core, verify
    if not args.stim or not os.path.isdir(args.stim):
        sys.exit('Error: --stim must point to an existing stimulus directory.')
    os.makedirs(out, exist_ok=True)
    sets = {k: core.layer_dir(args.stim, k) for k, _, _ in core.LAYERS}
    sets = {k: v for k, v in sets.items() if os.path.isdir(v)}
    n_frames = verify._detect_n_frames(args.stim, sets)
    rows = []
    for key, d in sets.items():
        for f in range(1, n_frames + 1):
            p = core.frame_path(d, f)
            if os.path.exists(p):
                rows.append(core.frame_stat(key, d, f).as_row())
    if not rows:
        sys.exit('Error: no sprite PNG frames found under %s' % args.stim)
    path = os.path.join(out, 'frames.csv')
    with open(path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print('Wrote %d frame metadata rows -> %s' % (len(rows), path))


def cmd_verify(args, out: str):
    from . import verify
    if not args.stim or not os.path.isdir(args.stim):
        sys.exit('Error: --stim must point to an existing stimulus directory.')
    os.makedirs(out, exist_ok=True)
    res = verify.run(args.stim, out, sample_step=args.step)
    md = verify.to_markdown(res)
    p_md = os.path.join(out, 'VERIFY.md')
    with open(p_md, 'w', encoding='utf-8') as fh:
        fh.write(md)
    p_js = os.path.join(out, 'verify.json')
    slim = {k: v for k, v in res.items() if k != 'V3_frame_angle'}
    slim['V3_frame_angle'] = {
        k: v for k, v in res['V3_frame_angle'].items() if k != 'rows'
    }
    with open(p_js, 'w', encoding='utf-8') as fh:
        json.dump(slim, fh, ensure_ascii=False, indent=2)
    print(md)
    print('\nSaved %s and %s' % (p_md, p_js))


def cmd_preview(args, out: str):
    from . import compose
    if not args.stim or not os.path.isdir(args.stim):
        sys.exit('Error: --stim must point to an existing stimulus directory.')
    os.makedirs(out, exist_ok=True)
    for light in ('LL', 'RL'):
        if not os.path.isdir(os.path.join(args.stim, 'shadow', light)):
            continue
        im = compose.delta_strip(
            args.stim, obj_frame=args.frame, deltas=(-20, -10, 0, 10, 20), light=light
        )
        p = os.path.join(out, 'preview_delta_%s.png' % light)
        im.save(p)
        print('Saved', p)
    im = compose.mask_overlay(args.stim, frame=args.frame, light=args.light)
    p = os.path.join(out, 'preview_mask_overlay.png')
    im.save(p)
    print('Saved', p)


def cmd_compose(args, out: str):
    from . import compose
    if not args.stim or not os.path.isdir(args.stim):
        sys.exit('Error: --stim must point to an existing stimulus directory.')
    n = compose.compose_batch(
        args.stim, out, delta_deg=args.delta, light=args.light, step=args.step
    )
    print('Composed %d RGB frames (delta=%+d deg, light=%s) -> %s'
          % (n, args.delta, args.light, out))


def cmd_solve_light(args, out: str):
    from . import verify
    if not args.stim or not os.path.isdir(args.stim):
        sys.exit('Error: --stim must point to an existing stimulus directory.')
    src = None if args.builtin else args.mesh
    res = verify.solve_light(
        args.stim,
        mesh_src=src,
        short=args.short,
        n_samples=min(18, max(6, args.frames)) if args.frames != 360 else 12,
        res=args.res or 270,
    )
    os.makedirs(out, exist_ok=True)
    p_js = os.path.join(out, 'solved_light.json')
    with open(p_js, 'w', encoding='utf-8') as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
    print('Solved directional illuminant:')
    print('  Elevation : %.2f deg' % res['best_elev_deg'])
    print('  Azimuth LL: %+.2f deg (IoU = %.4f)' % (res['best_azim_LL_deg'], res['iou_LL']))
    if 'iou_RL' in res:
        print('  Azimuth RL: %+.2f deg (IoU = %.4f)' % (res['best_azim_RL_deg'], res['iou_RL']))
    print('Saved ->', p_js)


def cmd_assets(args):
    from . import builtin
    d = args.assets_dir or builtin.ASSET_DIR
    got = builtin.save_assets(d)
    for k, p in got.items():
        print('  %-10s -> %s' % (k, p))
    print('Exported built-in benchmark .obj assets.')


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            try:
                stream.reconfigure(errors='replace')
            except Exception:
                pass
    ap = argparse.ArgumentParser(
        prog='castspin',
        description='CastSpin — Dynamic 3D Object-Shadow Stimulus Generation & Verification Toolbox',
    )
    ap.add_argument(
        'cmd',
        choices=[
            'gui', 'make', 'preview3d', 'blender', 'compose',
            'solve-light', 'manifest', 'verify', 'preview', 'all', 'assets',
        ],
        help='Subcommand to execute',
    )
    ap.add_argument('--stim', default=None, help='Existing stimulus root directory (for verify/manifest/preview/compose/solve-light)')
    ap.add_argument('--out', default=DEFAULT_OUT, help='Output directory (default: castspin/out)')
    ap.add_argument('--mesh', default=None, help='Path to 3D mesh file (.obj, .ply, .stl, .3ds)')
    ap.add_argument('--builtin', action='store_true', help='Use built-in parametric bent-rod benchmark')
    ap.add_argument('--short', action='store_true', help='With --builtin: use shortened rod variant')
    ap.add_argument('--frames', type=int, default=360, help='Total frames in full 360 deg cycle (default: 360)')
    ap.add_argument('--start-frame', type=int, default=1, dest='start_frame',
                    help='First 1-based frame index to render (default: 1)')
    ap.add_argument('--end-frame', type=int, default=None, dest='end_frame',
                    help='Last 1-based frame index to render inclusive (default: --frames; set equal to --start-frame for a single frame)')
    ap.add_argument('--res', type=int, default=None, help='Square sprite resolution in pixels (default: 540)')
    ap.add_argument('--init-offset', type=float, default=None, dest='init_offset',
                    help='Initial yaw angle at Frame 1 in degrees (default: 45.0)')
    ap.add_argument('--up-axis', default=None, dest='up_axis',
                    choices=['z', 'y', 'x', '-z', '-y', '-x'],
                    help='Source mesh vertical axis rotated to +Z (default: z)')
    ap.add_argument('--pivot', default=None, choices=['volume', 'bbox', 'mean', 'keep', 'auto'],
                    help='Rotation pivot mode (default: volume; keep for built-in)')
    ap.add_argument('--lift', type=float, default=None, help='Ground clearance in normalized mesh units (default: 0.5)')
    ap.add_argument('--off-x', type=float, default=None, dest='off_x', help='Horizontal X translation nudge')
    ap.add_argument('--off-y', type=float, default=None, dest='off_y', help='Horizontal Y translation nudge')
    ap.add_argument('--cam-elev', type=float, default=None, dest='cam_elev', help='Camera elevation angle in degrees (default: 47.7)')
    ap.add_argument('--cam-azim', type=float, default=None, dest='cam_azim', help='Camera azimuth angle in degrees (default: 0.0)')
    ap.add_argument('--fov', type=float, default=None, dest='fov', help='Vertical camera field of view in degrees (default: 39.6)')
    ap.add_argument('--light-elev', type=float, default=None, dest='light_elev', help='Illuminant elevation angle in degrees (default: 48.0)')
    ap.add_argument('--light-azim', type=float, default=None, dest='light_azim',
                    help='LL illuminant azimuth angle in degrees; RL is mirrored to -azim (default: -132.5)')
    ap.add_argument('--attached', default=None, choices=['none', 'true', 'fake'],
                    help='Attached surface shading: none (flat white), true (light-consistent), fake (reversed)')
    ap.add_argument('--grid', action='store_true', help='Also export perspective ground grid background (bg/0001.png)')
    ap.add_argument('--composite', action='store_true',
                    help='Also save ready-to-view RGB composite frames under composite/{LL,RL}/ (uses --delta and --bg)')
    ap.add_argument('--gif', action='store_true',
                    help='Also save looping animated GIF previews (preview_LL.gif / preview_RL.gif; implies --composite)')
    ap.add_argument('--bg', default=None,
                    help='Background color for composite/GIF/grid: preset (gray, midgray, black, white), gray 0-255, or R,G,B')
    ap.add_argument('--workers', type=int, default=1,
                    help='CPU worker processes for make (default: 1; use 0 for auto multicore speedup)')
    ap.add_argument('--keep-raw', action='store_true', dest='keep_raw',
                    help='Keep intermediate shadow_raw/ folder after Blender Cycles alpha conversion')
    ap.add_argument('--delta', type=int, default=0, help='Shadow-object phase mismatch in degrees (for compose / --composite)')
    ap.add_argument('--light', default='LL', choices=['LL', 'RL'], help='Illuminant side for compose/preview (default: LL)')
    ap.add_argument('--step', type=int, default=1, help='Frame sampling step (for compose/verify)')
    ap.add_argument('--frame', type=int, default=121, help='Reference object frame index (for preview)')
    ap.add_argument('--samples', type=int, default=48, help='Blender Cycles sample count (default: 48)')
    ap.add_argument('--sun-angle', type=float, default=0.5, dest='sun_angle',
                    help='Blender sun angular diameter in degrees (0.5 hard / 14.0 soft)')
    ap.add_argument('--blender', default=None, help='Path to blender executable (remembered after first use)')
    ap.add_argument('--assets-dir', default=None, dest='assets_dir', help='Output directory for assets command')
    a = ap.parse_args(argv)

    if a.cmd != 'gui':
        os.makedirs(a.out, exist_ok=True)

    if a.cmd in ('manifest', 'all'):
        cmd_manifest(a, a.out)
    if a.cmd in ('verify', 'all'):
        cmd_verify(a, a.out)
    if a.cmd in ('preview', 'all'):
        cmd_preview(a, a.out)
    if a.cmd == 'compose':
        cmd_compose(a, a.out)
    if a.cmd == 'solve-light':
        cmd_solve_light(a, a.out)
    if a.cmd in ('make', 'preview3d'):
        from . import generate
        over = _collect_overrides(a)
        if a.builtin:
            from . import builtin
            src = builtin.rod(not a.short)
            rec = builtin.recipe(not a.short)
            merged = dict(rec)
            merged.update(over)
            over = merged
            print('Built-in rod:', builtin.describe(not a.short))
        else:
            if not a.mesh:
                sys.exit('Error: specify --mesh <file> or pass --builtin.')
            src = a.mesh
            if over:
                print('Parameter overrides:', over)
        if a.cmd == 'make':
            meta = generate.generate(
                src, a.out, frames=a.frames,
                frame_start=a.start_frame,
                frame_end=a.end_frame,
                export_composite=a.composite,
                export_gif=a.gif,
                bg=a.bg,
                workers=a.workers,
                delta_deg=a.delta,
                progress=lambda i, n: print('  %d/%d (%.0f%%)' % (i, n, 100.0 * i / max(1, n)), flush=True),
                **over,
            )
            print('Completed ->', a.out)
            print('Vertices: %d | Triangles: %d' % (meta['mesh']['verts'], meta['mesh']['tris']))
            if meta['mesh']['issues']:
                print('Mesh warnings:', meta['mesh']['issues'])
        else:
            res_preview = over.pop('res', 540)
            p, issues = generate.preview(
                src, os.path.join(a.out, 'mesh_preview.png'),
                n=12, res=res_preview, **over,
            )
            print('Saved preview ->', p, ('| Mesh warnings: %s' % issues) if issues else '')
    if a.cmd == 'blender':
        from . import blender as B, render3d
        from .generate import DEFAULTS, make_camera, prepare
        if a.blender:
            exe = B.normalize_exe(a.blender)
            try:
                ver = B.probe(exe)
                print('Blender:', ver, '->', exe)
                where = B.conf_write(exe, ver)
                if where:
                    print('  Remembered ->', where)
            except Exception as e:                          # noqa: BLE001
                sys.exit('Error: unusable Blender path: %r' % (e,))
        else:
            exe = B.find_blender()
            if not exe:
                sys.exit(
                    'Error: Blender not found. Pass --blender <path> or set %s.' % B.ENV
                )
        over = _collect_overrides(a)
        if a.builtin:
            from . import builtin
            src = builtin.rod(not a.short)
            prm = dict(DEFAULTS, **builtin.recipe(not a.short))
            prm.update(over)
            print('Built-in rod:', builtin.describe(not a.short))
        else:
            if not a.mesh:
                sys.exit('Error: specify --mesh <file> or pass --builtin.')
            src = a.mesh
            prm = dict(DEFAULTS)
            prm.update(over)
        mesh, _ = prepare(src, prm)
        cam = make_camera(mesh, prm)
        lights = {
            lt: render3d.light_vector(prm['light_elev_deg'], prm['light_azim_deg'][lt])
            for lt in ('LL', 'RL')
        }
        f_end = a.frames if a.end_frame is None else a.end_frame
        print(
            'Blender Cycles render: frames %d-%d (of %d) | %d px | %d samples | sun angle %.1f deg'
            % (a.start_frame, f_end, a.frames, prm['res'], a.samples, a.sun_angle),
            flush=True,
        )
        res = B.render(
            mesh, a.out, cam, lights,
            frames=a.frames,
            frame_start=a.start_frame,
            frame_end=f_end,
            export_composite=a.composite,
            export_gif=a.gif,
            bg=a.bg,
            keep_raw=a.keep_raw,
            delta_deg=a.delta,
            res=prm['res'],
            init_offset=prm['init_offset'],
            attached=prm['attached'],
            sun_angle_deg=a.sun_angle,
            samples=a.samples,
            blender=exe,
            echo=True,
        )
        print(res['msg'])
        if not res['ok']:
            print(res['log_tail'][-1200:])
            sys.exit(1)
        print('Completed ->', a.out)
    if a.cmd == 'assets':
        cmd_assets(a)
    if a.cmd == 'gui':
        from . import gui
        gui.main(a.stim)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
