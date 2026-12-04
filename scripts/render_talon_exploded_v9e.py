"""Exploded axonometric of the TALON v9e print set (Blender Workbench, fast), plus label anchor json.
Parts sit at their assembly positions, lifted in z by EXPLODE. The tray is placed in the cradle with the pod frame
(models/talon_cage_pod_v9b_frame.json, same transform as scripts/measure_cradle_fit_v9b.py). The PLA disc and the FSR
are simple stand-ins (disc dia 18.9 x 0.7, FSR pad 18.3 x 0.5 with a 7.6 x 37.7 tail along the tail heading) from
models/talon_fsr_v9e.json.
Run: /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/render_talon_exploded_v9e.py
Writes renders/talon/talon_v9e_exploded_raw.png + talon_v9e_exploded_anchors.json (labels: scripts/label_talon_exploded_v9e.py)
"""
import json, math, os
import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "renders", "talon")
FSR = json.load(open(os.path.join(M, "talon_fsr_v9e.json")))
FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))

C95, C90, CPLA, CFSR = (0.50, 0.52, 0.56), (0.93, 0.93, 0.90), (0.95, 0.55, 0.20), (0.15, 0.15, 0.17)
#        file, colour, z lift, label key
PARTS = [("talon_sole_v9e_heel.stl", C95, 0, "sole_heel"), ("talon_sole_v9e_front.stl", C95, 0, "sole_front"),
         ("talon_fsr_plate_v9e_heel_placed.stl", (0.30, 0.55, 0.85), 45, "plates"), ("talon_fsr_plate_v9e_ball_placed.stl", (0.30, 0.55, 0.85), 45, "plates_b"),
         ("talon_insert_v9e_heel.stl", C90, 150, "insert_heel"), ("talon_insert_v9e_front.stl", C90, 150, "insert_front"),
         ("talon_upper_v9a_rear.stl", C90, 260, "upper_rear"), ("talon_upper_v9a_front.stl", C90, 260, "upper_front"),
         ("talon_tongue_v9b.stl", C90, 380, "tongue"), ("talon_cage_pod_v9b.stl", (0.80, 0.84, 0.88), 540, "cage"),
         ("talon_pod_tray_v9b.stl", CPLA, 630, "tray")]
Z_FSR = 95

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "OBJECT"
sc.display.shading.show_shadows = False
sc.display.shading.show_cavity = True
sc.display.shading.cavity_type = "WORLD"
sc.display.shading.show_object_outline = True
sc.render.resolution_x, sc.render.resolution_y = 2400, 3400
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("W"); sc.world.color = (1, 1, 1)
sc.display_settings.display_device = "sRGB"; sc.view_settings.view_transform = "Standard"

anchors = {}
objs = []
for fname, col, dz, key in PARTS:
    bpy.ops.wm.stl_import(filepath=os.path.join(M, fname))
    ob = bpy.context.active_object
    if key == "tray":
        t = FR["tilt_rad"]; o = FR["pod_org"]; ct, st = math.cos(t), math.sin(t)
        Mt = Matrix(((ct, 0, -st, o[0]), (0, 1, 0, o[1]), (st, 0, ct, o[2]), (0, 0, 0, 1))) @ Matrix.Translation((0, 0, FR["wall"]))
        ob.matrix_world = Mt
    ob.location.z += dz
    ob.color = (*col, 1.0)
    objs.append((ob, key))


def disc(name, xy, z, r, h, col):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(xy[0], xy[1], z + h / 2), vertices=64)
    ob = bpy.context.active_object; ob.name = name; ob.color = (*col, 1.0); return ob


def tail(name, xy, d, z, col):
    L = 37.7; cx, cy = xy[0] + d[0] * (9.15 + L / 2), xy[1] + d[1] * (9.15 + L / 2)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, z + 0.25))
    ob = bpy.context.active_object; ob.scale = (L, 7.6, 0.5); ob.rotation_euler = (0, 0, math.atan2(d[1], d[0])); ob.color = (*col, 1.0); return ob


