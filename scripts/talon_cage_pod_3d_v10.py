"""TALON cage v10 (PLA), regenerated from the v9a SDF builder (Cassius 2026-12-04: patched cages "look awful"; "let me
see a version from v8 and v9"; electronics "built into the cage"). Same field, same smoothing, nothing boolean-patched on
the surface. STYLE (argv[1]):
  v9 -> talon_cage_pod_v10b.stl: v9a's open cradle; the snap lips are left out (PLA cannot flex; the board is held by
        cord posts added after meshing).
  v8 -> talon_cage_pod_v10a.stl: v9a's panel + seat with v9's v8-style teardrop crest pod: enclosed 25 mm cavity, lid
        seat, USB-C port at the heel end, wire port at the toe end, elastic retention band (lid from v9, TPU 95A).
Unlike v9a, this script writes ONLY its cage (no slotting of the upper/tongue/inserts, which are printed or cut).
The original v9a docstring follows.
TALON 3D Cage + Pod v9 (90A) + snap lid + PLA tray + M1 cover, derived from talon_cage_pod_3d_v9.py.

v9 changes (docs/talon_v7_visual_diagnosis.md #3, #4, #7; decisions.md 2026-12-03):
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
STYLE = sys.argv[1]
assert STYLE in ("v8", "v9")
R = float(sys.argv[2]) if len(sys.argv) > 2 else 0.45
TAG = {"v8": "v10a", "v9": "v10b"}[STYLE]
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
    # v9a: an enclosed, inward-facing (negative-volume) shell thinner than one voxel is a sealed void sheet from the
    # field, not a part; dropping it fills the void. Reported below; anything else nontrivial still fails the build.
    # v10: the main shell is still inside-out here (inverted after), so same-sign extras are detached SOLID islands.
    # Islands < 100 mm3 are loose (not part of the cage): the 83 mm3 one sits inside the foot space at the lateral B1 root,
    # where the panel sheet follows the pad slot v9a cut into the upper. Dropped and reported; anything bigger still fails.
    voids = [c for c in extras if abs(float(c.volume)) < 100.0]
    # v9a: detached flakes with mean thickness < R/2 (unprintable with a 0.4 mm nozzle) are dropped and reported
    voids += [c for c in extras if float(c.volume) > 0 and 2.0 * float(c.volume) / max(float(c.area), 1e-9) < 0.5 * R
              and float(c.volume) < 1.0]
    for c in voids:
        print(f"{name}: dropped loose island {np.round(c.bounds, 2).tolist()} vol {float(c.volume):.3f} mm3")
    significant = [
        component for component in extras
        if component.area > area_threshold and abs(float(component.volume)) > volume_threshold
        and not any(component is v for v in voids)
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


_HE = json.load(open(os.path.join(ROOT, "references", "v7j", "instep_eff_v9a.json")))   # written by talon_upper_3d_v9a.py


def z_dorsum(x):
    """v9a: the last's instep (H_EFF, v7j-based), same as the upper/tongue builder; was the dorsum table + 2 in v9."""
    return z_foot(x) + INSERT_T + np.interp(x, _HE["x"], _HE["h_above_insert"])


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
pod_base_z = float(z_dorsum(PCX) + 6.0)   # v9a: tongue + clearance; +3.5 left the cradle floor 0.6 mm thick where the tongue cut it (ergonomics-fit)
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)

# ---------- v9 outer surface of the upper (front + rear + tongue), from the built v9 meshes ----------
SV = 0.5
SX0, SY0, SZ0 = 60.0, -62.0, 14.0
SHP = (int(180 / SV), int(124 / SV), int(128 / SV))
_occ = np.zeros(SHP, bool)
for fname in ("talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl", "talon_tongue_v9a.stl"):
    m_ = trimesh.load(os.path.join(ROOT, "models", fname))
    pts_ = np.vstack([m_.vertices, m_.triangles_center])
    idx_ = np.floor((pts_ - [SX0, SY0, SZ0]) / SV).astype(int)
    ok_ = np.all((idx_ >= 0) & (idx_ < SHP), axis=1)
    _occ[tuple(idx_[ok_].T)] = True
_occ = ndimage.binary_closing(_occ, iterations=4)          # close the 3 mm perforations without shifting the surface
# v10: talon_cage_pod_3d_v9a.py later cut slots for its root pads into these upper files (below z 42); read as surface they
# let the pads grow ~25 mm inward into the foot space. Close them in the wall plane only (x, z), so the wall does not move in y.
_kz = int((44.0 - SZ0) / SV)
_occ[:, :, :_kz] = ndimage.binary_closing(_occ[:, :, :_kz], structure=np.ones((31, 1, 31), bool), iterations=1)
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
Y_LAT_S = np.minimum(_fill_up(Y_LAT_S, -POD_SIDE), -22.0).astype(f32)   # v9a: panel stays on the sides (roof reads made slivers)
Y_MED_S = np.maximum(_fill_up(Y_MED_S, POD_SIDE), 22.0).astype(f32)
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

