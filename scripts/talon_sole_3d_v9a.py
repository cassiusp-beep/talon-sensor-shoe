"""TALON 3D Sole v9 (95A), derived from talon_sole_3d_v9.py.

v9 changes (docs/talon_v7_visual_diagnosis.md #2, #6, #9; decisions.md):
- Scales = the approved v8 tables: one tapered teardrop per params.json shoe.talon.side_big row (head x/z, length, width,
  tilt; tails to the heel) plus side_fill on the lateral side; medial uses v8's subset scaled x0.9 (talon_v8.py
  scales_for). Outward reach = half the plan width (plan_lat / plan_med). Replaces v7's procedural end-only lobes,
  which left the midfoot bare.
- Recessed ellipse cells (side_cells + v8's extra cells, up to 32 per side, same 2D filter as talon_v8.py: inside the
  sole silhouette, clear of scales and the window).
- Arch values from params: medial clearance arch_clear_assumed (12, decision "~12 mm"), lateral lift
  lateral_arch_lift_assumed (2), window top window_medial.top_z_assumed (13) with v8's rim. v7's 14.5 was unapproved.
  The ToF pocket reads the same window top, so it still opens into the window.
- Cavities, pegs, knobs and split unchanged from v7.

Usage: .venv/bin/python scripts/talon_sole_3d_v9.py [voxel_mm]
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
CLEAR = T["arch_clear_assumed"]
LAT_LIFT = T["lateral_arch_lift_assumed"]
WIN_TOP = T["window_medial"]["top_z_assumed"]
WM = T["window_medial"]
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


# ---- v8 scale + cell tables (params.json shoe.talon; talon_v8.py scales_for / cell filter) ----
def _teardrop2d(x, z, length, width, ang):
    head = Point(0, 0).buffer(width / 2, 48)
    tail = Point(-(length - width / 2 - width * 0.12), 0).buffer(width * 0.12, 16)
    hull = unary_union([head, tail]).convex_hull
    c, s_ = np.cos(np.radians(ang)), np.sin(np.radians(ang))
    return Polygon([(x + px * c - pz * s_, z + px * s_ + pz * c) for px, pz in np.array(hull.exterior.coords)])


def _plan_width(table, name):
    tag = name.split()[0]
    alias = {"T2": "T1", "H2": "heel", "H3": "heel"}
    keys = {r[0].split()[0]: r[2] for r in table}
    return keys.get(tag, keys.get(alias.get(tag, ""), None))


SCALES_LAT, SCALES_MED, POLY_LAT, POLY_MED = [], [], [], []
for r in T["side_big"]:
    name, hx, hz, ln, wd, tilt = r[:6]
    pw = _plan_width(T["plan_lat"], name) or wd
    SCALES_LAT.append((hx, hz, ln, wd, tilt, 0.6 * pw))   # v9a: prouder
    POLY_LAT.append(_teardrop2d(hx, hz, ln, wd, tilt))
    if name[:2] in ("T1", "T2", "B1", "R1", "H1", "H2", "H3"):
        pwm = _plan_width(T["plan_med"], name) or 0.9 * pw
        SCALES_MED.append((hx, hz, ln * 0.9, wd * 0.9, tilt, 0.6 * pwm))
        POLY_MED.append(_teardrop2d(hx, hz, ln * 0.9, wd * 0.9, tilt))
for r in T["side_fill"]:   # v9a (Cassius 2026-12-03: fewer, crisp teardrops): fillers no longer built; kept for the cell filter
    _, hx, hz, ln, wd, tilt = r[:6]
    POLY_LAT.append(_teardrop2d(hx, hz, ln, wd, tilt))

V8_EXTRA_CELLS = [  # talon_v8.py:286-296 (hard-coded there; ported verbatim)
    (92, 23.0, 7.2, 2.8, -6), (102, 25.5, 6.8, 2.7, -3), (112, 26.8, 6.4, 2.6, 0),
    (124, 27.0, 6.2, 2.5, 2), (138, 26.8, 6.2, 2.5, 0), (152, 26.4, 6.5, 2.6, -2),
    (164, 25.6, 6.8, 2.7, -4), (176, 23.8, 6.2, 2.5, -5), (186, 21.8, 5.2, 2.2, -5),
    (82, 24.5, 5.6, 2.4, -8), (72, 26.2, 5.2, 2.2, -10), (50, 27.5, 4.8, 2.0, -8),
    (38, 30.0, 5.0, 2.1, -12), (44, 31.8, 4.6, 2.0, -10), (58, 29.8, 5.2, 2.2, -8),
    (65, 23.2, 5.4, 2.2, -6), (78, 21.0, 5.5, 2.3, -4), (195, 23.2, 5.0, 2.1, -6),
    (204, 24.8, 4.8, 2.0, -7), (214, 25.8, 4.6, 2.0, -8), (224, 26.5, 4.5, 1.9, -10),
    (234, 28.0, 4.4, 1.9, -12), (242, 29.5, 4.2, 1.8, -14), (130, 23.5, 5.8, 2.3, 1),
]


def _side_body2d(medial):
    xs_ = np.linspace(8, L - 8, 300)
    lift = (lambda xv: arch_lift(xv, CLEAR)) if medial else (lambda xv: arch_lift(xv, LAT_LIFT))
    top = [(xv, z_top(xv)) for xv in xs_]
    bot = [(xv, z_bottom(xv) + lift(xv)) for xv in xs_[::-1]]
    return Polygon(top + bot)


def _cells(polys, medial):
    body2d = _side_body2d(medial).buffer(-1.0)
    taken = unary_union(polys).buffer(0.6)
    avoid = box(WM["x"][0], 0, WM["x"][1], WIN_TOP + 2.6) if medial else Point(-99, -99).buffer(0.1)
    out = []
    for (cx, cz, a, b, t) in list(T["side_cells"]) + V8_EXTRA_CELLS:
        if len(out) >= 32:
            break
        a2, b2 = max(a, 4.2) / 2, max(b, 1.8) / 2
        e = Polygon([(cx + a2 * np.cos(q) * np.cos(np.radians(t)) - b2 * np.sin(q) * np.sin(np.radians(t)),
                      cz + a2 * np.cos(q) * np.sin(np.radians(t)) + b2 * np.sin(q) * np.cos(np.radians(t)))
                     for q in np.linspace(0, 2 * np.pi, 40)])
        if body2d.contains(e) and not e.intersects(taken) and not e.intersects(avoid):
            out.append((cx, cz, a2, b2, t))
    return out


CELLS_LAT, CELLS_MED = _cells(POLY_LAT, False), _cells(POLY_MED, True)
print(f"v8 tables: scales lat {len(SCALES_LAT)} med {len(SCALES_MED)}; cells lat {len(CELLS_LAT)} med {len(CELLS_MED)}")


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
    zb_eff = zb + (arch_lift(x, LAT_LIFT) * (1.0 - med_frac) + arch_lift(x, CLEAR) * med_frac).astype(f32)

    rim_blend = sstep(-10.0, 2.0, d_foot)
    z_upper_surf = zf + (zt - zf) * rim_blend

    h_frac = np.clip((z - zb_eff) / np.maximum(zt - zb_eff, 8.0), 0.0, 1.0)
    side_bulge = 4.8 * np.maximum(np.sin(np.pi * h_frac), 0.0) ** 0.75
    body = smax(smax(d_sole - side_bulge, zb_eff - z, 3.8), z - z_upper_surf, 3.2)

    n_out = d_sole - side_bulge                       # outward distance from the body wall (plan)
    yc = np.interp(x, X_PROF, 0.5 * (np.nan_to_num(Y_MED) + np.nan_to_num(Y_LAT))).astype(f32)
    lat = (y < yc)

    # Medial arch window: v8 top (window_medial.top_z_assumed) + v8's rim (a 2.6 mm band standing 1.2 mm proud)
    wx0, wx1 = WM["x"]
    wt = np.clip((x - wx0) / (wx1 - wx0), 0.0, 1.0)
    w_top = zb + WIN_TOP * np.maximum(np.sin(np.pi * wt), 0.0) ** 0.55
    w2d = smax(smax(wx0 - x, x - wx1, 3.5), z - w_top, 3.5)
    w_box = smax(w2d, -2.0 - y, 3.0)
    rim = smax(smax(np.abs(w2d - 1.3) - 1.3, n_out - 1.2, 0.6), -n_out - 3.0, 0.6)
    rim = np.where(lat, 1e3, smax(rim, zb_eff + 0.4 - z, 0.6))
    body = smin(body, rim, 0.8)
    body = smax(body, -w_box, 2.5)

    # Recessed ellipse cells (1.4 mm deep), per side, pre-filtered in 2D like talon_v8.py
    for side_is_lat, cells in ((True, CELLS_LAT), (False, CELLS_MED)):
        for (cx, cz, a, b, t) in cells:
            ca, sa = np.cos(np.radians(t)), np.sin(np.radians(t))
            u = (x - cx) * ca + (z - cz) * sa
            v = -(x - cx) * sa + (z - cz) * ca
            ell = (np.sqrt((u / a) ** 2 + (v / b) ** 2) - 1.0) * min(a, b)
            rec = np.maximum(ell, -1.4 - n_out)
            rec = np.where(lat if side_is_lat else ~lat, rec, 1e3)
            body = smax(body, -rec, 0.35)

    # v8 scales: tapered teardrops on the side wall (x, z), half-embedded, reaching half their plan width outward
    scales = np.full(body.shape, 1e3, f32)
    for side_is_lat, rows in ((True, SCALES_LAT), (False, SCALES_MED)):
        mask = lat if side_is_lat else ~lat
        for (hx, hz, ln, wd, tilt, reach) in rows:
            r_h, r_t = wd * 0.5, wd * 0.28                 # blunt teardrop tails (v8), not points
            lt = max(ln - r_h - r_t, 1.0)
            tx_, tz_ = hx - lt * np.cos(np.radians(tilt)), hz - lt * np.sin(np.radians(tilt))
            sw = r_h / reach                                # squash the outward axis to the plan reach
            d = roundcone(x, z, n_out * sw, (hx, hz, 0.05 * r_h * sw), (tx_, tz_, -0.9 * r_t), r_h, r_t) / max(sw, 1.0)
            scales = np.minimum(scales, np.where(mask, d, 1e3))
    scales = smax(scales, (zb_eff + 0.6) - z, 1.0)          # never below the (arch-lifted) underside, as v7 lobes
    scales = smax(scales, z - (zt + 1.0), 4.0)              # no free-standing tails above the sole body (read as horns)
    shape = smin(body, scales, 0.5)                         # v9a: crisp junction (1.2 melted them into blobs)
    return np.maximum(shape, -z)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_outer_sole(xs[i:i + CH])
print(f"Outer Sole v9 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 1e-3, spacing=(R, R, R))  # 1e-3 iso offset: the flat underside lands exactly on grid nodes and made a degenerate strip
del F
v += [xs[0], ys[0], zs[0]]
outer_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(outer_tm, lamb=0.45, nu=-0.48, iterations=6)
outer_tm = require_single_component(outer_tm, "outer sole v9")
if outer_tm.volume < 0:
    outer_tm.invert()


def trimesh_to_manifold(tm):
    mm = mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32))
    mm.merge()
    return mf.Manifold(mm)


def manifold_to_trimesh(m):
    mm = m.to_mesh()
    tm = trimesh.Trimesh(vertices=np.array(mm.vert_properties)[:, :3], faces=np.array(mm.tri_verts), process=True)
    tm = require_single_component(tm, "manifold conversion v9")
    if tm.volume < 0:
        tm.invert()
    return tm


def box_cut(x0, x1, y0, y1, z0, z1):
    return mf.Manifold.cube([x1 - x0, y1 - y0, z1 - z0], center=False).translate([x0, y0, z0])


def cyl_cut(cx, cy, r, z0, z1):
    return mf.Manifold.cylinder(z1 - z0, r, r, 48).translate([cx, cy, z0])


def path_cut(pts_xy, width, z_bot_fn, depth, step=5.0):
    """Extruded polyline channel in manifold3d. v9a: the floor follows z_bot_fn in `step` mm pieces (v9 used one flat
    floor at the route's lowest point, which left 0.78 mm under the main channel over the arch: print-engineer)."""
    line = LineString(pts_xy)
    out = mf.Manifold()
    n = max(int(np.ceil(line.length / step)), 1)
    for k in range(n):
        a, b = line.interpolate(k * line.length / n), line.interpolate((k + 1) * line.length / n)
        seg = LineString([a, b]).buffer(width * 0.5, cap_style=1, join_style=1)
        zmin = min(z_bot_fn(a.x), z_bot_fn(b.x)) - depth
        tm = trimesh.creation.extrude_polygon(seg, height=50.0)
        tm.apply_translation([0, 0, zmin])
        out = out + trimesh_to_manifold(tm)
    return out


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
w_roof_z = float(z_bottom(tx) + WIN_TOP * np.sin(np.pi * (tx - wx0) / (wx1 - wx0)) ** 0.55)
tof_floor = w_roof_z + 2.0
cuts = cuts + box_cut(tx - bw * 0.5, tx + bw * 0.5, ty - bd * 0.5, ty + bd * 0.5, tof_floor, 60.0)
r_top = P["tof_hole_d"] * 0.5
r_bot = r_top + (tof_floor + 1.0) * np.tan(np.radians(P["tof_fov_deg"] * 0.5))
tof_cone_mf = mf.Manifold.cylinder(tof_floor + 2.0, r_bot, r_top, 48).translate([tx, ty, -1.0])
cuts = cuts + tof_cone_mf
tof_route = [(108.0, -10.0), (tx, LANES["tof_y"])]
cuts = cuts + path_cut(tof_route, 6.0, lambda xv: max(float(z_foot(xv)), tof_floor + 4.5), 4.5)   # v9a: floor never below the ToF pocket floor (1.1 mm over the window otherwise)

# 6. main_ch (8 x 6 mm): routed on its own lane at x=140, exiting at M1 (x=180)
med_180 = y_edge(180.0, 1) + 4.0
main_route = [(105.0, -10.0), (124.0, 31.0), (140.0, LANES["main_ch_y"]), (145.0, 33.0), (182.0, med_180)]   # v9a: lane moved out so the medial knob keeps its wall
cuts = cuts + path_cut(main_route, 8.0, z_foot, 6.0)

# 7. Snap-peg sockets at R2=84, M1=180, B1=208 (dia 5.4 mm)
for rx in PEG_XS:
    for side in (-1, 1):
        ry = y_edge(rx, side) - side * PEG_Y_INSET
        pass   # v9a: peg sockets are cut after the insert/upper carve (below)

mf_whole = mf_sole - cuts
# v9a: carve the sole by the insert and the upper so the stack seats without overlap (ergonomics-fit: the rim rose
# 3.5-5 mm into the insert at heel and toe; sole x upper was 2-3 cm3). Run talon_upper_3d_v9a.py first.
for _fn in ("talon_insert_v9a_heel.stl", "talon_insert_v9a_front.stl", "talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl"):
    mf_whole = mf_whole - trimesh_to_manifold(trimesh.load(os.path.join(ROOT, "models", _fn), force="mesh"))
# v9a: peg sockets after the carve, 4.5 mm deep below the carved top (= insert bottom, z_foot); print-engineer measured
# 1.5 mm when they were cut before the carve. Cage pins reach z_foot - 4.0 (talon_cage_pod_3d_v9a.py).
_sock = mf.Manifold()
for rx in PEG_XS:
    for side in (-1, 1):
        ry = y_edge(rx, side) - side * PEG_Y_INSET
        _sock = _sock + cyl_cut(rx, ry, 2.7, float(z_foot(rx)) - 4.5, 60.0)
mf_whole = mf_whole - _sock
whole_tm = manifold_to_trimesh(mf_whole)
whole_tm.export(os.path.join(ROOT, "models", "talon_sole_v9a_whole.stl"))
print(f"whole sole v9a: watertight={whole_tm.is_watertight} vol={whole_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")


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
for inset, side in ((16.0, -1), (22.0, 1)):   # v9a: medial knob moved in to y~15.6 (main channel cut it to 693 mm3 at inset 10)
    ky = y_edge(SPLIT_X, side) - side * inset
    knobs_male = knobs_male + make_knob_prism(SPLIT_X, ky, clearance=0.0)
    knobs_female = knobs_female + make_knob_prism(SPLIT_X, ky, clearance=0.2)

heel_tm = manifold_to_trimesh(mf_whole ^ (box_heel + knobs_male))
front_tm = manifold_to_trimesh(mf_whole ^ (box_front - knobs_female))
heel_tm = require_single_component(heel_tm, "sole heel half v9")
front_tm = require_single_component(front_tm, "sole forefoot half v9")
heel_tm.export(os.path.join(ROOT, "models", "talon_sole_v9a_heel.stl"))
front_tm.export(os.path.join(ROOT, "models", "talon_sole_v9a_front.stl"))
print(f"heel v9a: watertight={heel_tm.is_watertight} vol={heel_tm.volume/1000:.1f} cm3")
print(f"front v9a: watertight={front_tm.is_watertight} vol={front_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
