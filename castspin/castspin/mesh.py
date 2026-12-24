# -*- coding: utf-8 -*-
"""castspin.mesh — Stand-alone 3D mesh loaders (.obj, .ply, .stl, .3ds), normalization,
up-axis orientation, pivot centering, and vertex-clustering decimation.
"""
from __future__ import annotations

import os
import struct
from dataclasses import dataclass

import numpy as np


@dataclass
class Mesh:
    verts: np.ndarray          # (N, 3) float64
    tris: np.ndarray           # (M, 3) int32
    name: str = 'mesh'

    @property
    def n_verts(self):
        return len(self.verts)

    @property
    def n_tris(self):
        return len(self.tris)

    def bounds(self):
        return self.verts.min(0), self.verts.max(0)

    def size(self):
        lo, hi = self.bounds()
        return hi - lo

    def center(self):
        lo, hi = self.bounds()
        return (lo + hi) / 2

    def radius(self):
        return float(np.linalg.norm(self.verts - self.center(), axis=1).max())

    def orient_up(self, up_axis: str = 'z') -> 'Mesh':
        """Rotate mesh so the specified source axis points along +Z (vertical).

        Supported up_axis values: 'z' (identity), 'y' (common in ShapeNet/OBJ),
        'x', '-z', '-y', '-x'. Preserves right-handed orientation.
        """
        ax = (up_axis or 'z').strip().lower()
        if ax in ('z', '+z'):
            return self
        v = self.verts
        if ax in ('y', '+y'):
            # Rotate +90 deg around X: (x, y, z) -> (x, -z, y)
            nv = np.column_stack([v[:, 0], -v[:, 2], v[:, 1]])
        elif ax == '-y':
            # Rotate -90 deg around X: (x, y, z) -> (x, z, -y)
            nv = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
        elif ax in ('x', '+x'):
            # Rotate -90 deg around Y: (x, y, z) -> (-z, y, x)
            nv = np.column_stack([-v[:, 2], v[:, 1], v[:, 0]])
        elif ax == '-x':
            # Rotate +90 deg around Y: (x, y, z) -> (z, y, -x)
            nv = np.column_stack([v[:, 2], v[:, 1], -v[:, 0]])
        elif ax == '-z':
            # Rotate 180 deg around X: (x, y, z) -> (x, -y, -z)
            nv = np.column_stack([v[:, 0], -v[:, 1], -v[:, 2]])
        else:
            raise ValueError('Unsupported up_axis %r (use z, y, x, -z, -y, -x)' % (up_axis,))
        return Mesh(nv.astype(float, copy=True), self.tris.copy(), self.name)

    def normalized(self, size: float = 1.0, center_xy: bool = True) -> 'Mesh':
        lo, hi = self.bounds()
        ext = hi - lo
        s = size / max(1e-12, float(ext.max()))
        v = (self.verts - (lo + hi) / 2) * s
        return Mesh(v, self.tris.copy(), self.name)

    def rotate_z(self, deg: float) -> 'Mesh':
        t = np.radians(deg)
        c, s = np.cos(t), np.sin(t)
        R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        return Mesh(self.verts @ R.T, self.tris, self.name)

    def translate(self, dz: float = 0.0, dx: float = 0.0, dy: float = 0.0) -> 'Mesh':
        return Mesh(self.verts + np.array([dx, dy, dz]), self.tris, self.name)

    def drop_to(self, z_bottom: float) -> 'Mesh':
        return self.translate(dz=z_bottom - self.bounds()[0][2])

    def volume_centroid(self) -> np.ndarray:
        """Signed-volume weighted centroid (falls back to area-weighted if degenerate)."""
        v, t = self.verts, self.tris
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        vol6 = np.einsum('ij,ij->i', a, np.cross(b, c))
        tot = vol6.sum()
        if abs(tot) < 1e-12:
            ar = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            return (a * ar[:, None]).sum(0) / max(1e-12, ar.sum())
        return ((a + b + c) / 4.0 * vol6[:, None]).sum(0) / tot

    def vertex_mean(self) -> np.ndarray:
        return self.verts.mean(0)

    def recenter(self, mode: str = 'bbox') -> 'Mesh':
        """Shift chosen pivot (bbox | mean | volume | keep) to origin."""
        if mode in (None, 'keep', 'none'):
            return Mesh(self.verts.copy(), self.tris.copy(), self.name)
        if mode == 'bbox':
            c = self.center()
        elif mode == 'mean':
            c = self.vertex_mean()
        elif mode == 'volume':
            c = self.volume_centroid()
        else:
            raise ValueError('Unknown pivot mode: %s' % mode)
        return Mesh(self.verts - c, self.tris.copy(), self.name)

    def signed_volume(self) -> float:
        v, t = self.verts, self.tris
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)

    def orient_outward(self) -> 'Mesh':
        """Ensure consistent outward triangle winding (required for back-face culling)."""
        if self.signed_volume() < 0:
            return Mesh(self.verts, self.tris[:, ::-1].copy(), self.name)
        return self

    def decimate(self, cells: int = 64) -> 'Mesh':
        """Vertex-clustering decimation for interactive ~60 fps preview."""
        if self.n_tris <= 200:
            return self
        lo, hi = self.bounds()
        h = max(1e-9, float((hi - lo).max()) / max(4, int(cells)))
        key = np.floor((self.verts - lo) / h).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        n = int(inv.max()) + 1
        cnt = np.bincount(inv, minlength=n).astype(float)
        new = np.column_stack([
            np.bincount(inv, weights=self.verts[:, d], minlength=n) / cnt
            for d in range(3)
        ])
        t = inv[self.tris]
        keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        return Mesh(new, t[keep].astype(np.int32), self.name)

    def issues(self) -> list[str]:
        out = []
        if self.n_verts == 0:
            out.append('Mesh has no vertices')
        if self.n_tris == 0:
            out.append('Mesh has no triangular faces')
        if self.n_verts > 0:
            lo, hi = self.bounds()
            ext = hi - lo
            if ext.min() < 1e-6 * max(1e-12, ext.max()):
                out.append('Degenerate flat sheet (min extent = %.2e)' % ext.min())
            if ext.max() / max(1e-12, ext.min()) > 200:
                out.append('Extreme aspect ratio (%.0f:1)' % (ext.max() / ext.min()))
        if self.n_verts > 500000:
            out.append('High vertex count (%d); CPU rendering may be slow' % self.n_verts)
        return out


