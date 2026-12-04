"""TALON 3D Sole v3 (95A):
- High-res 0.45 mm SDF (crisper scale crests, zero marching-cubes mush).
- Killed rectangular lateral slot; replaced with smooth organic waist + F3-style 4.2 mm shingled scales.
- Fixed heel FSR->ch_h (starts x=47) & ball FSR->ch_b (ends x=185) continuity.
- Lateral puzzle knob moved outward (inset=16 mm -> y~-24) to clear ch_b.
- main_ch exits cleanly through medial rim at x=136..146.
- 95A<->90A snap-peg sockets at R2 (84), M1 (180), B1 (208) on both sides.

Usage: .venv/bin/python scripts/talon_sole_3d_v3.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from matplotlib.path import Path
from scipy import ndimage
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from skimage.measure import marching_cubes
import trimesh
import manifold3d as mf

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T, E = PJ["shoe"], PJ["shoe"]["talon"], PJ["electronics"]
OL = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s1.06.json")))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.45
f32 = np.float32


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


L = OL["length"]
BULGE = T["bulge"]
ARCH = T["arch_x_assumed"]
CLEAR = T["arch_clear_assumed"]
SPLIT_X = T["split_x_assumed"]
TOF_X = T["tof_x_assumed"]
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]
SPRING, SPRING_X = P["toe_spring_assumed"], P["ball_x"] + 5
BEVEL, BEVEL_LEN = P["heel_bevel_assumed"], P["heel_bevel_len_assumed"]

foot_poly = Polygon(OL["points"])
sole_plan = foot_poly.buffer(BULGE, 64)
wmid = 0.5 * (ARCH[0] + ARCH[1])
whalf = 0.5 * (ARCH[1] - ARCH[0])


def pinch_xy(x, y):
    k = np.exp(-((x - wmid) / (whalf * 0.75)) ** 2)
    return x, y - np.sign(y) * (T["waist_pinch_med_assumed"] if y > 0 else T["waist_pinch_lat_assumed"]) * k


sole_plan = Polygon([pinch_xy(x, y) for x, y in np.array(sole_plan.exterior.coords)])
sole_plan = sole_plan.union(foot_poly.buffer(1.0)).buffer(2.0).buffer(-2.0)

r2 = 0.25
X2 = np.arange(-25, L + 25, r2)
Y2 = np.arange(-85, 85, r2)
GX, GY = np.meshgrid(X2, Y2, indexing="ij")
pts_grid = np.c_[GX.ravel(), GY.ravel()]
inside_sole = Path(np.array(sole_plan.exterior.coords)).contains_points(pts_grid).reshape(GX.shape)
inside_foot = Path(np.array(foot_poly.exterior.coords)).contains_points(pts_grid).reshape(GX.shape)

D_SOLE = np.where(
    inside_sole,
    -ndimage.distance_transform_edt(inside_sole),
    ndimage.distance_transform_edt(~inside_sole),
).astype(f32) * r2
D_FOOT = np.where(
    inside_foot,
    -ndimage.distance_transform_edt(inside_foot),
    ndimage.distance_transform_edt(~inside_foot),
).astype(f32) * r2

X_PROF = np.arange(-15, L + 15, 0.5)
Y_LAT = np.zeros_like(X_PROF)
Y_MED = np.zeros_like(X_PROF)
for i, xv in enumerate(X_PROF):
    ix = int(np.clip(round((xv - X2[0]) / r2), 0, len(X2) - 1))
    ys_in = Y2[inside_sole[ix]]
    if len(ys_in):
        Y_LAT[i], Y_MED[i] = ys_in.min(), ys_in.max()
    else:
        Y_LAT[i], Y_MED[i] = np.nan, np.nan


def y_edge(xv, side):
    arr = Y_MED if side > 0 else Y_LAT
    valid = ~np.isnan(arr)
    return float(np.interp(xv, X_PROF[valid], arr[valid]))


def y_center(xv):
    return 0.5 * (y_edge(xv, 1) + y_edge(xv, -1))


def arch_lift(x, clear):
    return clear * sstep(ARCH[0], ARCH[0] + 30.0, x) * (1.0 - sstep(ARCH[1] - 30.0, ARCH[1], x))


def z_bottom(x):
    return BEVEL * (1.0 - sstep(0.0, BEVEL_LEN, x)) ** 1.6 + SPRING * sstep(SPRING_X, L + 6.0, x) ** 1.4


def z_foot(x):
    return H_HEEL - (H_HEEL - H_FORE) * sstep(55.0, 175.0, x) + SPRING * sstep(SPRING_X, L, x) ** 1.4


def z_top(x):
    return (
        z_foot(x)
        + 3.0
        + T["heel_climb_assumed"] * (1.0 - sstep(4.0, 66.0, x))
        + T["toe_climb_assumed"] * sstep(228.0, 264.0, x)
    )


def teardrop_3d_sdf(px, py, pz, hx, hy, hz, length, width, thickness, tilt_deg, yaw_deg):
    dx = px - hx
    dy = py - hy
    dz = pz - hz
    cy, sy = np.cos(np.radians(yaw_deg)), np.sin(np.radians(yaw_deg))
    lx = dx * cy + dy * sy
    ly = -dx * sy + dy * cy
    ct, st = np.cos(np.radians(tilt_deg)), np.sin(np.radians(tilt_deg))
    ux = lx * ct + dz * st
    uz = -lx * st + dz * ct

    r_head = width * 0.48
    r_tail = width * 0.14
    tail_len = max(length - r_head - r_tail, 1.0)
    t = np.clip(-ux / tail_len, 0.0, 1.0)
    cx = -t * tail_len
    rad_yz = r_head + (r_tail - r_head) * t
    d_xz = np.sqrt((ux - cx) ** 2 + uz ** 2) - rad_yz
    # Deep F3-style shingle step: thicker at head (4.2 mm), tapering smoothly into body at tail
    d_y = np.abs(ly) - thickness * (1.0 - 0.65 * t)
    return smax(d_xz, d_y, 1.2)


def build_scale_list():
    scales = []
    for side in (-1, 1):
        rows = T["side_big"] if side < 0 else [
            r for r in T["side_big"] if r[0][:2] in ("T1", "T2", "B1", "R1", "H1", "H2", "H3")
        ]
        if side > 0:
            rows = [[r[0], r[1], r[2], r[3] * 0.9, r[4] * 0.9, r[5]] for r in rows]
        for r in rows:
            hx, hz, ln, w, tilt = r[1], r[2], r[3], r[4], r[5]
            hy = y_edge(hx, side) - side * 0.3
            dy_dx = (y_edge(min(hx + 6, L), side) - y_edge(max(hx - 6, 0), side)) / 12.0
            yaw = np.degrees(np.arctan(dy_dx))
            scales.append((hx, hy, hz, ln, w, 4.2, tilt, yaw))
        if side < 0:
            for r in T["side_fill"]:
                hx, hz, ln, w, tilt = r[1], r[2], r[3], r[4], r[5]
                hy = y_edge(hx, side) - side * 0.3
                dy_dx = (y_edge(min(hx + 6, L), side) - y_edge(max(hx - 6, 0), side)) / 12.0
                yaw = np.degrees(np.arctan(dy_dx))
                scales.append((hx, hy, hz, ln, w, 3.2, tilt, yaw))
    return scales


SCALES = build_scale_list()

# Clean stretched directional cells (2.5:1) along scale valleys & arch rim (no random rim noise)
DIR_CELLS = [
    (42, 28, 7.5, 2.6, -12), (55, 26, 7.5, 2.6, -8), (68, 25, 7.0, 2.4, -5),
    (80, 23, 6.0, 2.2, -2), (92, 21, 5.0, 1.9, 0),
    (176, 20, 5.0, 1.9, -2), (188, 22, 6.0, 2.2, -4), (200, 23, 6.5, 2.4, -6),
    (214, 24, 7.0, 2.5, -8), (228, 26, 6.5, 2.4, -10), (240, 28, 6.0, 2.2, -14),
]

xs = np.arange(-12.0, L + 14.0, R, dtype=f32) + f32(R * 0.17)
ys = np.arange(-72.0, 72.0, R, dtype=f32) + f32(R * 0.23)
zs = np.arange(-2.0, 54.0, R, dtype=f32) + f32(R * 0.31)
WM = T["window_medial"]


def eval_field(xc):
    X, Y = np.meshgrid(xc, ys, indexing="ij")
    cx = (X - X2[0]) / r2
    cy = (Y - Y2[0]) / r2
    d_sole = ndimage.map_coordinates(D_SOLE, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]
    d_foot = ndimage.map_coordinates(D_FOOT, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]

    x = xc[:, None, None]
    y = ys[None, :, None]
    z = zs[None, None, :]

    zb = z_bottom(x).astype(f32)
    zf = z_foot(x).astype(f32)
    zt = z_top(x).astype(f32)

    med_frac = sstep(-8.0, 12.0, y)
    zb_eff = zb + (
        arch_lift(x, T["lateral_arch_lift_assumed"]) * (1.0 - med_frac)
        + arch_lift(x, CLEAR) * med_frac
    ).astype(f32)

    rim_blend = sstep(-10.0, 2.0, d_foot)
    z_upper_surf = zf + (zt - zf) * rim_blend
    body = smax(smax(d_sole, zb_eff - z, 3.0), z - z_upper_surf, 2.5)

    # Medial arch window (the ONLY large void; no rectangular lateral slot!)
    wx0, wx1 = WM["x"]
    wt = np.clip((x - wx0) / (wx1 - wx0), 0.0, 1.0)
    w_top = zb + WM["top_z_assumed"] * np.maximum(np.sin(np.pi * wt), 0.0) ** 0.55
    w_box = smax(
        smax(wx0 - x, x - wx1, 3.0),
        smax(-2.0 - y, z - w_top, 3.0),
        2.5,
    )
    body = smax(body, -w_box, 2.0)

    # Deeper F3-style shingled teardrop scales, clamped cleanly inside rolled rim (zero horns)
    scale_sdf = np.full(body.shape, 1e3, f32)
    for (hx, hy, hz, ln, w, th, tilt, yaw) in SCALES:
        if hx - ln - 8 > xc[-1] or hx + w + 8 < xc[0]:
            continue
        ds = teardrop_3d_sdf(x, y, z, hx, hy, hz, ln, w, th, tilt, yaw)
        ds = smax(ds, d_sole - 4.0, 1.0)
        ds = smax(ds, z - (zt + 1.2), 1.5)
        scale_sdf = np.minimum(scale_sdf, ds)
    shape = smin(body, scale_sdf, 1.2)

    # Clean stretched directional cells (2.5:1)
    cell_cut = np.full(body.shape, 1e3, f32)
    for side in (-1, 1):
        for (ex, ez, ea, eb, et) in DIR_CELLS:
            if ex - ea - 4 > xc[-1] or ex + ea + 4 < xc[0]:
                continue
            ey = y_edge(ex, side)
            ct, st = np.cos(np.radians(et)), np.sin(np.radians(et))
            dx, dz_ = x - ex, z - ez
            u = dx * ct + dz_ * st
            v = -dx * st + dz_ * ct
            d_ell_mm = (np.sqrt((u / (ea * 0.5)) ** 2 + (v / (eb * 0.5)) ** 2) - 1.0) * (eb * 0.5)
            d_depth = np.abs(y - ey) - 1.5
            cell_cut = np.minimum(cell_cut, smax(d_ell_mm, d_depth, 0.35))
    shape = smax(shape, -cell_cut, 0.4)

    # ---------- Electronics cavities (sharp, all continuity bugs fixed) ----------
    cut = np.full(shape.shape, 1e3, f32)
    dia, dp = P["fsr_pocket"]
    for fx, fy in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        fy_abs = y_center(fx) + fy
        z_fl = float(z_foot(fx))
        cyl = np.maximum(np.sqrt((x - fx) ** 2 + (y - fy_abs) ** 2) - dia * 0.5, (z_fl - dp) - z)
        cut = np.minimum(cut, cyl)

    for sx, sy in ((70.0, -2.0), (162.0, 8.0)):
        z_fl = float(z_foot(sx))
        sp = np.maximum(np.maximum(np.abs(x - sx) - 7.0, np.abs(y - sy) - 2.0), (z_fl - 4.0) - z)
        cut = np.minimum(cut, sp)

    jx, jy = T["junction_x_assumed"], T["junction_y_assumed"]
    jl, jh = T["junction_cavity_assumed"]
    zf_j = float(z_foot(jx))
    junc = np.maximum(np.maximum(np.abs(x - jx) - jl * 0.5, np.abs(y - jy) - 6.0), (zf_j - jh) - z)
    cut = np.minimum(cut, junc)

    # FIXED: ch_h starts at x=47 (inside heel FSR pocket) -> junction x=100
    ch_h = np.maximum(
        np.maximum(np.maximum(47.0 - x, x - 100.0), np.abs(y - (-1.0 - 9.0 * np.clip((x - 47.0) / 53.0, 0, 1))) - 4.5),
        (zf - 4.0) - z,
    )
    # FIXED: ch_b spans x=114..185 (inside ball FSR pocket)
    ch_b = np.maximum(
        np.maximum(np.maximum(114.0 - x, x - 185.0), np.abs(y - (-10.0 + 20.0 * np.clip((x - 114.0) / 71.0, 0, 1))) - 4.5),
        (zf - 4.0) - z,
    )
    cut = np.minimum(cut, np.minimum(ch_h, ch_b))

    tx, ty = TOF_X, 6.0
    bw, bd = P["tof_board_pocket_assumed"]
    w_roof_z = float(z_bottom(tx) + WM["top_z_assumed"] * np.sin(np.pi * (tx - wx0) / (wx1 - wx0)) ** 0.55)
    tof_floor = w_roof_z + 1.5
    tof_pocket = np.maximum(np.maximum(np.abs(x - tx) - bw * 0.5, np.abs(y - ty) - bd * 0.5), tof_floor - z)
    rr = P["tof_hole_d"] * 0.5 + np.clip(tof_floor - z, 0.0, None) * np.tan(np.radians(P["tof_fov_deg"] * 0.5))
    tof_cone = np.maximum(np.sqrt((x - tx) ** 2 + (y - ty) ** 2) - rr, z - (tof_floor + 0.5))
    tof_link = np.maximum(
        np.maximum(np.maximum(108.0 - x, x - tx), np.abs(y - (-10.0 + 16.0 * np.clip((x - 108.0) / 32.0, 0, 1))) - 3.0),
        (zf - 4.5) - z,
    )
    cut = np.minimum(cut, np.minimum(tof_pocket, np.minimum(tof_cone, tof_link)))

    # FIXED: main_ch exits cleanly out the medial sole rim at x=136..146
    mc_w, mc_d = T["main_channel_assumed"]
    med_142 = y_edge(142.0, 1) + 4.0
    t_mc = np.clip((x - 105.0) / (144.0 - 105.0), 0.0, 1.0)
    y_mc = -10.0 + (med_142 + 10.0) * t_mc
    main_ch = np.maximum(
        np.maximum(np.maximum(105.0 - x, x - 146.0), np.abs(y - y_mc) - mc_w * 0.5),
        (zf - mc_d) - z,
    )
    cut = np.minimum(cut, main_ch)

    # 95A sole <-> 90A cage snap-peg sockets (dia 5.4 mm, 4 mm deep) at R2 (84), M1 (180), B1 (208)
    for rx in (84.0, 180.0, 208.0):
        for side in (-1, 1):
            ry = y_edge(rx, side) - side * 4.5
            rz = float(z_top(rx))
            peg = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.7, (rz - 4.5) - z)
            cut = np.minimum(cut, peg)

    shape = np.maximum(shape, -cut)
    return np.maximum(shape, -z)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_field(xs[i:i + CH])
print(f"Sole v3 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
mesh = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(mesh, lamb=0.45, nu=-0.48, iterations=3)
mesh = max(mesh.split(only_watertight=False), key=lambda q: q.area)
if mesh.volume < 0:
    mesh.invert()

whole_path = os.path.join(ROOT, "models", "talon_sole_v3_whole.stl")
mesh.export(whole_path)
print(f"whole sole v3: watertight={mesh.is_watertight} vol={mesh.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")


def trimesh_to_manifold(tm):
    mm = mf.Mesh(
        vert_properties=np.asarray(tm.vertices, dtype=np.float32),
        tri_verts=np.asarray(tm.faces, dtype=np.uint32),
    )
    mm.merge()
    return mf.Manifold(mm)


def manifold_to_trimesh(m):
    mm = m.to_mesh()
    return trimesh.Trimesh(vertices=np.array(mm.vert_properties)[:, :3], faces=np.array(mm.tri_verts), process=True)


def make_knob_prism(x0, y0, clearance=0.0):
    j = PJ["swatches"]["jigsaw"]
    neck = box(x0 - 2.0, y0 - (j["neck_w"] * 0.5 + clearance), x0 + j["neck_len"], y0 + (j["neck_w"] * 0.5 + clearance))
    head = Point(x0 + j["neck_len"] + j["head_d"] * 0.5 - 1.0, y0).buffer(j["head_d"] * 0.5 + clearance, 48)
    poly = unary_union([neck, head])
    tm = trimesh.creation.extrude_polygon(poly, height=70.0)
    tm.apply_translation([0, 0, -5.0])
    return trimesh_to_manifold(tm)


mf_sole = trimesh_to_manifold(mesh)
box_heel = mf.Manifold.cube([SPLIT_X + 30.0, 200.0, 80.0], center=False).translate([-30.0, -100.0, -5.0])
box_front = mf.Manifold.cube([L + 40.0 - SPLIT_X, 200.0, 80.0], center=False).translate([SPLIT_X, -100.0, -5.0])

# FIXED: lateral knob moved outward to inset=16 mm (y~-24) to clear ch_b
knobs_male = mf.Manifold()
knobs_female = mf.Manifold()
for inset, side in ((16.0, -1), (12.0, 1)):
    ky = y_edge(SPLIT_X, side) - side * inset
    knobs_male = knobs_male + make_knob_prism(SPLIT_X, ky, clearance=0.0)
    knobs_female = knobs_female + make_knob_prism(SPLIT_X, ky, clearance=0.2)

heel_tm = manifold_to_trimesh(mf_sole ^ (box_heel + knobs_male))
front_tm = manifold_to_trimesh(mf_sole ^ (box_front - knobs_female))
if heel_tm.volume < 0:
    heel_tm.invert()
if front_tm.volume < 0:
    front_tm.invert()

heel_tm.export(os.path.join(ROOT, "models", "talon_sole_v3_heel.stl"))
front_tm.export(os.path.join(ROOT, "models", "talon_sole_v3_front.stl"))
print(f"heel v3: watertight={heel_tm.is_watertight} vol={heel_tm.volume/1000:.1f} cm3")
print(f"front v3: watertight={front_tm.is_watertight} vol={front_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
