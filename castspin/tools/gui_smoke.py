# -*- coding: utf-8 -*-
"""tools/gui_smoke.py — End-to-end GUI smoke test across built-in rod and bundled demo mesh."""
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
    from castspin import builtin, gui
    from castspin.generate import DEFAULTS, make_camera, place
    from castspin.mesh import load as load_mesh

    app = gui.App()
    app.update()
    errs = []
    app.report_callback_exception = lambda *a: errs.append(a)

    p('Window %dx%d | canvas items=%d | tree rows=%d'
      % (app.winfo_width(), app.winfo_height(),
         len(app.canvas.find_all()), len(app.tree.get_children())))
    p('Built-in status:', app.status.cget('text'))

    mp = os.path.join(builtin.ASSET_DIR, 'demo_chair.obj')
    assert os.path.isfile(mp), 'Missing bundled demo mesh: %s' % mp
    raw = load_mesh(mp)
    p('Loaded demo mesh: verts=%d tris=%d issues=%s' % (raw.n_verts, raw.n_tris, raw.issues() or 'none'))
    prm = dict(DEFAULTS, up_axis='y')
    m = place(raw, prm)
    app.mesh_raw = raw
    app.mesh3d, app.mesh_cam, app.mesh_path = m, make_camera(m, prm), mp
    app.up_axis.set('Y-up')
    app.render()
    app.update()
    p('Mesh status:', app.status.cget('text'))
    p('Metadata table:', [app.tree.item(i)['values'] for i in app.tree.get_children()])

    app.set_delta(30)
    app.update()
    p('Delta=+30 ->', app.status.cget('text'))

    app.sl_frame.set(180)
    app._on_frame()
    app.update()
    p('Frame 180 ->', app.status.cget('text'))

    app.mode.set(gui.MODE_MASK)
    app.render()
    app.update()
    p('Mask alignment items=%d' % len(app.canvas.find_all()))

    app.mode.set(gui.MODE_COMPOSITE)
    app.show_shd.set(False)
    app.render()
    app.update()
    p('Hide shadow toggle ok')

    img, _, _ = app._render_mesh(180, 30, 2)
    out = os.path.join(ROOT, 'out', 'gui_mesh_frame.png')
    img.save(out)
    p('Saved frame ->', os.path.basename(out))

    app.builtin_long.set(True)
    app.use_builtin(True)
    app.update()
    p('Restored built-in rod:', app.status.cget('text'))

    app.destroy()
    assert not errs, 'Tk callback exceptions: %r' % (errs,)
    p('RESULT: PASS')
    return 0


if __name__ == '__main__':
    code = 1
    try:
        code = main()
    except Exception:                                       # noqa: BLE001
        p('RESULT: FAIL')
        p(traceback.format_exc())
    with open(os.path.join(ROOT, 'out', 'gui_smoke.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOG) + '\n')
    sys.exit(code)
