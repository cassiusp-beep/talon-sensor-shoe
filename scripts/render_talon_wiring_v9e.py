"""Clean base renders for the TALON v9e wiring guide (Blender Workbench, orthographic) + pixel mapping json.
  plan  : sole v9e halves + FSR plates + FSR/disc + ToF board stand-ins, from above (toe right, medial up)
  medial: assembled shoe (sole v9e, upper v9a, tongue v9b, cage v9b, tray + board stand-in) from the medial side
Wires are NOT rendered here; scripts/overlay_talon_wiring_v9e.py draws them on top from the same 3D route points,
using the mapping written to renders/talon/wiring/map.json.
Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/render_talon_wiring_v9e.py
"""
import json, math, os
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "renders", "talon", "wiring")
os.makedirs(OUT, exist_ok=True)
FSR = json.load(open(os.path.join(M, "talon_fsr_v9e.json")))
FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))
C95, C90, CPLA, CFSR = (0.62, 0.64, 0.67), (0.92, 0.92, 0.90), (0.95, 0.60, 0.25), (0.15, 0.15, 0.17)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "OBJECT"
    sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = "WORLD"
    sc.display.shading.show_object_outline = True
    sc.world = bpy.data.worlds.new("W"); sc.world.color = (1, 1, 1)
    sc.view_settings.view_transform = "Standard"
    return sc


def stl(name, col, mat=None):
    bpy.ops.wm.stl_import(filepath=os.path.join(M, name))
    ob = bpy.context.active_object; ob.color = (*col, 1.0)
    if mat is not None:
        ob.matrix_world = mat
    return ob


def block(c, size, col, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    ob = bpy.context.active_object; ob.scale = size; ob.color = (*col, 1.0)
    if mat is not None:
        ob.matrix_world = mat @ Matrix.Translation(c) @ Matrix.Diagonal((*size, 1.0))
    return ob


def disc(xy, z, r, h, col):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(xy[0], xy[1], z + h / 2), vertices=64)
    bpy.context.active_object.color = (*col, 1.0)


def camera(sc, loc, tgt, up_hint, scale, res):
    cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = scale; cd.clip_end = 5000
    cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", up_hint).to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    return cam


maps = {}
t = FR["tilt_rad"]; o = FR["pod_org"]; ct, st = math.cos(t), math.sin(t)
POD = Matrix(((ct, 0, -st, o[0]), (0, 1, 0, o[1]), (st, 0, ct, o[2]), (0, 0, 0, 1)))

# ---------------- plan view ----------------
sc = reset()
stl("talon_sole_v9e_heel.stl", C95); stl("talon_sole_v9e_front.stl", C95)
stl("talon_fsr_plate_v9e_heel_placed.stl", (0.45, 0.65, 0.90)); stl("talon_fsr_plate_v9e_ball_placed.stl", (0.45, 0.65, 0.90))
for k in ("ball", "heel"):
    xy = FSR[f"{k}_fsr_xy"]; zf = FSR["floors"][0 if k == "ball" else 1]
    disc(xy, zf, 18.9 / 2, 0.7, CPLA); disc(xy, zf + 0.75, 18.3 / 2, 0.5, CFSR)
block((140.0, 6.0, 14.82 + 0.8), (26.0, 19.0, 1.6), (0.10, 0.50, 0.28))
cx, cy, S, res = 137.0, 0.0, 330.0, (3300, 1500)
camera(sc, (cx, cy, 500), (cx, cy, 0), "Y", S, res)
sc.render.filepath = os.path.join(OUT, "plan_base.png"); bpy.ops.render.render(write_still=True)
maps["plan"] = {"cx": cx, "cy": cy, "scale": S, "res": res, "axis": "x->right, y->up"}

# ---------------- medial side view ----------------
sc = reset()
for f, c in (("talon_sole_v9e_heel.stl", C95), ("talon_sole_v9e_front.stl", C95), ("talon_upper_v9a_rear.stl", C90),
             ("talon_upper_v9a_front.stl", C90), ("talon_tongue_v9b.stl", C90), ("talon_cage_pod_v9b.stl", (0.80, 0.84, 0.88))):
    stl(f, c)
stl("talon_pod_tray_v9b.stl", CPLA, POD @ Matrix.Translation((0, 0, FR["wall"])))
W0 = FR["wall"] + 1.6
block((0, 0, W0 + 4.25), (47.0, 35.0, 8.5), (0.97, 0.97, 0.97), POD)
block((-13.0, 0, W0 + 8.5 + 6.0), (21.0, 17.8, 1.2), (0.12, 0.20, 0.45), POD)
block((12.0, 0, W0 + 8.5 + 1.0), (21.0, 16.0, 1.6), (0.40, 0.15, 0.45), POD)
cx, cz, S, res = 135.0, 62.0, 320.0, (3300, 1750)
camera(sc, (cx, 600, cz), (cx, 0, cz), "Y", S, res)
sc.render.filepath = os.path.join(OUT, "medial_base.png"); bpy.ops.render.render(write_still=True)
maps["medial"] = {"cx": cx, "cz": cz, "scale": S, "res": res, "axis": "-x->right (toe on the left), z->up"}
json.dump(maps, open(os.path.join(OUT, "map.json"), "w"), indent=1)
print("maps", maps)
