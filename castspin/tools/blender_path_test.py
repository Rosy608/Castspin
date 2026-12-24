# -*- coding: utf-8 -*-
"""tools/blender_path_test.py — Unit test for Blender executable discovery and persistence."""
from __future__ import annotations

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
os.makedirs(os.path.join(ROOT, 'out'), exist_ok=True)
sys.path.insert(0, ROOT)

from castspin import blender as B                           # noqa: E402

LOG = []


def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)
    print(s)


def backup_conf():
    p = B.CONF_NAMES[0]
    old = open(p, 'rb').read() if os.path.isfile(p) else None
    return p, old


def restore_conf(p, old):
    if old is None:
        if os.path.isfile(p):
            os.remove(p)
    else:
        open(p, 'wb').write(old)


def main():
    p, old = backup_conf()
    fails = []
    try:
        fake = os.path.join(ROOT, 'castspin', 'blender.py')
        assert os.path.isfile(fake)

        # 1. Persist and reload
        where = B.conf_write(fake, 'Blender Test 9.9')
        log('1) Saved config ->', where)
        if B.remembered() != fake:
            fails.append('remembered() did not return persisted path')
        log('   remembered() =', B.remembered())

        # 2. Stale path ignored gracefully
        with open(B.CONF_NAMES[0], 'w', encoding='utf-8') as fh:
            json.dump({'path': r'C:\definitely\not\here\blender.exe'}, fh)
        if B.remembered() is not None:
            fails.append('Stale path was erroneously accepted')
        log('2) Stale path -> remembered() =', B.remembered())

        # 3. Resolution precedence
        os.environ[B.ENV] = fake
        try:
            if B.find_blender(fake) != fake:
                fails.append('Explicit argument did not take precedence')
            if B.find_blender() != fake:
                fails.append('Environment variable %s did not take precedence' % B.ENV)
            log('3) Precedence ok (%s)' % os.path.basename(fake))
        finally:
            os.environ.pop(B.ENV, None)

        # 4. blender-launcher.exe normalization
        lb = os.path.join(ROOT, 'out', '_bpytest', 'blender-launcher.exe')
        bx = os.path.join(ROOT, 'out', '_bpytest', 'blender.exe')
        os.makedirs(os.path.dirname(lb), exist_ok=True)
        open(lb, 'w').close()
        open(bx, 'w').close()
        got = B.normalize_exe(lb)
        if got != bx:
            fails.append('launcher normalization failed: %r' % got)
        log('4) blender-launcher.exe ->', os.path.basename(got))
        shutil.rmtree(os.path.dirname(lb), ignore_errors=True)

        # 5. Missing Blender graceful message
        old_cand = list(B.CANDIDATES)
        old_which = shutil.which
        old_remembered = B.remembered
        try:
            B.CANDIDATES[:] = []
            shutil.which = lambda *a, **k: None
            B.remembered = lambda: None
            os.environ.pop(B.ENV, None)
            os.environ.pop(B.LEGACY_ENV, None)
            r = B.render(
                object.__new__(type('M', (), {'verts': [], 'tris': []})),
                os.path.join(ROOT, 'out', '_bpytest_out'), None, {},
            )
            if r['ok'] or 'Blender not found' not in r['msg']:
                fails.append('Unexpected missing-Blender message: %r' % r['msg'])
            log('5) Missing-Blender message ->', r['msg'].replace('\n', ' '))
        finally:
            B.CANDIDATES[:] = old_cand
            shutil.which = old_which
            B.remembered = old_remembered
    finally:
        restore_conf(p, old)

    for f in fails:
        log('  FAIL: ' + f)
    log('RESULT: ' + ('PASS' if not fails else 'FAIL'))
    return 0 if not fails else 1


if __name__ == '__main__':
    code = 1
    try:
        code = main()
    except Exception:                                       # noqa: BLE001
        import traceback
        log(traceback.format_exc())
    with open(os.path.join(ROOT, 'out', 'blender_path_test.log'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(LOG) + '\n')
    sys.exit(code)
