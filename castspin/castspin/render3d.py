# -*- coding: utf-8 -*-
"""castspin.render3d — Pure-CPU geometric projector for silhouettes, attached shading,
planar cast shadows, and perspective ground grids.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .mesh import Mesh

OBJ_RGB = (255, 255, 255)
SHD_RGB = (0, 0, 0)
BG_GRAY = (194, 192, 194)


class Camera:
    """Pinhole camera parameterized by position, target, and vertical FOV."""

    def __init__(self, pos, target=(0.0, 0.0, 0.0), fov_deg=39.6,
                 res=540, up=(0.0, 0.0, 1.0)):
        self.pos = np.asarray(pos, float)
        self.target = np.asarray(target, float)
        self.fov = float(fov_deg)
        self.res = int(res)
        f = self.target - self.pos
        self.fwd = f / np.linalg.norm(f)
        up = np.asarray(up, float)
        r = np.cross(self.fwd, up)
        self.right = r / np.linalg.norm(r)
        self.up = np.cross(self.right, self.fwd)
        self.focal = (self.res / 2.0) / np.tan(np.radians(self.fov) / 2.0)

    def project(self, pts):
        rel = np.asarray(pts, float) - self.pos
        xc = rel @ self.right
        yc = rel @ self.up
        zc = rel @ self.fwd
        zc = np.where(np.abs(zc) < 1e-9, 1e-9, zc)
        u = self.res / 2.0 + self.focal * xc / zc
        v = self.res / 2.0 - self.focal * yc / zc
        return np.column_stack([u, v]), zc

    @staticmethod
    def from_orbit(distance, elev_deg, azim_deg=0.0, target=(0.0, 0.0, 0.0),
                   fov_deg=39.6, res=540):
        e, a = np.radians(elev_deg), np.radians(azim_deg)
        t = np.asarray(target, float)
        pos = t + distance * np.array([
            np.sin(a) * np.cos(e),
            -np.cos(a) * np.cos(e),
            np.sin(e),
        ])
        return Camera(pos, t, fov_deg, res)


def fit_distance(mesh: Mesh, cam_fov_deg, res, fill=0.38):
    r = max(1e-6, mesh.radius())
    half = np.tan(np.radians(cam_fov_deg) / 2.0)
    return r / (half * fill)


def light_vector(elev_deg, azim_deg):
    """Unit vector pointing from ground toward directional light source."""
    e, a = np.radians(elev_deg), np.radians(azim_deg)
    return np.array([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)])


def _face_normals(mesh, tris):
    v = mesh.verts
    a, b, c = v[tris[:, 0]], v[tris[:, 1]], v[tris[:, 2]]
    n = np.cross(b - a, c - a)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), (a + b + c) / 3.0


def front_faces(mesh, tris, cam):
    n, ctr = _face_normals(mesh, tris)
    return np.einsum('ij,ij->i', n, ctr - cam.pos) < 0


def lit_faces(mesh, tris, light):
    n, _ = _face_normals(mesh, tris)
    u = np.asarray(light, float)
    u = u / (np.linalg.norm(u) + 1e-12)
    return (n @ u) > 0


def _down(im, res):
    return np.asarray(im.resize((res, res), Image.LANCZOS)).astype(np.float32) / 255.0


def _fill_triangles(tri_px, res, ss, values=None, blur=0.0, base=0):
    n = res * ss
    im = Image.new('L', (n, n), base)
    if len(tri_px):
        poly = ImageDraw.Draw(im).polygon
        coords = (tri_px * ss).reshape(-1, 6).tolist()
        if values is None:
            for row in coords:
                poly(row, fill=255)
        else:
            vals = np.clip(np.rint(values * 255.0), 0, 255).astype(int).tolist()
            for row, v in zip(coords, vals):
                poly(row, fill=v)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur * ss))
    return im


def silhouette(mesh: Mesh, cam: Camera, ss=2):
    uv, z = cam.project(mesh.verts)
    tris = mesh.tris[(z[mesh.tris] > 0).all(1)]
    if len(tris):
        tris = tris[front_faces(mesh, tris, cam)]
    return _down(_fill_triangles(uv[tris], cam.res, ss), cam.res)


def ground_shadow(mesh: Mesh, cam: Camera, light, ground_z=0.0, ss=2,
                  penumbra_px=1.2):
    u = np.asarray(light, float)
    u = u / np.linalg.norm(u)
    if u[2] <= 1e-6:
        return np.zeros((cam.res, cam.res), np.float32)
    v = mesh.verts
    t = (v[:, 2] - ground_z) / u[2]
    p = v - t[:, None] * u
    p[:, 2] = ground_z
    uv, _ = cam.project(p)
    tris = mesh.tris
    if len(tris):
        tris = tris[lit_faces(mesh, tris, u)]
    return _down(_fill_triangles(uv[tris], cam.res, ss, blur=penumbra_px), cam.res)


def object_layer(mesh: Mesh, cam: Camera, attached='none', light=None,
                 ambient=0.22, ss=2):
    """Render object layer with optional Lambertian attached shading (none | true | fake)."""
    uv, z = cam.project(mesh.verts)
    tris = mesh.tris[(z[mesh.tris] > 0).all(1)]
    nrm = None
    if len(tris):
        nrm_all, ctr = _face_normals(mesh, tris)
        keep = np.einsum('ij,ij->i', nrm_all, ctr - cam.pos) < 0
        tris = tris[keep]
        nrm = nrm_all[keep]
    if len(tris) == 0:
        z0 = np.zeros((cam.res, cam.res), np.float32)
        return z0.copy(), z0
    cover = _fill_triangles(uv[tris], cam.res, ss)

    if attached == 'none' or light is None:
        lum = cover
    else:
        u = np.asarray(light, float)
        u = u / np.linalg.norm(u)
        if attached == 'fake':
            u = np.array([-u[0], u[1], u[2]])
        lam = np.maximum(0.0, nrm @ u)
        shade = ambient + (1.0 - ambient) * lam
        order = np.argsort(-z[tris].mean(1))
        lum = _fill_triangles(uv[tris][order], cam.res, ss, values=shade[order])

    return _down(lum, cam.res), _down(cover, cam.res)


def rgba_from_cover(cover, rgb=(255, 255, 255), lum=None):
    cov = np.clip(cover, 0.0, 1.0)
    a = (cov * 255.0 + 0.5).astype(np.uint8)
    img = np.zeros((cov.shape[0], cov.shape[1], 4), np.uint8)
    if lum is None:
        img[:, :, 0], img[:, :, 1], img[:, :, 2] = rgb
    else:
        g = (np.clip(lum, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        img[:, :, 0] = img[:, :, 1] = img[:, :, 2] = g
    img[:, :, 3] = a
    return Image.fromarray(img, 'RGBA')


def render_frame(mesh: Mesh, yaw_deg: float, cam: Camera, light,
                 ground_z=0.0, ss=2, penumbra_px=1.2, attached='none'):
    m = mesh.rotate_z(yaw_deg)
    lum, cover = object_layer(m, cam, attached=attached, light=light, ss=ss)
    obj = rgba_from_cover(cover, OBJ_RGB, None if attached == 'none' else lum)
    shd = rgba_from_cover(
        ground_shadow(m, cam, light, ground_z, ss, penumbra_px), SHD_RGB
    )
    return obj, shd


def ground_grid(cam: Camera, gap=0.25, extent=6.0, bg=BG_GRAY,
                color=(184, 182, 185), width=1, major_every=4,
                major_color=(164, 162, 166)):
    """Perspective ground grid on z = 0 for preview depth cues."""
    im = Image.new('RGB', (cam.res, cam.res), tuple(bg))
    draw_line = ImageDraw.Draw(im).line
    n = int(round(extent / gap))
    vals = np.arange(-n, n + 1, dtype=float) * gap
    m = len(vals)
    zeros = np.zeros(m)
    ext = np.full(m, float(extent))
    pts = np.vstack([
        np.column_stack([vals, -ext, zeros]),
        np.column_stack([vals, ext, zeros]),
        np.column_stack([-ext, vals, zeros]),
        np.column_stack([ext, vals, zeros]),
    ])
    uv, z = cam.project(pts)
    col_minor = tuple(color)
    col_major = tuple(major_color)
    maj = max(1, major_every)
    for k in range(m):
        col = col_major if (k % maj == 0) else col_minor
        i0, i1 = k, m + k
        if z[i0] > 1e-6 and z[i1] > 1e-6:
            draw_line((float(uv[i0, 0]), float(uv[i0, 1]), float(uv[i1, 0]), float(uv[i1, 1])),
                      fill=col, width=width)
        j0, j1 = 2 * m + k, 3 * m + k
        if z[j0] > 1e-6 and z[j1] > 1e-6:
            draw_line((float(uv[j0, 0]), float(uv[j0, 1]), float(uv[j1, 0]), float(uv[j1, 1])),
                      fill=col, width=width)
    return im


def compose_preview(obj: Image.Image, shd: Image.Image, bg=BG_GRAY, grid=None):
    base = grid.convert('RGBA') if grid is not None else Image.new('RGBA', obj.size, tuple(bg) + (255,))
    base = Image.alpha_composite(base, shd)
    base = Image.alpha_composite(base, obj)
    return base.convert('RGB')
