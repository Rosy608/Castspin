# -*- coding: utf-8 -*-
"""Internal Blender Cycles rendering script invoked by castspin.blender.

Usage (do not invoke directly):
    blender -b --factory-startup --python _bpy_render.py -- <params.json>

Receives pre-placed vertex/triangle arrays via NPZ (`from_pydata`) so that the
Blender Cycles backend shares vertex-exact geometry with the pure-CPU rasterizer.
Outputs RGBA object sprites to `object/%04d.png` and RGB ground-occlusion passes
to `shadow_raw/<light>/%04d.png` (converted to black+alpha RGBA on the host).
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
P = json.load(open(argv[0], encoding='utf-8'))

RES = int(P['res'])
FRAMES = int(P['frames'])
OUT = P['out_dir']
GRAY = P.get('ground_gray', 213) / 255.0


def log(*a):
    print('[bpy]', *a)
    sys.stdout.flush()


# ==================================================================== Scene setup
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.resolution_x = RES
scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.engine = 'CYCLES'
scene.cycles.samples = int(P.get('samples', 48))
scene.cycles.use_denoising = True

# Auto-enable GPU compute device when available; fall back cleanly to CPU
_dev_used = 'CPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for backend in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = (d.type == backend)
                scene.cycles.device = 'GPU'
                _dev_used = '%s (%s)' % (backend, gpus[0].name)
                break
        except Exception:
            continue
except Exception:
    pass
if _dev_used == 'CPU':
    scene.cycles.device = 'CPU'
log('cycles device:', _dev_used)
# Disable Filmic/AgX tone mapping to avoid contrast drift across conditions
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'

# ==================================================================== Geometry
d = np.load(P['geom_npz'])
verts = d['verts'].astype(float)
tris = d['tris'].astype(int)
log('geometry', verts.shape, tris.shape)

me = bpy.data.meshes.new('stim')
me.from_pydata([tuple(v) for v in verts], [], [tuple(t) for t in tris])
me.validate()
me.update()
obj = bpy.data.objects.new('stim', me)
scene.collection.objects.link(obj)
obj.rotation_mode = 'XYZ'

# Enforce outward face normals after from_pydata
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(me)
bm.free()
me.update()
log('normals recalculated')

# Material: emissive pure white for attached='none', matte diffuse for attached='true'
mat = bpy.data.materials.new('stimmat')
mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
if P.get('attached', 'none') == 'none':
    bsdf.inputs['Base Color'].default_value = (1, 1, 1, 1)
    bsdf.inputs['Emission Color'].default_value = (1, 1, 1, 1)
    bsdf.inputs['Emission Strength'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 1.0
else:
    bsdf.inputs['Base Color'].default_value = (0.72, 0.72, 0.72, 1)
    bsdf.inputs['Roughness'].default_value = 0.75
obj.data.materials.append(mat)

# ==================================================================== Ground plane
bpy.ops.mesh.primitive_plane_add(size=float(P.get('ground_size', 60)), location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = 'ground'
gm = bpy.data.materials.new('ground')
gm.use_nodes = True
gb = gm.node_tree.nodes['Principled BSDF']
gb.inputs['Base Color'].default_value = (GRAY, GRAY, GRAY, 1)
gb.inputs['Roughness'].default_value = 1.0
ground.data.materials.append(gm)

# ==================================================================== Camera
cam_data = bpy.data.cameras.new('cam')
cam_data.sensor_width = 36.0
cam_data.lens = 18.0 / math.tan(math.radians(float(P['fov_deg'])) / 2.0)
cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam)
cam.location = Vector(P['cam_pos'])
direction = Vector(P['cam_target']) - cam.location
cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
scene.camera = cam

# ==================================================================== Sun lights
def make_sun(name, light_vec):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = 3.5
    ld.angle = math.radians(float(P.get('sun_angle_deg', 0.5)))
    o = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(o)
    o.rotation_euler = (-Vector(light_vec)).to_track_quat('-Z', 'Y').to_euler()
    return o


suns = {k: make_sun('sun_' + k, v) for k, v in P['lights'].items()}
for o in suns.values():
    o.hide_render = True

world = bpy.data.worlds.new('w')
scene.world = world
world.use_nodes = True
wb = world.node_tree.nodes['Background']
wb.inputs['Color'].default_value = (1.0, 1.0, 1.0, 1.0)
wb.inputs['Strength'].default_value = 0.22

for sub in ('object',) + tuple('shadow_raw/' + k for k in P['lights']):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)


# ==================================================================== Render passes
def render_layer(path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def set_visibility(mode):
    """Switch between transparent object pass and white-ground shadow occlusion pass."""
    ground.hide_render = (mode == 'object')
    ground.is_shadow_catcher = False
    if mode == 'shadow':
        obj.hide_render = False
        obj.visible_camera = False
        obj.visible_diffuse = False
        obj.visible_glossy = False
        obj.visible_shadow = True
        bsdf.inputs['Emission Strength'].default_value = 0.0
        gb.inputs['Base Color'].default_value = (1, 1, 1, 1)
        world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
        scene.render.film_transparent = False
        scene.render.image_settings.color_mode = 'RGB'
    else:
        obj.hide_render = False
        obj.visible_camera = True
        obj.visible_diffuse = True
        obj.visible_glossy = True
        obj.visible_shadow = True
        bsdf.inputs['Emission Strength'].default_value = 1.0 if P.get('attached', 'none') == 'none' else 0.0
        gb.inputs['Base Color'].default_value = (GRAY, GRAY, GRAY, 1)
        wb.inputs['Strength'].default_value = 0.22
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = 'RGBA'


light_keys = list(P['lights'].keys())
attached_mode = P.get('attached', 'none')
per_light_obj = (attached_mode != 'none' and len(light_keys) > 1)
if per_light_obj:
    for k in light_keys:
        os.makedirs(os.path.join(OUT, 'object_' + k), exist_ok=True)


def _sun_for_object(light_key):
    if attached_mode == 'fake' and len(light_keys) >= 2:
        others = [k for k in light_keys if k != light_key]
        return others[0]
    return light_key


import shutil
f_start = max(1, min(FRAMES, int(P.get('frame_start', 1))))
f_end = max(1, min(FRAMES, int(P.get('frame_end', FRAMES))))
total_frames = max(1, f_end - f_start + 1)
delta_deg = int(round(float(P.get('delta_deg', 0))))
extra_shadow_frames = []
if P.get('export_composite') and delta_deg != 0:
    rendered_set = set(range(f_start, f_end + 1))
    seen_extra = set()
    for i in range(f_start, f_end + 1):
        g = ((i - 1 - delta_deg) % max(1, FRAMES)) + 1
        if g not in rendered_set and g not in seen_extra:
            seen_extra.add(g)
            extra_shadow_frames.append(g)

passes_per_frame = (len(light_keys) if per_light_obj else 1) + len(light_keys)
total_passes = total_frames * passes_per_frame + len(extra_shadow_frames) * len(light_keys)
pass_done = 0

log('RANGE %d-%d (%d frames, %d passes/frame, %d total passes)'
    % (f_start, f_end, total_frames, passes_per_frame, total_passes))

for idx, i in enumerate(range(f_start, f_end + 1), 1):
    yaw = float(P['init_offset']) + (i - 1) * 360.0 / max(1, FRAMES - 1)
    obj.rotation_euler[2] = math.radians(yaw)

    set_visibility('object')
    if per_light_obj:
        for idx_k, k in enumerate(light_keys):
            sun_k = _sun_for_object(k)
            for k_sun, o in suns.items():
                o.hide_render = (k_sun != sun_k)
            dst_k = os.path.join(OUT, 'object_' + k, '%04d.png' % i)
            render_layer(dst_k)
            if idx_k == 0:
                shutil.copy2(dst_k, os.path.join(OUT, 'object', '%04d.png' % i))
            pass_done += 1
            log('PASS %d/%d frame=%d idx=%d/%d layer=object_%s'
                % (pass_done, total_passes, i, idx, total_frames, k))
    else:
        sun_k = _sun_for_object(light_keys[0]) if light_keys else sorted(suns)[0]
        for k_sun, o in suns.items():
            o.hide_render = (k_sun != sun_k)
        render_layer(os.path.join(OUT, 'object', '%04d.png' % i))
        pass_done += 1
        log('PASS %d/%d frame=%d idx=%d/%d layer=object'
            % (pass_done, total_passes, i, idx, total_frames))

    set_visibility('shadow')
    for k in light_keys:
        for k_sun, o in suns.items():
            o.hide_render = (k_sun != k)
        render_layer(os.path.join(OUT, 'shadow_raw', k, '%04d.png' % i))
        pass_done += 1
        log('PASS %d/%d frame=%d idx=%d/%d layer=shadow_%s'
            % (pass_done, total_passes, i, idx, total_frames, k))

    log('FRAME %d/%d frame=%d' % (idx, total_frames, i))
    log('%d/%d' % (idx, total_frames))

if extra_shadow_frames:
    set_visibility('shadow')
    for g in extra_shadow_frames:
        yaw = float(P['init_offset']) + (g - 1) * 360.0 / max(1, FRAMES - 1)
        obj.rotation_euler[2] = math.radians(yaw)
        for k in light_keys:
            for k_sun, o in suns.items():
                o.hide_render = (k_sun != k)
            render_layer(os.path.join(OUT, 'shadow_raw', k, '%04d.png' % g))
            pass_done += 1
            log('PASS %d/%d frame=%d idx=%d/%d layer=shadow_%s_delta'
                % (pass_done, total_passes, g, total_frames, total_frames, k))

log('DONE', OUT)
