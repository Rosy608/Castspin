# -*- coding: utf-8 -*-
r"""Generate all publication-ready English figures (300 DPI) for the BRM manuscript.

Run from the repository root:
    python scripts/generate_figures.py
"""
from __future__ import annotations

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats as sps

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PAPER_DIR = os.path.dirname(SCRIPT_DIR)
FIG_DIR = os.path.join(PAPER_DIR, 'figures')
TOOLPACK_DIR = PAPER_DIR
CASTSPIN_ROOT = os.path.join(TOOLPACK_DIR, 'castspin')
DATA_DIR = os.path.join(TOOLPACK_DIR, 'data')
BRM_PKG_DIR = os.environ.get('CASTSPIN_REF_DIR', '')

os.makedirs(FIG_DIR, exist_ok=True)
sys.path.insert(0, CASTSPIN_ROOT)
sys.path.insert(0, os.path.join(DATA_DIR, '03_partD_30subj', 'analysis'))

from castspin import builtin, generate, render3d  # noqa: E402
import core as partd_core  # noqa: E402

# Global APA / BRM matplotlib styling
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'DejaVu Sans', 'Helvetica'],
    'axes.edgecolor': '#333333',
    'axes.linewidth': 0.9,
    'axes.labelsize': 10.5,
    'axes.titlesize': 11,
    'xtick.labelsize': 9.5,
    'ytick.labelsize': 9.5,
    'legend.fontsize': 9.2,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.facecolor': 'white',
    'axes.spines.top': False,
    'axes.spines.right': False,
})


def cousineau_morey_se(df_wide: pd.DataFrame) -> pd.Series:
    """Within-subjects SE using Cousineau-Morey correction (Morey, 2008)."""
    mat = df_wide.dropna().values.astype(float)
    n, k = mat.shape
    subj_mean = mat.mean(axis=1, keepdims=True)
    grand_mean = mat.mean()
    norm = mat - subj_mean + grand_mean
    corr = np.sqrt(k / max(k - 1, 1))
    se = norm.std(axis=0, ddof=1) / np.sqrt(n) * corr
    return pd.Series(se, index=df_wide.columns)


def render_rod_img(long=True, yaw_deg=0.0, delta_deg=0.0,
                   cam_elev=47.7, cam_azim=0.0,
                   light_elev=48.0, light_azim=-132.5,
                   grid=True, res=360, attached='none', shd_long=None):
    """Render a clean stimulus preview directly from castspin.

    When ``shd_long`` differs from ``long`` (e.g., short-rod object paired with
    long-rod cast shadow in Experiment 2 conditions B/D/F), the object and
    shadow meshes are rendered inside the shared long-rod camera frame.
    """
    if shd_long is None:
        shd_long = long
    rec_cam = builtin.recipe(True if (long or shd_long) else False)
    p = dict(generate.DEFAULTS, **rec_cam)
    p['res'] = res
    p['cam_elev_deg'] = cam_elev
    p['cam_azim_deg'] = cam_azim
    p['light_elev_deg'] = light_elev
    p['attached'] = attached
    mesh_cam_ref = generate.place(builtin.rod(True if (long or shd_long) else False), p)
    cam = generate.make_camera(mesh_cam_ref, p)
    mesh_obj = generate.place(builtin.rod(long), p)
    mesh_shd = mesh_obj if shd_long == long else generate.place(builtin.rod(shd_long), p)
    lt = render3d.light_vector(light_elev, light_azim)
    m_obj = mesh_obj.rotate_z(yaw_deg)
    m_shd = mesh_shd.rotate_z(yaw_deg - delta_deg)
    lum, cover = render3d.object_layer(m_obj, cam, attached=attached, light=lt, ss=2)
    obj = render3d.rgba_from_cover(cover, render3d.OBJ_RGB, None if attached == 'none' else lum)
    shd = render3d.rgba_from_cover(render3d.ground_shadow(m_shd, cam, lt, 0.0, ss=2, penumbra_px=1.2),
                                   render3d.SHD_RGB)
    g = render3d.ground_grid(cam, gap=0.25, extent=6.0) if grid else None
    return np.asarray(render3d.compose_preview(obj, shd, grid=g))


