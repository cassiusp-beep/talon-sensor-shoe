"""TALON 3D Sole v7 (95A):
- Broadened swept-back teardrop lobes, two staggered rows and a rounded heel transition.
- Deeper carved medial arch window (15.5 mm ceiling) + clean pinched midfoot waist (no isolated midfoot dot cluster, no internal void specks).
- Widened FSR splice pockets (6 x 10 mm at x=70 and x=162) per 3A decision.
- Fixed medial puzzle knob vs main_ch (>= 6 mm solid wall) & ToF floor (+1.5 mm -> >= 1.8 mm solid floor).
- Snap-peg sockets at R2=84, M1=180, B1=208 (shared with cage).

Usage: .venv/bin/python scripts/talon_sole_3d_v7.py [voxel_mm]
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
CLEAR = 14.5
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

pts_s = np.array(sole_plan.exterior.coords)[:-1]
line_s = LineString(np.vstack([pts_s, pts_s[:1]]))
PER = line_s.length
edge_s = inside_sole & ~ndimage.binary_erosion(inside_sole)
_, (ix_e, iy_e) = ndimage.distance_transform_edt(~edge_s, return_indices=True)
ex_i, ey_i = np.nonzero(edge_s)
SM = np.zeros(GX.shape, f32)
SM[ex_i, ey_i] = [line_s.project(Point(X2[a], Y2[b])) for a, b in zip(ex_i, ey_i)]
ANG = (2.0 * np.pi * SM[ix_e, iy_e] / PER).astype(f32)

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


def roundcone(ps, pn, pz, a, b, ra, rb):
    bas, ban, baz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    qs, qn, qz = ps - a[0], pn - a[1], pz - a[2]
    t = np.clip((qs * bas + qn * ban + qz * baz) / (bas * bas + ban * ban + baz * baz + 1e-9), 0.0, 1.0)
    return np.sqrt((qs - t * bas) ** 2 + (qn - t * ban) ** 2 + (qz - t * baz) ** 2) - (ra + (rb - ra) * t)


xs = np.arange(-12.0, L + 14.0, R, dtype=f32) + f32(R * 0.17)
ys = np.arange(-76.0, 76.0, R, dtype=f32) + f32(R * 0.23)
zs = np.arange(-2.0, 56.0, R, dtype=f32) + f32(R * 0.31)
WM = T["window_medial"]
LANES = P["wire_lanes_x140_assumed"]
PEG_XS = P["peg_xs_assumed"]
PEG_Y_INSET = P["peg_y_inset_assumed"]


def require_single_component(mesh, name):
    area_threshold = R * R * 1e-3
    volume_threshold = R ** 3
    components = mesh.split(only_watertight=False)
    if not components:
        raise RuntimeError(f"{name} produced no mesh components")
    main = max(components, key=lambda component: component.area)
    extras = [component for component in components if component is not main]
    significant = [
        component for component in extras
        if component.area > area_threshold and abs(float(component.volume)) > volume_threshold
    ]
    if significant:
        details = [
            {
                "area_mm2": round(float(component.area), 6),
                "volume_cm3": round(float(component.volume) / 1000.0, 6),
                "watertight": bool(component.is_watertight),
                "vertices": len(component.vertices),
                "faces": len(component.faces),
                "bounds_mm": np.round(component.bounds, 4).tolist(),
            }
            for component in significant
        ]
        raise RuntimeError(f"{name} produced {len(significant)} nontrivial detached components; details={details}")
    if extras:
        print(
            f"{name}: discarded {len(extras) - len(significant)} detached sub-voxel fragments "
            f"(area threshold={area_threshold:.7f} mm2; volume threshold={volume_threshold:.7f} mm3)"
        )
    if not main.is_watertight:
        raise RuntimeError(f"{name}'s primary component is not watertight")
    return main


# 1. Extract smooth outer sole body + plump F3 lobes FIRST, polish with Taubin(6), then boolean crisp cavities!
def eval_outer_sole(xc):
    X, Y = np.meshgrid(xc, ys, indexing="ij")
    cx = (X - X2[0]) / r2
    cy = (Y - Y2[0]) / r2
    d_sole = ndimage.map_coordinates(D_SOLE, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]
    d_foot = ndimage.map_coordinates(D_FOOT, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]
    c_ = ndimage.map_coordinates(np.cos(ANG), [cx, cy], order=1, mode="nearest")
    s_ = ndimage.map_coordinates(np.sin(ANG), [cx, cy], order=1, mode="nearest")
    s2 = (np.mod(np.arctan2(s_, c_), 2.0 * np.pi) * PER / (2.0 * np.pi)).astype(f32)[:, :, None]

    x = xc[:, None, None]
    y = ys[None, :, None]
    z = zs[None, None, :]

    zb = z_bottom(x).astype(f32)
    zf = z_foot(x).astype(f32)
    zt = z_top(x).astype(f32)

    med_frac = sstep(-8.0, 12.0, y)
    zb_eff = zb + (arch_lift(x, 5.0) * (1.0 - med_frac) + arch_lift(x, CLEAR) * med_frac).astype(f32)

    rim_blend = sstep(-10.0, 2.0, d_foot)
    z_upper_surf = zf + (zt - zf) * rim_blend

    h_frac = np.clip((z - zb_eff) / np.maximum(zt - zb_eff, 8.0), 0.0, 1.0)
    side_bulge = 4.8 * np.maximum(np.sin(np.pi * h_frac), 0.0) ** 0.75
    body = smax(smax(d_sole - side_bulge, zb_eff - z, 3.8), z - z_upper_surf, 3.2)

    # Deeper carved medial arch window (15.5 mm ceiling)
    wx0, wx1 = WM["x"]
    wt = np.clip((x - wx0) / (wx1 - wx0), 0.0, 1.0)
    w_top = zb + 14.5 * np.maximum(np.sin(np.pi * wt), 0.0) ** 0.55
    w_box = smax(smax(wx0 - x, x - wx1, 3.5), smax(-2.0 - y, z - w_top, 3.5), 3.0)
    body = smax(body, -w_box, 2.5)

    # Smooth plump F3 teardrop lobes (r_tip=3.5 mm so zero barnacle striations)
    end_w = np.maximum(1.0 - sstep(55.0, 88.0, x), sstep(172.0, 205.0, x))
    lean_s = -9.5 * end_w
    pitch_s = 22.0
    n_out = d_sole - side_bulge

    lobes = np.full(body.shape, 1e3, f32)
    for off, z_rel, out_reach, r_root, r_tip, min_ew in (
        (0.0, 8.0, 7.8, 9.6, 4.2, 1.0),
        (pitch_s * 0.5, 18.5, 6.8, 8.8, 3.8, 0.88),
    ):
        active = end_w * sstep(min_ew - 0.35, min_ew, end_w)
        for k in (-1, 0, 1):
            sl = np.mod(s2 - off, pitch_s) - pitch_s * 0.5 + k * pitch_s
            d_sp = roundcone(
                sl, n_out, z - (zb_eff + z_rel),
                (0.0, -4.5, 0.0),
                (lean_s, out_reach * active, 4.5),
                r_root * np.maximum(active, 0.1), r_tip * np.maximum(active, 0.1),
            )
            lobes = np.minimum(lobes, np.where(active > 0.08, d_sp, 1e3))

    lobes = smax(lobes, (zb_eff + 0.6) - z, 1.2)
    lobes = smax(lobes, z - (zt + 1.8), 2.0)
    shape = smin(body, lobes, 2.6)
    return np.maximum(shape, -z)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_outer_sole(xs[i:i + CH])
print(f"Outer Sole v7 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
outer_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(outer_tm, lamb=0.45, nu=-0.48, iterations=6)
outer_tm = require_single_component(outer_tm, "outer sole v7")
if outer_tm.volume < 0:
    outer_tm.invert()


def trimesh_to_manifold(tm):
    mm = mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32))
    mm.merge()
    return mf.Manifold(mm)


def manifold_to_trimesh(m):
    mm = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.array(mm.vert_properties)[:, :3], faces=np.array(mm.tri_verts), process=True)
    tm = require_single_component(tm, "manifold conversion v7")
    if tm.volume < 0:
        tm.invert()
    return tm


def box_cut(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def cyl_cut(cx, cy, r, z0, z1):
    return mf.Manifold.cylinder(z1 - z0, r, r, 48).translate([cx, cy, z0])


def path_cut(pts_xy, width, z_bot_fn, depth):
    """Extruded polyline channel in manifold3d."""
    poly = LineString(pts_xy).buffer(width * 0.5, cap_style=1, join_style=1)
    zmin = min(z_bot_fn(p[0]) for p in pts_xy) - depth
    tm = trimesh.creation.extrude_polygon(poly, height=50.0)
    tm.apply_translation([0, 0, zmin])
    return trimesh_to_manifold(tm)


# ---------- Exact B-Rep/Manifold3D Cavities (zero internal specks!) ----------
mf_sole = trimesh_to_manifold(outer_tm)
cuts = mf.Manifold()

# 1. FSR heel (x=40) & ball (x=190) pockets (dia 19.0, depth 1.8)
dia, dp = P["fsr_pocket"]
for fx, fy in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
    fy_abs = y_center(fx) + fy
    cuts = cuts + cyl_cut(fx, fy_abs, dia * 0.5, float(z_foot(fx)) - dp, 60.0)

# 2. Widened FSR splice pockets (3A: 6 x 10 mm at x=70, y=-2 and x=162, y=+8)
for sx, sy in ((70.0, -2.0), (162.0, 8.0)):
    cuts = cuts + box_cut(sx - 5.0, sx + 5.0, sy - 3.0, sy + 3.0, float(z_foot(sx)) - 4.0, 60.0)

# 3. Junction cavity (x=105, y=-10, 20 x 12 x 5 mm deep)
jx, jy = T["junction_x_assumed"], T["junction_y_assumed"]
jl, jh = T["junction_cavity_assumed"]
cuts = cuts + box_cut(jx - jl * 0.5, jx + jl * 0.5, jy - 6.0, jy + 6.0, float(z_foot(jx)) - jh, 60.0)

# 4. Tail channels ch_h & ch_b (9 x 4 mm)
cuts = cuts + path_cut([(47.0, -1.0), (70.0, -2.0), (100.0, -10.0)], 9.0, z_foot, 4.0)
ch_b_route = [(105.0, -10.0), (118.0, LANES["ch_b_y"]), (140.0, LANES["ch_b_y"]), (152.0, -8.0), (162.0, 8.0), (185.0, 10.0)]
cuts = cuts + path_cut(ch_b_route, 9.0, z_foot, 4.0)

# 5. ToF pocket (x=140, y=+6, 26x19) + 27-deg cone (tof_floor raised +1.5 mm for >= 1.8 mm solid floor!)
tx, ty = TOF_X, 6.0
bw, bd = P["tof_board_pocket_assumed"]
wx0, wx1 = WM["x"]
w_roof_z = float(z_bottom(tx) + 14.5 * np.sin(np.pi * (tx - wx0) / (wx1 - wx0)) ** 0.55)
tof_floor = w_roof_z + 2.0
cuts = cuts + box_cut(tx - bw * 0.5, tx + bw * 0.5, ty - bd * 0.5, ty + bd * 0.5, tof_floor, 60.0)
r_top = P["tof_hole_d"] * 0.5
r_bot = r_top + (tof_floor + 1.0) * np.tan(np.radians(P["tof_fov_deg"] * 0.5))
tof_cone_mf = mf.Manifold.cylinder(tof_floor + 2.0, r_bot, r_top, 48).translate([tx, ty, -1.0])
cuts = cuts + tof_cone_mf
tof_route = [(108.0, -10.0), (tx, LANES["tof_y"])]
cuts = cuts + path_cut(tof_route, 6.0, z_foot, 4.5)

# 6. main_ch (8 x 6 mm): routed on its own lane at x=140, exiting at M1 (x=180)
med_180 = y_edge(180.0, 1) + 4.0
main_route = [(105.0, -10.0), (124.0, 25.0), (140.0, LANES["main_ch_y"]), (145.0, 28.0), (182.0, med_180)]
cuts = cuts + path_cut(main_route, 8.0, z_foot, 6.0)

# 7. Snap-peg sockets at R2=84, M1=180, B1=208 (dia 5.4 mm)
for rx in PEG_XS:
    for side in (-1, 1):
        ry = y_edge(rx, side) - side * PEG_Y_INSET
        cuts = cuts + cyl_cut(rx, ry, 2.7, float(z_top(rx)) - 4.5, 60.0)

mf_whole = mf_sole - cuts
whole_tm = manifold_to_trimesh(mf_whole)
whole_tm.export(os.path.join(ROOT, "models", "talon_sole_v7_whole.stl"))
print(f"whole sole v7: watertight={whole_tm.is_watertight} vol={whole_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")


def make_knob_prism(x0, y0, clearance=0.0):
    j = PJ["swatches"]["jigsaw"]
    neck = box(x0 - 2.0, y0 - (j["neck_w"] * 0.5 + clearance), x0 + j["neck_len"], y0 + (j["neck_w"] * 0.5 + clearance))
    head = Point(x0 + j["neck_len"] + j["head_d"] * 0.5 - 1.0, y0).buffer(j["head_d"] * 0.5 + clearance, 48)
    poly = unary_union([neck, head])
    tm = trimesh.creation.extrude_polygon(poly, height=70.0)
    tm.apply_translation([0, 0, -5.0])
    return trimesh_to_manifold(tm)


box_heel = mf.Manifold.cube([SPLIT_X + 30.0, 200.0, 80.0], center=False).translate([-30.0, -100.0, -5.0])
box_front = mf.Manifold.cube([L + 40.0 - SPLIT_X, 200.0, 80.0], center=False).translate([SPLIT_X, -100.0, -5.0])

# Medial knob at inset=10 (y~+30, clears main_ch at y~+12); lateral knob at inset=16 (y~-24, clears ch_b)
knobs_male = mf.Manifold()
knobs_female = mf.Manifold()
for inset, side in ((16.0, -1), (10.0, 1)):
    ky = y_edge(SPLIT_X, side) - side * inset
    knobs_male = knobs_male + make_knob_prism(SPLIT_X, ky, clearance=0.0)
    knobs_female = knobs_female + make_knob_prism(SPLIT_X, ky, clearance=0.2)

heel_tm = manifold_to_trimesh(mf_whole ^ (box_heel + knobs_male))
front_tm = manifold_to_trimesh(mf_whole ^ (box_front - knobs_female))
heel_tm = require_single_component(heel_tm, "sole heel half v7")
front_tm = require_single_component(front_tm, "sole forefoot half v7")
heel_tm.export(os.path.join(ROOT, "models", "talon_sole_v7_heel.stl"))
front_tm.export(os.path.join(ROOT, "models", "talon_sole_v7_front.stl"))
print(f"heel v7: watertight={heel_tm.is_watertight} vol={heel_tm.volume/1000:.1f} cm3")
print(f"front v7: watertight={front_tm.is_watertight} vol={front_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
