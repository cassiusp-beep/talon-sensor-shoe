"""Render TALON 3D meshes (v11: reframed 3/4 views, extra angles, PLA white satin + hair-tie materials; copy of the v9 script) in Blender Cycles: white satin TPU (95A sole, 90A upper/cage), subtle layer lines.

Config comes from the RENDER_CFG environment variable (JSON):
  {"tag": "v9", "samples": 64, "res": [1400, 800],
   "parts": [["talon_sole_v9_heel.stl", "95"], ["talon_upper_v9_front.stl", "90"], ...],
   "views": ["side_lateral", "side_medial", "34_front", "34_rear_medial", "top"]}
Side and top views are orthographic so they can be laid next to the orthographic v8 drawing.
Outputs: renders/talon/talon_3d_<tag>_<view>.png
Run: RENDER_CFG='{...}' /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/render_talon_3d_v9.py
"""
import json
import os
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "renders", "talon")
os.makedirs(OUT, exist_ok=True)
CFG = json.loads(os.environ["RENDER_CFG"])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(CFG.get("samples", 64))
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = CFG.get("res", [1400, 800])
scene.render.image_settings.file_format = "PNG"

world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
wn.clear()
bg = wn.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.36, 0.37, 0.38, 1.0)
bg.inputs["Strength"].default_value = 0.85
w_out = wn.new("ShaderNodeOutputWorld")
wl.new(bg.outputs["Background"], w_out.inputs["Surface"])


def make_tpu_material(name, base_rgb, roughness, sss_weight):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = 1.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss_weight
        bsdf.inputs["Subsurface Scale"].default_value = 2.5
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


MATS = {"95": make_tpu_material("TPU_95A_White", (0.91, 0.90, 0.88), 0.34, 0.15),
        "90": make_tpu_material("TPU_90A_White", (0.94, 0.94, 0.92), 0.28, 0.28),
        "pla": make_tpu_material("PLA_Grey", (0.55, 0.56, 0.58), 0.45, 0.0),
        "plaw": make_tpu_material("PLA_White_Satin", (0.86, 0.86, 0.85), 0.42, 0.0),
        "tie": make_tpu_material("HairTie_Black", (0.03, 0.03, 0.03), 0.6, 0.0)}

for fname, mat in CFG["parts"]:
    bpy.ops.wm.stl_import(filepath=os.path.join(MODELS, fname))
    obj = bpy.context.active_object
    obj.data.materials.append(MATS[mat])
    for poly in obj.data.polygons:
        poly.use_smooth = True

bpy.ops.mesh.primitive_plane_add(size=1600, location=(135, 0, -0.1))
floor = bpy.context.active_object
mat_floor = bpy.data.materials.new("Floor")
mat_floor.use_nodes = True
mat_floor.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.33, 0.34, 1.0)
mat_floor.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
floor.data.materials.append(mat_floor)


def add_area_light(name, loc, target, energy, size):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy, ld.size = energy, size
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


center = Vector((135.0, 0.0, 50.0))
add_area_light("Key", (220, -280, 260), center, 220000, 180)
add_area_light("Fill", (-40, 260, 180), center, 95000, 220)
add_area_light("Rim", (120, 140, 260), center, 130000, 140)
add_area_light("Top", (135, 0, 400), center, 60000, 300)

cam_data = bpy.data.cameras.new("Cam")
cam_data.clip_end = 5000.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

VIEWS = {  # name: (location, target, orthographic scale or None for a 50 mm perspective)
    "side_lateral": ((136, -600, 62), (136, 0, 62), 320),
    "side_medial": ((136, 600, 62), (136, 0, 62), 320),
    "top": ((136, 0, 600), (136, 0, 0), 320),
    "34_front": ((380, -320, 250), (130, 0, 75), None),
    "34_rear_medial": ((-130, 280, 230), (120, 0, 70), None),
    "34_rear_lateral": ((-130, -280, 230), (120, 0, 70), None),
    "34_front_medial": ((380, 320, 250), (130, 0, 75), None),
}
for vname in CFG["views"]:
    loc, tgt, ortho = VIEWS[vname]
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y" if vname != "top" else "X").to_euler()
    if vname == "top":
        cam.rotation_euler = Vector((0, 0, 0))
    if ortho:
        cam_data.type, cam_data.ortho_scale = "ORTHO", ortho
    else:
        cam_data.type, cam_data.lens = "PERSP", 50.0
    scene.render.filepath = os.path.join(OUT, f"talon_3d_{CFG['tag']}_{vname}.png")
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {vname}")