for k, xy, d in (("ball", FSR["ball_fsr_xy"], FSR["tail_dir_ball"]), ("heel", FSR["heel_fsr_xy"], FSR["tail_dir_heel"])):
    zf = FSR["floors"][0 if k == "ball" else 1] + Z_FSR
    objs.append((disc(f"disc_{k}", xy, zf, 18.9 / 2, 0.7, CPLA), f"disc_{k}"))
    objs.append((disc(f"fsr_{k}", xy, zf + 4.0, 18.3 / 2, 0.5, CFSR), f"fsr_{k}"))
    objs.append((tail(f"tail_{k}", xy, d, zf + 4.0, CFSR), f"tail_{k}"))


def block(name, c, size, col, rot_y=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    ob = bpy.context.active_object; ob.name = name; ob.scale = size; ob.rotation_euler = (0, rot_y, 0); ob.color = (*col, 1.0); return ob


# ToF sensor: VL53L1X board (26 x 19 mm envelope, bom.md: assumed) on the sole pocket floor z 14.82 at (140, 6)
# (measured on talon_sole_v9e), sensor chip on the underside looking down through the 8 mm window.
Z_TOF = Z_FSR
objs.append((block("tof_board", (140.0, 6.0, 14.82 + 2.0 + 0.8 + Z_TOF), (26.0, 19.0, 1.6), (0.10, 0.45, 0.25)), "tof"))
objs.append((block("tof_chip", (140.0, 6.0, 14.82 + 2.0 - 0.6 + Z_TOF), (4.9, 2.5, 1.2), (0.05, 0.05, 0.06)), "tof_chip"))
# Toe touch electrode: 5 mm conductive tape on the 0.4 mm landing pad, x 236-256 on the upper toe (talon_upper_3d_v9a.py),
# top surface measured z 58.97 at x236 -> 55.01 at x256; shown on the upper layer.
Z_UP = 260
objs.append((block("toe_tape", (246.0, 0.5, 57.0 + 0.4 + Z_UP), (21.0, 5.0, 0.6), (0.80, 0.66, 0.20), rot_y=0.196), "toe_tape"))

# ---------- board stack on the tray (bom.md: breadboard 47 x 35 x 8.5; XIAO 21 x 17.8, ~7 mm above it on headers;
# IMU flat on a right-angle header). Placed in the pod frame like the tray; lifted Z_BOARD. Layout is schematic:
# XIAO at the heel end (antenna away from the wire port at the toe/medial side), IMU at the toe end.
Z_BOARD = 700
t = FR["tilt_rad"]; o = FR["pod_org"]; ct, st = math.cos(t), math.sin(t)
POD = Matrix(((ct, 0, -st, o[0]), (0, 1, 0, o[1]), (st, 0, ct, o[2]), (0, 0, 0, 1)))


def pod_block(name, lc, size, col, key):
    ob = block(name, (0, 0, 0), size, col)
    ob.matrix_world = Matrix.Translation((0, 0, Z_BOARD)) @ POD @ Matrix.Translation(lc) @ Matrix.Diagonal((*size, 1.0))
    objs.append((ob, key)); return ob


W0 = FR["wall"] + 1.6
pod_block("breadboard", (0, 0, W0 + 4.25), (47.0, 35.0, 8.5), (0.96, 0.96, 0.96), "board")
pod_block("xiao_pcb", (-13.0, 0, W0 + 8.5 + 6.0), (21.0, 17.8, 1.2), (0.12, 0.20, 0.45), "xiao")
pod_block("xiao_can", (-11.5, 0, W0 + 8.5 + 7.3), (11.0, 11.0, 1.6), (0.75, 0.76, 0.78), "xiao_can")
pod_block("imu", (12.0, 0, W0 + 8.5 + 1.0), (21.0, 16.0, 1.6), (0.40, 0.15, 0.45), "imu")


# ---------- wires (Workbench tubes). Sole-layer runs follow the v9e channels and sit on the FSR/ToF layer (Z_FSR);
# the trunk climbs the cage's M1 groove (centreline probed on talon_cage_pod_v9b.stl) on the cage layer; thin grey
# leaders join the layers, as in any exploded drawing. The toe wire's path inside the upper is approximate.
def zt(x):
    tt = min(max((x - 55.0) / 120.0, 0.0), 1.0); return 30.0 - 10.0 * tt * tt * (3.0 - 2.0 * tt)


def wire(name, pts, r, col, key=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1.0)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.color = (*col, 1.0)
    if key: objs.append((ob, key))
    return ob


def sole_pts(xy):
    return [(x, y, zt(x) - 1.0 + Z_FSR) for x, y in xy]


RED, ORG, BLU, GLD, LEAD = (0.85, 0.15, 0.15), (0.95, 0.55, 0.10), (0.15, 0.40, 0.85), (0.80, 0.66, 0.20), (0.55, 0.55, 0.58)
bd, hd = FSR["tail_dir_ball"], FSR["tail_dir_heel"]
b_end = (FSR["ball_fsr_xy"][0] + bd[0] * 56.85, FSR["ball_fsr_xy"][1] + bd[1] * 56.85)
h_end = (FSR["heel_fsr_xy"][0] + hd[0] * 56.85, FSR["heel_fsr_xy"][1] + hd[1] * 56.85)
wire("w_ball", sole_pts([b_end, (140.0, -17.0), (118.0, -17.0), (105.0, -10.0)]), 1.8, RED, "w_ball")
wire("w_heel", sole_pts([h_end, (100.0, -10.0), (105.0, -10.0)]), 1.8, ORG, "w_heel")
wire("w_tof", sole_pts([(132.0, 2.0), (108.0, -10.0), (105.0, -10.0)]), 1.8, BLU, "w_tof")
trunk = [(105.0, -10.0), (124.0, 31.0), (140.0, 32.0), (145.0, 33.0), (165.0, 45.0), (172.0, 52.0)]
wire("w_trunk", sole_pts(trunk), 2.6, (0.20, 0.20, 0.22), "w_trunk")
G = json.load(open(os.path.join(ROOT, "renders", "talon", "wiring", "groove.json")))["groove"]
groove = [(x, y - 1.0, z + 540.0) for x, y, z in G if z < 80.0] + [(156.8, 30.0, 95.4 + 540.0), (152.0, 24.0, 110.0 + 540.0)]
wire("w_groove", groove, 2.6, (0.20, 0.20, 0.22), "w_groove")
wire("lead_sole_cage", [(172.0, 52.0, zt(172.0) - 1.0 + Z_FSR), groove[0]], 0.5, LEAD)
board_port = POD @ Vector((14.0, 16.0, W0 + 8.5)); board_port.z += Z_BOARD
wire("lead_cage_board", [groove[-1], tuple(board_port)], 0.5, LEAD)
toe = [(237.0, 0.5, 57.0 + Z_UP), (226.0, 16.0, 47.0 + Z_UP), (205.0, 36.0, 33.0 + Z_UP), (184.0, 47.0, 25.0 + Z_UP)]
wire("w_toe", toe, 1.8, GLD, "w_toe")
wire("lead_toe_cage", [toe[-1], groove[1]], 0.5, LEAD)

cam_d = bpy.data.cameras.new("Cam"); cam_d.type = "ORTHO"; cam_d.ortho_scale = 900; cam_d.clip_end = 5000
cam = bpy.data.objects.new("Cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
tgt = Vector((140, 0, 400)); cam.location = tgt + Vector((420, 520, 380))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()

for ob, key in objs:
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    cen = sum(bb, Vector()) / 8
    p = world_to_camera_view(sc, cam, cen)
    anchors[key] = [p.x * sc.render.resolution_x, (1 - p.y) * sc.render.resolution_y]
sc.render.filepath = os.path.join(OUT, "talon_v9e_exploded_raw.png")
bpy.ops.render.render(write_still=True)
json.dump(anchors, open(os.path.join(OUT, "talon_v9e_exploded_anchors.json"), "w"), indent=1)
print("anchors", anchors)
