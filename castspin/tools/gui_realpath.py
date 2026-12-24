# -*- coding: utf-8 -*-
"""tools/gui_realpath.py — Real-path GUI regression test via load_model() and interactive widgets."""
from __future__ import annotations

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
sys.path.insert(0, ROOT)

LOG = []


def p(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


def main():
    import tkinter.filedialog as fd
    import numpy as np
    from castspin import builtin, gui

    errors = []
    ok = True
    app = gui.App()
    app.update()

    app._tk_error = lambda exc, val, tb: errors.append('%s: %s' % (exc.__name__, val))
    app.report_callback_exception = app._tk_error

    mp = os.path.join(builtin.ASSET_DIR, 'demo_chair.obj')
    assert os.path.isfile(mp), 'Missing demo mesh: %s' % mp
    fd.askopenfilename = lambda **kw: mp
    gui.filedialog.askopenfilename = fd.askopenfilename

    p('=== Real load_model() ===')
    app.load_model()
    app.update()
    p('mesh_raw =', None if app.mesh_raw is None else '%d verts' % app.mesh_raw.n_verts)
    p('mesh_path =', os.path.basename(app.mesh_path or ''))
    p('_light_vec =', 'OK' if app._light_vec is not None else 'None')
    if app.mesh_raw is None:
        ok = False
        p('FAIL: load_model did not set mesh_raw')

    def shot():
        img, _, _ = app._render_mesh(int(app.frame.get()), int(app.delta.get()), 1)
        return np.asarray(img).astype(np.int16)

    base = shot()
    p('Rendered frame shape:', base.shape)

    p('=== Up-Axis switching ===')
    for ax in ('Y-up', 'X-up', 'Z-up'):
        app.up_axis.set(ax)
        app._reload_mesh()
        app.update()
        s = shot()
        p('  up_axis=%-5s diff_px=%d errors=%d'
          % (ax, int((np.abs(s - base).sum(axis=2) > 8).sum()), len(errors)))

    # Set Y-up for demo_chair and recapture base
    app.up_axis.set('Y-up')
    app._reload_mesh()
    app.update()
    base = shot()

    p('=== Lift / X / Y sliders ===')
    for v in (0.9, 1.3):
        app.sl_lift.set(v)
        app._on_pos()
        app.update()
        s = shot()
        p('  lift=%.1f changed=%s errors=%d' % (v, bool(np.abs(s - base).sum() > 0), len(errors)))
    app.sl_ox.set(0.3)
    app._on_pos()
    app.update()
    s = shot()
    p('  off_x=+0.30 diff_px=%d errors=%d' % (int((np.abs(s - base).sum(axis=2) > 8).sum()), len(errors)))
    app.sl_oy.set(-0.25)
    app._on_pos()
    app.update()
    s = shot()
    p('  off_y=-0.25 diff_px=%d errors=%d' % (int((np.abs(s - base).sum(axis=2) > 8).sum()), len(errors)))

    p('=== Reset placement ===')
    app._reset_pos()
    app.update()
    s = shot()
    p('  diff_from_base=%d (expected 0) errors=%d'
      % (int((np.abs(s - base).sum(axis=2) > 8).sum()), len(errors)))

    p('=== Pivot modes ===')
    for pv in ('Bounding box', 'Vertex mean', 'Volume centroid', 'Auto (min wobble)'):
        app.pivot.set(pv)
        app._pivot_used = None
        app._reload_mesh()
        app.update()
        p('  pivot=%-18s resolved=%s errors=%d' % (pv, app._pivot_used, len(errors)))

    p('=== Attached shading ===')
    for at in ('Consistent (true light)', 'Reversed (fake light)', 'None (flat white)'):
        app.attached.set(at)
        app.render()
        app.update()
        s = shot()
        p('  %-24s range=%d-%d errors=%d' % (at, s.min(), s.max(), len(errors)))

    p('=== Follow camera toggle ===')
    for flag in (False, True):
        app.follow.set(flag)
        app._reload_mesh()
        app.update()
        p('  follow=%-5s ok errors=%d' % (flag, len(errors)))

    app.destroy()
    if errors:
        ok = False
        p('FAIL: captured Tk callback exceptions:')
        for e in errors[:10]:
            p('  ', e)
    p('RESULT:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    code = 1
    try:
        code = main()
    except Exception:                                       # noqa: BLE001
        p('EXCEPTION')
        p(traceback.format_exc())
        p('RESULT: FAIL')
    with open(os.path.join(ROOT, 'out', 'gui_realpath.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOG) + '\n')
    sys.exit(code)
