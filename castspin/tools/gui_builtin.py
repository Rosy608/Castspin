# -*- coding: utf-8 -*-
"""tools/gui_builtin.py — Automated verification of CastSpin GUI startup and built-in rods."""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
sys.path.insert(0, ROOT)

from castspin import gui                                    # noqa: E402

LOG = []


def log(s: str):
    LOG.append(s)
    print(s)


def _load_font(size: int = 14):
    for name in ('arial.ttf', 'DejaVuSans.ttf', 'segoeui.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def frames_of(app, f: int = 1, d: int = 0):
    img, oc, _ = app._render_mesh(f, d, 1)
    return np.asarray(img.convert('L'), float), oc


def main():
    app = gui.App()
    app.update()
    errs = []
    app.report_callback_exception = lambda *a: errs.append(a)

    # 1. Startup state
    assert app.mesh3d is not None, 'Startup must load a 3D mesh'
    n = app.mesh_raw.n_tris
    log('1) Startup 3D: tris=%d, pivot=%s, init_offset=%.1f, cam_tz=%.2f'
        % (n, app._pivot_used, app._init_offset(), app.mesh_cam.target[2]))
    assert 400 < n < 900, 'Unexpected built-in rod triangle count: %d' % n
    assert app.pivot.get() == 'Keep native axis'

    # 2. Long vs. short rod
    img_l, cov_l = frames_of(app)
    app.builtin_long.set(False)
    app.use_builtin(False)
    app.update()
    img_s, cov_s = frames_of(app)
    diff = int((np.abs(img_l - img_s) > 3).sum())
    a_l, a_s = int((cov_l > 0.5).sum()), int((cov_s > 0.5).sum())
    log('2) Long vs. Short rod: diff_px=%d, silhouette_area=%d -> %d' % (diff, a_l, a_s))
    assert diff > 2000 and a_s < a_l

    # 3. All 6 camera presets
    for name in gui.CAM_PRESETS:
        app.preset.set(name)
        app._on_preset()
        app.update()
    log('3) All %d camera presets cycled cleanly' % len(gui.CAM_PRESETS))

    # 4. Ground grid toggle
    app.grid_on.set(True)
    app._grid_cache = None
    g_on, _ = frames_of(app)
    app.grid_on.set(False)
    g_off, _ = frames_of(app)
    gdiff = int((np.abs(g_on - g_off) > 3).sum())
    log('4) Ground grid on/off diff_px=%d' % gdiff)
    assert gdiff > 500

    # 5. Light preset response
    app.light_preset.set('Backlit 45/180')
    app._on_light_preset()
    app.update()
    lit, _ = frames_of(app)
    ldiff = int((np.abs(g_off - lit) > 3).sum())
    log('5) Backlit preset diff_px=%d' % ldiff)
    assert ldiff > 500
    app._reset_light()
    app.update()

    # 6. Export 2x2 diagnostic contact sheet
    tiles = []
    for long, pname in (
        (True, 'Standard 47.7 deg'),
        (False, 'Standard 47.7 deg'),
        (True, 'Top-Down 65 deg'),
        (False, 'Top-Down 65 deg'),
    ):
        if long != bool(app.builtin_long.get()):
            app.builtin_long.set(long)
            app.use_builtin(long, quiet=True)
        app.preset.set(pname)
        app._on_preset()
        app.grid_on.set(True)
        app._grid_cache = None
        app.update()
        img, _, _ = app._render_mesh(1, 0, 2)
        tiles.append((('Long' if long else 'Short') + ' | ' + pname, img))

    W = 300
    font = _load_font(14)
    sheet = Image.new('RGB', (2 * W, 2 * (W + 24)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(tiles):
        x, y = (i % 2) * W, (i // 2) * (W + 24)
        sheet.paste(im.convert('RGB').resize((W, W), Image.LANCZOS), (x, y))
        d.text((x + 6, y + W + 4), name, fill=(0, 0, 0), font=font)
    out = os.path.join(ROOT, 'out', 'gui_builtin.png')
    sheet.save(out)
    log('6) Saved diagnostic sheet -> out/gui_builtin.png')

    app.destroy()
    log('Tk callback exceptions: %d' % len(errs))
    if errs:
        for e in errs[:3]:
            log('  %r' % (e,))
        return 1
    log('RESULT: PASS')
    return 0


if __name__ == '__main__':
    code = 1
    try:
        code = main()
    except Exception:                                       # noqa: BLE001
        import traceback
        log(traceback.format_exc())
    with open(os.path.join(ROOT, 'out', 'gui_builtin.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOG) + '\n')
    sys.exit(code)