def load(path: str) -> Mesh:
    return _load(path).orient_outward()


def _load(path: str) -> Mesh:
    ext = os.path.splitext(path)[1].lower()
    if ext == '.obj':
        return _load_obj(path)
    if ext == '.ply':
        return _load_ply(path)
    if ext == '.stl':
        return _load_stl(path)
    if ext == '.3ds':
        return _load_3ds(path)
    raise ValueError('Unsupported mesh format %s (supported: .obj, .ply, .stl, .3ds)' % ext)


def _load_obj(path: str) -> Mesh:
    verts, tris = [], []
    with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
        for line in fh:
            if line.startswith('v '):
                p = line.split()
                verts.append((float(p[1]), float(p[2]), float(p[3])))
            elif line.startswith('f '):
                idx = []
                for tok in line.split()[1:]:
                    i = int(tok.split('/')[0])
                    idx.append(i - 1 if i > 0 else len(verts) + i)
                for k in range(1, len(idx) - 1):
                    tris.append((idx[0], idx[k], idx[k + 1]))
    return Mesh(
        np.array(verts, float),
        np.array(tris, np.int32),
        os.path.splitext(os.path.basename(path))[0],
    )


def save_obj(mesh: 'Mesh', path: str, scale: float = 1.0, header: str = '') -> str:
    """Write Wavefront OBJ preserving exact vertex coordinates and native rotation axis."""
    v = np.asarray(mesh.verts, float) * float(scale)
    t = np.asarray(mesh.tris, np.int64) + 1
    lines = ['# CastSpin mesh: %s' % (mesh.name or 'mesh')]
    for s in (header or '').splitlines():
        lines.append('# ' + s)
    lines.append('# verts %d  tris %d  scale %g' % (len(v), len(t), scale))
    lines.append('o %s' % (mesh.name or 'mesh'))
    for p in v:
        lines.append('v %.6f %.6f %.6f' % (p[0], p[1], p[2]))
    for f in t:
        lines.append('f %d %d %d' % (f[0], f[1], f[2]))
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')
    return path


