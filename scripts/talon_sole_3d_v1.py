"""TALON 3D Sole v1 (95A): SDF sole body + overlapping teardrop scales + medial arch window + 32 recessed ellipses/side + all electronics cavities + x=124 puzzle-knob split.

Reads params.json and references/v7j/insole_outline_s1.06.json.
Frame: Rhino X heel->toe (mm), Y = -z (lateral -Y, medial +Y), Z up, floor 0.
Outputs:
  models/talon_sole_v1_whole.stl
  models/talon_sole_v1_heel.stl
  models/talon_sole_v1_front.stl
  renders/talon/talon_sole_3d_v1_checks.json

Usage: python3 scripts/talon_sole_3d_v1.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from matplotlib.path import Path
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from skimage.measure import marching_cubes
import trimesh
import manifold3d as mf

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T, E = PJ["shoe"], PJ["shoe"]["talon"], PJ["electronics"]
OL = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s1.06.json")))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
f32 = np.float32

os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "renders", "talon"), exist_ok=True)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------- 2D plan outline (with TALON bulge + waist pinch) ----------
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

# Compute medial (+Y) and lateral (-Y) boundary Y(x) for side-scale placement
X_PROF = np.arange(-15, L + 15, 0.5)
Y_LAT = np.zeros_like(X_PROF)
Y_MED = np.zeros_like(X_PROF)
for i, xv in enumerate(X_PROF):
    ix = int(np.clip(round((xv - X2[0]) / r2), 0, len(X2) - 1))
    ys_in = Y2[inside_sole[ix]]
    if len(ys_in):
        Y_LAT[i] = ys_in.min()
        Y_MED[i] = ys_in.max()
    else:
        Y_LAT[i] = np.nan
        Y_MED[i] = np.nan


def y_edge(xv, side):
    arr = Y_MED if side > 0 else Y_LAT
    valid = ~np.isnan(arr)
    return float(np.interp(xv, X_PROF[valid], arr[valid]))


def y_center(xv):
    return 0.5 * (y_edge(xv, 1) + y_edge(xv, -1))


print(f"2D plan fields ready ({time.time() - T0:.1f}s)")


# ---------- Z profiles (matching talon_v8.py) ----------
def arch_lift(x, clear):
    return clear * sstep(ARCH[0], ARCH[0] + 30.0, x) * (1.0 - sstep(ARCH[1] - 30.0, ARCH[1], x))


def z_bottom(x):
    return (
        BEVEL * (1.0 - sstep(0.0, BEVEL_LEN, x)) ** 1.6
        + SPRING * sstep(SPRING_X, L + 6.0, x) ** 1.4
    )


def z_foot(x):
    return (
        H_HEEL
        - (H_HEEL - H_FORE) * sstep(55.0, 175.0, x)
        + SPRING * sstep(SPRING_X, L, x) ** 1.4
    )


def z_top(x):
    return (
        z_foot(x)
        + 3.0
        + T["heel_climb_assumed"] * (1.0 - sstep(4.0, 66.0, x))
        + T["toe_climb_assumed"] * sstep(228.0, 264.0, x)
    )


# ---------- 3D Teardrop Scale SDF helper ----------
def teardrop_3d_sdf(px, py, pz, hx, hy, hz, length, width, thickness, tilt_deg, yaw_deg):
    """Oriented 3D teardrop shingle.
    Head is at (hx, hy, hz), tail extends backward (-X) by `length`, tilted by `tilt_deg` (+ = tail down),
    and yawed by `yaw_deg` in XY.
    """
    dx = px - hx
    dy = py - hy
    dz = pz - hz
    cy, sy = np.cos(np.radians(yaw_deg)), np.sin(np.radians(yaw_deg))
    lx = dx * cy + dy * sy
    ly = -dx * sy + dy * cy
    ct, st = np.cos(np.radians(tilt_deg)), np.sin(np.radians(tilt_deg))
    # tilt: +tilt means tail (-lx) goes down (-lz)
    ux = lx * ct + dz * st
    uz = -lx * st + dz * ct

    r_head = width * 0.5
    r_tail = width * 0.12
    tail_len = max(length - r_head - r_tail, 1.0)
    # t = 0 at head (ux=0), t = 1 at tail (ux=-tail_len)
    t = np.clip(-ux / tail_len, 0.0, 1.0)
    cx = -t * tail_len
    rad_yz = r_head + (r_tail - r_head) * t
    # Flatten slightly in thickness direction (ly is outward normal on side scales)
    d_xz = np.sqrt((ux - cx) ** 2 + uz ** 2) - rad_yz
    # Outer crest is rounded; inner root blends into body
    d_y = np.abs(ly) - thickness * (1.0 - 0.55 * t)
    return smax(d_xz, d_y, min(1.5, thickness * 0.4))


def build_scale_list():
    """Return list of (hx, hy, hz, length, width, thickness, tilt_deg, yaw_deg) for side & plan scales."""
    scales = []
    # Side scales (lateral -Y and medial +Y)
    for side in (-1, 1):
        rows = T["side_big"] if side < 0 else [
            r for r in T["side_big"] if r[0][:2] in ("T1", "T2", "B1", "R1", "H1", "H2", "H3")
        ]
        if side > 0:
            rows = [[r[0], r[1], r[2], r[3] * 0.9, r[4] * 0.9, r[5]] for r in rows]
        for r in rows:
            hx, hz, ln, w, tilt = r[1], r[2], r[3], r[4], r[5]
            hy = y_edge(hx, side) + side * 0.5
            # Slight yaw following plan curvature
            dy_dx = (y_edge(min(hx + 4, L), side) - y_edge(max(hx - 4, 0), side)) / 8.0
            yaw = np.degrees(np.arctan(dy_dx))
            scales.append((hx, hy, hz, ln, w, 3.6, tilt, yaw))
        if side < 0:
            for r in T["side_fill"]:
                hx, hz, ln, w, tilt = r[1], r[2], r[3], r[4], r[5]
                hy = y_edge(hx, side) + side * 0.3
                dy_dx = (y_edge(min(hx + 4, L), side) - y_edge(max(hx - 4, 0), side)) / 8.0
                yaw = np.degrees(np.arctan(dy_dx))
                scales.append((hx, hy, hz, ln, w, 2.8, tilt, yaw))
    return scales


SCALES = build_scale_list()

# Recessed ellipses (from talon_v8.py side_cells + extra_cells)
EXTRA_CELLS = [
    (92, 23.0, 7.2, 2.8, -6), (102, 25.5, 6.8, 2.7, -3), (112, 26.8, 6.4, 2.6, 0),
    (124, 27.0, 6.2, 2.5, 2), (138, 26.8, 6.2, 2.5, 0), (152, 26.4, 6.5, 2.6, -2),
    (164, 25.6, 6.8, 2.7, -4), (176, 23.8, 6.2, 2.5, -5), (186, 21.8, 5.2, 2.2, -5),
    (82, 24.5, 5.6, 2.4, -8), (72, 26.2, 5.2, 2.2, -10), (50, 27.5, 4.8, 2.0, -8),
    (38, 30.0, 5.0, 2.1, -12), (44, 31.8, 4.6, 2.0, -10), (58, 29.8, 5.2, 2.2, -8),
    (65, 23.2, 5.4, 2.2, -6), (78, 21.0, 5.5, 2.3, -4), (195, 23.2, 5.0, 2.1, -6),
    (204, 24.8, 4.8, 2.0, -7), (214, 25.8, 4.6, 2.0, -8), (224, 26.5, 4.5, 1.9, -10),
    (234, 28.0, 4.4, 1.9, -12), (242, 29.5, 4.2, 1.8, -14), (130, 23.5, 5.8, 2.3, 1),
]
ALL_CELLS = list(T["side_cells"]) + EXTRA_CELLS

# Filter cells per side so they don't hit scales or arch window/scoop
def filter_cells(side):
    kept = []
    for (cx, cz, a, b, t) in ALL_CELLS:
        if len(kept) >= 32:
            break
        if side < 0 and 96 <= cx <= 174 and cz <= 22:
            continue
        if side > 0 and 90 <= cx <= 178 and cz <= 21:
            continue
        if cz > z_top(cx) - 2.2 or cz < z_bottom(cx) + 4.0:
            continue
        kept.append((cx, cz, max(a, 4.2), max(b, 1.8), t))
    return kept


CELLS_LAT = filter_cells(-1)
CELLS_MED = filter_cells(1)

# ---------- 3D grid ----------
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

    # Bottom profile: lateral column only lifts 2 mm; medial lifts arch_clear_assumed (12 mm)
    med_frac = sstep(-8.0, 12.0, y)
    zb_eff = zb + (
        arch_lift(x, T["lateral_arch_lift_assumed"]) * (1.0 - med_frac)
        + arch_lift(x, CLEAR) * med_frac
    ).astype(f32)

    # Dished footbed: floor is z_foot inside foot_poly, rising smoothly to z_top at sole outer rim
    rim_blend = sstep(-10.0, 2.0, d_foot)
    z_upper_surf = zf + (zt - zf) * rim_blend

    # Base sole body
    body = smax(smax(d_sole, zb_eff - z, 3.0), z - z_upper_surf, 2.5)

    # Medial arch window (open on +Y medial side and open underneath so ToF sees floor)
    wx0, wx1 = WM["x"]
    wt = np.clip((x - wx0) / (wx1 - wx0), 0.0, 1.0)
    w_top = zb + WM["top_z_assumed"] * np.maximum(np.sin(np.pi * wt), 0.0) ** 0.55
    # Window cuts from medial edge inward to y = -2 mm (leaving lateral column y < -2 solid!)
    w_box = smax(
        smax(wx0 - x, x - wx1, 3.0),
        smax(-2.0 - y, z - w_top, 3.0),
        2.5,
    )
    body = smax(body, -w_box, 2.0)

    # Lateral & medial side-wall scoops above the arch
    scoop_lat = smax(
        smax(98.0 - x, x - 174.0, 4.0),
        smax(np.abs(z - 13.0) - 8.0, d_sole + 6.0, 3.0),
        3.0,
    )
    scoop_lat = np.where(y < 0.0, scoop_lat, 1e3)
    body = smax(body, -scoop_lat, 2.0)

    # Add overlapping teardrop scales
    scale_sdf = np.full(body.shape, 1e3, f32)
    for (hx, hy, hz, ln, w, th, tilt, yaw) in SCALES:
        # Quick bounding-box skip per chunk
        if hx - ln - 8 > xc[-1] or hx + w + 8 < xc[0]:
            continue
        ds = teardrop_3d_sdf(x, y, z, hx, hy, hz, ln, w, th, tilt, yaw)
        scale_sdf = np.minimum(scale_sdf, ds)
    shape = smin(body, scale_sdf, 1.4)

    # Recessed stretched ellipses (32 per side)
    cell_cut = np.full(body.shape, 1e3, f32)
    for side, clist in ((-1, CELLS_LAT), (1, CELLS_MED)):
        for (ex, ez, ea, eb, et) in clist:
            if ex - ea - 4 > xc[-1] or ex + ea + 4 < xc[0]:
                continue
            ey = y_edge(ex, side)
            ct, st = np.cos(np.radians(et)), np.sin(np.radians(et))
            dx, dz_ = x - ex, z - ez
            u = dx * ct + dz_ * st
            v = -dx * st + dz_ * ct
            d_ell = np.sqrt((u / (ea * 0.5)) ** 2 + (v / (eb * 0.5)) ** 2) - 1.0
            d_ell_mm = d_ell * (eb * 0.5)
            # Shallow recess (1.6 mm into sidewall)
            d_depth = np.abs(y - ey) - 1.8
            c_sdf = smax(d_ell_mm, d_depth, 0.4)
            cell_cut = np.minimum(cell_cut, c_sdf)
    shape = smax(shape, -cell_cut, 0.5)

    # ---------- Electronics cavities (sharp, from talon_v8.py & params.json) ----------
    cut = np.full(shape.shape, 1e3, f32)

    # 1. FSR heel (x=45, y=0) & ball (x=190, y=0) pockets (dia 19.4, depth 2.0)
    dia, dp = P["fsr_pocket"]
    for fx, fy in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        fy_abs = y_center(fx) + fy
        z_fl = float(z_foot(fx))
        cyl = np.maximum(np.sqrt((x - fx) ** 2 + (y - fy_abs) ** 2) - dia * 0.5, (z_fl - dp) - z)
        cut = np.minimum(cut, cyl)

    # 2. Splice pockets: heel (70, -2) and ball (162, +8), 14x4 mm, 4 mm deep
    for sx, sy in ((70.0, -2.0), (162.0, 8.0)):
        z_fl = float(z_foot(sx))
        sp = np.maximum(np.maximum(np.abs(x - sx) - 7.0, np.abs(y - sy) - 2.0), (z_fl - 4.0) - z)
        cut = np.minimum(cut, sp)

    # 3. Junction cavity in lateral column of heel half: x=105, y=-10, 20x12x5 mm deep
    jx, jy = T["junction_x_assumed"], T["junction_y_assumed"]
    jl, jh = T["junction_cavity_assumed"]
    zf_j = float(z_foot(jx))
    junc = np.maximum(np.maximum(np.abs(x - jx) - jl * 0.5, np.abs(y - jy) - 6.0), (zf_j - jh) - z)
    cut = np.minimum(cut, junc)

    # 4. FSR tail channels connecting pockets -> splices -> junction (open top, 4 mm deep)
    # Heel: x 54..100 along y ~ -2..-10
    ch_h = np.maximum(
        np.maximum(np.maximum(54.0 - x, x - 100.0), np.abs(y - (-2.0 - 8.0 * np.clip((x - 54.0) / 46.0, 0, 1))) - 4.5),
        (zf - 4.0) - z,
    )
    cut = np.minimum(cut, ch_h)
    # Ball: x 114..181 along y ~ -10..+8
    ch_b = np.maximum(
        np.maximum(np.maximum(114.0 - x, x - 181.0), np.abs(y - (-10.0 + 18.0 * np.clip((x - 114.0) / 67.0, 0, 1))) - 4.5),
        (zf - 4.0) - z,
    )
    cut = np.minimum(cut, ch_b)

    # 5. ToF pocket (x=140, y=+6, 26x19 mm) + 27-deg FOV cone into arch window + link to junction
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

    # 6. Main wire channel (8x6 mm) from junction (105,-10) across x=124 to medial edge (x=136, y=med-8)
    mc_w, mc_d = T["main_channel_assumed"]
    med_136 = y_edge(136.0, 1) - 8.0
    t_mc = np.clip((x - 105.0) / (138.0 - 105.0), 0.0, 1.0)
    y_mc = -10.0 + (med_136 + 10.0) * t_mc
    main_ch = np.maximum(
        np.maximum(np.maximum(105.0 - x, x - 142.0), np.abs(y - y_mc) - mc_w * 0.5),
        (zf - mc_d) - z,
    )
    cut = np.minimum(cut, main_ch)

    shape = np.maximum(shape, -cut)
    # Flat ground contact at z = 0
    return np.maximum(shape, -z)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_field(xs[i:i + CH])
print(f"SDF evaluated {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
mesh = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(mesh, lamb=0.45, nu=-0.48, iterations=4)
parts = mesh.split(only_watertight=False)
mesh = max(parts, key=lambda q: q.area)
if mesh.volume < 0:
    mesh.invert()

whole_path = os.path.join(ROOT, "models", "talon_sole_v1_whole.stl")
mesh.export(whole_path)
print(f"whole sole: watertight={mesh.is_watertight} vol={mesh.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")


# ---------- Split at x=124 with jigsaw puzzle knobs using manifold3d ----------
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
# Heel half box: x <= SPLIT_X
box_heel = mf.Manifold.cube([SPLIT_X + 30.0, 200.0, 80.0], center=False).translate([-30.0, -100.0, -5.0])
box_front = mf.Manifold.cube([L + 40.0 - SPLIT_X, 200.0, 80.0], center=False).translate([SPLIT_X, -100.0, -5.0])

# Two puzzle knobs (lateral & medial) protruding from heel half (+X) into front half
knob_ys = []
for inset, side in T["knobs_assumed"]:
    ins_val = 12.0 if side > 0 else inset
    ky = y_edge(SPLIT_X, side) - side * ins_val
    knob_ys.append(ky)

knobs_male = mf.Manifold()
knobs_female = mf.Manifold()
for ky in knob_ys:
    knobs_male = knobs_male + make_knob_prism(SPLIT_X, ky, clearance=0.0)
    knobs_female = knobs_female + make_knob_prism(SPLIT_X, ky, clearance=0.2)

heel_mf = mf_sole ^ (box_heel + knobs_male)
front_mf = mf_sole ^ (box_front - knobs_female)

heel_tm = manifold_to_trimesh(heel_mf)
front_tm = manifold_to_trimesh(front_mf)
if heel_tm.volume < 0:
    heel_tm.invert()
if front_tm.volume < 0:
    front_tm.invert()

heel_path = os.path.join(ROOT, "models", "talon_sole_v1_heel.stl")
front_path = os.path.join(ROOT, "models", "talon_sole_v1_front.stl")
heel_tm.export(heel_path)
front_tm.export(front_path)

print(f"heel: watertight={heel_tm.is_watertight} vol={heel_tm.volume/1000:.1f} cm3")
print(f"front: watertight={front_tm.is_watertight} vol={front_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
