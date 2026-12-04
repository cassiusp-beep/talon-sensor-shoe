"""TALON 3D Cage + Pod v9 (90A) + snap lid + PLA tray + M1 cover, derived from talon_cage_pod_3d_v9.py.

v9 changes (docs/talon_v9_visual_diagnosis.md #3, #4, #7; decisions.md 2026-12-03):
- Cage = v8's unified panel: the six tapered spline ribs of talon_v8.py integrated_cage_and_pod (R2->pod_b, R2->pod_m,
  M1->pod_m, M1->pod_f, B1->pod_f, cross rib), closed with v8's buffer(5).buffer(-5) into one panel with windows,
  then wrapped onto the v9 upper's real outer surface (3 mm thick). v7's ribs were placed from the sole edge and
  stood off the upper as round tubes. No accordion relief (Cassius).
- Pod: v7 internals, lid seat, USB, retention band and pegs unchanged. A seat skirt now runs down to the upper/tongue
  so the pod's toe end no longer floats 7-13 mm above it. The lid gets a low dome so the pod has no flat roof.
- M1 wire cover: a curved strip lying flush in a recess along the medial M1 rib (not a standing plank) (Cassius).
- Open (not changed here, for reviewers): the pod's heel end overlaps the tongue 1-7 mm at x 120-160, inherited from
  the decided seat height.

Usage: .venv/bin/python scripts/talon_cage_pod_3d_v9.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from matplotlib.path import Path
from scipy import ndimage
from skimage.measure import marching_cubes
import trimesh
import manifold3d as mf
import build123d as bd

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T, E = PJ["shoe"], PJ["shoe"]["talon"], PJ["electronics"]
OL = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s1.06.json")))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.45
f32 = np.float32

L = OL["length"]
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]
SPRING, SPRING_X = P["toe_spring_assumed"], P["ball_x"] + 5
INSERT_T = P["insole_t_assumed"]
PIN_L, PIN_W, PIN_H = P["pod_inside"]
PIN_H_CAV = PIN_H + 2.2  # 27.2 mm so full 25.0 mm remains under 2.2 mm lid plug
WALL = T["pod_wall_assumed"]
PCX = T["pod_center_x_assumed"]
USB_W, USB_H = E["usb_c_opening"]
PEG_XS = P["peg_xs_assumed"]
PEG_Y_INSET = P["peg_y_inset_assumed"]

LID_LIP_L, LID_LIP_W = PIN_L + 2.0, PIN_W + 2.0
assert LID_LIP_L > PIN_L and LID_LIP_W > PIN_W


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
                "volume_mm3": round(float(component.volume), 6),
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


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def z_foot(x):
    return H_HEEL - (H_HEEL - H_FORE) * sstep(55.0, 175.0, x) + SPRING * sstep(SPRING_X, L, x) ** 1.4


def z_top(x):
    return (
        z_foot(x)
        + 3.0
        + T["heel_climb_assumed"] * (1.0 - sstep(4.0, 66.0, x))
        + T["toe_climb_assumed"] * sstep(228.0, 264.0, x)
    )


DX, DH = np.array(T["dorsum_h_assumed"]).T


def z_dorsum(x):
    return z_foot(x) + INSERT_T + np.interp(x, DX, DH, left=DH[0], right=DH[-1]) + 2.0


# Use sole_plan edge so peg Y matches talon_sole_3d_v9.py exactly!
foot_poly = Polygon(OL["points"])
sole_plan = foot_poly.buffer(T["bulge"], 64)
ARCH = T["arch_x_assumed"]
wmid, whalf = 0.5 * (ARCH[0] + ARCH[1]), 0.5 * (ARCH[1] - ARCH[0])
sole_plan = Polygon([
    (x, y - np.sign(y) * (T["waist_pinch_med_assumed"] if y > 0 else T["waist_pinch_lat_assumed"]) * np.exp(-((x - wmid) / (whalf * 0.75)) ** 2))
    for x, y in np.array(sole_plan.exterior.coords)
]).union(foot_poly.buffer(1.0)).buffer(2.0).buffer(-2.0)

X_PROF = np.arange(0, L + 1, 1.0)
Y_LAT = np.zeros_like(X_PROF)
Y_MED = np.zeros_like(X_PROF)
for i, xv in enumerate(X_PROF):
    ys_ = [p[1] for p in sole_plan.exterior.coords if abs(p[0] - xv) < 6.0]
    if ys_:
        Y_LAT[i], Y_MED[i] = min(ys_), max(ys_)
    elif i > 0:
        Y_LAT[i], Y_MED[i] = Y_LAT[i - 1], Y_MED[i - 1]


def y_edge(xv, side):
    arr = Y_MED if side > 0 else Y_LAT
    return float(np.interp(xv, X_PROF, arr))


def qbez3(p0, p1, p2, n=32):
    t = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


def ribbon_chain_sdf(px, py, pz, pts, w0, w1, th0, th1):
    d = np.full(px.shape, 1e3, f32)
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        t_seg, t_next = i / n, (i + 1) / n
        ba = b - a
        ba2 = float(np.dot(ba, ba)) + 1e-9
        t = np.clip(((px - a[0]) * ba[0] + (py - a[1]) * ba[1] + (pz - a[2]) * ba[2]) / ba2, 0.0, 1.0)
        tt = t_seg + (t_next - t_seg) * t
        w = (w0 + (w1 - w0) * tt) * 0.5
        th = (th0 + (th1 - th0) * tt) * 0.5
        dx = px - a[0] - t * ba[0]
        dy = py - a[1] - t * ba[1]
        dz = pz - a[2] - t * ba[2]
        dist = np.sqrt((dx / w) ** 2 + (dy / th) ** 2 + (dz / w) ** 2) - 1.0
        d = np.minimum(d, dist * th)
    return d


X0, X1 = PCX - PIN_L * 0.5, PCX + PIN_L * 0.5
pod_tilt_rad = np.arctan2(z_dorsum(X1) - z_dorsum(X0), X1 - X0)
pod_base_z = float(z_dorsum(PCX) + 1.5)
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)

# ---------- v9 outer surface of the upper (front + rear + tongue), from the built v9 meshes ----------
SV = 0.5
SX0, SY0, SZ0 = 60.0, -62.0, 14.0
SHP = (int(180 / SV), int(124 / SV), int(128 / SV))
_occ = np.zeros(SHP, bool)
for fname in ("talon_upper_v9_front.stl", "talon_upper_v9_rear.stl", "talon_tongue_v9.stl"):
    m_ = trimesh.load(os.path.join(ROOT, "models", fname))
    pts_ = np.vstack([m_.vertices, m_.triangles_center])
    idx_ = np.floor((pts_ - [SX0, SY0, SZ0]) / SV).astype(int)
    ok_ = np.all((idx_ >= 0) & (idx_ < SHP), axis=1)
    _occ[tuple(idx_[ok_].T)] = True
_occ = ndimage.binary_closing(_occ, iterations=4)          # close the 3 mm perforations without shifting the surface
_any_y = _occ.any(axis=1)
_jl = np.where(_any_y, np.argmax(_occ, axis=1), -1)                       # first occupied index from -Y (lateral)
_jm = np.where(_any_y, SHP[1] - 1 - np.argmax(_occ[:, ::-1, :], axis=1), -1)
Y_LAT_S = np.where(_jl >= 0, SY0 + SV * _jl, np.nan)                         # (x, z) -> outer lateral y
Y_MED_S = np.where(_jm >= 0, SY0 + SV * (_jm + 1), np.nan)
_any_z = _occ.any(axis=2)
Z_TOP_S = np.where(_any_z, SZ0 + SV * (SHP[2] - np.argmax(_occ[:, :, ::-1], axis=2)), np.nan)   # (x, y) -> top z
del _occ


def _fill_up(a, toward):
    """above the upper (no surface at that height) the panel runs to the pod side wall: fill NaN upward/downward."""
    a = a.copy()
    for i in range(a.shape[0]):
        ok = ~np.isnan(a[i])
        if not ok.any():
            a[i] = toward
            continue
        first, last = np.argmax(ok), len(ok) - 1 - np.argmax(ok[::-1])
        idx = np.arange(len(ok))
        a[i, first:last + 1] = np.interp(idx[first:last + 1], idx[ok], a[i][ok])   # gaps where holes stayed open
        a[i, :first] = a[i, first]
        top = a[i, last]
        n = len(ok) - 1 - last
        if n > 0:
            a[i, last + 1:] = top + (toward - top) * np.clip(np.arange(1, n + 1) / 16.0, 0, 1)
    a = ndimage.median_filter(a, size=(5, 9), mode="nearest")      # drop see-through-a-hole spikes
    return ndimage.gaussian_filter(a, 1.5, mode="nearest")


POD_SIDE = PIN_W * 0.5 + WALL + 2.0
Y_LAT_S = _fill_up(Y_LAT_S, -POD_SIDE).astype(f32)
Y_MED_S = _fill_up(Y_MED_S, POD_SIDE).astype(f32)
Z_TOP_S = np.where(np.isnan(Z_TOP_S), 500.0, Z_TOP_S).astype(f32)   # no upper below -> no skirt


def _smap(arr, x, other, o0):
    return ndimage.map_coordinates(arr, [np.clip((x - SX0) / SV, 0, arr.shape[0] - 1),
                                         np.clip((other - o0) / SV, 0, arr.shape[1] - 1)], order=1, mode="nearest").astype(f32)


# ---------- v8 panel, in side view (x, z) exactly as talon_v8.py integrated_cage_and_pod ----------
def z_upper_v8(x):          # talon_v8.py z_upper (side-view topline the v8 ribs attach to)
    smooth = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    collar = z_foot(x) + INSERT_T + T["collar_above_insole"]
    dors = z_foot(x) + INSERT_T + np.interp(x, DX, DH, left=DH[0], right=DH[-1]) + 2
    top = collar + (dors - collar) * smooth((x - 40) / 55)
    ends = smooth((x - 2) / 14) * (1 - 0.75 * smooth((x - (L - 22)) / 20))
    return z_top(x) + (top - z_top(x)) * ends


def qbez2(p0, p1, p2, n=24):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


def tapered_spline_rib(pts, w0, w1):
    pl, pr = [], []
    n = len(pts)
    for i in range(n):
        t = i / (n - 1)
        w = (w0 * (1 - t) + w1 * t) / 2.0
        d = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        d = d / (np.linalg.norm(d) + 1e-6)
        nx, nz = -d[1], d[0]
        pl.append((pts[i][0] + nx * w, pts[i][1] + nz * w))
        pr.append((pts[i][0] - nx * w, pts[i][1] - nz * w))
    return Polygon(pl + pr[::-1]).buffer(0.5)


p_r2, p_m1, p_b1 = (84, z_top(84) - 6), (180, z_top(180) - 6), (208, z_top(208) - 6)
pod_b, pod_m, pod_f = (118, z_upper_v8(118) + 3), (144, z_upper_v8(144) + 3), (172, z_upper_v8(172) + 3)
RIBS_2D = [
    tapered_spline_rib(qbez2(p_r2, (90, 62), pod_b), 14.0, 9.0),
    tapered_spline_rib(qbez2(p_r2, (104, 50), pod_m), 11.0, 7.5),
    tapered_spline_rib(qbez2(p_m1, (166, 56), pod_m), 13.0, 8.5),
    tapered_spline_rib(qbez2(p_m1, (175, 44), pod_f), 11.0, 7.5),
    tapered_spline_rib(qbez2(p_b1, (194, 40), pod_f), 9.0, 6.0),
    tapered_spline_rib(qbez2((104, 52), (138, 44), (168, 54)), 8.0, 8.0),
]
# v8 also unions the pod seat/shell before closing; the 3D pod shell is added below, so close the ribs with a pod band
pod_band = Polygon([(X0 - 11, z_upper_v8(X0) - 2), (X1 + 24, z_upper_v8(X1 + 24) - 2),
                    (X1 + 24, z_upper_v8(X1 + 24) + 8), (X0 - 11, z_upper_v8(X0) + 8)])
PANEL_2D = unary_union(RIBS_2D + [pod_band]).buffer(5.0, 32).buffer(-5.0, 32)
# grid SDF of the panel in (x, z)
PX = np.arange(SX0, SX0 + 180, 0.25)
PZ = np.arange(SZ0, SZ0 + 128, 0.25)
_g = np.c_[np.repeat(PX, len(PZ)), np.tile(PZ, len(PX))]
_in = np.zeros(len(_g), bool)
for poly in getattr(PANEL_2D, "geoms", [PANEL_2D]):
    _in |= Path(np.array(poly.exterior.coords)).contains_points(_g)
    for hole in poly.interiors:
        _in &= ~Path(np.array(hole.coords)).contains_points(_g)
_in = _in.reshape(len(PX), len(PZ))
PANEL_SDF = (np.where(_in, -ndimage.distance_transform_edt(_in), ndimage.distance_transform_edt(~_in)) * 0.25).astype(f32)
print(f"v8 panel: area {PANEL_2D.area:.0f} mm2, windows {sum(len(p.interiors) for p in getattr(PANEL_2D, 'geoms', [PANEL_2D]))}")

PANEL_T = 3.0          # panel thickness, outward from the upper's surface
PANEL_GAP = 0.3        # clearance to the upper
M1_T = 7.0             # medial M1 band thickened to carry the 6 x 4 open-top wire groove (as v7)
# medial M1 wire groove centreline in side view: M1 peg -> up the M1 rib -> into the pod cavity side wall
z_port = float(pod_base_z + WALL + 8.5 + (152.0 - PCX) * np.tan(pod_tilt_rad))
GROOVE_2D = LineString(qbez2((180.0, z_top(180) + 4.0), (168.0, 52.0), (152.0, z_port), 32))
import shapely
_ing = shapely.distance(GROOVE_2D, shapely.points(_g)).reshape(len(PX), len(PZ)).astype(f32)
GROOVE_D = _ing                                         # distance to the groove centreline in (x, z)


def _pmap(arr, x, z):
    return ndimage.map_coordinates(arr, [np.clip((x - PX[0]) / 0.25, 0, len(PX) - 1),
                                         np.clip((z - PZ[0]) / 0.25, 0, len(PZ) - 1)], order=1, mode="nearest").astype(f32)


xs = np.arange(72.0, 218.0, R, dtype=f32)
ys = np.arange(-56.0, 56.0, R, dtype=f32)
zs = np.arange(18.0, 138.0, R, dtype=f32)


def eval_cage_pod(xc):
    x = xc[:, None, None]
    y = ys[None, :, None]
    z = zs[None, None, :]

    dx = x - pod_org[0]
    dz = z - pod_org[2]
    ct, st = np.cos(pod_tilt_rad), np.sin(pod_tilt_rad)
    lx = dx * ct + dz * st
    lz = -dx * st + dz * ct
    ly = y

    t_x = np.clip((lx + 38.0) / 80.0, 0.0, 1.0)
    env_h = (WALL + PIN_H_CAV + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.42
    env_w = (PIN_W * 0.5 + WALL + 5.0) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.38
    teardrop_env = smax(
        smax(lx - 42.0, -38.0 - lx, 5.0),
        smax(np.abs(ly) - np.maximum(env_w, 5.0), smax(-lz, lz - np.maximum(env_h, 4.0), 5.0), 5.0),
        5.0,
    )
    cav_wall = smax(
        smax(np.abs(lx) - (PIN_L * 0.5 + WALL + 1.2), np.abs(ly) - (PIN_W * 0.5 + WALL + 1.2), 7.0),
        smax(-lz, lz - (WALL + PIN_H_CAV + 1.5), 11.0),
        11.0,
    )
    pod_shell = smin(teardrop_env, cav_wall, 7.0)      # v9: rounder crest (v7 used 7/4 mm and read as a box)

    # External lateral-angled USB-C strain-relief hood at rear (-lx)
    hood = smax(
        smax(lx - (-PIN_L * 0.5 + 1.0), (-PIN_L * 0.5 - 10.0) - lx, 3.0),
        smax(np.abs(ly - (-3.0)) - 9.5, smax(12.0 - lz, lz - (WALL + PIN_H_CAV + 1.0), 3.0), 3.0),
        3.0,
    )
    pod_shell = smin(pod_shell, hood, 2.5)

    # 6A: Top 90A retention band overlaps the pod roof at the front edge of the lid.
    ret_band = smax(
        smax(np.abs(lx - 21.0) - 3.5, np.abs(ly) - (PIN_W * 0.5 + 3.0), 1.5),
        smax((WALL + PIN_H_CAV + 0.3) - lz, lz - (WALL + PIN_H_CAV + 3.6), 1.0),
        1.0,
    )
    pod_shell = smin(pod_shell, ret_band, 1.2)

    # v8 panel wrapped onto the upper (both sides), M1 band thickened on the medial side
    xb = np.broadcast_to(x, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    zb = np.broadcast_to(z, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    p2 = _pmap(PANEL_SDF, xb, zb)[:, None, :]
    gd = _pmap(GROOVE_D, xb, zb)[:, None, :]
    yl = _smap(Y_LAT_S, xb, zb, SZ0)[:, None, :]
    ym = _smap(Y_MED_S, xb, zb, SZ0)[:, None, :]
    th_m = PANEL_T + (M1_T - PANEL_T) * (1.0 - sstep(5.0, 8.0, gd))
    lat_sheet = np.abs(y - (yl - PANEL_GAP - PANEL_T * 0.5)) - PANEL_T * 0.5
    med_sheet = np.abs(y - (ym + PANEL_GAP + th_m * 0.5)) - th_m * 0.5
    sheet = np.where(y < 0, lat_sheet, med_sheet)
    panel = smax(p2, sheet, 0.8)
    panel = smax(panel, (np.asarray(z_top(x), f32) + 0.3) - z, 0.6)      # never into the sole rim
    # root pads: panel foot -> peg pin at R2, M1, B1
    for rx in PEG_XS:
        for side in (-1, 1):
            ry = y_edge(rx, side) - side * PEG_Y_INSET
            rz = float(z_top(rx))
            pad = smax(np.sqrt((x - rx) ** 2 / 2.2 + (y - ry) ** 2) - 4.5, smax((rz + 0.3) - z, z - (rz + 9.0), 1.0), 1.0)
            panel = smin(panel, pad, 2.0)

    # pod seat skirt: fill from the upper/tongue top (+0.3) up to the pod's underside, inside the pod footprint
    xy_top = ndimage.map_coordinates(Z_TOP_S, [np.clip((np.broadcast_to(x, (x.shape[0], y.shape[1], 1))[:, :, 0] - SX0) / SV, 0, Z_TOP_S.shape[0] - 1),
                                               np.clip((np.broadcast_to(y, (x.shape[0], y.shape[1], 1))[:, :, 0] - SY0) / SV, 0, Z_TOP_S.shape[1] - 1)],
                                     order=1, mode="nearest").astype(f32)[:, :, None]
    foot = smax(smax(lx - 40.0, 8.0 - lx, 4.0), np.abs(ly) - np.maximum(env_w, 5.0) + 1.0, 4.0)   # toe end only (the 7-13 mm gap)
    skirt = smax(foot, smax((xy_top + 0.3) - z, lz - 3.0, 2.0), 2.0)
    unified = smin(smin(pod_shell, panel, 8.0), skirt, 4.0)   # v9: pod grows out of the cage panel (v8: no seam)

    # Aligned 95A<->90A snap-peg pins at R2=84, M1=180, B1=208 (y_edge - side*4.5)
    for rx in PEG_XS:
        for side in (-1, 1):
            ry = y_edge(rx, side) - side * PEG_Y_INSET
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((rz - 3.5) - z, z - (rz + 1.0)))
            unified = np.minimum(unified, pin)

    inside = np.maximum(
        np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
        np.maximum(WALL - lz, lz - (WALL + PIN_H_CAV - 2.2)),
    )
    lid_plug_open = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
        (WALL + PIN_H_CAV - 2.2) - lz,
    )
    lid_lip_seat = np.maximum(
        np.maximum(np.abs(lx) - (LID_LIP_L * 0.5 + 0.2), np.abs(ly) - (LID_LIP_W * 0.5 + 0.2)),
        (WALL + PIN_H_CAV) - lz,
    )
    usb_cz = WALL + 15.2
    t_uh = np.clip((-PIN_L * 0.5 - lx) / 10.0, 0.0, 1.0)
    usb_y = -4.0 * t_uh
    usb_cut = np.maximum(
        np.maximum(lx - (-PIN_L * 0.5 + 1.5), np.abs(ly - usb_y) - USB_W * 0.5),
        (usb_cz - USB_H * 0.5) - lz,
    )
    # Open-top 6 x 4 mm wire groove along the medial M1 band + a 1.2 mm recess for the flush cover strip
    outer_m = ym + PANEL_GAP + th_m
    groove = smax(gd - 3.0, smax((outer_m - 4.0) - y, (z_top(PEG_XS[1]) + 4.0) - z, 0.5), 0.5)
    recess = smax(gd - 4.2, (outer_m - 1.2) - y, 0.4)
    wire_groove = np.where(y > 0, np.minimum(groove, recess), 1e3)
    wire_port = np.maximum(
        np.sqrt((ly - 12.0) ** 2 + (lz - (WALL + 8.5)) ** 2) - 3.8,
        np.maximum((PIN_L * 0.5 - 2.0) - lx, lx - (PIN_L * 0.5 + 10.0)),
    )

    cuts = np.minimum(
        np.minimum(inside, np.minimum(lid_plug_open, lid_lip_seat)),
        np.minimum(usb_cut, np.minimum(wire_groove, wire_port)),
    )
    return np.maximum(unified, -cuts)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_cage_pod(xs[i:i + CH])
print(f"Cage+Pod v9 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 1e-3, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=6)
cage_tm = require_single_component(cage_tm, "cage/pod v9")
if cage_tm.volume < 0:
    cage_tm.invert()


def _to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


# v9: the pod seat and panel rest ON the tongue/upper; subtract them so no part prints into another (interference check)
_cage_mf = _to_mf(cage_tm)
for _fn in ("talon_tongue_v9.stl", "talon_upper_v9_front.stl", "talon_upper_v9_rear.stl"):
    _other = _to_mf(trimesh.load(os.path.join(ROOT, "models", _fn), force="mesh"))
    if "upper" in _fn:  # below z 42 the root pads pass through the upper wall to the sole pegs (OPEN: needs upper slots)
        _other = _other ^ mf.Manifold.cube([400.0, 200.0, 200.0]).translate([-50.0, -100.0, 42.0])
    _cage_mf = _cage_mf - _other
_m = _cage_mf.to_mesh()
cage_tm = require_single_component(trimesh.Trimesh(_m.vert_properties[:, :3], _m.tri_verts, process=True), "cage/pod v9 (seated)")

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v9.stl"))
print(f"cage+pod v9: watertight={cage_tm.is_watertight} components=1 vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# ---------- build123d Domed Teardrop Snap Lid + Widened 36.0 mm PLA Tray ----------
with bd.BuildPart() as lid_bp:
    bd.Box(PIN_L - 3.4, PIN_W - 3.4, 2.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    with bd.Locations((0, 0, 2.2)):
        bd.Box(LID_LIP_L, LID_LIP_W, 2.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bd.fillet(lid_bp.edges().filter_by(bd.Axis.Z), radius=6.0)
    bd.fillet(lid_bp.faces().sort_by(bd.Axis.Z)[-1].edges(), radius=2.0)
    for sx in (-12.0, 12.0):
        for sy in (-(PIN_W - 3.4) * 0.5, (PIN_W - 3.4) * 0.5):
            with bd.Locations((sx, sy, 0.8)):
                bd.Sphere(0.85)
    with bd.Locations((-(LID_LIP_L * 0.5 - 3.0), 0.0, 0)):
        bd.Box(12.0, USB_W + 1.0, 6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

lid_stl = os.path.join(ROOT, "models", "talon_pod_lid_v9.stl")
bd.export_stl(lid_bp.part, lid_stl)
lid_m = trimesh.load(lid_stl, force="mesh")
mm = mf.Mesh(np.asarray(lid_m.vertices, np.float32), np.asarray(lid_m.faces, np.uint32))
mm.merge()
lid_manifold = mf.Manifold(mm)
# v9: low 4 mm dome on the lid (fused with manifold3d) so the pod has no flat roof; USB notch end kept clear
# kept to lid x -16..16: clear of the 6A retention band (lid x 17.5-24.5) and the USB notch (lid x -29..-17)
_dome = mf.Manifold.sphere(1.0, 96).scale([16.0, LID_LIP_W * 0.5 - 3.0, 4.0]).translate([0.0, 0.0, 4.3])
_cap = mf.Manifold.cube([32.0, LID_LIP_W, 5.0], center=False).translate([-16.0, -LID_LIP_W * 0.5, 4.3])
lid_manifold = lid_manifold + (_dome ^ _cap)
lid_mesh = lid_manifold.to_mesh()
lid_clean = trimesh.Trimesh(np.array(lid_mesh.vert_properties)[:, :3], np.array(lid_mesh.tri_verts), process=True)
lid_clean = require_single_component(lid_clean, "pod lid v9")
lid_clean.export(lid_stl)
print(f"pod lid v9: watertight={lid_clean.is_watertight} components=1 vol={lid_clean.volume/1000:.2f} cm3")

T_mat = np.eye(4)
T_mat[:3, :3] = np.array([
    [np.cos(pod_tilt_rad), 0, -np.sin(pod_tilt_rad)],
    [0, 1, 0],
    [np.sin(pod_tilt_rad), 0, np.cos(pod_tilt_rad)],
])
T_mat[:3, 3] = pod_org + T_mat[:3, :3] @ np.array([0.0, 0.0, WALL + PIN_H_CAV - 2.2])
lid_placed = lid_clean.copy()
lid_placed.apply_transform(T_mat)
lid_placed.export(os.path.join(ROOT, "models", "talon_pod_lid_v9_placed.stl"))

# Widened 36.0 mm rail-to-rail PLA tray (38.4 mm outer <= 39.0 mm inside)
with bd.BuildPart() as tray_bp:
    bd.Box(PIN_L - 1.0, 38.4, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for sy in (-18.6, 18.6):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 3.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
tray_stl = os.path.join(ROOT, "models", "talon_pod_tray_v9.stl")
bd.export_stl(tray_bp.part, tray_stl)
tray_check = require_single_component(trimesh.load(tray_stl, force="mesh"), "pod tray v9")
print(f"pod tray v9: watertight={tray_check.is_watertight} components=1 vol={tray_check.volume/1000:.2f} cm3 ({time.time() - T0:.1f}s)")

# ---------- M1 cover v9: a curved 8.0 x 1.1 mm strip lying flush in the 8.4 x 1.2 mm recess ----------
cx_ = np.arange(140.0, 196.0, R, dtype=f32)
cy_ = np.arange(10.0, 60.0, R, dtype=f32)
cz_ = np.arange(18.0, 110.0, R, dtype=f32)
Fc = np.empty((len(cx_), len(cy_), len(cz_)), f32)
for i in range(0, len(cx_), 20):
    xc = cx_[i:i + 20]
    x = xc[:, None, None]; y = cy_[None, :, None]; z = cz_[None, None, :]
    xb = np.broadcast_to(x, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    zb = np.broadcast_to(z, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    gd = _pmap(GROOVE_D, xb, zb)[:, None, :]
    ym = _smap(Y_MED_S, xb, zb, SZ0)[:, None, :]
    outer_m = ym + PANEL_GAP + M1_T
    strip = smax(gd - 4.0, smax((outer_m - 1.15) - y, y - (outer_m - 0.05), 0.3), 0.3)
    strip = smax(strip, (z_top(PEG_XS[1]) + 5.0) - z, 0.5)
    strip = smax(strip, z - (z_port - 2.0), 0.5)
    Fc[i:i + 20] = strip
Fc[0], Fc[-1], Fc[:, 0], Fc[:, -1], Fc[:, :, 0], Fc[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(Fc, 1e-3, spacing=(R, R, R))
v += [cx_[0], cy_[0], cz_[0]]
cover_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
cover_tm = require_single_component(cover_tm, "M1 cover v9")
if cover_tm.volume < 0:
    cover_tm.invert()
cover_tm.export(os.path.join(ROOT, "models", "talon_m1_cover_v9.stl"))
print(f"M1 cover v9: watertight={cover_tm.is_watertight} components=1 vol={cover_tm.volume/1000:.2f} cm3")
