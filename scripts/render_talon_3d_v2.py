"""Render TALON 3D v1 (sole_heel, sole_front, cage_pod) in Blender Cycles with white satin TPU material + subtle layer lines, then compose 4-view sheet and F3 side-by-side.

Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/render_talon_3d_v1.py
"""
import math
import os
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "renders", "talon")
os.makedirs(OUT, exist_ok=True)

# Clear scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 850
scene.render.image_settings.file_format = "PNG"

# World lighting (soft neutral studio gradient)
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.36, 0.37, 0.38, 1.0)
bg.inputs["Strength"].default_value = 0.85
w_out = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], w_out.inputs["Surface"])


def make_tpu_material(name, base_rgb, roughness, sss_weight):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = 1.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss_weight
        bsdf.inputs["Subsurface Scale"].default_value = 2.5
    # Subtle 0.25 mm FDM horizontal layer-line bump
    tex_coord = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 160.0
    wave.inputs["Distortion"].default_value = 0.4
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.2
    links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


mat_95a = make_tpu_material("TPU_95A_White", (0.91, 0.90, 0.88), 0.34, 0.15)
mat_90a = make_tpu_material("TPU_90A_White", (0.94, 0.94, 0.92), 0.28, 0.28)


def import_stl(fname, mat):
    path = os.path.join(MODELS, fname)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.active_object
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


import_stl("talon_sole_v2_heel.stl", mat_95a)
import_stl("talon_sole_v2_front.stl", mat_95a)
import_stl("talon_cage_pod_v2.stl", mat_90a)

# Ground plane (matte mid-grey studio floor)
bpy.ops.mesh.primitive_plane_add(size=1600, location=(135, 0, -0.1))
floor = bpy.context.active_object
mat_floor = bpy.data.materials.new("Floor")
mat_floor.use_nodes = True
mat_floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.33, 0.34, 1.0)
mat_floor.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(mat_floor)


def add_area_light(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


center = Vector((135.0, 0.0, 42.0))
add_area_light("Key", (220, -280, 260), center, 220000, 180)
add_area_light("Fill", (-40, 260, 180), center, 95000, 220)
add_area_light("Rim", (120, 140, 260), center, 130000, 140)

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 55.0
cam_data.clip_end = 5000.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

views = [
    ("side_lateral", (135, -420, 62), (135, 0, 56)),
    ("side_medial", (135, 420, 62), (135, 0, 56)),
    ("34_front", (340, -290, 175), (135, 0, 48)),
    ("top", (135, 0, 460), (135, 0, 20)),
]

for vname, loc, tgt in views:
    cam.location = Vector(loc)
    d = Vector(tgt) - Vector(loc)
    up = "Y" if vname != "top" else "X"
    cam.rotation_euler = d.to_track_quat("-Z", up).to_euler()
    if vname == "top":
        cam.rotation_euler = Vector((0, 0, 0))
    scene.render.filepath = os.path.join(OUT, f"talon_3d_v2_{vname}.png")
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {vname}")