CRADLE_H = 11.5        # v9a exposed cradle: tray 1.6 + breadboard 8.5 = 10.1, + 0.2 gap + 1.2 mm snap lip     # v9a crest half-width, height, tail start/end (pod frame)
CR_XR = -(PIN_L * 0.5 + WALL + 3.0)                     # heel-side end
LZ_SEAT = WALL + PIN_H_CAV - 2.2                         # lid plug bottom (27.5)
LZ_LIP0 = WALL + PIN_H_CAV                               # lid lip bottom (29.7)
LZ_LIP1 = LZ_LIP0 + 2.4 + 0.3                            # lid lip top + 0.3 clearance
RIM = 1.5                                                # undercut rim over the lid lip (retention)
PANEL_T = 3.0          # panel thickness, outward from the upper's surface
PANEL_GAP = 0.3        # clearance to the upper
M1_T = 8.0             # medial M1 band thickened to carry the 6 x 4 open-top wire groove (as v7)
# medial M1 wire groove centreline in side view: M1 peg -> up the M1 rib -> into the pod cavity side wall
z_port = float(pod_base_z + WALL + 8.5 + (152.0 - PCX) * np.tan(pod_tilt_rad))
GROOVE_2D = LineString(qbez2((180.0, z_top(180) - 2.0), (168.0, 52.0), (152.0, z_port), 32))
import shapely
_ing = shapely.distance(GROOVE_2D, shapely.points(_g)).reshape(len(PX), len(PZ)).astype(f32)
GROOVE_D = _ing                                         # distance to the groove centreline in (x, z)


def _pmap(arr, x, z):
    return ndimage.map_coordinates(arr, [np.clip((x - PX[0]) / 0.25, 0, len(PX) - 1),
                                         np.clip((z - PZ[0]) / 0.25, 0, len(PZ) - 1)], order=1, mode="nearest").astype(f32)


xs = np.arange(72.113, 218.0, R, dtype=f32)   # v9a: grid offset by a voxel fraction so flat map steps never sit on
ys = np.arange(-56.071, 56.0, R, dtype=f32)   # grid nodes (v9a's first run made 2 flat 0.3 mm3 void sheets at z = 18 + 0.45k)
zs = np.arange(12.137, 150.0, R, dtype=f32)   # v9a: down to 12 for the longer peg pins (bottom z 16)


