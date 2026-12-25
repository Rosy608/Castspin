# -*- coding: utf-8 -*-
"""castspin.blender — Optional headless Blender Cycles photorealistic rendering backend.

Purpose:
  The default pure-CPU rasterizer renders object silhouettes, Lambertian attached
  shading, and planar ground shadows without external software. When true self-
  shadowing, concave ray-traced occlusion, or physical penumbral softness is needed,
  this optional backend transmits the exact placed vertices and triangles via NPZ
  (`from_pydata`) directly to a local Blender installation for Cycles rendering.

CLI usage:
  python -m castspin blender --mesh model.obj --out out_dir [--frames 360] [--samples 48]
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time

import numpy as np

from . import compose as comp_mod
from .mesh import Mesh

CANDIDATES = [
    r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
    r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe',
    r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe',
    r'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe',
    r'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe',
    '/Applications/Blender.app/Contents/MacOS/Blender',
    '/usr/bin/blender',
]
ENV = 'CASTSPIN_BLENDER'
LEGACY_ENV = 'RODSTIM_BLENDER'
BPY = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_bpy_render.py')
PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONF_NAMES = [
    os.path.join(PKG, 'blender_path.json'),
    os.path.join(os.path.expanduser('~'), '.castspin', 'blender.json'),
]


def conf_read() -> dict:
    for p in CONF_NAMES:
        try:
            with open(p, encoding='utf-8') as fh:
                d = json.load(fh)
            if isinstance(d, dict):
                d['_from'] = p
                return d
        except Exception:                                   # noqa: BLE001
            continue
    return {}


def conf_write(path: str | None, version: str = '') -> str | None:
    """Persist the verified Blender executable path to the first writable config file."""
    d = dict(path=os.path.abspath(path) if path else '', version=version or '')
    for p in CONF_NAMES:
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'w', encoding='utf-8') as fh:
                json.dump(d, fh, ensure_ascii=False, indent=2)
            return p
        except Exception:                                   # noqa: BLE001
            continue
    return None


def remembered() -> str | None:
    p = conf_read().get('path')
    return p if p and os.path.isfile(p) else None


def normalize_exe(path: str) -> str:
    """Redirect Windows blender-launcher.exe to the sibling blender.exe when present."""
    base = os.path.basename(path).lower()
    if base.startswith('blender-launcher'):
        alt = os.path.join(os.path.dirname(path), 'blender.exe')
        if os.path.isfile(alt):
            return alt
    return path


def find_blender(explicit: str | None = None) -> str | None:
    """Search order: explicit arg -> CASTSPIN_BLENDER -> RODSTIM_BLENDER -> remembered -> common paths -> PATH."""
    for c in (
        explicit,
        os.environ.get(ENV),
        os.environ.get(LEGACY_ENV),
        remembered(),
        *CANDIDATES,
    ):
        if c and os.path.isfile(c):
            return c
    return shutil.which('blender')


def probe(exe: str, timeout: int = 40) -> str:
    """Run `blender --version` and return the version banner, raising if invalid."""
    if not exe or not os.path.isfile(exe):
        raise FileNotFoundError(exe or '(empty path)')
    r = subprocess.run(
        [exe, '--version'],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        timeout=timeout,
    )
    out = ((r.stdout or '') + (r.stderr or '')).strip()
    first = out.splitlines()[0].strip() if out else ''
    if 'blender' not in first.lower():
        raise ValueError('Executable does not appear to be Blender (output: %r)' % first[:120])
    return first


def ask_and_remember(parent=None) -> str | None:
    """Open a file dialog to select blender executable, verify it, and remember it."""
    from tkinter import filedialog, messagebox

    cur = (find_blender() or '').replace('/', '\\')
    p = filedialog.askopenfilename(
        parent=parent,
        title='Select Blender Executable (remembered after first selection)',
        filetypes=[
            ('Blender executable', 'blender.exe;blender'),
            ('Executable files', '*.exe'),
            ('All files', '*.*'),
        ],
        initialfile='blender.exe' if os.name == 'nt' else 'blender',
        initialdir=os.path.dirname(cur) if cur and os.path.isdir(os.path.dirname(cur)) else os.path.expanduser('~'),
    )
    if not p:
        return None
    p = normalize_exe(p)
    try:
        ver = probe(p)
    except Exception as e:                                  # noqa: BLE001
        if not messagebox.askyesno(
            'Verify Blender Path',
            'Running `--version` failed:\n\n%r\n\nUse this executable anyway?' % (e,),
            parent=parent,
        ):
            return None
        ver = ''
    where = conf_write(p, ver)
    if where:
        messagebox.showinfo(
            'Blender Path Saved',
            '%s\n\n%s\n\nSaved to: %s\n(Click "Blender Path..." anytime to change it.)'
            % (p, ver or '(version unverified)', where),
            parent=parent,
        )
    return p


def save_geom(mesh: Mesh, path: str):
    np.savez(
        path,
        verts=np.asarray(mesh.verts, float),
        tris=np.asarray(mesh.tris, np.int32),
    )


def _fmt_dur(sec: float) -> str:
    sec = max(0, int(round(sec)))
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h:
        return '%dh%02dm%02ds' % (h, m, s)
    if m:
        return '%dm%02ds' % (m, s)
    return '%ds' % s


def render(mesh: Mesh, out_dir: str, cam, lights: dict, frames: int = 360,
           res: int = 540, init_offset: float = 45.0, attached: str = 'none',
           sun_angle_deg: float = 0.5, samples: int = 48, ground_size: float = 60.0,
           ground_gray: int = 213, blender: str | None = None,
           progress=None, on_status=None, timeout: int = 7200,
           frame_start: int = 1, frame_end: int | None = None,
           export_composite: bool = False, delta_deg: int = 0,
           bg=(194, 192, 194), export_gif: bool = False, gif_fps: int = 30,
           keep_raw: bool = False, cancel_event=None,
           echo: bool = True) -> dict:
    """Invoke headless Blender Cycles to render object and dual-illuminant shadow layers.

    Streams real-time per-pass, per-frame, and ETA progress both to the console
    (when ``echo=True``) and to optional ``progress(done, total)`` /
    ``on_status(pct, text)`` callbacks.
    """
    exe = find_blender(blender)
    if not exe:
        return dict(
            ok=False,
            msg='Blender not found. Click "Blender Path..." in the GUI, pass --blender, '
                'or set environment variable %s.' % ENV,
            cmd='',
            log_tail='',
        )
    n_tot = int(frames)
    f_start = max(1, min(n_tot, int(frame_start)))
    f_end = n_tot if frame_end is None else max(1, min(n_tot, int(frame_end)))
    if f_start > f_end:
        return dict(
            ok=False,
            msg='Invalid frame range: start (%d) > end (%d)' % (f_start, f_end),
            cmd='',
            log_tail='',
        )
    total_frames = f_end - f_start + 1
    bg_rgb = comp_mod.parse_bg(bg)
    if export_gif:
        export_composite = True

    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='castspin_bpy_')
    geom = os.path.join(tmp, 'geom.npz')
    save_geom(mesh, geom)

    params = dict(
        geom_npz=geom,
        out_dir=os.path.abspath(out_dir),
        frames=n_tot,
        frame_start=f_start,
        frame_end=f_end,
        export_composite=bool(export_composite),
        delta_deg=int(round(delta_deg)),
        res=int(res),
        init_offset=float(init_offset),
        cam_pos=list(map(float, cam.pos)),
        cam_target=list(map(float, cam.target)),
        fov_deg=float(cam.fov),
        lights={k: list(map(float, v)) for k, v in lights.items()},
        sun_angle_deg=float(sun_angle_deg),
        samples=int(samples),
        ground_size=float(ground_size),
        ground_gray=int(ground_gray),
        attached=attached,
    )
    pj = os.path.join(tmp, 'params.json')
    with open(pj, 'w', encoding='utf-8') as fh:
        json.dump(params, fh, ensure_ascii=False, indent=2)

    def _emit(pct: float, text: str, to_console: bool = True):
        if echo and to_console:
            print('[CastSpin/Blender] ' + text, flush=True)
        if on_status:
            on_status(pct, text)

    range_lbl = ('frame #%d' % f_start) if f_start == f_end else ('frames %d-%d (%d total)' % (f_start, f_end, total_frames))
    _emit(0.0, 'Launching %s | %s | %d px | %d samples | sun %.1f deg'
          % (os.path.basename(exe), range_lbl, int(res), int(samples), float(sun_angle_deg)))

    cmd = [exe, '-b', '--factory-startup', '--python', BPY, '--', pj]
    if progress:
        progress(0, total_frames)
    lines = []
    rc = -1
    t_start = time.monotonic()
    t_render_start = None
    last_sample_echo = 0.0
    cur_pass_done = 0
    cur_total_passes = total_frames * ((len(lights) if (attached != 'none' and len(lights) > 1) else 1) + len(lights))
    cur_frame_idx = 0
    cur_frame_num = f_start
    cancelled = False
    stop_watch = threading.Event()
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
            bufsize=1,
        )
        if cancel_event is not None:
            def _watch_cancel():
                while not stop_watch.is_set():
                    if cancel_event.is_set():
                        try:
                            proc.terminate()
                        except Exception:
                            pass
                        try:
                            proc.wait(timeout=2.0)
                        except Exception:
                            try:
                                proc.kill()
                            except Exception:
                                pass
                        break
                    stop_watch.wait(0.15)
            threading.Thread(target=_watch_cancel, daemon=True).start()
        assert proc.stdout is not None
        for line in proc.stdout:
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                break
            lines.append(line)
            s = line.strip()
            now = time.monotonic()
            if s.startswith('[bpy] '):
                tok = s[6:].strip()
                if tok.startswith('cycles device:'):
                    dev = tok.split(':', 1)[1].strip()
                    _emit(1.0, 'Cycles device: %s | initializing geometry...' % dev)
                elif tok.startswith('RANGE '):
                    t_render_start = now
                    _emit(2.0, 'Scene ready (%s) | rendering...' % tok[6:])
                elif tok.startswith('PASS '):
                    # Format: PASS p_done/p_tot frame=F idx=I/N layer=L
                    parts = tok.split()
                    pd_s, pt_s = parts[1].split('/', 1)
                    cur_pass_done = int(pd_s)
                    cur_total_passes = max(1, int(pt_s))
                    kv = dict(p.split('=', 1) for p in parts[2:] if '=' in p)
                    cur_frame_num = int(kv.get('frame', cur_frame_num))
                    idx_s = kv.get('idx', '0/0')
                    layer = kv.get('layer', '')
                    pct = 100.0 * cur_pass_done / cur_total_passes
                    elapsed = now - (t_render_start or t_start)
                    eta = (elapsed / cur_pass_done) * (cur_total_passes - cur_pass_done)
                    msg = ('Frame %s (#%04d) | %s | pass %d/%d (%.1f%%) | elapsed %s | ETA %s'
                           % (idx_s, cur_frame_num, layer, cur_pass_done, cur_total_passes,
                              pct, _fmt_dur(elapsed), _fmt_dur(eta)))
                    _emit(pct, msg)
                elif tok.startswith('FRAME '):
                    parts = tok.split()
                    fi_s, fn_s = parts[1].split('/', 1)
                    cur_frame_idx = int(fi_s)
                    if progress:
                        progress(cur_frame_idx, int(fn_s))
                elif '/' in tok:
                    parts = tok.split('/', 1)
                    if parts[0].isdigit() and parts[1].isdigit() and progress:
                        progress(int(parts[0]), int(parts[1]))
            elif 'Sample ' in s and '/' in s and (now - last_sample_echo) >= 1.5:
                # Blender Cycles prints lines like: Fra:1 Mem:42M | Sample 16/48
                samp_part = s.split('Sample ', 1)[1].split()[0]
                if '/' in samp_part:
                    sp = samp_part.split('/', 1)
                    if sp[0].isdigit() and sp[1].isdigit():
                        last_sample_echo = now
                        frac = (cur_pass_done + float(sp[0]) / max(1.0, float(sp[1]))) / max(1, cur_total_passes)
                        pct = min(99.5, 100.0 * frac)
                        elapsed = now - (t_render_start or t_start)
                        msg = ('Rendering frame %d/%d (#%04d) | Sample %s | %.1f%% | elapsed %s'
                               % (min(total_frames, cur_frame_idx + 1), total_frames,
                                  cur_frame_num, samp_part, pct, _fmt_dur(elapsed)))
                        _emit(pct, msg)
            if now - t_start > timeout:
                proc.kill()
                proc.wait()
                return dict(
                    ok=False,
                    msg='Blender timed out after %d s' % timeout,
                    cmd=' '.join(cmd),
                    log_tail=''.join(lines)[-3000:],
                )
        rc = proc.wait()
        if cancel_event is not None and cancel_event.is_set():
            cancelled = True
    finally:
        stop_watch.set()
        shutil.rmtree(tmp, ignore_errors=True)
    tail = ''.join(lines)[-3000:]
    if cancelled:
        _emit(0.0, 'Cancelled by user.')
        return dict(
            ok=False,
            cancelled=True,
            msg='Cancelled by user',
            cmd=' '.join(cmd),
            log_tail=tail,
        )
    ok = (
        rc == 0
        and os.path.isdir(os.path.join(out_dir, 'object'))
        and len(os.listdir(os.path.join(out_dir, 'object'))) > 0
    )
    if ok:
        try:
            _emit(98.5, 'Converting Cycles shadow passes to RGBA alpha...')
            convert_shadow(out_dir, list(lights))
            if not keep_raw:
                shutil.rmtree(os.path.join(out_dir, 'shadow_raw'), ignore_errors=True)
            if export_composite:
                _emit(99.2, 'Compositing RGB object + shadow frames (delta=%+d deg, bg=%s)...'
                      % (int(round(delta_deg)), bg_rgb))
                n_comp = export_composites(
                    out_dir, list(lights),
                    frame_start=f_start, frame_end=f_end,
                    delta_deg=int(round(delta_deg)), n_frames=n_tot,
                    bg=bg_rgb,
                )
                _emit(99.6, 'Saved %d composite RGB frame(s) -> composite/{%s}/'
                      % (n_comp, ','.join(lights)))
            gifs = {}
            if export_gif and total_frames >= 2:
                _emit(99.8, 'Encoding animated GIF preview(s)...')
                for lt in lights:
                    gif_p = os.path.join(out_dir, 'preview_%s.gif' % lt)
                    n_g = comp_mod.save_gif_from_dir(
                        os.path.join(out_dir, 'composite', lt), gif_p, fps=gif_fps
                    )
                    if n_g:
                        gifs[lt] = os.path.basename(gif_p)
            meta = dict(
                renderer='blender_cycles',
                blender_exe=exe,
                mesh=dict(verts=mesh.n_verts, tris=mesh.n_tris),
                params=dict(
                    frames=n_tot,
                    res=int(res),
                    init_offset=float(init_offset),
                    fov_deg=float(cam.fov),
                    attached=attached,
                    sun_angle_deg=float(sun_angle_deg),
                    samples=int(samples),
                ),
                lights=list(lights),
                angle_law='theta(f) = init_offset + (f-1)*360/(frames-1)',
            )
            if f_start != 1 or f_end != n_tot:
                meta['frame_range'] = [f_start, f_end]
            if export_composite:
                meta['composite'] = dict(
                    delta_deg=int(round(delta_deg)),
                    bg=list(bg_rgb),
                    layers={lt: 'composite/' + lt for lt in lights},
                )
            if gifs:
                meta['gifs'] = gifs
            with open(os.path.join(out_dir, 'render_params.json'), 'w', encoding='utf-8') as fh:
                json.dump(meta, fh, ensure_ascii=False, indent=2)
            _emit(100.0, 'Completed %d frame(s) in %s -> %s'
                  % (total_frames, _fmt_dur(time.monotonic() - t_start), out_dir))
        except Exception as e:                              # noqa: BLE001
            return dict(
                ok=False,
                msg='Shadow alpha conversion failed: %r' % (e,),
                cmd=' '.join(cmd),
                log_tail=tail,
            )
    else:
        _emit(0.0, 'Failed (Blender exited with code %s)' % rc)
    return dict(
        ok=ok,
        msg='Completed (%s)' % range_lbl if ok else 'Blender exited with code %s' % rc,
        cmd=' '.join(cmd),
        log_tail=tail,
    )


def convert_shadow(out_dir: str, keys, bright_pct: float = 90.0) -> int:
    """Convert white-ground Cycles occlusion images (shadow_raw/RGB) to black+alpha RGBA."""
    from PIL import Image

    n_done = 0
    for k in keys:
        raw = os.path.join(out_dir, 'shadow_raw', k)
        dst = os.path.join(out_dir, 'shadow', k)
        if not os.path.isdir(raw):
            continue
        os.makedirs(dst, exist_ok=True)
        files = sorted(f for f in os.listdir(raw) if f.lower().endswith('.png'))
        samples = []
        for f in files[:: max(1, len(files) // 6)]:
            a = np.asarray(Image.open(os.path.join(raw, f)).convert('L'), float)
            samples.append(np.percentile(a, bright_pct))
        l_ref = max(1.0, float(np.median(samples)) if samples else 255.0)
        for f in files:
            a = np.asarray(Image.open(os.path.join(raw, f)).convert('L'), float)
            alpha = np.clip(1.0 - a / l_ref, 0.0, 1.0)
            img = np.zeros(a.shape + (4,), np.uint8)
            img[:, :, 3] = (alpha * 255.0 + 0.5).astype(np.uint8)
            Image.fromarray(img, 'RGBA').save(os.path.join(dst, f))
            n_done += 1
    return n_done


def export_composites(out_dir: str, keys, frame_start: int = 1, frame_end: int | None = None,
                      delta_deg: int = 0, n_frames: int = 360,
                      bg: tuple[int, int, int] = (194, 192, 194)) -> int:
    """Alpha-composite object + shadow RGBA layers into ready-to-view RGB PNGs under composite/<light>/."""
    from PIL import Image

    obj_root = os.path.join(out_dir, 'object')
    if frame_end is None:
        nums = sorted(
            int(os.path.splitext(f)[0])
            for f in os.listdir(obj_root)
            if f.lower().endswith('.png') and os.path.splitext(f)[0].isdigit()
        )
    else:
        nums = list(range(int(frame_start), int(frame_end) + 1))

    n_done = 0
    for k in keys:
        obj_dir = os.path.join(out_dir, 'object_' + k)
        if not os.path.isdir(obj_dir):
            obj_dir = obj_root
        shd_dir = os.path.join(out_dir, 'shadow', k)
        if not os.path.isdir(shd_dir):
            continue
        dst_dir = os.path.join(out_dir, 'composite', k)
        os.makedirs(dst_dir, exist_ok=True)
        for f in nums:
            p_obj = os.path.join(obj_dir, '%04d.png' % f)
            if not os.path.isfile(p_obj):
                continue
            g = ((f - 1 - int(round(delta_deg))) % max(1, int(n_frames))) + 1
            p_shd = os.path.join(shd_dir, '%04d.png' % g)
            if not os.path.isfile(p_shd):
                p_shd = os.path.join(shd_dir, '%04d.png' % f)
            if not os.path.isfile(p_shd):
                continue
            obj_im = Image.open(p_obj).convert('RGBA')
            shd_im = Image.open(p_shd).convert('RGBA')
            base = Image.new('RGBA', obj_im.size, tuple(bg) + (255,))
            base = Image.alpha_composite(base, shd_im)
            base = Image.alpha_composite(base, obj_im)
            base.convert('RGB').save(os.path.join(dst_dir, '%04d.png' % f))
            n_done += 1
    return n_done
