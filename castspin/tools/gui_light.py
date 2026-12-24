# -*- coding: utf-8 -*-
"""tools/gui_light.py — Automated verification of CastSpin GUI illuminant controls."""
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


def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


def _load_font(size: int = 13):
    for name in ('arial.ttf', 'DejaVuSans.ttf', 'segoeui.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render(app, f: int = 1, d: int = 0):
    img, obj, shd = app._render_mesh(f, d, 1)
    return np.asarray(img.convert('L'), float), obj, shd


def sbox(cov, thr: float = 0.05):
    ys, xs = np.nonzero(cov > thr)
    if not len(xs):
        return None
    return dict(
        x0=xs.min(), x1=xs.max(), y0=ys.min(), y1=ys.max(),
        w=xs.max() - xs.min() + 1, h=ys.max() - ys.min() + 1,
        cx=xs.mean(), cy=ys.mean(), area=int((cov > thr).sum()),
    )


def main():
    app = gui.App()
    app.update()
    errs = []
    app.report_callback_exception = lambda *a: errs.append(a)
    fails = []

    # 1-2. Cycle all illuminant presets
    shots = {}
    for name in gui.LIGHT_PRESETS:
        app.light_preset.set(name)
        app._on_light_preset()
        app.update()
        el, az = gui.LIGHT_PRESETS[name]
        if abs(app.light_elev.get() - el) > 1e-6 or abs(app.light_azim.get() - az) > 1e-6:
            fails.append('%s did not update state' % name)
        img, _, shd = render(app)
        shots[name] = (img, shd)
        b = sbox(shd)
        log('1) %-20s bbox %dx%d  centroid (%.1f, %.1f)  area %d'
            % (name, b['w'], b['h'], b['cx'], b['cy'], b['area']))
    names = list(shots)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            d = int((np.abs(shots[names[i]][0] - shots[names[j]][0]) > 3).sum())
            if d == 0:
                fails.append('Presets %s and %s produced identical images' % (names[i], names[j]))
    log('2) All %d presets produce pairwise distinct images' % len(names))

    # 3. Left/Right bilateral mirroring
    app.light_preset.set(gui.LIGHT_DEFAULT)
    app._on_light_preset()
    app.update()
    _, _, shd_l = render(app)
    app.light_preset.set('Default RL 48/+133')
    app._on_light_preset()
    app.update()
    _, _, shd_r = render(app)
    bl, br = sbox(shd_l), sbox(shd_r)
    dx_l, dx_r = bl['cx'] - 540 / 2.0, br['cx'] - 540 / 2.0
    log('3) Bilateral mirror: LL cx offset %+.1f px, RL %+.1f px' % (dx_l, dx_r))
    if not (dx_l * dx_r < 0):
        fails.append('LL and RL shadows did not cast to opposite sides')

    # 4. Lower elevation -> longer shadow
    lens = {}
    for el in (85.0, 45.0, 20.0):
        app.sl_lelev.set(el)
        app.sl_lazim.set(-60.0)
        app._on_light()
        app.update()
        _, _, shd = render(app)
        b = sbox(shd)
        lens[el] = (max(b['w'], b['h']), b['area'])
        log('4) Elev %2.0f deg -> max_span %3d px, area %5d' % (el, lens[el][0], lens[el][1]))
    if not (lens[85.0][0] < lens[45.0][0] < lens[20.0][0]):
        fails.append('Shadow did not lengthen as elevation decreased: %r' % (lens,))
    if app.light_preset.get() != gui.LIGHT_CUSTOM:
        fails.append('Slider drag did not switch preset to Custom: %r' % app.light_preset.get())

    # 5. Reset button
    app._reset_light()
    app.update()
    if app.light_preset.get() != gui.LIGHT_DEFAULT:
        fails.append('Reset did not restore default light preset')
    log('5) Reset -> %s (%.0f/%+.0f deg)' % (
        app.light_preset.get(), app.light_elev.get(), app.light_azim.get(),
    ))

    # 6. Export light-pair bilateral symmetry
    pair = app._lights_for_export()
    if not (
        abs(pair['LL'][0] + pair['RL'][0]) < 1e-9
        and abs(pair['LL'][1] - pair['RL'][1]) < 1e-9
        and abs(pair['LL'][2] - pair['RL'][2]) < 1e-9
    ):
        fails.append('Export light pair not symmetric: %r' % (pair,))
    log('6) Export light pair LL=%s  RL=%s' % (np.round(pair['LL'], 3), np.round(pair['RL'], 3)))

    # 7. Controls persist across mesh switches
    vals = tuple(app.cb_light.cget('values'))
    if vals != tuple(gui.LIGHT_PRESETS.keys()) + (gui.LIGHT_CUSTOM,):
        fails.append('Light dropdown mismatch: %r' % (vals,))
    app.builtin_long.set(False)
    app.use_builtin(False)
    app.update()
    if tuple(app.cb_light.cget('values')) != vals:
        fails.append('Light dropdown changed after switching rod')
    app.light_preset.set('Low-Right 20/+60')
    app._on_light_preset()
    app.update()
    app.builtin_long.set(True)
    app.use_builtin(True)
    app.update()

    # Export contact sheet
    W = 260
    font = _load_font(13)
    cols = 4
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * W, rows * (W + 22)), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        x, y = (i % cols) * W, (i // cols) * (W + 22)
        sheet.paste(
            Image.fromarray(shots[name][0].astype(np.uint8)).convert('RGB').resize((W, W), Image.LANCZOS),
            (x, y),
        )
        d.text((x + 5, y + W + 3), name, fill=(0, 0, 0), font=font)
    sheet.save(os.path.join(ROOT, 'out', 'gui_light.png'))
    log('Saved diagnostic sheet -> out/gui_light.png')

    app.destroy()
    log('Tk callback exceptions: %d' % len(errs))
    for e in errs[:3]:
        log('  %r' % (e,))
    for f in fails:
        log('  FAIL: ' + f)
    log('RESULT: ' + ('PASS' if not (fails or errs) else 'FAIL'))
    return 0 if not (fails or errs) else 1


if __name__ == '__main__':
    code = 1
    try:
        code = main()
    except Exception:                                       # noqa: BLE001
        import traceback
        log(traceback.format_exc())
    with open(os.path.join(ROOT, 'out', 'gui_light.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOG) + '\n')
    sys.exit(code)
