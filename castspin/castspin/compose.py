# -*- coding: utf-8 -*-
"""castspin.compose — Runtime and batch sprite composition with phase mismatch (delta).

Phase mismatch rule:
    g = ((f - 1 - delta) % n_frames) + 1
"""
from __future__ import annotations

import os
from PIL import Image, ImageDraw, ImageFont

from . import core


def _load_font(size: int = 15):
    for name in ('arial.ttf', 'DejaVuSans.ttf', 'segoeui.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _detect_n_frames(stim_root: str) -> int:
    obj_dir = core.layer_dir(stim_root, 'object')
    nums = [
        int(os.path.splitext(f)[0])
        for f in os.listdir(obj_dir)
        if f.lower().endswith('.png') and os.path.splitext(f)[0].isdigit()
    ]
    return max(nums) if nums else core.N_FRAMES


def shd_frame_for(obj_frame: int, delta_deg: int, n_frames: int = core.N_FRAMES) -> int:
    """Return 1-based shadow frame index for a given object frame and delta offset."""
    return int((obj_frame - 1 - round(delta_deg)) % n_frames) + 1


def compose(obj_frame: int, shd_frame: int, light: str = 'LL',
            stim_root: str | None = None, bg=core.BG_GRAY,
            obj_layer: str = 'auto') -> Image.Image:
    if obj_layer == 'auto':
        cand = core.layer_dir(stim_root, 'object_' + light)
        use_layer = ('object_' + light) if os.path.isdir(cand) else 'object'
    else:
        use_layer = obj_layer
    obj = core.load_rgba(core.frame_path(core.layer_dir(stim_root, use_layer), obj_frame))
    shd = core.load_rgba(core.frame_path(core.layer_dir(stim_root, 'shadow_' + light), shd_frame))
    base = Image.new('RGBA', obj.size, tuple(bg) + (255,))
    base = Image.alpha_composite(base, shd)
    base = Image.alpha_composite(base, obj)
    return base.convert('RGB')


def compose_batch(stim_root: str, out_dir: str, delta_deg: int = 0,
                  light: str = 'LL', bg=core.BG_GRAY, obj_layer: str = 'auto',
                  step: int = 1) -> int:
    """Batch-export RGB composite frames at a fixed phase offset delta_deg."""
    n = _detect_n_frames(stim_root)
    os.makedirs(out_dir, exist_ok=True)
    count = 0
    for f in range(1, n + 1, max(1, int(step))):
        g = shd_frame_for(f, delta_deg, n_frames=n)
        im = compose(f, g, light=light, stim_root=stim_root, bg=bg, obj_layer=obj_layer)
        im.save(os.path.join(out_dir, '%04d.png' % f))
        count += 1
    return count


def delta_strip(stim_root: str, obj_frame: int = 121, deltas=(-20, -10, 0, 10, 20),
                light: str = 'LL', cell: int = 300) -> Image.Image:
    """Horizontal preview strip showing multiple delta offsets at one object orientation."""
    n_tot = _detect_n_frames(stim_root)
    n = len(deltas)
    pad, lab = 8, 26
    W = n * cell + (n + 1) * pad
    H = cell + lab + 2 * pad
    out = Image.new('RGB', (W, H), (255, 255, 255))
    dr = ImageDraw.Draw(out)
    font = _load_font(15)
    for i, d in enumerate(deltas):
        g = shd_frame_for(obj_frame, d, n_frames=n_tot)
        im = compose(obj_frame, g, light=light, stim_root=stim_root)
        im = im.resize((cell, cell), Image.LANCZOS)
        x = pad + i * (cell + pad)
        out.paste(im, (x, pad))
        txt = 'Delta=%+d deg  Obj %d / Shd %d' % (d, obj_frame, g)
        dr.text((x, pad + cell + 4), txt, fill=(20, 20, 20), font=font)
    return out


def mask_overlay(stim_root: str, frame: int = 45, light: str = 'LL',
                 cell: int = 300) -> Image.Image:
    """Color-coded alpha overlay of object, optional object_nocap, and shadow layers."""
    import numpy as np
    ob = core.alpha_mask(core.frame_path(core.layer_dir(stim_root, 'object'), frame))
    sh = core.alpha_mask(core.frame_path(core.layer_dir(stim_root, 'shadow_' + light), frame))
    rgb = np.full(ob.shape + (3,), 255, np.uint8)
    rgb[sh] = (180, 200, 235)
    rgb[ob] = (215, 215, 215)
    nc_dir = core.layer_dir(stim_root, 'object_nocap')
    has_nc = os.path.isdir(nc_dir) and os.path.isfile(core.frame_path(nc_dir, frame))
    if has_nc:
        nc = core.alpha_mask(core.frame_path(nc_dir, frame))
        rgb[nc] = (40, 40, 40)
    im = Image.fromarray(rgb).resize((cell, cell), Image.LANCZOS)
    out = Image.new('RGB', (cell + 16, cell + 42), (255, 255, 255))
    out.paste(im, (8, 8))
    dr = ImageDraw.Draw(out)
    font = _load_font(13)
    lbl = ('Frame %d | LightGray=Long DarkGray=Short Blue=Shd(%s)' if has_nc
           else 'Frame %d | Gray=Object Blue=Shadow(%s)') % (frame, light)
    dr.text((8, cell + 12), lbl, fill=(20, 20, 20), font=font)
    return out


BG_PRESETS = {
    'Light Gray (194)': (194, 192, 194),
    'Mid Gray (128)':   (128, 128, 128),
    'Black (0)':        (0, 0, 0),
    'White (255)':      (255, 255, 255),
}


def parse_bg(val) -> tuple[int, int, int]:
    """Parse a background color specification (tuple, preset name, grayscale int, or 'R,G,B')."""
    if val is None:
        return core.BG_GRAY
    if isinstance(val, (tuple, list)) and len(val) == 3:
        return tuple(max(0, min(255, int(c))) for c in val)
    if isinstance(val, (int, float)):
        g = max(0, min(255, int(round(val))))
        return (g, g, g)
    s = str(val).strip()
    if s in BG_PRESETS:
        return BG_PRESETS[s]
    low = s.lower().replace(' ', '').replace('-', '').replace('_', '')
    aliases = {
        'gray': (194, 192, 194), 'lightgray': (194, 192, 194), 'default': (194, 192, 194),
        'midgray': (128, 128, 128), 'grey': (194, 192, 194), 'midgrey': (128, 128, 128),
        'black': (0, 0, 0), 'white': (255, 255, 255),
    }
    if low in aliases:
        return aliases[low]
    if ',' in s:
        parts = [int(p.strip()) for p in s.split(',')]
        if len(parts) == 3:
            return tuple(max(0, min(255, c)) for c in parts)
    if s.isdigit():
        g = max(0, min(255, int(s)))
        return (g, g, g)
    raise ValueError('Invalid background color specification: %r' % (val,))


def save_gif_from_dir(img_dir: str, out_gif: str, fps: int = 30,
                      max_frames: int = 180, size: int | None = None) -> int:
    """Assemble sorted PNG frames in ``img_dir`` into a looping animated GIF via Pillow."""
    if not os.path.isdir(img_dir):
        return 0
    files = sorted(
        f for f in os.listdir(img_dir)
        if f.lower().endswith('.png') and os.path.splitext(f)[0].isdigit()
    )
    if len(files) < 2:
        return 0
    step = max(1, (len(files) + max_frames - 1) // max_frames)
    sel = files[::step]
    frames = []
    for f in sel:
        with Image.open(os.path.join(img_dir, f)) as im:
            rgb = im.convert('RGB')
            if size and rgb.size != (size, size):
                rgb = rgb.resize((size, size), Image.LANCZOS)
            frames.append(rgb.quantize(colors=128, method=Image.Quantize.MEDIANCUT))
    dur_ms = max(20, int(round(1000.0 * step / max(1, int(fps)))))
    frames[0].save(
        out_gif,
        save_all=True,
        append_images=frames[1:],
        duration=dur_ms,
        loop=0,
        optimize=True,
    )
    return len(frames)
