# -*- coding: utf-8 -*-
"""castspin.gui — Interactive desktop studio for dynamic 3D object-shadow stimuli.

Launch:
    python -m castspin gui      (or double-click launch_castspin.bat on Windows)

Allows loading any arbitrary 3D mesh (.obj, .ply, .stl, .3ds) or the built-in
parametric bent-rod benchmarks, adjusting camera, lighting, up-axis, pivot,
attached shading, ground grid, and shadow-object phase mismatch (Delta) in real
time, and exporting verified 360-frame RGBA sprite libraries without external 3D
rendering software.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np
from PIL import Image, ImageTk

from . import compose as comp_mod, core, render3d, verify
from .generate import DEFAULTS
from .mesh import load as load_mesh

# Camera presets: label -> (elevation_deg, azimuth_deg)
CAM_PRESETS = {
    'Standard 47.7 deg':   (47.7, 0.0),
    'Front 22 deg':        (22.0, 0.0),
    'Top-Down 65 deg':     (65.0, 0.0),
    'Low 15 deg':          (15.0, 0.0),
    'Left-Oblique 35/-30': (35.0, -30.0),
    'Right-Oblique 35/+30': (35.0, 30.0),
}
CAM_DEFAULT = 'Standard 47.7 deg'
CAM_CUSTOM = 'Custom'

# Light presets: label -> (elevation_deg, azimuth_deg). Azimuth 0=front, -=left, +=right, +-180=back.
LIGHT_PRESETS = {
    'Default LL 48/-133': (48.0, -132.5),
    'Default RL 48/+133': (48.0, 132.5),
    'Front-Left 45/-60':  (45.0, -60.0),
    'Front-Right 45/+60': (45.0, 60.0),
    'Overhead 85/0':      (85.0, 0.0),
    'Front 30/0':         (30.0, 0.0),
    'Low-Left 20/-60':    (20.0, -60.0),
    'Low-Right 20/+60':   (20.0, 60.0),
    'Backlit 45/180':     (45.0, 180.0),
}
LIGHT_CUSTOM = 'Custom'
LIGHT_DEFAULT = 'Default LL 48/-133'

PIVOT_MAP = {
    'Keep native axis': 'keep',
    'Volume centroid':  'volume',
    'Bounding box':     'bbox',
    'Vertex mean':      'mean',
    'Auto (min wobble)': 'auto',
}

ATTACHED_MAP = {
    'None (flat white)':      'none',
    'Consistent (true light)': 'true',
    'Reversed (fake light)':  'fake',
}

UP_AXIS_MAP = {
    'Z-up':  'z',
    'Y-up':  'y',
    'X-up':  'x',
    '-Z-up': '-z',
    '-Y-up': '-y',
    '-X-up': '-x',
}

MODE_COMPOSITE = 'Composite'
MODE_MASK = 'Mask Alignment'

BG = tuple(core.BG_GRAY)
VIEW = 520


class App(tk.Tk):
    def __init__(self, stim_root: str | None = None):
        """stim_root is accepted for backward compatibility; GUI starts live in 3D mode."""
        super().__init__()
        self.title('CastSpin — 3D Dynamic Object-Shadow Stimulus Toolbox')
        self.geometry('1240x850')
        self.minsize(1080, 720)

        self.frame = tk.IntVar(value=1)
        self.delta = tk.IntVar(value=0)
        self.light_elev = tk.DoubleVar(value=DEFAULTS['light_elev_deg'])
        self.light_azim = tk.DoubleVar(value=DEFAULTS['light_azim_deg']['LL'])
        self.mode = tk.StringVar(value=MODE_COMPOSITE)
        self.show_obj = tk.BooleanVar(value=True)
        self.show_shd = tk.BooleanVar(value=True)

        self.mesh_raw = None          # Loaded raw mesh
        self.mesh3d = None            # Placed full-resolution mesh
        self.mesh_lo = None           # Placed decimated mesh for interactive dragging
        self.mesh_lo_raw = None       # Raw decimated mesh
        self.mesh_cam = None
        self.mesh_path = ''
        self._light_vec = None

        # Placement, orientation, camera, and shading controls
        self.up_axis = tk.StringVar(value='Z-up')
        self.pivot = tk.StringVar(value='Keep native axis')
        self.attached = tk.StringVar(value='None (flat white)')
        self.follow = tk.BooleanVar(value=False)
        self.preset = tk.StringVar(value=CAM_DEFAULT)
        self.cam_elev = tk.DoubleVar(value=47.7)
        self.cam_azim = tk.DoubleVar(value=0.0)
        self.grid_on = tk.BooleanVar(value=True)
        self.grid_gap = tk.DoubleVar(value=0.25)
        self._grid_cache = None
        self.lift = tk.DoubleVar(value=0.5)
        self.off_x = tk.DoubleVar(value=0.0)
        self.off_y = tk.DoubleVar(value=0.0)
        self.builtin_long = tk.BooleanVar(value=True)
        self.export_start = tk.IntVar(value=1)
        self.export_end = tk.IntVar(value=core.N_FRAMES)
        self.save_composite = tk.BooleanVar(value=True)
        self.save_gif = tk.BooleanVar(value=False)
        self.bg_choice = tk.StringVar(value='Light Gray (194)')
        self.cycles_samples = tk.IntVar(value=48)
        self.cycles_sun = tk.DoubleVar(value=14.0)
        self._cancel_event = None
        self.scene_over = {}

        self.playing = False
        self._updating = True
        self._photo = None
        self._fast = False
        self._hq_id = None
        self._pivot_used = None
        self._edge_note = ''
        self._after_id = None
        self._busy = False

        self.report_callback_exception = self._tk_error
        self._build()
        self._bind_keys()
        self._updating = False
        self.use_builtin(True)

    def _bind_keys(self):
        self.bind('<Left>', lambda e: self._step_frame(-1))
        self.bind('<Right>', lambda e: self._step_frame(+1))
        self.bind('<Shift-Left>', lambda e: self._step_frame(-10))
        self.bind('<Shift-Right>', lambda e: self._step_frame(+10))
        self.bind('<space>', lambda e: self.toggle_play())

    def _step_frame(self, step: int):
        f = ((int(self.frame.get()) - 1 + step) % core.N_FRAMES) + 1
        self._apply(f=f)

    # ------------------------------------------------------------------ UI Layout
    def _build(self):
        top = ttk.Frame(self, padding=(10, 8))
        top.pack(side='top', fill='x')

        ttk.Label(top, text='View').pack(side='left')
        cb = ttk.Combobox(top, textvariable=self.mode, width=14, state='readonly',
                          values=[MODE_COMPOSITE, MODE_MASK])
        cb.pack(side='left', padx=(4, 10))
        cb.bind('<<ComboboxSelected>>', lambda e: self.render())

        ttk.Checkbutton(top, text='Object', variable=self.show_obj,
                        command=self.render).pack(side='left', padx=(6, 0))
        ttk.Checkbutton(top, text='Shadow', variable=self.show_shd,
                        command=self.render).pack(side='left', padx=(4, 10))

        ttk.Button(top, text='Load 3D Mesh...', command=self.load_model).pack(side='left')
        ttk.Label(top, text='Built-in:').pack(side='left', padx=(10, 2))
        for txt, val in (('Long Rod', True), ('Short Rod', False)):
            ttk.Radiobutton(top, text=txt, value=val, variable=self.builtin_long,
                            command=self._on_builtin).pack(side='left', padx=(2, 4))
        ttk.Button(top, text='Export Frame', command=self.export).pack(side='left', padx=(8, 0))
        ttk.Button(top, text='Export Sequence...', command=self.export_frames).pack(side='left', padx=6)
        ttk.Button(top, text='Blender Cycles...', command=self.export_blender).pack(side='left')

        self.btn_play = ttk.Button(top, text='Play Rotation', command=self.toggle_play)
        self.btn_play.pack(side='right')

        body = ttk.Frame(self, padding=(10, 0))
        body.pack(side='top', fill='both', expand=True)

        # Pack bottom status bar first so it stays pinned to the bottom edge
        status_bar = ttk.Frame(self)
        status_bar.pack(side='bottom', fill='x')
        self.status = ttk.Label(status_bar, padding=(10, 2), anchor='w', relief='sunken')
        self.status.pack(side='left', fill='x', expand=True)
        self.pbar = ttk.Progressbar(status_bar, length=180, mode='determinate', maximum=100)
        self.pbar.pack(side='right', padx=(4, 8), pady=2)
        self.btn_cancel = ttk.Button(status_bar, text='Cancel', width=8,
                                     command=self.cancel_task, state='disabled')
        self.btn_cancel.pack(side='right', padx=(4, 2), pady=1)

        # Blender Cycles settings + path strip
        strip = ttk.Frame(self, padding=(10, 2, 0, 2))
        strip.pack(side='bottom', fill='x')
        ttk.Label(strip, text='Cycles Samples:').pack(side='left')
        self.sp_samples = ttk.Spinbox(strip, from_=4, to=512, increment=8, width=5,
                                      textvariable=self.cycles_samples)
        self.sp_samples.pack(side='left', padx=(4, 10))
        ttk.Label(strip, text='Sun Angle (deg):').pack(side='left')
        self.sp_sun = ttk.Spinbox(strip, from_=0.1, to=45.0, increment=0.5, width=5,
                                  textvariable=self.cycles_sun)
        self.sp_sun.pack(side='left', padx=(4, 12))
        ttk.Button(strip, text='Save Preset...', width=12,
                   command=self.save_preset).pack(side='left', padx=(4, 3))
        ttk.Button(strip, text='Load Preset...', width=12,
                   command=self.load_preset).pack(side='left', padx=(0, 8))

        ttk.Button(strip, text='Blender Path...', width=14,
                   command=self.choose_blender).pack(side='right', padx=(0, 8), pady=1)
        self.lbl_bpy = ttk.Label(strip, text='', anchor='e', foreground='#666')
        self.lbl_bpy.pack(side='right', padx=(0, 6))
        self._refresh_blender_label()

        # Export Range, Background, Composite & GIF strip
        export_bar = ttk.Frame(self, padding=(10, 2, 10, 2))
        export_bar.pack(side='bottom', fill='x')
        ttk.Label(export_bar, text='Export Range:').pack(side='left')
        self.sp_start = ttk.Spinbox(export_bar, from_=1, to=core.N_FRAMES, width=5,
                                    textvariable=self.export_start)
        self.sp_start.pack(side='left', padx=(4, 2))
        ttk.Label(export_bar, text='to').pack(side='left')
        self.sp_end = ttk.Spinbox(export_bar, from_=1, to=core.N_FRAMES, width=5,
                                  textvariable=self.export_end)
        self.sp_end.pack(side='left', padx=(2, 6))
        ttk.Button(export_bar, text='Current', width=8,
                   command=self._set_range_current).pack(side='left', padx=(0, 3))
        ttk.Button(export_bar, text='All (1-360)', width=10,
                   command=self._set_range_all).pack(side='left')
        ttk.Label(export_bar, text='BG:').pack(side='left', padx=(12, 3))
        self.cb_bg = ttk.Combobox(export_bar, textvariable=self.bg_choice, width=15,
                                  state='readonly', values=list(comp_mod.BG_PRESETS.keys()))
        self.cb_bg.pack(side='left')
        self.cb_bg.bind('<<ComboboxSelected>>', lambda e: self._on_bg_change())
        ttk.Checkbutton(export_bar, text='Save Composite',
                        variable=self.save_composite).pack(side='left', padx=(12, 4))
        ttk.Checkbutton(export_bar, text='Save GIF',
                        variable=self.save_gif).pack(side='left', padx=(4, 0))

        left = ttk.Frame(body)
        left.pack(side='left', fill='y')
        self.canvas = tk.Canvas(left, width=VIEW, height=VIEW, bg='#c2c0c2',
                                highlightthickness=1, highlightbackground='#888')
        self.canvas.pack()

        right = ttk.Frame(body, padding=(12, 0, 0, 0))
        right.pack(side='left', fill='both', expand=True)
        ttk.Label(right, text='Current Frame Metadata', font=('', 10, 'bold')).pack(anchor='w')
        cols = ('Layer', 'Frame', 'Area (px)', 'Cx', 'Cy', 'BBox')
        self.tree = ttk.Treeview(right, columns=cols, show='headings', height=5)
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=86, anchor='center')
        self.tree.pack(fill='x', pady=(4, 8))

        bar = ttk.Frame(right)
        bar.pack(fill='x')
        ttk.Label(bar, text='Verification Suite', font=('', 10, 'bold')).pack(side='left')
        ttk.Button(bar, text='Run V1-V7', command=self.run_check).pack(side='right')
        self.txt = tk.Text(right, height=17, wrap='word', font=('Consolas', 9))
        sb = ttk.Scrollbar(right, command=self.txt.yview)
        self.txt.configure(yscrollcommand=sb.set)
        self.txt.pack(side='left', fill='both', expand=True, pady=(6, 0))
        sb.pack(side='left', fill='y', pady=(6, 0))
        self.txt.insert(
            '1.0',
            'Click "Run V1-V7" to render a 72-frame sequence of the current model '
            'and run the automated V1-V7 verification checks in the background.\n\n'
            'For full 360-frame verification reports saved to disk, use:\n'
            '  python -m castspin verify --stim <dir> --out <out_dir>'
        )

        # Row 5 (bottom-most control row): Object frame and phase mismatch Delta
        bottom = ttk.Frame(self, padding=(10, 6))
        bottom.pack(side='bottom', fill='x')

        # Row 4: Illuminant direction
        row4 = ttk.Frame(self, padding=(10, 0, 10, 5))
        row4.pack(side='bottom', fill='x')
        ttk.Label(row4, text='Light').pack(side='left')
        self.light_preset = tk.StringVar(value=LIGHT_DEFAULT)
        self.cb_light = ttk.Combobox(
            row4, textvariable=self.light_preset, width=19, state='readonly',
            values=list(LIGHT_PRESETS.keys()) + [LIGHT_CUSTOM],
        )
        self.cb_light.pack(side='left', padx=(4, 2))
        self.cb_light.bind('<<ComboboxSelected>>', lambda e: self._on_light_preset())
        ttk.Label(row4, text='Elev').pack(side='left', padx=(8, 0))
        self.sl_lelev = ttk.Scale(row4, from_=5, to=89, orient='horizontal',
                                  length=110, command=self._on_light)
        self.sl_lelev.set(self.light_elev.get())
        self.sl_lelev.pack(side='left', padx=(4, 2))
        self.lbl_lelev = ttk.Label(row4, text='%.0f deg' % self.light_elev.get(), width=7)
        self.lbl_lelev.pack(side='left')
        ttk.Label(row4, text='Azim').pack(side='left', padx=(8, 0))
        self.sl_lazim = ttk.Scale(row4, from_=-180, to=180, orient='horizontal',
                                  length=140, command=self._on_light)
        self.sl_lazim.set(self.light_azim.get())
        self.sl_lazim.pack(side='left', padx=(4, 2))
        self.lbl_lazim = ttk.Label(row4, text='%+.0f deg' % self.light_azim.get(), width=8)
        self.lbl_lazim.pack(side='left')
        self.btn_lreset = ttk.Button(row4, text='Reset', width=6, command=self._reset_light)
        self.btn_lreset.pack(side='left', padx=(8, 8))

        # Row 3: Camera and ground grid
        row3 = ttk.Frame(self, padding=(10, 0, 10, 5))
        row3.pack(side='bottom', fill='x')
        ttk.Label(row3, text='Camera').pack(side='left')
        cb3 = ttk.Combobox(row3, textvariable=self.preset, width=19, state='readonly',
                           values=list(CAM_PRESETS.keys()))
        cb3.pack(side='left', padx=(4, 2))
        cb3.bind('<<ComboboxSelected>>', lambda e: self._on_preset())
        ttk.Label(row3, text='Elev').pack(side='left', padx=(8, 0))
        self.sl_elev = ttk.Scale(row3, from_=8, to=80, orient='horizontal',
                                 length=115, command=self._on_cam)
        self.sl_elev.set(self.cam_elev.get())
        self.sl_elev.pack(side='left', padx=(4, 2))
        self.lbl_elev = ttk.Label(row3, text='%.0f deg' % self.cam_elev.get(), width=7)
        self.lbl_elev.pack(side='left')
        ttk.Label(row3, text='Azim').pack(side='left', padx=(8, 0))
        self.sl_azim = ttk.Scale(row3, from_=-80, to=80, orient='horizontal',
                                 length=105, command=self._on_cam)
        self.sl_azim.set(self.cam_azim.get())
        self.sl_azim.pack(side='left', padx=(4, 2))
        self.lbl_azim = ttk.Label(row3, text='%+.0f deg' % self.cam_azim.get(), width=7)
        self.lbl_azim.pack(side='left')
        ttk.Checkbutton(row3, text='Ground Grid', variable=self.grid_on,
                        command=self.render).pack(side='left', padx=(12, 4))
        ttk.Label(row3, text='Gap').pack(side='left')
        self.sl_gap = ttk.Scale(row3, from_=0.08, to=0.8, orient='horizontal',
                                length=90, command=self._on_gap)
        self.sl_gap.set(self.grid_gap.get())
        self.sl_gap.pack(side='left', padx=(4, 2))
        self.lbl_gap = ttk.Label(row3, text='%.2f' % self.grid_gap.get(), width=5)
        self.lbl_gap.pack(side='left')

        # Row 2: Up-axis, Pivot, Placement, Attached Shading
        row2 = ttk.Frame(self, padding=(10, 0, 10, 5))
        row2.pack(side='bottom', fill='x')
        ttk.Label(row2, text='Up Axis').pack(side='left')
        self.cb_up = ttk.Combobox(row2, textvariable=self.up_axis, width=6, state='readonly',
                                  values=list(UP_AXIS_MAP.keys()))
        self.cb_up.pack(side='left', padx=(4, 8))
        self.cb_up.bind('<<ComboboxSelected>>', lambda e: self._reload_mesh())

        ttk.Label(row2, text='Pivot').pack(side='left')
        cb2 = ttk.Combobox(row2, textvariable=self.pivot, width=16, state='readonly',
                           values=list(PIVOT_MAP.keys()))
        cb2.pack(side='left', padx=(4, 8))
        cb2.bind('<<ComboboxSelected>>', lambda e: self._reload_mesh())

        ttk.Label(row2, text='Lift').pack(side='left')
        self.sl_lift = ttk.Scale(row2, from_=0.0, to=1.5, orient='horizontal',
                                 length=100, command=self._on_pos)
        self.sl_lift.set(self.lift.get())
        self.sl_lift.pack(side='left', padx=(4, 2))
        ttk.Label(row2, text='X').pack(side='left', padx=(6, 0))
        self.sl_ox = ttk.Scale(row2, from_=-0.6, to=0.6, orient='horizontal',
                               length=80, command=self._on_pos)
        self.sl_ox.set(0)
        self.sl_ox.pack(side='left', padx=(3, 2))
        ttk.Label(row2, text='Y').pack(side='left', padx=(6, 0))
        self.sl_oy = ttk.Scale(row2, from_=-0.6, to=0.6, orient='horizontal',
                               length=80, command=self._on_pos)
        self.sl_oy.set(0)
        self.sl_oy.pack(side='left', padx=(3, 2))
        ttk.Button(row2, text='Reset', width=6, command=self._reset_pos).pack(side='left', padx=(6, 8))

        ttk.Checkbutton(row2, text='Follow Cam', variable=self.follow,
                        command=self._reload_mesh).pack(side='left', padx=(2, 8))
        ttk.Label(row2, text='Shading').pack(side='left')
        cb_att = ttk.Combobox(row2, textvariable=self.attached, width=21, state='readonly',
                              values=list(ATTACHED_MAP.keys()))
        cb_att.pack(side='left', padx=(4, 0))
        cb_att.bind('<<ComboboxSelected>>', lambda e: self.render())

        ttk.Label(bottom, text='Object Frame').pack(side='left')
        self.sl_frame = ttk.Scale(bottom, from_=1, to=360, orient='horizontal',
                                  length=300, command=self._on_frame)
        self.sl_frame.set(1)
        self.sl_frame.pack(side='left', padx=(4, 4))
        self.lbl_frame = ttk.Label(bottom, text='1', width=4)
        self.lbl_frame.pack(side='left')

        ttk.Label(bottom, text='Delta').pack(side='left', padx=(14, 0))
        self.sl_delta = ttk.Scale(bottom, from_=-180, to=180, orient='horizontal',
                                  length=230, command=self._on_delta)
        self.sl_delta.set(0)
        self.sl_delta.pack(side='left', padx=(4, 4))
        self.lbl_delta = ttk.Label(bottom, text='0 deg', width=8)
        self.lbl_delta.pack(side='left')
        for d in (-20, -10, 0, 10, 20):
            ttk.Button(bottom, text='%+d' % d, width=4,
                       command=lambda d=d: self.set_delta(d)).pack(side='left', padx=1)

    # ------------------------------------------------------------------ Interactions
    def _on_frame(self, _=None):
        if self._updating:
            return
        self.frame.set(max(1, min(core.N_FRAMES, int(float(self.sl_frame.get())))))
        self.render()

    def _on_delta(self, _=None):
        if self._updating:
            return
        self.delta.set(int(float(self.sl_delta.get())))
        self.render()

    def _apply(self, f=None, d=None):
        self._updating = True
        try:
            if f is not None:
                f = max(1, min(core.N_FRAMES, int(f)))
                self.frame.set(f)
                self.sl_frame.set(f)
            if d is not None:
                d = int(d)
                self.delta.set(d)
                self.sl_delta.set(d)
        finally:
            self._updating = False
        self.render()

    def set_delta(self, d):
        self._apply(d=d)

    def _params(self):
        base = dict(DEFAULTS)
        base.update(self.scene_over)
        base.update(dict(
            up_axis=UP_AXIS_MAP[self.up_axis.get()],
            pivot=PIVOT_MAP[self.pivot.get()],
            attached=ATTACHED_MAP[self.attached.get()],
            lift=float(self.sl_lift.get()),
            off_x=float(self.sl_ox.get()),
            off_y=float(self.sl_oy.get()),
            follow=bool(self.follow.get()),
            cam_elev_deg=float(self.sl_elev.get()),
            cam_azim_deg=float(self.sl_azim.get()),
            grid=bool(self.grid_on.get()),
            grid_gap=float(self.sl_gap.get()),
            light_elev_deg=float(self.light_elev.get()),
            light_azim_deg={
                'LL': float(self.light_azim.get()),
                'RL': -float(self.light_azim.get()),
            },
        ))
        return base

    def _on_pos(self, _=None):
        if self._updating:
            return
        self.lift.set(float(self.sl_lift.get()))
        self.off_x.set(float(self.sl_ox.get()))
        self.off_y.set(float(self.sl_oy.get()))
        self._fast = True
        self._reload_mesh()
        try:
            if self._hq_id:
                self.after_cancel(self._hq_id)
        except Exception:                                   # noqa: BLE001
            pass
        self._hq_id = self.after(260, self._finish_drag)

    def _finish_drag(self):
        self._hq_id = None
        self._fast = False
        self.render()

    def _on_preset(self):
        name = self.preset.get()
        if name not in CAM_PRESETS:
            return
        el, az = CAM_PRESETS[name]
        self._updating = True
        try:
            self.sl_elev.set(el)
            self.sl_azim.set(az)
        finally:
            self._updating = False
        self.lbl_elev.configure(text='%.0f deg' % el)
        self.lbl_azim.configure(text='%+.0f deg' % az)
        self._reload_mesh()

    def _on_cam(self, _=None):
        if self._updating:
            return
        self.lbl_elev.configure(text='%.0f deg' % float(self.sl_elev.get()))
        self.lbl_azim.configure(text='%+.0f deg' % float(self.sl_azim.get()))
        self.preset.set(CAM_CUSTOM)
        self._grid_cache = None
        self._reload_mesh()

    def _on_gap(self, _=None):
        if self._updating:
            return
        self.lbl_gap.configure(text='%.2f' % float(self.sl_gap.get()))
        self._grid_cache = None
        self.render()

    def _reset_pos(self):
        self._updating = True
        try:
            self.sl_lift.set(0.5)
            self.sl_ox.set(0.0)
            self.sl_oy.set(0.0)
        finally:
            self._updating = False
        self.lift.set(0.5)
        self.off_x.set(0.0)
        self.off_y.set(0.0)
        self._reload_mesh()

    def _reload_mesh(self):
        """Re-orient and re-place the loaded mesh in memory without re-reading disk."""
        if self.mesh_raw is None:
            self.render()
            return
        try:
            from .generate import make_camera, orbit_wobble, place
            p = self._params()
            if p['pivot'] == 'auto':
                if self._pivot_used in ('volume', 'bbox', 'mean'):
                    p['pivot'] = self._pivot_used
                else:
                    p['pivot'] = orbit_wobble(self.mesh_raw, dict(p, pivot='bbox'))['best']
            m = place(self.mesh_raw, p)
            self.mesh3d, self.mesh_cam = m, make_camera(m, p)
            key = (
                round(p['cam_elev_deg'], 2),
                round(p['cam_azim_deg'], 2),
                round(p['grid_gap'], 3),
                p['res'],
            )
            if self._grid_cache and self._grid_cache[0] != key:
                self._grid_cache = None
            try:
                self.mesh_lo = place(self.mesh_lo_raw, p) if self.mesh_lo_raw else m
            except Exception:
                self.mesh_lo = m
            self._pivot_used = p['pivot']
        except Exception as e:                              # noqa: BLE001
            messagebox.showerror('Placement Failed', '%r' % (e,))
            return
        self.render()

    def toggle_play(self):
        self.playing = not self.playing
        self.btn_play.configure(text='Pause' if self.playing else 'Play Rotation')
        if self.playing:
            self._tick()

    def _tick(self):
        if not self.playing:
            return
        self._apply(f=int(self.frame.get()) % core.N_FRAMES + 1)
        self._after_id = self.after(33, self._tick)

    # ------------------------------------------------------------------ Mesh loading
    def load_model(self):
        from . import builtin
        _assets = builtin.ASSET_DIR
        p = filedialog.askopenfilename(
            title='Select 3D Mesh (castspin/assets/ includes benchmark rods and demo mesh)',
            initialdir=_assets if os.path.isdir(_assets) else None,
            filetypes=[
                ('3D Meshes', '*.obj *.ply *.stl *.3ds'),
                ('OBJ', '*.obj'),
                ('PLY', '*.ply'),
                ('STL', '*.stl'),
                ('3DS', '*.3ds'),
                ('All files', '*.*'),
            ],
        )
        if not p:
            return
        try:
            raw = load_mesh(p)
            issues = raw.issues()
            self._updating = True
            try:
                self.sl_lift.set(0.5)
                self.sl_ox.set(0.0)
                self.sl_oy.set(0.0)
                self.pivot.set('Volume centroid')
            finally:
                self._updating = False
            self.lift.set(0.5)
            self.off_x.set(0.0)
            self.off_y.set(0.0)
            self.scene_over = {}
            self._grid_cache = None
            prm = self._params()
        except Exception as e:                              # noqa: BLE001
            messagebox.showerror('Load Failed', '%r' % (e,))
            return
        self.mesh_raw = raw
        try:
            self.mesh_lo_raw = raw.decimate(24) if raw.n_tris > 400 else raw
        except Exception:
            self.mesh_lo_raw = raw
        self.mesh_path = p
        self._pivot_used = None if prm['pivot'] == 'auto' else prm['pivot']
        self._ensure_light(force=True)
        self._reload_mesh()
        self.status.configure(
            text='Loaded %s | Vertices %d | Triangles %d | Pivot %s%s'
            % (
                os.path.basename(p),
                raw.n_verts,
                raw.n_tris,
                self._pivot_used or 'auto',
                (' | Warning: ' + '; '.join(issues)) if issues else '',
            )
        )
        self.render()

    def _on_builtin(self):
        self.use_builtin(bool(self.builtin_long.get()))

    def use_builtin(self, long=None, quiet: bool = False):
        """Load built-in parametric bent-rod benchmark (long or short)."""
        from . import builtin
        long = bool(self.builtin_long.get()) if long is None else bool(long)
        self._updating = True
        try:
            self.builtin_long.set(long)
            self.up_axis.set('Z-up')
            self.pivot.set('Keep native axis')
            self.follow.set(False)
            self.lift.set(0.0)
            self.off_x.set(0.0)
            self.off_y.set(0.0)
            try:
                self.sl_lift.set(0.0)
                self.sl_ox.set(0.0)
                self.sl_oy.set(0.0)
            except Exception:                               # noqa: BLE001
                pass
            rec = builtin.recipe(long)
            self.scene_over = rec
            self.cam_elev.set(rec['cam_elev_deg'])
            self.cam_azim.set(rec['cam_azim_deg'])
            try:
                self.sl_elev.set(rec['cam_elev_deg'])
                self.sl_azim.set(rec['cam_azim_deg'])
            except Exception:                               # noqa: BLE001
                pass
            self.preset.set(CAM_DEFAULT)
            self._grid_cache = None
        finally:
            self._updating = False
        raw = builtin.load_asset(long)
        self.mesh_raw = raw
        self.mesh_lo_raw = raw if raw.n_tris <= 400 else raw.decimate(24)
        self.mesh_path = (
            builtin.asset_path(long) if os.path.isfile(builtin.asset_path(long)) else ''
        )
        self._pivot_used = 'keep'
        self._ensure_light(force=True)
        self._reload_mesh()
        if not quiet:
            self.status.configure(
                text='%s | Vertices %d | Triangles %d | Built-in procedural geometry'
                % (builtin.describe(long), raw.n_verts, raw.n_tris)
            )

    # ------------------------------------------------------------------ Rendering
    def _init_offset(self):
        return float(self.scene_over.get('init_offset', DEFAULTS['init_offset']))

    def _yaw(self, f):
        return self._init_offset() + (f - 1) * 360.0 / (core.N_FRAMES - 1)

    def render(self):
        f = int(self.frame.get())
        d = int(self.delta.get())
        fast = bool(self.playing or self._fast)
        ss = 1 if fast else 2

        mesh = self.mesh_lo if (fast and self.mesh_lo is not None) else self.mesh3d
        cam = self._cam_for(fast)
        img, cov_o, cov_s = self._render_mesh(f, d, ss, mesh, cam)
        self.lbl_frame.configure(text=str(f))
        self.lbl_delta.configure(text='%+d deg' % d)
        self._photo = ImageTk.PhotoImage(img.resize((VIEW, VIEW), Image.LANCZOS))
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, anchor='nw', image=self._photo)
        self._refresh_tree_cov(cov_o, cov_s, f)
        self.status.configure(
            text='Mesh %s | Frame %d (yaw %.1f deg) | Delta %+d deg | %s | %s%s%s'
            % (
                os.path.basename(self.mesh_path) or 'Built-in Rod',
                f,
                self._yaw(f) % 360,
                d,
                self._light_label(),
                self.mode.get(),
                ' | Preview %d tris' % mesh.n_tris if fast and mesh is not self.mesh3d else '',
                self._edge_note,
            )
        )

    def _light_label(self):
        return 'Light %.0f/%+.0f deg' % (
            float(self.light_elev.get()),
            float(self.light_azim.get()),
        )

    def _ensure_light(self, force: bool = False):
        if self._light_vec is None or force:
            self._light_vec = render3d.light_vector(
                float(self.light_elev.get()),
                float(self.light_azim.get()),
            )
        return self._light_vec

    def _lights_for_export(self):
        e = float(self.light_elev.get())
        a = float(self.light_azim.get())
        return {
            'LL': render3d.light_vector(e, a),
            'RL': render3d.light_vector(e, -a),
        }

    def _on_light_preset(self):
        name = self.light_preset.get()
        if name not in LIGHT_PRESETS:
            return
        el, az = LIGHT_PRESETS[name]
        self._updating = True
        try:
            self.sl_lelev.set(el)
            self.sl_lazim.set(az)
        finally:
            self._updating = False
        self.lbl_lelev.configure(text='%.0f deg' % el)
        self.lbl_lazim.configure(text='%+.0f deg' % az)
        self.light_elev.set(el)
        self.light_azim.set(az)
        self._ensure_light(force=True)
        self.render()

    def _on_light(self, _=None):
        if self._updating:
            return
        el, az = float(self.sl_lelev.get()), float(self.sl_lazim.get())
        self.light_elev.set(el)
        self.light_azim.set(az)
        self.lbl_lelev.configure(text='%.0f deg' % el)
        self.lbl_lazim.configure(text='%+.0f deg' % az)
        self.light_preset.set(LIGHT_CUSTOM)
        self._ensure_light(force=True)
        self._fast = True
        self.render()
        try:
            if self._hq_id:
                self.after_cancel(self._hq_id)
        except Exception:                                   # noqa: BLE001
            pass
        self._hq_id = self.after(260, self._finish_drag)

    def _reset_light(self):
        self.light_preset.set(LIGHT_DEFAULT)
        self._on_light_preset()

    def _tk_error(self, exc, val, tb):
        import traceback
        txt = ''.join(traceback.format_exception(exc, val, tb))
        log_path = os.path.join(os.path.expanduser('~'), '.castspin', 'gui_error.log')
        try:
            os.makedirs(os.path.dirname(log_path), exist_ok=True)
            with open(log_path, 'a', encoding='utf-8') as fh:
                fh.write(txt + '\n')
        except Exception:                                   # noqa: BLE001
            log_path = os.path.join(os.getcwd(), 'castspin_gui_error.log')
            try:
                with open(log_path, 'a', encoding='utf-8') as fh:
                    fh.write(txt + '\n')
            except Exception:                               # noqa: BLE001
                pass
        head = '%s: %s' % (getattr(exc, '__name__', exc), val)
        try:
            self.status.configure(text='Error: ' + head[:160])
        except Exception:                                   # noqa: BLE001
            pass
        try:
            messagebox.showerror('CastSpin Error', head + '\n\nDetails written to ' + log_path)
        except Exception:                                   # noqa: BLE001
            pass

    def _cam_for(self, fast: bool):
        cam = self.mesh_cam
        if not fast:
            return cam
        return render3d.Camera(cam.pos, cam.target, cam.fov, max(120, cam.res // 2))

    def _bg_rgb(self):
        return comp_mod.parse_bg(self.bg_choice.get())

    def _on_bg_change(self):
        self._grid_cache = None
        self.render()

    def _grid_image(self, cam):
        bg_rgb = self._bg_rgb()
        if not self.grid_on.get():
            return Image.new('RGB', (cam.res, cam.res), bg_rgb)
        key = (
            round(float(self.sl_elev.get()), 2),
            round(float(self.sl_azim.get()), 2),
            round(float(self.sl_gap.get()), 3),
            cam.res,
            bg_rgb,
        )
        if self._grid_cache and self._grid_cache[0] == key:
            return self._grid_cache[1]
        g = render3d.ground_grid(
            cam, gap=float(self.sl_gap.get()),
            extent=DEFAULTS.get('grid_extent', 6.0), bg=bg_rgb,
        )
        self._grid_cache = (key, g)
        return g

    def _render_mesh(self, f, d, ss, mesh=None, cam=None):
        light = self._ensure_light()
        m = self.mesh3d if mesh is None else mesh
        cam = self.mesh_cam if cam is None else cam
        y_obj = self._yaw(f)
        y_shd = y_obj - d
        att = ATTACHED_MAP[self.attached.get()]
        lum, obj_cov = render3d.object_layer(
            m.rotate_z(y_obj), cam, attached=att, light=light,
            ambient=DEFAULTS['ambient'], ss=ss,
        )
        shd_cov = render3d.ground_shadow(
            m.rotate_z(y_shd), cam, light, ss=ss, penumbra_px=1.2,
        )
        if self.mode.get() == MODE_MASK:
            rgb = np.full((cam.res, cam.res, 3), 255, np.uint8)
            rgb[shd_cov > 0.02] = (170, 195, 235)
            rgb[obj_cov > 0.02] = (45, 45, 45)
            img = Image.fromarray(rgb)
        else:
            base = self._grid_image(cam).convert('RGBA')
            if self.show_shd.get():
                base = Image.alpha_composite(
                    base, render3d.rgba_from_cover(shd_cov, render3d.SHD_RGB)
                )
            if self.show_obj.get():
                base = Image.alpha_composite(
                    base,
                    render3d.rgba_from_cover(
                        obj_cov, render3d.OBJ_RGB,
                        None if att == 'none' else lum,
                    ),
                )
            img = base.convert('RGB')
        notes = []
        if self._touches_edge(shd_cov):
            notes.append('shadow clipped')
        if self._touches_edge(obj_cov):
            notes.append('object clipped')
        self._edge_note = (' | Warning: ' + ', '.join(notes)) if notes else ''
        return img, obj_cov, shd_cov

    @staticmethod
    def _touches_edge(cov, thr: float = 0.05):
        c = cov > thr
        return bool(c[0].any() or c[-1].any() or c[:, 0].any() or c[:, -1].any())

    def _refresh_tree_cov(self, obj_cov, shd_cov, f):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for name, cov in (('object', obj_cov), ('shadow', shd_cov)):
            ys, xs = np.nonzero(cov > 0.02)
            if len(xs) == 0:
                continue
            self.tree.insert(
                '', 'end',
                values=(
                    name,
                    f,
                    int(len(xs)),
                    '%.1f' % xs.mean(),
                    '%.1f' % ys.mean(),
                    '%dx%d' % (xs.max() - xs.min() + 1, ys.max() - ys.min() + 1),
                ),
            )

    # ------------------------------------------------------------------ Actions
    def export(self):
        p = filedialog.asksaveasfilename(
            defaultextension='.png',
            filetypes=[('PNG', '*.png')],
            initialfile='trial_f%03d_d%+d.png' % (self.frame.get(), self.delta.get()),
        )
        if not p:
            return
        f, d = int(self.frame.get()), int(self.delta.get())
        img, _, _ = self._render_mesh(f, d, 2)
        img.save(p)
        self.status.configure(text='Exported frame to %s' % p)

    def cancel_task(self):
        if self._cancel_event is not None:
            self._cancel_event.set()
            self.btn_cancel.configure(state='disabled')
            self.status.configure(text='Cancelling task...')

    def save_preset(self):
        p = filedialog.asksaveasfilename(
            title='Save CastSpin Scene Preset',
            defaultextension='.json',
            filetypes=[('JSON Preset', '*.json')],
            initialfile='castspin_preset.json',
        )
        if not p:
            return
        prm = self._params()
        data = dict(
            format='castspin_preset_v1',
            params=prm,
            ui=dict(
                delta=int(self.delta.get()),
                bg=self.bg_choice.get(),
                export_start=int(self.export_start.get()),
                export_end=int(self.export_end.get()),
                save_composite=bool(self.save_composite.get()),
                save_gif=bool(self.save_gif.get()),
                cycles_samples=int(self.cycles_samples.get()),
                cycles_sun=float(self.cycles_sun.get()),
            ),
        )
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        self.status.configure(text='Saved preset -> %s' % p)

    def load_preset(self):
        p = filedialog.askopenfilename(
            title='Load CastSpin Preset or render_params.json',
            filetypes=[('JSON Files', '*.json'), ('All Files', '*.*')],
        )
        if not p:
            return
        try:
            raw = json.load(open(p, encoding='utf-8'))
            prm = raw.get('params', raw)
            ui = raw.get('ui', {})
        except Exception as e:                              # noqa: BLE001
            messagebox.showerror('Load Preset Failed', '%r' % (e,))
            return

        inv_up = {v: k for k, v in UP_AXIS_MAP.items()}
        inv_piv = {v: k for k, v in PIVOT_MAP.items()}
        inv_att = {v: k for k, v in ATTACHED_MAP.items()}

        self._updating = True
        try:
            if prm.get('up_axis') in inv_up:
                self.up_axis.set(inv_up[prm['up_axis']])
            if prm.get('pivot') in inv_piv:
                self.pivot.set(inv_piv[prm['pivot']])
            if prm.get('attached') in inv_att:
                self.attached.set(inv_att[prm['attached']])
            if 'lift' in prm:
                self.lift.set(float(prm['lift'])); self.sl_lift.set(float(prm['lift']))
            if 'off_x' in prm:
                self.off_x.set(float(prm['off_x'])); self.sl_ox.set(float(prm['off_x']))
            if 'off_y' in prm:
                self.off_y.set(float(prm['off_y'])); self.sl_oy.set(float(prm['off_y']))
            if 'follow' in prm:
                self.follow.set(bool(prm['follow']))
            if 'cam_elev_deg' in prm:
                ce = float(prm['cam_elev_deg'])
                self.cam_elev.set(ce); self.sl_elev.set(ce)
                self.lbl_elev.configure(text='%.0f deg' % ce)
            if 'cam_azim_deg' in prm:
                ca = float(prm['cam_azim_deg'])
                self.cam_azim.set(ca); self.sl_azim.set(ca)
                self.lbl_azim.configure(text='%+.0f deg' % ca)
            if 'grid' in prm:
                self.grid_on.set(bool(prm['grid']))
            if 'grid_gap' in prm:
                gg = float(prm['grid_gap'])
                self.grid_gap.set(gg); self.sl_gap.set(gg)
                self.lbl_gap.configure(text='%.2f' % gg)
            if 'light_elev_deg' in prm:
                le = float(prm['light_elev_deg'])
                self.light_elev.set(le); self.sl_lelev.set(le)
                self.lbl_lelev.configure(text='%.0f deg' % le)
            if isinstance(prm.get('light_azim_deg'), dict) and 'LL' in prm['light_azim_deg']:
                la = float(prm['light_azim_deg']['LL'])
                self.light_azim.set(la); self.sl_lazim.set(la)
                self.lbl_lazim.configure(text='%+.0f deg' % la)
            if 'delta' in ui:
                self.delta.set(int(ui['delta'])); self.sl_delta.set(int(ui['delta']))
            if ui.get('bg') in comp_mod.BG_PRESETS:
                self.bg_choice.set(ui['bg'])
            if 'export_start' in ui:
                self.export_start.set(int(ui['export_start']))
            if 'export_end' in ui:
                self.export_end.set(int(ui['export_end']))
            if 'save_composite' in ui:
                self.save_composite.set(bool(ui['save_composite']))
            if 'save_gif' in ui:
                self.save_gif.set(bool(ui['save_gif']))
            if 'cycles_samples' in ui:
                self.cycles_samples.set(int(ui['cycles_samples']))
            if 'cycles_sun' in ui:
                self.cycles_sun.set(float(ui['cycles_sun']))
            self._grid_cache = None
        finally:
            self._updating = False
        self._ensure_light(force=True)
        self._reload_mesh()
        self.status.configure(text='Loaded preset <- %s' % os.path.basename(p))

    def _set_range_current(self):
        f = max(1, min(core.N_FRAMES, int(self.frame.get())))
        self.export_start.set(f)
        self.export_end.set(f)
        self.status.configure(text='Export range set to single frame #%d' % f)

    def _set_range_all(self):
        self.export_start.set(1)
        self.export_end.set(core.N_FRAMES)
        self.status.configure(text='Export range reset to full 1-%d sequence' % core.N_FRAMES)

    def _get_export_range(self):
        try:
            s = int(self.export_start.get())
            e = int(self.export_end.get())
        except (ValueError, tk.TclError):
            messagebox.showerror('Invalid Range', 'Start and End frames must be integers between 1 and %d.' % core.N_FRAMES)
            return None
        s = max(1, min(core.N_FRAMES, s))
        e = max(1, min(core.N_FRAMES, e))
        if s > e:
            messagebox.showerror('Invalid Range', 'Start frame (%d) must be <= End frame (%d).' % (s, e))
            return None
        self.export_start.set(s)
        self.export_end.set(e)
        return s, e

    def export_frames(self):
        if self._busy:
            messagebox.showinfo('Export Busy', 'Another export or verification task is currently running.')
            return
        rng = self._get_export_range()
        if rng is None:
            return
        f_start, f_end = rng
        total = f_end - f_start + 1
        range_lbl = ('frame #%d' % f_start) if f_start == f_end else ('frames %d-%d (%d total)' % (f_start, f_end, total))
        d = filedialog.askdirectory(title='Select output directory for %s (writes object/ and shadow/)' % range_lbl)
        if not d:
            return
        from . import generate as gen
        prm = self._params()
        want_comp = bool(self.save_composite.get())
        want_gif = bool(self.save_gif.get())
        bg_rgb = self._bg_rgb()
        cur_delta = int(self.delta.get())
        self._busy = True
        self._cancel_event = threading.Event()
        self.btn_cancel.configure(state='normal')
        self.pbar['value'] = 0
        self.status.configure(text='Exporting %s (0/%d)...' % (range_lbl, total))
        self.update_idletasks()

        def on_prog(i, n):
            pct = 100.0 * i / max(1, n)
            print('[CastSpin/CPU] %s: %d/%d (%.0f%%)' % (range_lbl, i, n, pct), flush=True)
            def _upd(i=i, n=n, pct=pct):
                self.pbar['value'] = pct
                self.status.configure(text='Exporting %s (%d/%d | %.0f%%)...' % (range_lbl, i, n, pct))
            self.after(0, _upd)

        def work():
            try:
                meta = gen.generate(
                    self.mesh_raw, d, progress=on_prog,
                    frame_start=f_start, frame_end=f_end,
                    export_composite=want_comp, export_gif=want_gif,
                    bg=bg_rgb, workers=0, cancel_event=self._cancel_event,
                    delta_deg=cur_delta, **prm,
                )
                if meta.get('cancelled'):
                    msg = 'Export cancelled by user.'
                else:
                    comp_note = ('\nComposite RGB (Delta=%+d deg) -> composite/{LL,RL}/' % cur_delta) if (want_comp or want_gif) else ''
                    gif_note = ('\nAnimated GIFs -> %s' % ', '.join(meta['gifs'].values())) if meta.get('gifs') else ''
                    msg = 'Completed (%s) -> %s%s%s\nVertices: %d | Triangles: %d' % (
                        range_lbl, d, comp_note, gif_note, meta['mesh']['verts'], meta['mesh']['tris'],
                    )
            except Exception as e:                          # noqa: BLE001
                msg = 'Export failed: %r' % (e,)
            def done():
                self._busy = False
                self._cancel_event = None
                self.btn_cancel.configure(state='disabled')
                self.pbar['value'] = 100 if msg.startswith('Completed') else 0
                self.status.configure(text=msg.split('\n')[0])
                messagebox.showinfo('Export Sequence', msg)
            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def _refresh_blender_label(self):
        try:
            from . import blender as B
            cur = B.find_blender()
            ver = B.conf_read().get('version') or ''
            if cur:
                tag = ' (saved)' if B.remembered() else ' (auto-detected)'
                self.lbl_bpy.configure(text='%s | %s%s' % (ver or 'Blender', cur, tag))
            else:
                self.lbl_bpy.configure(
                    text='Blender: not configured (optional photorealistic Cycles backend)'
                )
        except Exception:                                   # noqa: BLE001
            self.lbl_bpy.configure(text='')

    def choose_blender(self):
        from . import blender as B
        cur = B.find_blender()
        if cur:
            if not messagebox.askyesno(
                'Blender Path',
                'Current executable:\n%s\n\nSelect a different Blender path?' % cur,
            ):
                return cur
        p = B.ask_and_remember(self)
        self._refresh_blender_label()
        if p:
            self.status.configure(text='Blender executable set to %s' % p)
        return p

    def export_blender(self):
        if self._busy:
            messagebox.showinfo('Export Busy', 'Another export or verification task is currently running.')
            return
        if self.mesh3d is None:
            messagebox.showinfo(
                'Blender Cycles Backend',
                'Load a 3D mesh first, or run via CLI:\n'
                'python -m castspin blender --mesh model.obj --out out_dir',
            )
            return
        from . import blender as B
        exe = B.find_blender()
        if not exe:
            exe = self.choose_blender()
            if not exe:
                messagebox.showinfo(
                    'Blender Not Found',
                    'Blender is optional and only required for photorealistic Cycles '
                    'ray-tracing (self-shadowing & soft penumbras).\n\n'
                    'Click "Blender Path..." to locate blender.exe, set %s, or use '
                    '"Export 360 Frames..." for the built-in pure-CPU renderer.' % B.ENV,
                )
                return
        rng = self._get_export_range()
        if rng is None:
            return
        f_start, f_end = rng
        total = f_end - f_start + 1
        range_lbl = ('frame #%d' % f_start) if f_start == f_end else ('frames %d-%d (%d total)' % (f_start, f_end, total))

        d = filedialog.askdirectory(title='Select Blender Cycles output directory (%s)' % range_lbl)
        if not d:
            return
        mesh, cam = self.mesh3d, self.mesh_cam
        lights = self._lights_for_export()
        prm = self._params()
        att = prm['attached']
        want_comp = bool(self.save_composite.get())
        want_gif = bool(self.save_gif.get())
        bg_rgb = self._bg_rgb()
        cur_delta = int(self.delta.get())
        try:
            n_samples = max(4, min(1024, int(self.cycles_samples.get())))
            sun_ang = max(0.1, min(60.0, float(self.cycles_sun.get())))
        except (ValueError, tk.TclError):
            n_samples, sun_ang = 48, 14.0
        self._busy = True
        self._cancel_event = threading.Event()
        self.btn_cancel.configure(state='normal')
        self.pbar['value'] = 0
        self.txt.delete('1.0', 'end')
        self.txt.insert('end', '=== Blender Cycles Render (%s | %d samples | sun %.1f deg) ===\nOutput: %s\n'
                        % (range_lbl, n_samples, sun_ang, d))
        self.status.configure(text='Launching Blender Cycles (%s)...' % range_lbl)
        self.update_idletasks()

        def on_status(pct, text):
            def _upd(pct=pct, text=text):
                self.pbar['value'] = max(0.0, min(100.0, pct))
                self.status.configure(text='Blender: ' + text)
                self.txt.insert('end', text + '\n')
                self.txt.see('end')
            self.after(0, _upd)

        def work():
            r = B.render(
                mesh, d, cam, lights,
                frames=core.N_FRAMES,
                frame_start=f_start,
                frame_end=f_end,
                export_composite=want_comp,
                export_gif=want_gif,
                bg=bg_rgb,
                delta_deg=cur_delta,
                res=prm['res'],
                init_offset=prm['init_offset'],
                attached=att,
                sun_angle_deg=sun_ang,
                samples=n_samples,
                blender=exe,
                on_status=on_status,
                cancel_event=self._cancel_event,
                echo=True,
            )
            if r.get('cancelled'):
                msg = 'Blender Cycles render cancelled by user.'
            elif r['ok']:
                comp_note = ('\nComposite RGB (Delta=%+d deg) -> composite/{LL,RL}/' % cur_delta) if (want_comp or want_gif) else ''
                gif_note = ('\nAnimated GIFs -> preview_LL.gif, preview_RL.gif') if (want_gif and total >= 2) else ''
                msg = 'Completed -> %s\n(%s x object + dual-illuminant Cycles shadows)%s%s' % (
                    d, range_lbl, comp_note, gif_note
                )
            else:
                msg = 'Failed: %s\n\n%s' % (r['msg'], r['log_tail'][-1200:])
            def done():
                self._busy = False
                self._cancel_event = None
                self.btn_cancel.configure(state='disabled')
                self.pbar['value'] = 100 if r['ok'] else 0
                self.status.configure(text='Blender: ' + r['msg'])
                messagebox.showinfo('Blender Cycles', msg)
            self.after(0, done)

        threading.Thread(target=work, daemon=True).start()

    def run_check(self):
        if self._busy:
            messagebox.showinfo('Task Busy', 'Another export or verification task is currently running.')
            return
        self._busy = True
        self.txt.delete('1.0', 'end')
        self.txt.insert('1.0', 'Running V1-V7 verification on 72-frame sequence...\n')
        self.status.configure(text='Running V1-V7 verification...')
        prm = self._params()
        prm['res'] = 540
        prm['frames'] = 72

        def work():
            try:
                from . import generate as gen
                with tempfile.TemporaryDirectory(prefix='castspin_check_') as tmpdir:
                    stim = os.path.join(tmpdir, 'stim')
                    gen.generate(self.mesh_raw, stim, **prm)
                    note = '> Verified target: **Current 3D model** (72-frame quick check)\n\n'
                    res = verify.run(stim, tmpdir)
                    md = note + verify.to_markdown(res)
            except Exception as e:                          # noqa: BLE001
                md = 'Verification error: %r' % (e,)
            self.after(0, lambda: self._show_report(md))

        threading.Thread(target=work, daemon=True).start()

    def _show_report(self, md: str):
        self._busy = False
        self.txt.delete('1.0', 'end')
        self.txt.insert('1.0', md)
        self.status.configure(
            text='Verification complete (use CLI `python -m castspin verify` to save VERIFY.md)'
        )


def main(stim_root: str | None = None):
    """Launch the CastSpin desktop GUI."""
    try:
        App(stim_root).mainloop()
    except Exception:                                       # noqa: BLE001
        import traceback
        out = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            'out',
        )
        os.makedirs(out, exist_ok=True)
        p = os.path.join(out, 'gui_error.log')
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write(traceback.format_exc())
        try:
            import tkinter.messagebox as mb
            mb.showerror('CastSpin Launch Failed', 'See log:\n%s' % p)
        except Exception:
            pass
        raise


if __name__ == '__main__':
    main()