def _load_ply(path: str) -> Mesh:
    with open(path, 'rb') as fh:
        raw = fh.read()
    end = raw.find(b'end_header')
    if end < 0:
        raise ValueError('PLY file missing end_header')
    head = raw[:end].decode('ascii', 'ignore')
    body = raw[end + len(b'end_header'):].lstrip(b'\r\n')
    ascii_mode = 'format ascii' in head
    nv = ne = 0
    props = []
    for line in head.splitlines():
        p = line.split()
        if len(p) >= 3 and p[0] == 'element' and p[1] == 'vertex':
            nv = int(p[2])
        elif len(p) >= 3 and p[0] == 'element' and p[1] == 'face':
            ne = int(p[2])
        elif len(p) >= 3 and p[0] == 'property' and p[1] != 'list':
            props.append(p[2])
    if ascii_mode:
        lines = body.decode('ascii', 'ignore').splitlines()
        vi = [props.index(k) for k in ('x', 'y', 'z')]
        verts = [[float(lines[i].split()[j]) for j in vi] for i in range(nv)]
        tris = []
        for i in range(nv, nv + ne):
            t = lines[i].split()
            n = int(t[0])
            idx = [int(x) for x in t[1:1 + n]]
            for k in range(1, n - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
    else:
        dt = np.dtype([('x', '<f4'), ('y', '<f4'), ('z', '<f4')])
        v = np.frombuffer(body, dtype=dt, count=nv)
        verts = np.column_stack([v['x'], v['y'], v['z']]).tolist()
        off = nv * dt.itemsize
        tris = []
        for _ in range(ne):
            n = struct.unpack_from('<B', body, off)[0]
            off += 1
            idx = list(struct.unpack_from('<%dI' % n, body, off))
            off += 4 * n
            for k in range(1, n - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
    return Mesh(
        np.array(verts, float),
        np.array(tris, np.int32),
        os.path.splitext(os.path.basename(path))[0],
    )


def _load_stl(path: str) -> Mesh:
    with open(path, 'rb') as fh:
        raw = fh.read()
    if raw[:5] == b'solid' and b'facet' in raw[:2048]:
        verts, tris, cur = [], [], []
        for line in raw.decode('ascii', 'ignore').splitlines():
            p = line.split()
            if p[:1] == ['vertex']:
                cur.append(tuple(float(x) for x in p[1:4]))
                if len(cur) == 3:
                    base = len(verts)
                    verts += cur
                    tris.append((base, base + 1, base + 2))
                    cur = []
    else:
        n = struct.unpack_from('<I', raw, 80)[0]
        rec = np.dtype([('n', '<3f4'), ('v', '<9f4'), ('attr', '<u2')])
        arr = np.frombuffer(raw, dtype=rec, count=n, offset=84)
        verts = arr['v'].reshape(-1, 3)
        tris = np.arange(len(verts)).reshape(-1, 3)
    return Mesh(
        np.array(verts, float),
        np.array(tris, np.int32),
        os.path.splitext(os.path.basename(path))[0],
    )


_M3D, _EDIT3D, _OBJ, _TRI = 0x4D4D, 0x3D3D, 0x4000, 0x4100
_VERTL, _FACEL1, _LOCAL = 0x4110, 0x4120, 0x4160


def _iter_chunks(b, s, e):
    o = s
    while o + 6 <= e:
        cid = struct.unpack_from('<H', b, o)[0]
        ln = struct.unpack_from('<I', b, o + 2)[0]
        if ln < 6 or o + ln > e:
            break
        yield cid, o + 6, o + ln
        o += ln


def _parse_3ds_mesh(b, s, e):
    verts, faces, mat = [], [], None
    for cid, cs, ce in _iter_chunks(b, s, e):
        if cid == _VERTL:
            n = struct.unpack_from('<H', b, cs)[0]
            verts = list(struct.unpack_from('<%df' % (3 * n), b, cs + 2))
            verts = [tuple(verts[i:i + 3]) for i in range(0, 3 * n, 3)]
        elif cid == _FACEL1:
            nf = struct.unpack_from('<H', b, cs)[0]
            faces = [
                tuple(struct.unpack_from('<3H', b, cs + 2 + 8 * i))
                for i in range(nf)
            ]
        elif cid == _LOCAL:
            m = struct.unpack_from('<12f', b, cs)
            mat = np.array([
                [m[0], m[1], m[2], m[9]],
                [m[3], m[4], m[5], m[10]],
                [m[6], m[7], m[8], m[11]],
                [0, 0, 0, 1],
            ], float)
    if verts and mat is not None:
        v = np.c_[np.array(verts, float), np.ones(len(verts))]
        verts = (v @ mat.T)[:, :3].tolist()
    return verts, faces


def _cstr_end(b, o, e):
    i = o
    while i < e and b[i] != 0:
        i += 1
    return min(i + 1, e)


def _load_3ds(path: str) -> Mesh:
    raw = open(path, 'rb').read()
    all_v, all_f = [], []
    for cid, s, e in _iter_chunks(raw, 0, len(raw)):
        if cid != _M3D:
            continue
        for cid2, s2, e2 in _iter_chunks(raw, s, e):
            if cid2 != _EDIT3D:
                continue
            for cid3, s3, e3 in _iter_chunks(raw, s2, e2):
                if cid3 != _OBJ:
                    continue
                s3 = _cstr_end(raw, s3, e3)
                for cid4, s4, e4 in _iter_chunks(raw, s3, e3):
                    if cid4 != _TRI:
                        continue
                    v, f = _parse_3ds_mesh(raw, s4, e4)
                    if v and f:
                        base = len(all_v)
                        all_v += v
                        all_f += [(a + base, b + base, c + base) for a, b, c in f]
    return Mesh(
        np.array(all_v, float),
        np.array(all_f, np.int32),
        os.path.splitext(os.path.basename(path))[0],
    )
