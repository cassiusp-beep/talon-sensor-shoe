"""TALON 3D Cage + Pod Shell + Snap-in Lid v2: fixes v1 bugs:
1. True smooth curved teardrop pod (no boxy rectangle, no thin rear thread).
2. Flat/ribbon-like organic branching 90A cage bands (not round pipes) flaring smoothly into the sole rim & pod.
3. Open 90-deg upward USB-C throat + clean top/medial snap-in lid opening.

Usage: python3 scripts/talon_cage_pod_3d_v2.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from shapely.geometry import Polygon
from skimage.measure import marching_cubes
import trimesh
import manifold3d as mf

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T, E = PJ["shoe"], PJ["shoe"]["talon"], PJ["electronics"]
OL = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s1.06.json")))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
f32 = np.float32

L = OL["length"]
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]
SPRING, SPRING_X = P["toe_spring_assumed"], P["ball_x"] + 5
INSERT_T = P["insole_t_assumed"]
PIN_L, PIN_W, PIN_H = P["pod_inside"]
WALL = T["pod_wall_assumed"]
PCX = T["pod_center_x_assumed"]
USB_W, USB_H = E["usb_c_opening"]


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


X_PROF = np.arange(0, L + 1, 1.0)
Y_LAT = np.zeros_like(X_PROF)
Y_MED = np.zeros_like(X_PROF)
for i, xv in enumerate(X_PROF):
    ys_ = [p[1] for p in OL["points"] if abs(p[0] - xv) < 8.0]
    if ys_:
        Y_LAT[i], Y_MED[i] = min(ys_), max(ys_)
    elif i > 0:
        Y_LAT[i], Y_MED[i] = Y_LAT[i - 1], Y_MED[i - 1]


def y_foot(xv, side):
    arr = Y_MED if side > 0 else Y_LAT
    return float(np.interp(xv, X_PROF, arr))


def qbez3(p0, p1, p2, n=28):
    t = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


def ribbon_chain_sdf(px, py, pz, pts, w0, w1, th0, th1):
    """Smooth organic ribbon-like band (wide along X/Z, thin in radial Y) along 3D polyline."""
    d = np.full(px.shape, 1e3, f32)
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        t_seg = i / n
        t_next = (i + 1) / n
        ba = b - a
        ba2 = float(np.dot(ba, ba)) + 1e-9
        t = np.clip(((px - a[0]) * ba[0] + (py - a[1]) * ba[1] + (pz - a[2]) * ba[2]) / ba2, 0.0, 1.0)
        tt = t_seg + (t_next - t_seg) * t
        w = (w0 + (w1 - w0) * tt) * 0.5
        th = (th0 + (th1 - th0) * tt) * 0.5
        dx = px - a[0] - t * ba[0]
        dy = py - a[1] - t * ba[1]
        dz = pz - a[2] - t * ba[2]
        # Elliptical cross-section: thicker/wider in XZ, flatter in Y
        dist = np.sqrt((dx / w) ** 2 + (dy / th) ** 2 + (dz / w) ** 2) - 1.0
        d = np.minimum(d, dist * th)
    return d


X0, X1 = PCX - PIN_L * 0.5, PCX + PIN_L * 0.5
pod_tilt_rad = np.arctan2(z_dorsum(X1) - z_dorsum(X0), X1 - X0)
pod_base_z = float(z_dorsum(PCX) + T["pod_seat_t"])
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)

RIB_CHAINS = []
for side in (-1, 1):
    p_r2 = np.array([84.0, side * (abs(y_foot(84.0, side)) + 3.0), z_top(84.0) - 3.0])
    p_m1 = np.array([180.0, side * (abs(y_foot(180.0, side)) + 3.0), z_top(180.0) - 3.0])
    p_b1 = np.array([208.0, side * (abs(y_foot(208.0, side)) + 3.0), z_top(208.0) - 3.0])

    pod_b = np.array([120.0, side * (PIN_W * 0.5 + 1.0), z_dorsum(120.0) + 10.0])
    pod_m = np.array([144.0, side * (PIN_W * 0.5 + 1.0), z_dorsum(144.0) + 10.0])
    pod_f = np.array([170.0, side * (PIN_W * 0.5), z_dorsum(170.0) + 8.0])

    ym_90 = abs(y_foot(90.0, side)) + 4.5
    ym_104 = abs(y_foot(104.0, side)) + 4.5
    ym_166 = abs(y_foot(166.0, side)) + 4.5
    ym_175 = abs(y_foot(175.0, side)) + 4.5
    ym_194 = abs(y_foot(194.0, side)) + 4.5

    # Flat ribbon straps flaring from sole rim into the pod
    RIB_CHAINS.append((qbez3(p_r2, [94.0, side * ym_90, 72.0], pod_b), 12.0, 9.0, 4.0, 3.6))
    RIB_CHAINS.append((qbez3(p_r2, [108.0, side * ym_104, 58.0], pod_m), 10.0, 8.0, 3.6, 3.4))
    RIB_CHAINS.append((qbez3(p_m1, [166.0, side * ym_166, 66.0], pod_m), 11.5, 8.5, 4.0, 3.6))
    RIB_CHAINS.append((qbez3(p_m1, [176.0, side * ym_175, 52.0], pod_f), 10.0, 8.0, 3.6, 3.4))
    RIB_CHAINS.append((qbez3(p_b1, [194.0, side * ym_194, 44.0], pod_f), 9.0, 7.0, 3.4, 3.2))


xs = np.arange(72.0, 218.0, R, dtype=f32)
ys = np.arange(-56.0, 56.0, R, dtype=f32)
zs = np.arange(20.0, 138.0, R, dtype=f32)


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

    # Smooth curved teardrop pod outer shell (ellipsoidal dome + vamp tail, NO boxy corners)
    # Teardrop center around lx = +4, half-lengths: rear 42 mm, front 48 mm, width 24 mm, height 31 mm
    t_x = np.clip((lx + 38.0) / 86.0, 0.0, 1.0)
    # Smooth asymmetric dome profile: steeper rounded rear over USB-C, long tapered vamp tail
    env_h = (WALL + PIN_H + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.45
    env_w = (PIN_W * 0.5 + WALL + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.42
    # Rounded capsule around cavity + teardrop envelope blended smoothly
    cav_wall = smax(
        smax(np.abs(lx) - (PIN_L * 0.5 + WALL), np.abs(ly) - (PIN_W * 0.5 + WALL), 6.0),
        smax(-lz, lz - (WALL + PIN_H + 2.0), 6.0),
        6.0,
    )
    teardrop_env = smax(
        smax(lx - 48.0, -38.0 - lx, 5.0),
        smax(np.abs(ly) - np.maximum(env_w, 5.0), smax(-lz, lz - np.maximum(env_h, 3.0), 5.0), 5.0),
        5.0,
    )
    pod_shell = smin(cav_wall, teardrop_env, 4.0)

    ribs_sdf = np.full(pod_shell.shape, 1e3, f32)
    for pts, w0, w1, th0, th1 in RIB_CHAINS:
        if pts[:, 0].max() + 10 < xc[0] or pts[:, 0].min() - 10 > xc[-1]:
            continue
        ribs_sdf = smin(ribs_sdf, ribbon_chain_sdf(x, y, z, pts, w0, w1, th0, th1), 3.0)

    unified = smin(pod_shell, ribs_sdf, 4.0)

    # Clear inside foot dorsum under the pod seat
    dors_cl = np.interp(x, DX, DH, left=DH[0], right=DH[-1]).astype(f32) + z_foot(x).astype(f32) + INSERT_T + 2.0
    foot_clear = smax(np.abs(y) - 24.0, z - dors_cl, 2.0)
    unified = smax(unified, -foot_clear, 1.5)

    # Pod inside cavity (50 x 39 x 25 mm)
    inside = np.maximum(
        np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
        np.maximum(WALL - lz, lz - (WALL + PIN_H)),
    )
    # Clean top lid opening (extends all the way up so no thin rear thread remains)
    lid_open = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
        (WALL + PIN_H - 2.0) - lz,
    )
    # Open 90-deg upward USB-C throat at rear (-lx) extending up past lid rim
    usb_cz = WALL + 15.2
    usb_cut = np.maximum(
        np.maximum(lx - (-PIN_L * 0.5 + 1.0), np.abs(ly) - USB_W * 0.5),
        (usb_cz - USB_H * 0.5) - lz,
    )
    # Wire entry port at front-medial
    wire_port = np.maximum(
        np.sqrt((ly - 10.0) ** 2 + (lz - (WALL + 5.0)) ** 2) - 3.2,
        np.maximum((PIN_L * 0.5 - 2.0) - lx, lx - (PIN_L * 0.5 + 10.0)),
    )

    cuts = np.minimum(np.minimum(inside, lid_open), np.minimum(usb_cut, wire_port))
    return np.maximum(unified, -cuts)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_cage_pod(xs[i:i + CH])
print(f"Cage+Pod v2 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=5)
cage_tm = max(cage_tm.split(only_watertight=False), key=lambda q: q.area)
if cage_tm.volume < 0:
    cage_tm.invert()

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v2.stl"))
print(f"cage+pod v2: watertight={cage_tm.is_watertight} vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# Snap-in pod lid placed at pod opening coordinates so it drops right in
lid_mf = mf.Manifold.cube([PIN_L - 3.4, PIN_W - 3.4, 2.8], center=True) + mf.Manifold.cube([PIN_L - 1.0, PIN_W - 1.0, 1.4], center=True).translate([0, 0, 1.4])
mm = lid_mf.to_mesh()
lid_tm = trimesh.Trimesh(np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts), process=True)
# Transform lid to sit in the pod's top opening in Rhino world coords
T_mat = np.eye(4)
T_mat[:3, :3] = np.array([
    [np.cos(pod_tilt_rad), 0, -np.sin(pod_tilt_rad)],
    [0, 1, 0],
    [np.sin(pod_tilt_rad), 0, np.cos(pod_tilt_rad)],
])
local_top = np.array([0.0, 0.0, WALL + PIN_H - 0.5])
world_pos = pod_org + T_mat[:3, :3] @ local_top
T_mat[:3, 3] = world_pos
lid_tm.apply_transform(T_mat)
lid_tm.export(os.path.join(ROOT, "models", "talon_pod_lid_v2.stl"))
print(f"pod lid v2: watertight={lid_tm.is_watertight} vol={lid_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