# ============================================================================
# FIG 1: Toolbox Overview & Architecture Diagram (analogous to MATCH Fig. 1)
# ============================================================================
def make_fig1():
    fig, ax = plt.subplots(figsize=(12.0, 5.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.6)
    ax.axis('off')

    def box(x, y, w, h, title, body, fc='#f7f9fc', ec='#2c5282', title_fc='#2c5282', lw=1.4):
        rect = FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.08,rounding_size=0.14',
                              facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(rect)
        # Header band
        hdr_h = 0.44
        hdr = FancyBboxPatch((x, y + h - hdr_h), w, hdr_h,
                             boxstyle='round,pad=0.08,rounding_size=0.14',
                             facecolor=title_fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2 + 0.01, title, color='white',
                ha='center', va='center', fontsize=9.5, fontweight='bold')
        ax.text(x + 0.12, y + h - hdr_h - 0.16, body, color='#222222',
                ha='left', va='top', fontsize=8.3, linespacing=1.38)

    def arrow(x1, y1, x2, y2, color='#444444', rad=0.0):
        arr = FancyArrowPatch((x1, y1), (x2, y2),
                              connectionstyle=f'arc3,rad={rad}',
                              arrowstyle='-|>,head_length=6.5,head_width=3.8',
                              color=color, linewidth=1.4)
        ax.add_patch(arr)

    # Title banner
    ax.text(6.0, 5.36, 'Overview of the CastSpin Toolbox Pipeline',
            ha='center', va='center', fontsize=12.5, fontweight='bold', color='#1a202c')

    # Column 1: Input
    box(0.25, 2.95, 2.25, 1.95, '0. Input Geometry',
        '• Built-in parametric rod\n'
        '  (Long / Short, 600 tris,\n'
        '  zero external assets)\n'
        '• Any user 3D mesh:\n'
        '  .obj  .ply  .stl  .3ds\n'
        '• No Blender modeling req.',
        fc='#eef4fb', ec='#2b6cb0', title_fc='#2b6cb0')

    # Column 2: Stage 1 & Stage 2
    box(3.05, 3.05, 2.55, 1.85, '1. Mesh Prep & Pivot',
        '• Up-axis alignment (Z / Y / X)\n'
        '• Outward normal orientation\n'
        '• Unit-scale normalization\n'
        '• Pivot: volume, bbox, mean,\n'
        '  keep, or auto (min wobble)\n'
        '• Mesh diagnostic checks',
        fc='#f7fafc', ec='#2c5282', title_fc='#2c5282')

    box(3.05, 0.55, 2.55, 2.05, '2. Controls (GUI + CLI)',
        '• Camera: 6 presets + free\n'
        '  elev (8°–80°) / azim (±80°)\n'
        '• Light: 9 presets + free\n'
        '  elev (5°–89°) / azim (±180°)\n'
        '• Attached shading:\n'
        '  none | true | fake\n'
        '• Phase mismatch Δ (±180°)\n'
        '• Ground depth grid (preview)',
        fc='#f7fafc', ec='#2c5282', title_fc='#2c5282')

    # Column 3: Dual Backends
    box(6.20, 2.95, 2.65, 1.95, '3a. Pure-CPU Projector (Default)',
        '• NumPy + Pillow + Tkinter\n'
        '• Back-face culling + 2× SSAA\n'
        '• Parallel-light z=0 projection\n'
        '• Gaussian penumbra approx.\n'
        '• Interactive decimation:\n'
        '  ~60 fps (8,912-face mesh)\n'
        '• 360×3 export: 2.7–5.3 s (mc)',
        fc='#f0fff4', ec='#276749', title_fc='#276749')

    box(6.20, 0.55, 2.65, 1.95, '3b. Blender Cycles (Optional)',
        '• Headless auto-invoked CLI\n'
        '• Exact vertex transfer via\n'
        '  geom.npz (from_pydata)\n'
        '• True soft penumbra (sun\n'
        '  angular diameter) & self-\n'
        '  shadowing for concave meshes\n'
        '• Same RGBA output schema',
        fc='#fffaf0', ec='#b7791f', title_fc='#b7791f')

    # Column 4: Outputs & Verification
    box(9.45, 2.95, 2.30, 1.95, '4. Stimulus Package',
        '• object/0001..0360.png\n'
        '• shadow/LL/0001..0360.png\n'
        '• shadow/RL/0001..0360.png\n'
        '  (540×540 RGBA transparent)\n'
        '• render_params.json\n'
        '  (full reproducibility record)',
        fc='#faf5ff', ec='#553c9a', title_fc='#553c9a')

    box(9.45, 0.55, 2.30, 1.95, '5. Verification (V1–V7)',
        '• V1–V2: File & alpha integrity\n'
        '• V3: Elliptic orbit & NN flow\n'
        '• V4: Long/short subset ratio\n'
        '• V5–V6: LL/RL sym. & UI spec\n'
        '• V7: Frame 1 ≡ Frame 360\n'
        '• solve-light inverse solver\n'
        '  → VERIFY.md + frames.csv',
        fc='#fff5f5', ec='#9b2c2c', title_fc='#9b2c2c')

    # Note box bottom-left
    note = FancyBboxPatch((0.25, 0.55), 2.25, 1.95, boxstyle='round,pad=0.08,rounding_size=0.14',
                          facecolor='#fdfdfd', edgecolor='#a0aec0', linewidth=1.1, linestyle='--')
    ax.add_patch(note)
    ax.text(1.375, 2.32, 'Two Entry Points', ha='center', va='center',
            fontsize=9.2, fontweight='bold', color='#4a5568')
    ax.text(0.37, 2.04,
            'GUI (python -m castspin gui):\n'
            '  Real-time 3D preview,\n'
            '  all sliders, playback, 1-click\n'
            '  export & V1–V7 panel.\n\n'
            'CLI (make / compose /\n'
            '  solve-light / blender / verify):\n'
            '  Scriptable batch pipeline.',
            ha='left', va='top', fontsize=8.1, color='#4a5568', linespacing=1.34)

    # Arrows
    arrow(2.58, 3.95, 2.97, 3.95)
    arrow(4.32, 2.97, 4.32, 2.68)
    arrow(5.68, 3.95, 6.12, 3.95)
    arrow(5.68, 1.50, 6.12, 1.50)
    arrow(5.68, 2.05, 6.12, 3.30, rad=-0.08)
    arrow(8.93, 3.95, 9.37, 3.95)
    arrow(8.93, 1.75, 9.37, 3.30, rad=-0.08)
    arrow(10.60, 2.87, 10.60, 2.58)

    fig.tight_layout(pad=0.2)
    out = os.path.join(FIG_DIR, 'fig1_architecture.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 2: Interactive Rendering Controls (Camera, Light, Delta & Shape)
# ============================================================================
def make_fig2():
    fig, axes = plt.subplots(3, 5, figsize=(13.2, 8.2))
    plt.subplots_adjust(wspace=0.06, hspace=0.26)

    # Row 0: Camera presets
    cams = [
        ('Low (15°, 0°)', 15.0, 0.0),
        ('Front (22°, 0°)', 22.0, 0.0),
        ('Standard (47.7°, 0°)', 47.7, 0.0),
        ('Top-Down (65°, 0°)', 65.0, 0.0),
        ('Left-Oblique (35°, −30°)', 35.0, -30.0),
    ]
    for j, (lbl, el, az) in enumerate(cams):
        img = render_rod_img(long=True, yaw_deg=120.0, cam_elev=el, cam_azim=az, grid=True, res=320)
        axes[0, j].imshow(img)
        axes[0, j].set_title(lbl, fontsize=9.2, pad=4)
        axes[0, j].set_xticks([]); axes[0, j].set_yticks([])

    # Row 1: Illumination presets
    lights = [
        ('Default LL (48°, −132.5°)', 48.0, -132.5),
        ('Default RL (48°, +132.5°)', 48.0, 132.5),
        ('Overhead (85°, 0°)', 85.0, 0.0),
        ('Low-Left (20°, −60°)', 20.0, -60.0),
        ('Backlit (45°, 180°)', 45.0, 180.0),
    ]
    for j, (lbl, el, az) in enumerate(lights):
        img = render_rod_img(long=True, yaw_deg=120.0, light_elev=el, light_azim=az, grid=True, res=320)
        axes[1, j].imshow(img)
        axes[1, j].set_title(lbl, fontsize=9.2, pad=4)
        axes[1, j].set_xticks([]); axes[1, j].set_yticks([])

    # Row 2: Delta mismatch & Short rod
    deltas = [
        ('Long Rod, Δ = −20°', True, -20.0),
        ('Long Rod, Δ = −10°', True, -10.0),
        ('Long Rod, Δ = 0°', True, 0.0),
        ('Long Rod, Δ = +20°', True, 20.0),
        ('Short Rod, Δ = 0°', False, 0.0),
    ]
    for j, (lbl, is_long, dl) in enumerate(deltas):
        img = render_rod_img(long=is_long, yaw_deg=120.0, delta_deg=dl, grid=False, res=320)
        axes[2, j].imshow(img)
        axes[2, j].set_title(lbl, fontsize=9.2, pad=4)
        axes[2, j].set_xticks([]); axes[2, j].set_yticks([])

    # Row headings on left
    row_labels = [
        'A. Camera Viewpoint Presets\n(Ground Grid Enabled)',
        'B. Illumination Presets\n(Elevation / Azimuth)',
        'C. Phase Mismatch (Δ)\n& Short-Rod Morph'
    ]
    for i, rlbl in enumerate(row_labels):
        axes[i, 0].set_ylabel(rlbl, fontsize=9.5, fontweight='bold', labelpad=8)
    for ax_tile in axes.flat:
        for sp in ax_tile.spines.values():
            sp.set_visible(True)
            sp.set_color('#cccccc')
            sp.set_linewidth(0.75)

    out = os.path.join(FIG_DIR, 'fig2_rendering_controls.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 3: Arbitrary 3D Mesh Support, Attached Shading, & Dual Backends
# ============================================================================
def make_fig3():
    # Look for bundled source panels first (figures/source_panels), then optional CASTSPIN_REF_DIR
    sp_dir = os.path.join(FIG_DIR, 'source_panels')
    names = ('mesh_preview.png', 'attached_compare.png', 'fig_7_software_vs_blender.png')
    resolved = []
    for fn in names:
        local_p = os.path.join(sp_dir, fn)
        ref_p = os.path.join(BRM_PKG_DIR, fn) if BRM_PKG_DIR else ''
        if os.path.isfile(local_p):
            resolved.append(local_p)
        elif ref_p and os.path.isfile(ref_p):
            resolved.append(ref_p)
        else:
            print('Skipping Fig. 3 (source panel not found:', fn, ')')
            return
    p_mesh, p_att, p_swb = resolved

    im_mesh = Image.open(p_mesh)
    im_att = Image.open(p_att)
    im_swb = Image.open(p_swb)

    # Top row of mesh_preview (supports both 1x6 strip and legacy 2x6 contact sheet)
    mw, mh = im_mesh.size
    im_mesh_row = im_mesh.crop((0, 0, mw, mh // 2)) if mh > mw // 4 else im_mesh

    # Layout: 2 rows; Top full width = 6-frame rotation; Bottom left = 3 attached shading modes; Bottom right = SW vs Blender
    fig = plt.figure(figsize=(12.6, 7.8))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.64, 1.36], width_ratios=[1.22, 1.0],
                          hspace=0.28, wspace=0.14)

    ax_top = fig.add_subplot(gs[0, :])
    ax_top.imshow(im_mesh_row)
    ax_top.set_title('A. Imported Arbitrary 3D Mesh (Greeble, .3ds): Sampled 360° Rotation Frames',
                     fontsize=10.5, fontweight='bold', loc='left', pad=6)
    ax_top.set_xticks([(k + 0.5) * mw / 6.0 for k in range(6)])
    ax_top.set_xticklabels(['0°', '60°', '120°', '180°', '240°', '300°'], fontsize=8.8)
    ax_top.set_yticks([])
    ax_top.tick_params(axis='x', length=0, pad=4)
    for sp in ax_top.spines.values():
        sp.set_visible(True); sp.set_color('#cccccc')

    ax_bl = fig.add_subplot(gs[1, 0])
    ax_bl.imshow(im_att)
    ax_bl.set_title('B. Independent Attached-Shading Manipulation (Identical Cast Shadow)',
                    fontsize=10.5, fontweight='bold', loc='left', pad=6)
    ax_bl.set_xticks([]); ax_bl.set_yticks([])
    # Add English row labels on left side of panel B
    ah = im_att.size[1]
    ax_bl.set_yticks([ah * 0.16, ah * 0.50, ah * 0.84])
    ax_bl.set_yticklabels(['None\n(Flat White)', 'Consistent\n(True Light)', 'Reversed\n(Fake Light)'],
                          fontsize=9.0, fontweight='bold')
    ax_bl.tick_params(axis='y', length=0, pad=5)
    for sp in ax_bl.spines.values():
        sp.set_visible(True); sp.set_color('#cccccc')

    ax_br = fig.add_subplot(gs[1, 1])
    sw_w, sw_h = im_swb.size
    if sw_h > sw_w * 0.52:
        im_swb = im_swb.crop((0, 0, sw_w, int(sw_h * 0.94)))
        sw_w, sw_h = im_swb.size
    ax_br.imshow(im_swb)
    ax_br.set_title('C. Dual Backends: CPU Projector vs. Optional Blender Cycles',
                    fontsize=10.5, fontweight='bold', loc='left', pad=6)
    ax_br.set_xticks([sw_w * 0.25, sw_w * 0.75])
    ax_br.set_xticklabels(['Pure-CPU Projector\n(Lambert + Gaussian Edge)',
                           'Blender Cycles\n(Self-Shadow + 14° Soft Edge)'],
                          fontsize=8.3)
    ax_br.set_yticks([])
    ax_br.tick_params(axis='x', length=0, pad=5)
    for sp in ax_br.spines.values():
        sp.set_visible(True); sp.set_color('#cccccc')

    out = os.path.join(FIG_DIR, 'fig3_arbitrary_3d_meshes.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 4: Technical Validation (IoU Fidelity, Pivot Wobble, Performance)
# ============================================================================
def make_fig4():
    fig, axes = plt.subplots(2, 2, figsize=(13.4, 8.3))
    plt.subplots_adjust(wspace=0.30, hspace=0.40)

    # Panel A: Pure-CPU Projector vs. Blender Cycles Ray-Tracing Fidelity (6 meshes, 12 yaw angles)
    ax = axes[0, 0]
    m_lbls = ['rod_long\n(600f)', 'rod_short\n(600f)', 'demo_chair\n(96f)',
              'poly_F1_01\n(88f)', 'f1-11\n(2,217f)', 'm1_110\n(8,912f)']
    obj_iou = [0.9758, 0.9699, 0.9909, 0.9947, 0.9945, 0.9938]
    shd_iou = [0.8389, 0.8137, 0.9235, 0.9608, 0.9598, 0.9555]
    x = np.arange(len(m_lbls))
    w = 0.36
    ax.bar(x - w / 2, obj_iou, width=w, color='#2b6cb0', edgecolor='#222222', lw=0.7, label='Object Silhouette IoU')
    ax.bar(x + w / 2, shd_iou, width=w, color='#319795', edgecolor='#222222', lw=0.7, label='Cast Shadow IoU (LL/RL Mean)')
    ax.axhline(0.95, color='#a0aec0', linestyle=':', linewidth=0.9, zorder=1)
    for xi, vo, vs in zip(x, obj_iou, shd_iou):
        ax.text(xi - w / 2 - 0.02, vo + 0.012, f'{vo:.3f}', ha='center', va='bottom',
                fontsize=6.9, fontweight='bold', color='#1a365d')
        dy = 0.008 if abs(vs - 0.9235) > 0.01 else 0.006
        ax.text(xi + w / 2 + 0.04, vs + dy, f'{vs:.3f}', ha='center', va='bottom',
                fontsize=6.9, color='#234e52',
                bbox=dict(boxstyle='square,pad=0.06', fc='white', ec='none', alpha=0.82))
    ax.set_ylim(0.65, 1.15)
    ax.set_xticks(x)
    ax.set_xticklabels(m_lbls, fontsize=8.0)
    ax.set_ylabel('Contour IoU (CPU vs. Cycles)')
    ax.set_title('A. Pure-CPU vs. Blender Cycles Fidelity (6 Meshes)', fontweight='bold', pad=8)
    ax.legend(frameon=False, loc='upper center', ncol=2, fontsize=8.0)

    # Panel B: Pivot optimization (orbit_wobble in pixels) across 4 external meshes (Sec. 3.2)
    ax = axes[0, 1]
    m_names = ['demo_chair\n(96f, .obj)', 'poly_F1_01\n(88f, .obj)',
               'f1-11\n(2,217f, .3ds)', 'm1_110\n(8,912f, .3ds)']
    bb_vals = [5.820, 9.922, 14.502, 15.088]
    mn_vals = [21.984, 5.481, 7.011, 26.593]
    vl_vals = [3.037, 4.014, 2.978, 1.955]
    x = np.arange(len(m_names))
    w = 0.26
    ax.bar(x - w, bb_vals, width=w, color='#a0aec0', edgecolor='#222222', lw=0.7, label='Bounding-Box Center')
    ax.bar(x, mn_vals, width=w, color='#dd8452', edgecolor='#222222', lw=0.7, label='Vertex Mean')
    ax.bar(x + w, vl_vals, width=w, color='#2b6cb0', edgecolor='#222222', lw=0.7, label='Volume Centroid (Default)')
    for xi, vv, vb in zip(x, vl_vals, bb_vals):
        red = (vv - vb) / vb * 100.0
        ax.text(xi + w + 0.03, vv + 0.6, f'{vv:.2f}\n({red:.1f}%)', ha='center', va='bottom',
                fontsize=6.9, fontweight='bold', color='#1a365d')
    ax.set_ylim(0, 30.5)
    ax.set_xticks(x)
    ax.set_xticklabels(m_names, fontsize=8.1)
    ax.set_ylabel('Centroid Orbit Wobble Radius (px)')
    ax.set_title('B. Pivot Wobble Reduction Across 4 External Meshes', fontweight='bold', pad=8)
    ax.legend(frameon=False, loc='upper left', fontsize=8.0)

    # Panel C: Pure-CPU Per-Frame Latency & Multicore Export (Sec. 3.2)
    ax = axes[1, 0]
    tasks = ['Ground Grid\n(540 px)', 'Rod Object\n(600 tris)', 'Rod Shadow\n(600 tris)',
             'Greeble Preview\n(Decimated)', 'Greeble Full\n(8,912 tris)']
    ms = [1.7, 9.9, 12.0, 17.0, 57.0]
    cols_c = ['#718096', '#2b6cb0', '#319795', '#38a169', '#d69e2e']
    y = np.arange(len(tasks))[::-1]
    ax.axvline(16.7, color='#c53030', linestyle=':', linewidth=1.1, zorder=1, label='60 fps budget (16.7 ms)')
    ax.barh(y, ms, color=cols_c, height=0.58, edgecolor='#222222', lw=0.7, zorder=2)
    for yi, v in zip(y, ms):
        ax.text(v + 1.2, yi, f'{v:.1f} ms', va='center', ha='left', fontsize=8.3, fontweight='bold', zorder=3,
                bbox=dict(boxstyle='square,pad=0.12', fc='white', ec='none', alpha=0.90))
    ax.set_xlim(0, 72)
    ax.set_yticks(y)
    ax.set_yticklabels(tasks, fontsize=8.4)
    ax.set_xlabel('CPU Render Time per Frame (ms)')
    ax.set_title('C. Pure-CPU Per-Frame Latency (Multicore 360×3: 2.7–5.3 s)', fontweight='bold', pad=8)
    ax.legend(frameon=False, loc='upper right', fontsize=8.1)

    # Panel D: Frame-by-frame contour IoU vs. Archival Validation Blender Bank (72 frames, Sec. 3.4)
    ax = axes[1, 1]
    cats = ['Long\nObject', 'Short\nObject', 'Long Shd\n(LL)',
            'Long Shd\n(RL)', 'Short Self*\nvs. Shared']
    means = [0.8668, 0.8741, 0.8298, 0.8307, 0.3974]
    mins = [0.8175, 0.8481, 0.7994, 0.8002, 0.3221]
    maxs = [0.9189, 0.9336, 0.8577, 0.8640, 0.6017]
    cols = ['#2b6cb0', '#2b6cb0', '#319795', '#319795', '#a0aec0']
    x = np.arange(len(cats))
    ax.bar(x, means, color=cols, width=0.56, edgecolor='#222222', linewidth=0.7)
    yerr_lo = [m - lo for m, lo in zip(means, mins)]
    yerr_hi = [hi - m for m, hi in zip(means, maxs)]
    ax.errorbar(x, means, yerr=[yerr_lo, yerr_hi], fmt='none', ecolor='#222222',
                elinewidth=1.2, capsize=3.5)
    for xi, m, hi in zip(x, means, maxs):
        ax.text(xi, hi + 0.025, f'{m:.3f}', ha='center', va='bottom', fontsize=8.2, fontweight='bold')
    ax.axhline(0.80, color='#718096', linestyle='--', linewidth=0.9)
    ax.text(4.38, 0.815, 'IoU = 0.80', ha='right', va='bottom', fontsize=7.8, color='#4a5568')
    ax.set_ylim(0, 1.08)
    ax.set_xticks(x)
    ax.set_xticklabels(cats, fontsize=8.2)
    ax.set_ylabel('Contour IoU (Mean & Min–Max)')
    ax.set_title('D. Fidelity to Archival Validation Bank (72 Frames)', fontweight='bold', pad=8)

    out = os.path.join(FIG_DIR, 'fig4_technical_validation.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 5: Pilot Feasibility Study (01_stick_7subj, N=7)
# ============================================================================
def make_fig5():
    df = pd.read_csv(os.path.join(DATA_DIR, '01_stick_7subj', 'results', 'trials_filtered.csv'))
    inc = df[df['shadow'] == 'N'].copy()

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.3))
    plt.subplots_adjust(wspace=0.28)

    # Panel A: Accuracy across angular offset by task (S80, D80, D200)
    ax = axes[0]
    colors = {'S80': '#4a5568', 'D80': '#2b6cb0', 'D200': '#c53030'}
    markers = {'S80': 'o', 'D80': 's', 'D200': '^'}
    labels = {'S80': 'Static 80 ms (S80)', 'D80': 'Dynamic 80 ms (D80)', 'D200': 'Dynamic 200 ms (D200)'}
    angles = sorted(inc['angle'].unique())

    for task in ['S80', 'D80', 'D200']:
        sub_t = inc[inc['task'] == task]
        piv = sub_t.groupby(['sub', 'angle'])['correct'].mean().unstack() * 100.0
        means = piv.mean(axis=0)
        ses = cousineau_morey_se(piv)
        ax.errorbar(angles, means.loc[angles], yerr=ses.loc[angles],
                    color=colors[task], marker=markers[task], lw=1.8, ms=6.2,
                    capsize=3.2, label=labels[task])
    ax.axhline(50, color='#a0aec0', linestyle='--', lw=0.9, label='Chance (50%)')
    ax.set_xticks(angles)
    ax.set_ylim(45, 102)
    ax.set_xlabel('Object–Shadow Angular Offset (°)')
    ax.set_ylabel('Illuminant Accuracy on Inconsistent Trials (%)')
    ax.set_title('A. Accuracy by Offset & Presentation Mode (N = 7)', fontweight='bold', pad=8)
    ax.legend(frameon=True, facecolor='white', framealpha=0.92, edgecolor='#dddddd',
              loc='lower right', fontsize=8.3)

    # Panel B: Individual subject stem-matching accuracy across S80 / D80 / D200
    ax = axes[1]
    piv_sub = inc.groupby(['sub', 'task'])['correct'].mean().unstack()[['S80', 'D80', 'D200']] * 100.0
    xs = [0, 1, 2]
    other_labeled = False
    for sub_id, row in piv_sub.iterrows():
        sid = int(sub_id)
        if sid == 5:
            ax.plot(xs, row.values, marker='s', ms=5.8, color='#c53030', alpha=0.92, lw=1.7,
                    label='S05 (near-chance)')
        elif sid == 6:
            ax.plot(xs, row.values, marker='^', ms=6.2, color='#dd6b20', alpha=0.92, lw=1.7,
                    label='S06 (low perf.)')
        else:
            lbl = 'Other observers (n = 5)' if not other_labeled else None
            other_labeled = True
            ax.plot(xs, row.values, marker='o', ms=5.0, color='#718096', alpha=0.55, lw=1.1,
                    label=lbl)
    # Group means
    gm = piv_sub.mean(axis=0)
    ax.plot(xs, gm.values, marker='D', ms=8, color='#1a365d', lw=2.4, label='Group Mean (N = 7)')
    for xi, mv in zip(xs, gm.values):
        ax.text(xi + 0.06, mv + 1.8, f'{mv:.1f}%', fontsize=8.8, fontweight='bold', color='#1a365d')

    ax.axhline(50, color='#a0aec0', linestyle='--', lw=0.9)
    ax.set_xticks(xs)
    ax.set_xticklabels(['S80\n(1.0% RT<100ms)', 'D80\n(9.4% RT<100ms)', 'D200\n(35.9% RT<100ms)'])
    ax.set_xlim(-0.25, 2.38)
    ax.set_ylim(14, 106)
    ax.set_ylabel('Mean Inconsistent-Trial Accuracy (%)')
    ax.set_title('B. Individual Variability & RT Buffer Artifact', fontweight='bold', pad=8)
    ax.legend(frameon=True, facecolor='white', framealpha=0.92, edgecolor='#dddddd',
              loc='lower right', ncol=2, fontsize=7.6)

    out = os.path.join(FIG_DIR, 'figS1_pilot_stick.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 6: Experiment 1 (02_angle_21subj, N=21 Main / N=22 Sensitivity)
# ============================================================================
def make_fig6():
    df = pd.read_csv(os.path.join(DATA_DIR, '02_angle_21subj', 'data', 'exp1_long_1011.csv'))
    main_df = df[df['sub'] != 0].copy()

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.4))
    plt.subplots_adjust(wspace=0.28)

    # Panel A: Bias (frames) by angleDiff x speedStep (N=21)
    ax = axes[0]
    spd_labels = {0: 'Static (0 frames)', 1: 'Slow (9 frames)',
                  2: 'Medium (18 frames)', 3: 'Fast (27 frames)'}
    spd_cols = {0: '#2f855a', 1: '#3182ce', 2: '#d69e2e', 3: '#c53030'}
    spd_mk = {0: 'o', 1: 's', 2: '^', 3: 'D'}
    angs = [0, 15, 30, 45, 60]

    for sp in [0, 1, 2, 3]:
        sub_s = main_df[main_df['speedStep'] == sp]
        piv = sub_s.groupby(['sub', 'angleDiff'])['errFrames'].mean().unstack()[angs]
        m = piv.mean(axis=0)
        se = cousineau_morey_se(piv)
        ax.errorbar(angs, m.values, yerr=se.values, color=spd_cols[sp], marker=spd_mk[sp],
                    lw=1.9, ms=6.2, capsize=3.2, label=spd_labels[sp])

    ax.axhline(0, color='#718096', linestyle=':', lw=1.0)
    ax.set_xticks(angs)
    ax.set_ylim(-9.6, 2.6)
    ax.set_xlabel('Shadow–Object Angular Offset (°)')
    ax.set_ylabel('Orientation Judgment Bias (Frames)')
    ax.set_title('A. Bias by Shadow Offset & Rotation Speed (N = 21)', fontweight='bold', pad=8)
    ax.legend(frameon=False, loc='lower left', ncol=2, fontsize=8.1)

    # Panel B: Per-subject linear slopes (N=21 + S00 marked separately)
    ax = axes[1]
    slopes = {}
    for s, g in df.groupby('sub'):
        m_ang = g.groupby('angleDiff')['errFrames'].mean()
        slopes[int(s)] = float(np.polyfit(m_ang.index.values.astype(float), m_ang.values, 1)[0])

    main_s = np.array([v for k, v in sorted(slopes.items()) if k != 0])
    s00_val = slopes[0]
    s09_val = slopes[9]

    # Plot main subjects distribution + mean 95% CI
    rng = np.random.default_rng(42)
    jit = rng.uniform(-0.14, 0.14, size=len(main_s))
    ax.scatter(jit, main_s, s=38, color='#2b6cb0', alpha=0.82, edgecolor='white', lw=0.6,
               label='Main Sample (S01–S21, N = 21)')
    ax.scatter([0.0], [s00_val], s=65, marker='X', color='#d69e2e', edgecolor='#222222', lw=0.7,
               zorder=5, label='Excluded S00 (−0.085)')
    ax.annotate('S09 (−0.284)', xy=(jit[8], s09_val), xytext=(-0.40, s09_val + 0.045),
                arrowprops=dict(arrowstyle='->', color='#4a5568', lw=0.9),
                fontsize=8.4, color='#2d3748')

    mean_sl = main_s.mean()
    lo, hi = sps.t.interval(0.95, len(main_s) - 1, loc=mean_sl, scale=sps.sem(main_s))
    lo_s = f'{lo:+.3f}'.replace('-', '−')
    hi_s = f'{hi:+.3f}'.replace('-', '−')
    mean_s = f'{mean_sl:+.4f}'.replace('-', '−')
    ax.errorbar(0.55, mean_sl, yerr=[[mean_sl - lo], [hi - mean_sl]], fmt='D', color='#1a202c',
                ms=7.5, capsize=5, lw=1.9, label=f'Mean = {mean_s} [{lo_s}, {hi_s}]')

    ax.axhline(0, color='#718096', linestyle=':', lw=1.0)
    ax.set_xlim(-0.48, 0.95)
    ax.set_ylim(-0.31, 0.11)
    ax.set_xticks([0.0, 0.55])
    ax.set_xticklabels(['Individual Slopes', 'Group Mean ± 95% CI'])
    ax.set_ylabel('Linear Bias–Offset Slope (Frames / deg)')
    ax.set_title(r'B. Shadow Weight Slopes ($p$ = .585, $\mathrm{BF}_{01}$ = 3.83)', fontweight='bold', pad=8)
    ax.legend(frameon=False, loc='lower right', fontsize=8.0)

    out = os.path.join(FIG_DIR, 'fig5_exp1_angle.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 7: Experiment 2 (partD) Trial Schematic & Static/Dynamic Detection d'
# ============================================================================
def make_fig7():
    fig = plt.figure(figsize=(12.6, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1.0], wspace=0.22)

    # Panel A: Trial Sequence Schematic (analogous to MATCH Fig. 12)
    ax = fig.add_subplot(gs[0, 0])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.55)
    ax.axis('off')
    ax.set_title('A. Validation Experiment Trial Sequence (Rotation Extrapolation)',
                 fontsize=10.5, fontweight='bold', loc='left', pad=10)

    # Render miniature stimulus frames for schematic (balanced centered yaw)
    f_start = render_rod_img(long=True, shd_long=True, yaw_deg=120.0, delta_deg=20.0, grid=False, res=160)
    # In Exp 2 morphed trials (B/D/F), the short rod is paired with the shared long-rod cast shadow
    f_morph = render_rod_img(long=False, shd_long=True, yaw_deg=210.0, delta_deg=20.0, grid=False, res=160)
    f_probe = render_rod_img(long=True, yaw_deg=215.0, delta_deg=0.0, grid=False, res=160)
    # Make ghost probe look translucent over gray
    bg_arr = np.full_like(f_probe, 194, dtype=float)
    # Remove shadow from probe (just re-render without shadow)
    m_raw = builtin.rod(True)
    p = dict(generate.DEFAULTS, **builtin.recipe(True), res=160)
    mesh = generate.place(m_raw, p)
    cam = generate.make_camera(mesh, p)
    _, cov = render3d.object_layer(mesh.rotate_z(215.0), cam, attached='none', ss=2)
    ghost = np.clip(bg_arr * (1 - 0.35 * cov[:, :, None]) + 255.0 * (0.35 * cov[:, :, None]), 0, 255).astype(np.uint8)

    # Five diagonal/stepped boxes
    boxes = [
        (0.2, 4.45, 1.55, 1.25, '1. Fixation\n(500 ms)', None, '+'),
        (1.9, 3.30, 1.85, 1.65, '2. Rotation Start\n(0–60°; Long Rod\n+ Shadow Δ)', f_start, None),
        (4.1, 2.20, 1.85, 1.65, '3. Morph (B/D/F)\n(60–100°; Short Rod,\nTotal 500 ms)', f_morph, None),
        (6.3, 1.20, 1.50, 1.25, '4. Blank Delay\n(1,200 ms;\nBoth Disappear)', None, ''),
        (8.0, 0.25, 1.85, 1.65, '5. Ghost Probe\n(Random ±15°;\nAdjust → Space)', ghost, None),
    ]
    for bx, by, bw, bh, lbl, im, sym in boxes:
        r = FancyBboxPatch((bx, by), bw, bh, boxstyle='round,pad=0.04,rounding_size=0.08',
                           facecolor='#c2c0c2', edgecolor='#2d3748', lw=1.2)
        ax.add_patch(r)
        if im is not None:
            ax.imshow(im, extent=[bx + 0.06, bx + bw - 0.06, by + 0.06, by + bh - 0.06], zorder=3)
        elif sym == '+':
            ax.text(bx + bw / 2, by + bh / 2, '+', ha='center', va='center',
                    fontsize=18, fontweight='bold', color='white', zorder=3)
        ax.text(bx + bw / 2, by + bh + 0.14, lbl, ha='center', va='bottom',
                fontsize=7.8, color='#1a202c', linespacing=1.18)

    # Diagonal time arrow
    t_arr = FancyArrowPatch((0.6, 3.9), (7.6, 0.45),
                            arrowstyle='-|>,head_length=7,head_width=4',
                            color='#2b6cb0', lw=1.6)
    ax.add_patch(t_arr)
    ax.text(3.6, 1.55, 'Time  (200°/s continuous sweep)', rotation=-25.5,
            ha='center', va='center', fontsize=8.8, fontweight='bold', color='#2b6cb0')

    # Panel B: Static vs Dynamic Detection Sensitivity d' (N=30)
    ax2 = fig.add_subplot(gs[0, 1])
    det_s = partd_core.load_det(os.path.join(DATA_DIR, '03_partD_30subj', 'data'), 'partD_detect', 'S')
    det_d = partd_core.load_det(os.path.join(DATA_DIR, '03_partD_30subj', 'data'), 'partD_detect_dyn', 'S')
    ts = partd_core.det_table(det_s)
    td = partd_core.det_table(det_d)

    levels = [5, 10, 20]
    x = np.arange(len(levels))
    w = 0.32
    s_means, s_ci, d_means, d_ci = [], [], [], []
    for lv in levels:
        vs = ts[ts['delta'] == lv]['dp'].values
        vd = td[td['delta'] == lv]['dp'].values
        s_means.append(vs.mean())
        d_means.append(vd.mean())
        s_ci.append(sps.t.ppf(0.975, len(vs) - 1) * sps.sem(vs))
        d_ci.append(sps.t.ppf(0.975, len(vd) - 1) * sps.sem(vd))

    ax2.bar(x - w / 2, s_means, width=w, yerr=s_ci, capsize=4, color='#2b6cb0',
            edgecolor='#222222', lw=0.8, label='Static (500 ms; 800 ms S01–S04; FA = 35.7%)')
    ax2.bar(x + w / 2, d_means, width=w, yerr=d_ci, capsize=4, color='#dd6b20',
            edgecolor='#222222', lw=0.8, label='Dynamic (500 ms; FA = 25.2%)')

    # Annotate significance vs 0
    sig_s = ['n.s.', '*', '***']
    sig_d = ['n.s.', 'n.s.', '**']
    for xi, sm, sci, ss, dm, dci, sd in zip(x, s_means, s_ci, sig_s, d_means, d_ci, sig_d):
        ax2.text(xi - w / 2, sm + sci + 0.03, f'{sm:.2f}\n({ss})', ha='center', va='bottom', fontsize=8.0, color='#1a365d')
        ax2.text(xi + w / 2, dm + dci + 0.03, f'{dm:.2f}\n({sd})', ha='center', va='bottom', fontsize=8.0, color='#9c4221')

    ax2.axhline(0, color='#4a5568', lw=0.9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(['Δ = 5°', 'Δ = 10°', 'Δ = 20°'])
    ax2.set_ylim(-0.18, 0.98)
    ax2.set_ylabel("Mismatch Detection Sensitivity (d', ± 95% CI)")
    ax2.set_title('B. Perceptual Calibration: Mismatch Detection (N = 30)', fontweight='bold', pad=8)
    ax2.legend(frameon=False, loc='upper left', fontsize=8.4)

    out = os.path.join(FIG_DIR, 'fig6_exp2_design_and_detection.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


# ============================================================================
# FIG 8: Experiment 2 (partD, N=30) Main Behavioral Results
# ============================================================================
def make_fig8():
    res_dir = os.path.join(DATA_DIR, '03_partD_30subj', 'results')
    WT = pd.read_csv(os.path.join(res_dir, 'w.csv'))
    W = pd.read_csv(os.path.join(res_dir, 'w_per_subject.csv'))
    SD = pd.read_csv(os.path.join(res_dir, 'sd_ratio.csv'))
    AB = pd.read_csv(os.path.join(res_dir, 'abs_ratio.csv'))
    DL = pd.read_csv(os.path.join(res_dir, 'abs_by_delta.csv'))

    pooled_row = WT[WT['group'] == 'All'].iloc[0]
    bf_pooled = float(pooled_row['BF10'])

    fig = plt.figure(figsize=(15.0, 5.1))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.08, 1.25, 0.87], wspace=0.58)

    # Panel A: w_diff across cohorts (Cohort 1 vs merged Cohort 2) and pooled N=30
    ax1 = fig.add_subplot(gs[0, 0])
    groups = [
        ('Cohort 1', W[W['cohort'] == 'COH1']['w_diff'].values, '#4c72b0'),
        ('Cohort 2', W[W['cohort'].isin(['COH2', 'COH3', 'COH4'])]['w_diff'].values, '#55a868'),
        ('Pooled', W['w_diff'].values, '#1a202c'),
    ]
    for i, (k, v, col) in enumerate(groups):
        m = v.mean()
        lo, hi = sps.t.interval(0.95, len(v) - 1, loc=m, scale=sps.sem(v))
        if k == 'Pooled':
            ax1.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt='D', color=col,
                         ms=8, capsize=4.5, lw=2.0)
            ax1.text(hi + 0.02, i, f'{m:+.3f}\n' + r'$\mathrm{BF}_{10}$=' + f'{bf_pooled:.1f}',
                     va='center', ha='left', fontsize=8.2, fontweight='bold', color='#1a202c')
        else:
            jit = np.linspace(-0.14, 0.14, len(v))
            ax1.scatter(v, np.full(len(v), i) + jit, s=30, color=col, alpha=0.85,
                        edgecolor='white', lw=0.5)
            ax1.errorbar(m, i + 0.25, xerr=[[m - lo], [hi - m]], fmt='o', ms=5.0,
                         color=col, capsize=3.5, lw=1.6)
            ax1.text(hi + 0.015, i + 0.25, f'{m:+.3f}', va='center', ha='left',
                     fontsize=8.0, color=col, fontweight='bold')
    ax1.axvline(0, color='#718096', ls=':', lw=1.0)
    ax1.set_xlim(-0.24, 0.54)
    ax1.set_ylim(-0.45, 2.55)
    ax1.set_yticks(range(len(groups)))
    ax1.set_yticklabels([f'{k} (n={len(v)})' for k, v, _ in groups], fontsize=8.8)
    ax1.set_xlabel(r'Shadow Weight Difference $w_{\mathrm{diff}}$ (Short $-$ Long)')
    ax1.set_title(r'A. Cue Reweighting ($w_{\mathrm{diff}}$)', fontweight='bold', pad=8)

    # Panel B: Contrasts — Residual SD ratio & Mean |err| ratio side by side
    ax2 = fig.add_subplot(gs[0, 1])
    contrast_labels = [
        'C/A  Consistent vs. No-Shd (L)',
        'E/A  Conflict vs. No-Shd (L)',
        'E/C  Conflict vs. Consistent (L)',
        'D/B  Consistent vs. No-Shd (S)',
        'F/B  Conflict vs. No-Shd (S)',
        'F/D  Conflict vs. Consistent (S)',
        'B/A  Short vs. Long (No-Shd)',
        'F/E  Short vs. Long (Conflict)',
    ]
    y = np.arange(len(contrast_labels))[::-1]
    off = 0.16
    for i in range(len(contrast_labels)):
        r_sd = SD.iloc[i]
        r_ab = AB.iloc[i]
        c_sd = '#c53030' if r_sd['p'] < 0.05 else '#4a5568'
        c_ab = '#2b6cb0' if r_ab['p'] < 0.05 else '#a0aec0'
        ax2.errorbar(r_sd['ratio'], y[i] + off,
                     xerr=[[r_sd['ratio'] - r_sd['ci_lo']], [r_sd['ci_hi'] - r_sd['ratio']]],
                     fmt='o', ms=5.5, color=c_sd, capsize=3, lw=1.5)
        ax2.errorbar(r_ab['ratio'], y[i] - off,
                     xerr=[[r_ab['ratio'] - r_ab['ci_lo']], [r_ab['ci_hi'] - r_ab['ratio']]],
                     fmt='s', ms=5.2, color=c_ab, capsize=3, lw=1.3)
    ax2.axvline(1.0, color='#718096', ls=':', lw=1.0)
    ax2.set_ylim(-1.45, 7.6)
    ax2.set_yticks(y)
    ax2.set_yticklabels(contrast_labels, fontsize=8.0)
    ax2.set_xlabel('Condition Precision Ratio (>1 = Larger Error/SD)')
    ax2.set_title('B. Precision Ratios (95% CI)', fontweight='bold', pad=8)
    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], marker='o', color='#c53030', lw=1.5, ms=5.5, label='Residual SD (p<.05 red / n.s. gray)'),
        Line2D([0], [0], marker='s', color='#2b6cb0', lw=1.3, ms=5.2, label='Mean |err| (p<.05 blue / n.s. gray)'),
    ]
    ax2.legend(handles=handles, frameon=False, loc='lower right', fontsize=7.6)

    # Panel C: Mean |err| vs |Delta| with +/- 1 Cousineau-Morey within-subject SE
    ax3 = fig.add_subplot(gs[0, 2])
    shape_map = {'Long': ('Long Rod', '#2b6cb0', 'o'), 'Short': ('Short Rod', '#c53030', 's')}
    for key, (en, col, mk) in shape_map.items():
        sub = DL[DL['shape'] == key].sort_values('abs_delta')
        ax3.errorbar(sub['abs_delta'], sub['mean_abs_err'], yerr=sub['se_within'],
                     marker=mk, color=col, lw=2.0, ms=6.2, capsize=3.2, label=en)
        for _, r in sub.iterrows():
            dx = 6 if r['abs_delta'] == 0 else (-6 if r['abs_delta'] == 20 else 0)
            ax3.annotate(f"{r['mean_abs_err']:.2f}°", (r['abs_delta'], r['mean_abs_err'] + r['se_within']),
                         textcoords='offset points', xytext=(dx, 6),
                         ha='center', fontsize=8.1, color=col)
    ax3.set_xlim(-2.5, 22.5)
    ax3.set_xticks([0, 10, 20])
    ax3.set_ylim(11.0, 16.4)
    ax3.set_xlabel('Absolute Shadow Offset |Δ| (°)')
    ax3.set_ylabel('Mean |err| (° ± 1 within-subj. SE)')
    ax3.set_title('C. Mean |err| vs. |Δ|', fontweight='bold', pad=8)
    ax3.legend(frameon=False, loc='center right', fontsize=8.4)

    out = os.path.join(FIG_DIR, 'fig7_exp2_main_results.png')
    fig.savefig(out, bbox_inches='tight')
    plt.close(fig)
    print('Saved', out)


if __name__ == '__main__':
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    make_fig7()
    make_fig8()
    print('All 8 figures generated successfully.')
