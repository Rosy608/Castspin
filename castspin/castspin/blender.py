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
import time

import numpy as np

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


def render(mesh: Mesh, out_dir: str, cam, lights: dict, frames: int = 360,
           res: int = 540, init_offset: float = 45.0, attached: str = 'none',
           sun_angle_deg: float = 0.5, samples: int = 48, ground_size: float = 60.0,
           ground_gray: int = 213, blender: str | None = None,
           progress=None, timeout: int = 7200) -> dict:
    """Invoke headless Blender Cycles to render object and dual-illuminant shadow layers."""
    exe = find_blender(blender)
    if not exe:
        return dict(
            ok=False,
            msg='Blender not found. Click "Blender Path..." in the GUI, pass --blender, '
                'or set environment variable %s.' % ENV,
            cmd='',
            log_tail='',
        )
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='castspin_bpy_')
    geom = os.path.join(tmp, 'geom.npz')
    save_geom(mesh, geom)

    params = dict(
        geom_npz=geom,
        out_dir=os.path.abspath(out_dir),
        frames=int(frames),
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

    cmd = [exe, '-b', '--factory-startup', '--python', BPY, '--', pj]
    if progress:
        progress(0, frames)
    lines = []
    rc = -1
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        t_start = time.monotonic()
        assert proc.stdout is not None
        for line in proc.stdout:
            lines.append(line)
            if progress and line.startswith('[bpy] '):
                tok = line[6:].strip()
                if '/' in tok:
                    parts = tok.split('/', 1)
                    if parts[0].isdigit() and parts[1].isdigit():
                        progress(int(parts[0]), int(parts[1]))
            if time.monotonic() - t_start > timeout:
                proc.kill()
                proc.wait()
                return dict(
                    ok=False,
                    msg='Blender timed out after %d s' % timeout,
                    cmd=' '.join(cmd),
                    log_tail=''.join(lines)[-3000:],
                )
        rc = proc.wait()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    tail = ''.join(lines)[-3000:]
    ok = (
        rc == 0
        and os.path.isdir(os.path.join(out_dir, 'object'))
        and len(os.listdir(os.path.join(out_dir, 'object'))) > 0
    )
    if ok:
        try:
            convert_shadow(out_dir, list(lights))
            meta = dict(
                renderer='blender_cycles',
                blender_exe=exe,
                mesh=dict(verts=mesh.n_verts, tris=mesh.n_tris),
                params=dict(
                    frames=int(frames),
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
            with open(os.path.join(out_dir, 'render_params.json'), 'w', encoding='utf-8') as fh:
                json.dump(meta, fh, ensure_ascii=False, indent=2)
        except Exception as e:                              # noqa: BLE001
            return dict(
                ok=False,
                msg='Shadow alpha conversion failed: %r' % (e,),
                cmd=' '.join(cmd),
                log_tail=tail,
            )
    return dict(
        ok=ok,
        msg='Completed' if ok else 'Blender exited with code %s' % rc,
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