def rrect(u, v, hx, hy, r):
    qx, qy = np.abs(u) - hx + r, np.abs(v) - hy + r
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r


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

    # v9a (Cassius 2026-12-04): electronics EXPOSED - a low open cradle, no lid, no crest. Rounded rim, soft outer edge.
    by = PIN_W * 0.5 + WALL                                    # used by the seat skirt
    body = smax(rrect(lx, ly, PIN_L * 0.5 + WALL, PIN_W * 0.5 + WALL, 12.0),
                smax(-lz - 1.0, lz - (WALL + CRADLE_H), 3.0), 3.0)
    # v8 teardrop plan (Cassius 2026-12-04: low, rounded, follows v8): a tail toward the toe, narrowing and falling to 0
    tt = np.clip((lx - PIN_L * 0.5) / 22.0, 0.0, 1.0)
    tail = smax(smax(lx - (PIN_L * 0.5 + 22.0), (PIN_L * 0.5 - 6.0) - lx, 6.0),
                smax(np.abs(ly) - (PIN_W * 0.5 + WALL) * (1.0 - 0.75 * tt),
                     smax(-lz - 1.0, lz - (WALL + CRADLE_H) * (1.0 - tt), 3.0), 4.0), 4.0)
    pod_shell = smin(body, tail, 6.0)
    if STYLE == "v8":   # v10a: v9 builder's crest (v8 sheet teardrop), unchanged
        t_x = np.clip((lx + 38.0) / 80.0, 0.0, 1.0)
        env_h = (WALL + PIN_H_CAV + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.42
        env_w = (PIN_W * 0.5 + WALL + 5.0) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.38
        teardrop_env = smax(smax(lx - 42.0, -38.0 - lx, 5.0),
                            smax(np.abs(ly) - np.maximum(env_w, 5.0), smax(-lz, lz - np.maximum(env_h, 4.0), 5.0), 5.0), 5.0)
        cav_wall = smax(smax(np.abs(lx) - (PIN_L * 0.5 + WALL + 1.2), np.abs(ly) - (PIN_W * 0.5 + WALL + 1.2), 7.0),
                        smax(-lz, lz - (WALL + PIN_H_CAV + 1.5), 11.0), 11.0)
        pod_shell = smin(teardrop_env, cav_wall, 7.0)
        ret_band = smax(smax(np.abs(lx - 21.0) - 3.5, np.abs(ly) - (PIN_W * 0.5 + 3.0), 1.5),
                        smax((WALL + PIN_H_CAV + 0.3) - lz, lz - (WALL + PIN_H_CAV + 3.6), 1.0), 1.0)
        pod_shell = smin(pod_shell, ret_band, 1.2)

    # External lateral-angled USB-C strain-relief hood at rear (-lx)
    hood = smax(
        smax(lx - (-PIN_L * 0.5 + 1.0), (-PIN_L * 0.5 - 10.0) - lx, 3.0),
        smax(np.abs(ly - (-3.0)) - 9.5, smax(12.0 - lz, lz - (WALL + PIN_H_CAV + 1.0), 3.0), 3.0),
        3.0,
    )
    # v9a: no USB hood (port is open above the rim)

    # v9a: the 6A band was cut away by the lip seat (electronics-integration); the lid is now held by a 1.5 mm undercut rim

    # v8 panel wrapped onto the upper (both sides), M1 band thickened on the medial side
    xb = np.broadcast_to(x, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    zb = np.broadcast_to(z, (x.shape[0], 1, z.shape[2]))[:, 0, :]
    p2 = _pmap(PANEL_SDF, xb, zb)[:, None, :]
    # v9a: v8 draws the panel rising into the pod; the instep is now higher than v8's, so bridge the panel top up to
    # the pod base along the pod's length (one form, no seam)
    p2 = smin(p2, smax(smax(np.abs(x - (PCX + 2.0)) - 20.0, (pod_base_z - 18.0) - z, 10.0), z - (pod_base_z + 4.0), 6.0), 6.0)   # ends inside the crest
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
            pad = smax(pad, np.where(y < 0, y - (yl + 2.9), (ym - 2.9) - y), 0.5)   # v9a: stop 0.5 mm outside the foot space
            panel = smin(panel, pad, 2.0)

    # pod seat skirt: fill from the upper/tongue top (+0.3) up to the pod's underside, inside the pod footprint
    xy_top = ndimage.map_coordinates(Z_TOP_S, [np.clip((np.broadcast_to(x, (x.shape[0], y.shape[1], 1))[:, :, 0] - SX0) / SV, 0, Z_TOP_S.shape[0] - 1),
                                               np.clip((np.broadcast_to(y, (x.shape[0], y.shape[1], 1))[:, :, 0] - SY0) / SV, 0, Z_TOP_S.shape[1] - 1)],
                                     order=1, mode="nearest").astype(f32)[:, :, None]
    foot = smax(np.abs(lx) - (PIN_L * 0.5 + WALL - 3.0), np.abs(ly) - np.minimum(np.maximum(by - 4.0, 5.0), 22.0), 4.0)   # v9a: under the crest, tongue width only
    skirt = smax(foot, smax((xy_top - 1.0) - z, lz - 3.0, 2.0), 2.0)   # v9a: into the upper; the upper is subtracted after (no flat voids on the 0.5 mm map steps)
    unified = smin(smin(pod_shell, panel, 8.0), skirt, 4.0)   # v9a: pod grows out of the cage panel (v8: no seam)

    # Aligned 95A<->90A snap-peg pins at R2=84, M1=180, B1=208 (y_edge - side*4.5)
    for rx in PEG_XS:
        for side in (-1, 1):
            ry = y_edge(rx, side) - side * PEG_Y_INSET
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((float(z_foot(rx)) - 4.0) - z, z - (rz + 1.0)))   # v9a: into the post-carve socket
            unified = np.minimum(unified, pin)

    inside = np.maximum(rrect(lx, ly, PIN_L * 0.5, PIN_W * 0.5, 4.0), WALL - lz)      # open top
    lid_plug_open = lid_lip_seat = np.full_like(inside, 1e3)
    if STYLE == "v8":   # v10a: v9's enclosed cavity + lid plug opening + lid lip seat
        inside = np.maximum(np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
                            np.maximum(WALL - lz, lz - (WALL + PIN_H_CAV - 2.2)))
        lid_plug_open = np.maximum(np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
                                   (WALL + PIN_H_CAV - 2.2) - lz)
        lid_lip_seat = np.maximum(np.maximum(np.abs(lx) - (LID_LIP_L * 0.5 + 0.2), np.abs(ly) - (LID_LIP_W * 0.5 + 0.2)),
                                  (WALL + PIN_H_CAV) - lz)
    # lips reach 1 mm over the 35 mm breadboard (edge |y| 17.5), 0.2 mm above its top (electronics-integration v9a)
    lips = smax(smax(np.abs(ly) - PIN_W * 0.5 - 0.5, 16.5 - np.abs(ly), 0.3),
                smax(smax((WALL + 10.3) - lz, lz - (WALL + CRADLE_H), 0.3), np.abs(lx) - 15.0, 0.5), 0.3)
    usb_cz = WALL + 15.2
    t_uh = np.clip((-PIN_L * 0.5 - lx) / 10.0, 0.0, 1.0)
    usb_y = -4.0 * t_uh
    # heel-end rim notch for the right-angle USB-C plug (Cassius 2026-12-04: cable down the lateral side)
    usb_cut = np.maximum(np.maximum(lx - (-PIN_L * 0.5 + 1.0), np.abs(ly + 4.0) - 7.0), (WALL + CRADLE_H - 3.0) - lz)
    # medial rim notch where the M1 groove wires enter, outside the lips (lx 17-25)
    usb_cut = np.minimum(usb_cut, np.maximum(np.maximum(np.abs(lx - 21.0) - 4.0, (PIN_W * 0.5 - 0.5) - ly), (WALL + CRADLE_H - 4.0) - lz))
    # Open-top 6 x 4 mm wire groove along the medial M1 band + a 1.2 mm recess for the flush cover strip
    outer_m = ym + PANEL_GAP + th_m
    groove = smax(gd - 4.0, smax((outer_m - 5.0) - y, (z_top(PEG_XS[1]) + 0.5) - z, 0.5), 0.5)   # v9a: 8 x 5 mm, from the sole exit
    recess = smax(gd - 5.2, (outer_m - 1.2) - y, 0.4)
    wire_groove = np.where(y > 0, np.minimum(groove, recess), 1e3)
    wire_port = np.full_like(lx, 1e3)   # v9a: dropped (led nowhere); wires enter over the medial notch
    if STYLE == "v8":   # v10a: closed walls, so the USB-C port and the medial wire entry are side openings (v9 sizes)
        usb_cut = np.maximum(np.maximum(lx - (-PIN_L * 0.5 + 1.5), np.abs(ly - usb_y) - USB_W * 0.5),
                             np.abs(lz - usb_cz) - USB_H * 0.5)
        wire_port = np.maximum(np.maximum(np.abs(lx - 21.0) - 4.0, (PIN_W * 0.5 - 0.5) - ly),
                               np.maximum((WALL + 3.0) - lz, lz - (WALL + 12.0)))   # medial wall window where the M1 groove arrives

    cuts = np.minimum(
        np.minimum(inside, np.minimum(lid_plug_open, lid_lip_seat)),
        np.minimum(usb_cut, np.minimum(wire_groove, wire_port)),
    )
    return np.maximum(unified, -cuts)   # v10: no snap lips (PLA)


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


# v9a: the pod seat and panel rest ON the tongue/upper; subtract them so no part prints into another (interference check)
_cage_mf = _to_mf(cage_tm)
for _fn in ("talon_tongue_v9a.stl", "talon_tongue_v9b.stl", "talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl"):
    _other = _to_mf(trimesh.load(os.path.join(ROOT, "models", _fn), force="mesh"))
    if "upper" in _fn:  # below z 42 the root pads pass through the upper wall to the sole pegs (OPEN: needs upper slots)
        _other = _other ^ mf.Manifold.cube([400.0, 200.0, 200.0]).translate([-50.0, -100.0, 42.0])
    _cage_mf = _cage_mf - _other
_parts = sorted(_cage_mf.decompose(), key=lambda m: -m.volume())
for _p in _parts[1:]:
    print(f"seated: dropped detached piece {_p.volume():.2f} mm3 at {np.round(np.array(_p.bounding_box()), 1).tolist()}")
    assert _p.volume() < 100.0, "a large piece came off in the seat subtraction"
_m = _parts[0].to_mesh()
cage_tm = trimesh.Trimesh(_m.vert_properties[:, :3], _m.tri_verts, process=False)
print(f"seated: manifold, genus {_parts[0].genus()}, trimesh watertight {cage_tm.is_watertight}")

cage_tm.export(os.path.join(ROOT, "models", f"talon_cage_pod_{TAG}_raw.stl"))
json.dump({"pod_org": [float(v) for v in pod_org], "tilt_rad": float(pod_tilt_rad), "wall": float(WALL),
           "pin": [PIN_L, PIN_W, PIN_H_CAV], "lid_seat_lz": float(WALL + PIN_H_CAV - 2.2)},
          open(os.path.join(ROOT, "models", f"talon_cage_pod_{TAG}_frame.json"), "w"), indent=1)
print(f"cage {TAG} ({STYLE} style) raw: watertight={cage_tm.is_watertight} vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
