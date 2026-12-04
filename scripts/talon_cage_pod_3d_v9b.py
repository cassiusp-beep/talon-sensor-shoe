"""TALON 3D Cage + Pod v9b: v9a with the cradle rebuilt (Cassius 2026-12-04: low, rounded, v8 teardrop plan,
filleted into the tongue, lips that grip the board, right-angle USB-C down the lateral side).

v9b vs v9a (cradle only; panel, pads, pins, groove path unchanged):
- Plan = v8's teardrop (talon_v8.py: hull of the walled cavity and a r6 circle 14 mm ahead of the toe end),
  heel corners r8. The top falls smoothly from the rim to the tail tip, so the toe end is a ramp, not a 17 mm block.
- The whole cradle sits 1.0 mm above the tongue/upper surface map and flares 3 mm at its foot (fillet look);
  the seat is set so the floor clears the tongue by 1.0 mm (v9a: 3 mm air gap under the floor, skirt cut into the
  perforated upper -> ragged faces).
- Rim: bullnose outer edge, 0.5 mm inner round. USB and medial wire notches are U scallops (v9a: box cuts -> fins).
- Lips: same reach (|y| 16.5, 0.2 mm over the board), rounded ends and blended into the rim.
- Reads talon_tongue_v9b.stl (run scripts/talon_tongue_trim_v9b.py first). Writes ONLY talon_cage_pod_v9b, talon_pod_tray_v9b, talon_m1_cover_v9b. It reads the v9a upper/tongue/inserts
  and checks that slotting them again would remove nothing (the v9a sole is already printing).

--- v9a header ---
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
    # v9a: an enclosed, inward-facing (negative-volume) shell thinner than one voxel is a sealed void sheet from the
    # field, not a part; dropping it fills the void. Reported below; anything else nontrivial still fails the build.
    voids = [c for c in extras if float(c.volume) < 0 and 2.0 * abs(float(c.volume)) / max(float(c.area), 1e-9) < R
             and np.all(c.bounds[0] >= main.bounds[0]) and np.all(c.bounds[1] <= main.bounds[1])]
    # v9a: detached flakes with mean thickness < R/2 (unprintable with a 0.4 mm nozzle) are dropped and reported
    voids += [c for c in extras if float(c.volume) > 0 and 2.0 * float(c.volume) / max(float(c.area), 1e-9) < 0.5 * R
              and float(c.volume) < 1.0]
    for c in voids:
        print(f"{name}: filled sealed void sheet {np.round(c.bounds, 2).tolist()} vol {float(c.volume):.3f} mm3 (mean thickness {2*abs(float(c.volume))/float(c.area):.2f} mm)")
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
V9A_BASE, V9A_TILT = pod_base_z, float(pod_tilt_rad)   # v9b: bridge and M1 groove keep v9a's values (frozen outside the cradle)

# ---------- v9 outer surface of the upper (front + rear + tongue), from the built v9 meshes ----------
SV = 0.5
SX0, SY0, SZ0 = 60.0, -62.0, 14.0
SHP = (int(180 / SV), int(124 / SV), int(128 / SV))
_occ = np.zeros(SHP, bool)
for fname in ("talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl", "talon_tongue_v9b.stl"):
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


# v9b: surface map smoothed (no 0.5 mm terraces) and the seat set so the cavity floor's underside (lz = 0)
# clears the tongue/upper by SEAT_GAP everywhere under the walled cavity
SEAT_GAP = 0.5   # round 2: 1.0 read as a dark gap line (design-critic)
_nan = np.isnan(Z_TOP_S)
_ni = ndimage.distance_transform_edt(_nan, return_distances=False, return_indices=True)
Z_TOP_SM = ndimage.gaussian_filter(Z_TOP_S[tuple(_ni)], 2.5, mode="nearest").astype(f32)   # holes (collar) -> nearest surface
_px = np.arange(X0 - WALL, X1 + WALL + 0.01, 0.5)
_py = np.arange(-(PIN_W * 0.5 + WALL), PIN_W * 0.5 + WALL + 0.01, 0.5)
_PX, _PY = np.meshgrid(_px, _py, indexing="ij")
_zt = ndimage.map_coordinates(Z_TOP_SM, [(_PX - SX0) / SV, (_PY - SY0) / SV], order=1, mode="nearest")
_ridge = _zt.max(axis=1)                                   # highest surface across the cradle width, per x
_slope = float(np.polyfit(_px, _ridge, 1)[0])
print(f"v9b tilt: v9a {np.degrees(pod_tilt_rad):.1f} deg (dorsum) -> {np.degrees(np.arctan(_slope)):.1f} deg (fit to the surface under the cradle)")
pod_tilt_rad = float(np.arctan(_slope))
FLOOR_MIN = 1.6                                            # cavity floor >= 1.6 mm (4 TPU lines) where the tongue bulges
_need = _zt + SEAT_GAP + FLOOR_MIN - WALL - (_PX - PCX) * np.tan(pod_tilt_rad)
print(f"v9b seat: v9a pod_base_z {pod_base_z:.1f} -> {float(_need.max()):.1f} (floor >= {FLOOR_MIN} mm, {SEAT_GAP} mm above the surface)")
_k = np.unravel_index(np.argmax(_need), _need.shape)
print(f"v9b seat: limiting point x {_PX[_k]:.1f} y {_PY[_k]:.1f} surface z {_zt[_k]:.1f}; need at centre line "
      + " ".join(f"x{_px[i]:.0f}:{_need[i, len(_py) // 2]:.1f}" for i in range(0, len(_px), 8)))
pod_base_z = float(_need.max())
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)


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

_CR_HL, _CR_HW = PIN_L * 0.5 + WALL, PIN_W * 0.5 + WALL
TIP_AHEAD = 20.0   # v8 draws the tail circle at X1 + 14; v9b moves it to + 20 so the tail reads as a ramp down the vamp
TIP_LX = PIN_L * 0.5 + TIP_AHEAD + 6.0
_rr = Polygon([(-_CR_HL, -_CR_HW), (_CR_HL, -_CR_HW), (_CR_HL, _CR_HW), (-_CR_HL, _CR_HW)]).buffer(-8.0).buffer(8.0, 48)
CR_PLAN = unary_union([_rr, Point(PIN_L * 0.5 + TIP_AHEAD, 0.0).buffer(6.0, 48)]).convex_hull.buffer(3.0, 48).buffer(-3.0, 48)
CPX = np.arange(-50.0, 60.0, 0.2)
CPY = np.arange(-40.0, 40.2, 0.2)
_gc = np.c_[np.repeat(CPX, len(CPY)), np.tile(CPY, len(CPX))]
_inc = Path(np.array(CR_PLAN.exterior.coords)).contains_points(_gc).reshape(len(CPX), len(CPY))
CR_SDF = (np.where(_inc, -ndimage.distance_transform_edt(_inc), ndimage.distance_transform_edt(~_inc)) * 0.2).astype(f32)
print(f"v9b cradle plan: {CR_PLAN.bounds[2] - CR_PLAN.bounds[0]:.1f} x {CR_PLAN.bounds[3] - CR_PLAN.bounds[1]:.1f} mm, tip lx {TIP_LX:.0f}")


def _crmap(lx, ly):
    lx, ly = np.broadcast_arrays(lx, ly)
    return ndimage.map_coordinates(CR_SDF, [np.clip((lx - CPX[0]) / 0.2, 0, len(CPX) - 1),
                                            np.clip((ly - CPY[0]) / 0.2, 0, len(CPY) - 1)], order=1, mode="nearest").astype(f32)


WALL_LEAN_DEG = 12.0   # round 2 (design-critic, antislop): trapezoid section, not a U
RIM_R = 4.0
CRADLE_H = 1.6 + 4.25   # round 4 (Cassius 2026-12-04: low rim + elastic strap): rim at half the board height (v9a/b: 11.5 with snap lips)
GZONE_Z0 = 36.0        # round 7 (electronics r5): lips down to z 36 (z 45 before; check the pad overlap)
GROOVE_ZMAX = 68.0     # round 6b: measured channel (mouth 1.1-1.5, 32-36 mm2) exists to z 66; above, two cord tie-posts
TIE_ZS = (80.0, 98.0)  # tie-post heights along the groove path (world z), on the outermost surface (Y_OUT)
STRAP_LX = -2.0        # round 6 (electronics r4): strap lane at lx -2 (lx 0 sat on the 3V3/GND jumper columns)
STRAP_HOOK_LZ = 4.5     # hook post height in the pod frame (board top is at WALL + 1.6 + 8.5 = 12.6)        # v9a exposed cradle: tray 1.6 + breadboard 8.5 = 10.1, + 0.2 gap + 1.2 mm snap lip     # v9a crest half-width, height, tail start/end (pod frame)
CR_XR = -(PIN_L * 0.5 + WALL + 3.0)                     # heel-side end
LZ_SEAT = WALL + PIN_H_CAV - 2.2                         # lid plug bottom (27.5)
LZ_LIP0 = WALL + PIN_H_CAV                               # lid lip bottom (29.7)
LZ_LIP1 = LZ_LIP0 + 2.4 + 0.3                            # lid lip top + 0.3 clearance
RIM = 1.5                                                # undercut rim over the lid lip (retention)
PANEL_T = 3.0          # panel thickness, outward from the upper's surface
PANEL_GAP = 0.3        # clearance to the upper
M1_T = 8.0             # medial M1 band thickened to carry the 6 x 4 open-top wire groove (as v7)
# medial M1 wire groove centreline in side view: M1 peg -> up the M1 rib -> into the pod cavity side wall
z_port = float(V9A_BASE + WALL + 8.5 + (152.0 - PCX) * np.tan(V9A_TILT))
GROOVE_2D = LineString(qbez2((180.0, z_top(180) - 2.0), (168.0, 52.0), (152.0, z_port), 32))
import shapely
_ing = shapely.distance(GROOVE_2D, shapely.points(_g)).reshape(len(PX), len(PZ)).astype(f32)
GROOVE_D = _ing                                         # distance to the groove centreline in (x, z)


def _pmap(arr, x, z):
    return ndimage.map_coordinates(arr, [np.clip((x - PX[0]) / 0.25, 0, len(PX) - 1),
                                         np.clip((z - PZ[0]) / 0.25, 0, len(PZ) - 1)], order=1, mode="nearest").astype(f32)


xs = np.arange(72.113, 200.0, R, dtype=f32)   # v9a: grid offset by a voxel fraction so flat map steps never sit on
ys = np.arange(-56.071, 56.0, R, dtype=f32)   # grid nodes (v9a's first run made 2 flat 0.3 mm3 void sheets at z = 18 + 0.45k)
zs = np.arange(28.137, 150.0, R, dtype=f32)   # round 5: groove zone starts at z 45   # v9b: cradle zone only (pads/pins come from the frozen v9a cage)   # v9a: down to 12 for the longer peg pins (bottom z 16)


def rrect(u, v, hx, hy, r):
    qx, qy = np.abs(u) - hx + r, np.abs(v) - hy + r
    return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r


EVAL_MODE = "full"      # round 6: "outer" returns the uncut outer form (used to map the groove's reference surface)
Y_OUT = None            # (x, z) -> medial outer surface y, from the "outer" pass
YO_X0 = YO_Z0 = 0.0


def _yo(x, z):
    return ndimage.map_coordinates(Y_OUT, [np.clip((x - YO_X0) / R, 0, Y_OUT.shape[0] - 1),
                                           np.clip((z - YO_Z0) / R, 0, Y_OUT.shape[1] - 1)], order=1, mode="nearest").astype(f32)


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

    # v9b cradle: v8 teardrop plan, top falling to the tail tip, sitting SEAT_GAP above the surface with a flared foot
    by = PIN_W * 0.5 + WALL
    dx = x - pod_org[0]
    ct, st = np.cos(pod_tilt_rad), np.sin(pod_tilt_rad)
    xy_top = ndimage.map_coordinates(Z_TOP_SM, [np.clip((np.broadcast_to(x, (x.shape[0], y.shape[1], 1))[:, :, 0] - SX0) / SV, 0, Z_TOP_SM.shape[0] - 1),
                                                np.clip((np.broadcast_to(y, (x.shape[0], y.shape[1], 1))[:, :, 0] - SY0) / SV, 0, Z_TOP_SM.shape[1] - 1)],
                                     order=1, mode="nearest").astype(f32)[:, :, None]
    z_bot = xy_top + SEAT_GAP
    h_up = z - z_bot
    flare = 3.0 * np.clip(1.0 - h_up / 6.0, 0.0, 1.0) ** 2
    lean = np.tan(np.radians(WALL_LEAN_DEG)) * np.clip((WALL + CRADLE_H) - lz, 0.0, None)   # walls lean out toward the base
    skirt = np.tan(np.radians(35.0)) * np.clip(-lz, 0.0, 11.0)   # <= 7.7 mm wider    # round 5: below the floor the flank slopes out (blister, not a 30 mm wall)
    plan = _crmap(lx, ly) - flare - lean   # round 5: the 35 deg skirt was reverted (seam steps up to 5 mm at the zone edge)
    # top: the rim (in the pod frame) over the cavity; past the toe-end wall it falls to 2 mm ABOVE THE SURFACE at the
    # tip (the vamp drops faster than the pod tilt, so a frame-based fall left a 17 mm wedge)
    t_fall = np.clip((lx - (PIN_L * 0.5 + WALL)) / (TIP_LX - (PIN_L * 0.5 + WALL)), 0.0, 1.0)   # toe-end wall keeps the rim
    s_fall = t_fall * t_fall * (3.0 - 2.0 * t_fall)
    z_rim = pod_org[2] + ((WALL + CRADLE_H) + dx * st) / ct           # world z of the rim plane at this (x)
    z_cap = z_rim * (1.0 - s_fall) + (z_bot + 0.6) * s_fall      # round 2: the tip feathers onto the vamp
    top = np.where(t_fall > 0.0, (z - z_cap) * ct, lz - (WALL + CRADLE_H))
    pod_shell = smax(plan, smax(z_bot - z, top, 1.0), RIM_R)     # outer rim round (design-critic: >= 4 mm)
    pod_shell = smax(pod_shell, np.maximum(lz - (WALL + CRADLE_H + 1.0), -lz - 16.0), 0.5)   # bounded in its own frame (-8 left a cave over the vamp)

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
    # bridge: lateral ends at x~146 (ragged throat faces); medial keeps v9a's x 118-158 because it carries the M1 groove's top
    p2 = smin(p2, smax(smax(np.where(y > 0, np.abs(x - (PCX + 2.0)) - 20.0, np.abs(x - (PCX - 4.0)) - 14.0), (V9A_BASE - 18.0) - z, 10.0), z - (V9A_BASE + 4.0), 6.0), 6.0)   # ends inside the cradle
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

    unified = smin(pod_shell, panel, 8.0)   # v9b: no separate skirt; the cradle itself sits on the surface
    # round 6 (Cassius: "make it the cage's crest"): one raised strut band per flank at the strap lane (lx -2), 9 wide,
    # 2.5 proud of the cradle wall, from the cage panel up to just under the rim, filleted in; the strap posts grow out of it
    # strut stands 2.5 proud of the actual (flared) wall
    strut = smax(smax(np.abs(lx - STRAP_LX) - 7.5, plan - 4.0, 1.0), smax(lz - (WALL + CRADLE_H - 0.8), (z_bot - 2.0) - z, 1.0), 1.0)
    strut = smax(strut, -lz - 6.0, 2.0)   # band ends 6 mm under the floor (lower, it ran into the zone edge: 9.7 mm seam)
    unified = smin(unified, strut, 1.5)   # round 7: 15 wide, 4 proud, tighter fillet so the band reads (design-critic r5)

    # Aligned 95A<->90A snap-peg pins at R2=84, M1=180, B1=208 (y_edge - side*4.5)
    for rx in PEG_XS:
        for side in (-1, 1):
            ry = y_edge(rx, side) - side * PEG_Y_INSET
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((float(z_foot(rx)) - 4.0) - z, z - (rz + 1.0)))   # v9a: into the post-carve socket
            unified = np.minimum(unified, pin)

    inside = np.maximum(rrect(lx, ly, PIN_L * 0.5, PIN_W * 0.5, 4.0), WALL - lz)      # open top
    rim = WALL + CRADLE_H
    # round 4: no snap lips and no rim notches. The rim (lz 8.35) sits below the XIAO's USB-C port (~lz 17.7) and below the
    # M1 groove's end (lz ~10.7), so the right-angle plug and the 11 front-zone wires pass over it. The board is held by an
    # elastic strap hooked on one post per long side.
    # round 5 (electronics r3): post to |ly| 31 (~4.5 mm bare), disc head |ly| 31-32.5 cut flat at the post bottom (D shape,
    # prints without support). Strap posts at lx 0 both sides; a third post at lx -20 lateral is the USB cable tie-down
    # (Cassius: USB plugged in while walking).
    hook = np.full_like(lx, 1e3)
    # round 6: strap posts at the strut bands (lx -2), head at |ly| 32-33.5; USB tie-down at the heel-lateral corner
    # (lx -27, Cassius: cable exits lateral), head at |ly| 26-27.5 because the corner wall is further in
    for hx, side, y0, y1 in ((STRAP_LX, -1.0, 20.0, 32.0), (STRAP_LX, 1.0, 20.0, 32.0), (-27.0, -1.0, 12.0, 26.0)):
        r2 = np.sqrt((lx - hx) ** 2 + (lz - STRAP_HOOK_LZ) ** 2)
        post = smax(r2 - 1.6, np.abs(side * ly - 0.5 * (y0 + y1)) - 0.5 * (y1 - y0), 0.3)
        head = smax(r2 - 3.2, np.abs(side * ly - (y1 + 0.75)) - 0.75, 0.4)
        head = smax(head, (STRAP_HOOK_LZ - 1.6) - lz, 0.3)                               # flat underside
        hook = np.minimum(hook, smin(post, head, 0.5))
    if Y_OUT is not None:   # round 6b: cord tie-posts along the wire path above the channel, built out of the outer surface
        for tz in TIE_ZS:
            gx = float(np.interp(tz, GROOVE_Z_ASC, GROOVE_X_ASC))
            gy = float(_yo(np.array([gx]), np.array([tz]))[0])
            r2 = np.sqrt((x - gx) ** 2 + (z - tz) ** 2)
            post = smax(r2 - 2.2, np.abs(y - (gy + 0.5)) - 3.5, 0.3)          # y gy-3 -> gy+4; r 2.2 (electronics r5: stiffer)
            head = smax(r2 - 3.6, np.abs(y - (gy + 4.75)) - 0.75, 0.4)        # disc gy+4 -> gy+5.5
            head = smax(head, (tz - 2.2) - z, 0.3)
            hook = np.minimum(hook, smin(post, head, 0.5))
    lips = hook
    usb_cut = np.full_like(lx, 1e3)
    # round 5 (Cassius: no cover): 8 x 5 mm wire groove along the medial M1 band whose mouth is narrowed to 2.5 mm by
    # 1.2 mm thick flexible TPU lips; the 11 wires press in under the lips and pull out by hand. No cover recess.
    # Lips stop at z 95 (above that a lip had no wall to hang from), where the wires turn over the rim.
    outer_m = ym + PANEL_GAP + th_m
    if EVAL_MODE == "outer":
        return smin(unified, lips, 2.0)
    # round 6 (electronics r4, Cassius: Dupont male, 11 x 1.5 mm): channel 8.5 wide x 6 deep, measured from the REAL outer
    # surface (Y_OUT; above z ~80 that is the cradle flank, where the round-5 cut referenced to the panel missed);
    # 1.6 mm lips close the mouth to 0.9 mm designed (rounding + smoothing open it ~0.4); wires press in, pull out by hand
    yo = np.maximum(_yo(xb, zb)[:, None, :], outer_m) if Y_OUT is not None else outer_m
    groove = smax(np.where(y > yo - 2.4, gd - 0.45, gd - 5.0), smax((yo - 6.0) - y, (z_top(PEG_XS[1]) + 0.5) - z, 0.5), 0.5)
    groove = smax(groove, z - GROOVE_ZMAX, 1.0)   # round 6b: lipped channel ends at z ~68 (above, the cut found no wall: measured)
    wire_groove = np.where(y > 0, groove, 1e3)

    body = smax(unified, -inside, 0.5)                    # 0.5 mm round on the inner rim and floor edges
    body = smax(body, -usb_cut, 0.8)
    body = smax(body, -wire_groove, 0.8)                 # round 4: rounded groove edges (torn faces at the medial toe corner)
    return smin(body, lips, 2.0)                          # round 6: 2 mm root fillet (bosses)


_gc = np.array(GROOVE_2D.coords)
_o = np.argsort(_gc[:, 1])
GROOVE_Z_ASC, GROOVE_X_ASC = _gc[_o, 1], _gc[_o, 0]
# round 6 pass 1: uncut outer form over the groove's x range -> medial outer-surface map Y_OUT(x, z)
_gx = (xs > 138.0) & (xs < 192.0)
_xs1 = xs[_gx]
EVAL_MODE = "outer"
F1 = np.concatenate([eval_cage_pod(_xs1[i:i + 20]) for i in range(0, len(_xs1), 20)], axis=0)
EVAL_MODE = "full"
_med = ys > 5.0
_inside = F1[:, _med, :] < 0.0
_last = np.where(_inside.any(axis=1), _inside.shape[1] - 1 - np.argmax(_inside[:, ::-1, :], axis=1), -1)
_yv = ys[_med]
Y_OUT = np.where(_last >= 0, _yv[np.clip(_last, 0, None)], np.nan)
_nn = ndimage.distance_transform_edt(np.isnan(Y_OUT), return_distances=False, return_indices=True)
Y_OUT = ndimage.gaussian_filter(Y_OUT[tuple(_nn)], 2.0, mode="nearest").astype(f32)
YO_X0, YO_Z0 = float(_xs1[0]), float(zs[0])
del F1
print(f"round 6: outer-surface map {Y_OUT.shape}, medial y {np.nanmin(Y_OUT):.1f}..{np.nanmax(Y_OUT):.1f}")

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
if cage_tm.volume < 0:
    cage_tm.invert()


def _to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


# v9b: frozen-mesh edit (Veruzka's method). Keep the v9a cage; replace only a zone around the cradle (plan + 14 mm,
# vertical in the pod frame), taken from the v9b field. Then subtract tongue/uppers as v9a did.
_ct, _st = float(np.cos(pod_tilt_rad)), float(np.sin(pod_tilt_rad))
POD_MAT = [[_ct, 0.0, -_st, float(pod_org[0])], [0.0, 1.0, 0.0, float(pod_org[1])], [_st, 0.0, _ct, float(pod_org[2])]]
ZONE_PLAN = CR_PLAN.buffer(14.0, 48)
from shapely.geometry.polygon import orient as _orient
_zcs = mf.CrossSection([np.array(_orient(ZONE_PLAN, 1.0).exterior.coords)[:-1].tolist()])
ZONE = mf.Manifold.extrude(_zcs, 60.0).translate([0.0, 0.0, -40.0]).transform(POD_MAT)
_field = mf.Manifold(mf.Mesh(vert_properties=np.asarray(cage_tm.vertices, np.float32), tri_verts=np.asarray(cage_tm.faces, np.uint32)))
_v9a = _to_mf(trimesh.load(os.path.join(ROOT, "models", "talon_cage_pod_v9a.stl"), force="mesh"))
print(f"v9b zone vol {ZONE.volume() / 1000:.1f} cm3, field vol {_field.volume() / 1000:.1f} cm3, v9a vol {_v9a.volume() / 1000:.1f} cm3")
_zcs_in = mf.CrossSection([np.array(_orient(ZONE_PLAN.buffer(-0.4, 48), 1.0).exterior.coords)[:-1].tolist()])
ZONE_IN = mf.Manifold.extrude(_zcs_in, 59.2).translate([0.0, 0.0, -39.6]).transform(POD_MAT)
# round 5: a second zone along the M1 groove (x-z corridor = groove centreline + 9 mm, medial side y 5..70)
def _xz_zone(buf):
    poly = _orient(GROOVE_2D.buffer(buf, 32), 1.0)
    cs = mf.CrossSection([np.array(poly.exterior.coords)[:-1].tolist()])
    slab = mf.Manifold.extrude(cs, 65.0).translate([0.0, 0.0, -70.0]).rotate([90.0, 0.0, 0.0])   # (u, v, w) -> (x=u, y=-w, z=v)
    return slab ^ mf.Manifold.cube([400.0, 400.0, 200.0]).translate([-100.0, -200.0, GZONE_Z0])   # above the M1 pad
GZONE, GZONE_IN = _xz_zone(9.0), _xz_zone(8.6)
print(f"v9b groove zone: vol {GZONE.volume() / 1000:.1f} cm3, bounds {np.round(np.array(GZONE.bounding_box()), 1).tolist()}")
_cage_mf = ((_v9a - ZONE_IN - GZONE_IN) + (_field ^ (ZONE + GZONE))).simplify(0.01)   # 0.4 mm seam overlap; collapse sub-0.01 mm edges
print(f"v9b zone: v9a part removed {(_v9a ^ ZONE).volume() / 1000:.1f} cm3, v9b cradle zone {(_field ^ ZONE).volume() / 1000:.1f} cm3")
# v9b: the printed v9a sole halves are final, so the peg pins are trimmed to their sockets (v9a: 9.5 + 6.3 mm3 overlap)
for _fn in ("talon_tongue_v9b.stl", "talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl",
            "talon_sole_v9a_heel.stl", "talon_sole_v9a_front.stl"):
    _other = _to_mf(trimesh.load(os.path.join(ROOT, "models", _fn), force="mesh"))
    if "upper" in _fn:
        _other = _other ^ mf.Manifold.cube([400.0, 200.0, 200.0]).translate([-50.0, -100.0, 42.0])
    _cage_mf = _cage_mf - _other
_m = _cage_mf.to_mesh()
_tm = trimesh.Trimesh(_m.vert_properties[:, :3], _m.tri_verts, process=False)
_parts = _tm.split(only_watertight=False)
_main = max(_parts, key=lambda c: c.area)
for c in _parts:   # round 5: detached boolean slivers (< 0.5 mm mean thickness, < 20 mm3) from the two zone cuts are dropped
    if c is not _main and 2.0 * abs(float(c.volume)) / max(float(c.area), 1e-9) < 0.5 and abs(float(c.volume)) < 20.0:
        print(f"CHECK v9b: dropped detached sliver {abs(float(c.volume)):.1f} mm3, mean thickness {2 * abs(float(c.volume)) / float(c.area):.2f} mm, at {np.round(c.bounds[0], 1).tolist()}")
_tm = trimesh.util.concatenate([c for c in _parts if c is _main or not (2.0 * abs(float(c.volume)) / max(float(c.area), 1e-9) < 0.5 and abs(float(c.volume)) < 20.0)])
cage_tm = require_single_component(_tm, "cage/pod v9b (seated)")
# seam check: v9a and v9b fields should agree on the zone boundary (no step where the zone was cut)
_bd = trimesh.load(os.path.join(ROOT, "models", "talon_cage_pod_v9a.stl"), force="mesh")
_vv = cage_tm.vertices
_dx, _dz = _vv[:, 0] - pod_org[0], _vv[:, 2] - pod_org[2]
_lxv, _lzv = _dx * _ct + _dz * _st, -_dx * _st + _dz * _ct
_bdist = shapely.distance(ZONE_PLAN.exterior, shapely.points(np.c_[_lxv, _vv[:, 1]]))
_samp = _vv[(_bdist < 0.3) & (_lzv > -39.5)]
if len(_samp):
    _dd = np.abs(trimesh.proximity.closest_point(_bd, _samp)[1])
    print(f"CHECK v9b seam: {len(_samp)} vertices on the zone boundary, distance to the v9a surface: median {np.median(_dd):.2f} mm, 95% {np.percentile(_dd, 95):.2f} mm, max {_dd.max():.2f} mm")
    _big = _samp[_dd > 1.0]
    if len(_big):
        print(f"CHECK v9b seam: {len(_big)} boundary vertices > 1 mm off v9a, bounds {np.round(_big.min(0), 1).tolist()} .. {np.round(_big.max(0), 1).tolist()}")

# v9a slots/cavity vs the v9b cage: report what would still be removed (v9a parts are not re-exported)
_cav = mf.Manifold.cube([PIN_L + 0.4, PIN_W + 0.4, CRADLE_H + 30.0]).translate([-(PIN_L + 0.4) / 2, -(PIN_W + 0.4) / 2, WALL - 0.2]).transform(POD_MAT)
_pads = _to_mf(cage_tm) ^ mf.Manifold.cube([400.0, 200.0, 42.0 + 50.0]).translate([-50.0, -100.0, -50.0])
_upf = _to_mf(trimesh.load(os.path.join(ROOT, "models", "talon_upper_v9a_front.stl"), force="mesh"))
_upr = _to_mf(trimesh.load(os.path.join(ROOT, "models", "talon_upper_v9a_rear.stl"), force="mesh"))
_cage_all = _to_mf(cage_tm)
for _fn, _cut in (("talon_tongue_v9b.stl", _cav + _upf + _upr),
                  ("talon_upper_v9a_front.stl", _pads + _cav), ("talon_upper_v9a_rear.stl", _pads),
                  ("talon_insert_v9a_heel.stl", _cage_all), ("talon_insert_v9a_front.stl", _cage_all)):
    # v9b: NOT re-exported (v9a parts stay as built; the v9a sole was carved by them and is printing).
    # Check instead what slotting them against the v9b cage would still remove.
    _o = _to_mf(trimesh.load(os.path.join(ROOT, "models", _fn), force="mesh"))
    _rem = (_o ^ _cut).volume()
    print(f"CHECK v9b: {_fn} vs v9b cage cuts: {_rem:.1f} mm3 would be removed (want ~0)")

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v9b.stl"))
_re = trimesh.load(os.path.join(ROOT, "models", "talon_cage_pod_v9b.stl"), force="mesh")
_bodies = _re.split(only_watertight=False)
if len(_bodies) > 1:   # STL float32 reload can fold a seam sliver into a 2-face, 0-volume body; drop it and re-export
    _main = max(_bodies, key=lambda c: c.area)
    for c in _bodies:
        if c is not _main:
            print(f"CHECK v9b reload: dropped {len(c.faces)}-face body, vol {abs(float(c.volume)):.3f} mm3 at {np.round(c.bounds[0], 1).tolist()}")
            assert abs(float(c.volume)) < 0.01 and c.area < 1.0
    _main.export(os.path.join(ROOT, "models", "talon_cage_pod_v9b.stl"))
    _re = trimesh.load(os.path.join(ROOT, "models", "talon_cage_pod_v9b.stl"), force="mesh")
print(f"CHECK v9b reloaded STL: watertight={_re.is_watertight} bodies={len(_re.split(only_watertight=False))}")
assert _re.is_watertight, "reloaded v9b cage STL is not watertight"
json.dump({"pod_org": [float(v) for v in pod_org], "tilt_rad": float(pod_tilt_rad), "wall": WALL, "cradle_h": CRADLE_H},
          open(os.path.join(ROOT, "models", "talon_cage_pod_v9b_frame.json"), "w"), indent=1)   # for fit checks
print(f"cage+pod v9b: watertight={cage_tm.is_watertight} components=1 vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# v9b: tray and M1 cover are unchanged; reuse talon_pod_tray_v9a.stl and talon_m1_cover_v9a.stl
# (the groove path keeps v9a's z_port, so the cover still fits its recess)
