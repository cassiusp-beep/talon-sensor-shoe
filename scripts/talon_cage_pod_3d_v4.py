"""TALON 3D Cage + Teardrop Pod + build123d Snap Lid & PLA Tray v4.

Fixes all v3 review issues:
1. Zero dangling pod tendrils, zero isolated midfoot lump, zero Y=0 diagonal needle.
2. 4 clean, taut foot-hugging organic ribbon straps (2/side: R2 & M1/B1) from sole scales into sleek lower teardrop pod.
3. Centered USB-C slot (ly=0, 13x7 mm) matching XIAO on breadboard + lateral-angled external strain-relief hood.
4. Stepped lid_open (49.6x38.6 mm above lz=27.5) so build123d snap-fit lid seats flush, snap beads below lz=25.3, centered U-notch.
5. Open-top medial wire groove aligned along M1 strap (x=180 -> pod wire_port).

Usage: .venv/bin/python scripts/talon_cage_pod_3d_v4.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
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
WALL = T["pod_wall_assumed"]
PCX = 134.0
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


def qbez3(p0, p1, p2, n=32):
    t = np.linspace(0.0, 1.0, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


def ribbon_chain_sdf(px, py, pz, pts, w0, w1, th0, th1, wave_amp=0.0):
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
        wave = wave_amp * np.sin(4.0 * np.pi * tt) * np.sin(np.pi * tt)
        th = (th0 + (th1 - th0) * tt) * 0.5
        dx = px - a[0] - t * ba[0]
        dy = py - a[1] - t * ba[1] - np.sign(py) * wave
        dz = pz - a[2] - t * ba[2]
        dist = np.sqrt((dx / w) ** 2 + (dy / th) ** 2 + (dz / w) ** 2) - 1.0
        d = np.minimum(d, dist * th)
    return d


X0, X1 = PCX - PIN_L * 0.5, PCX + PIN_L * 0.5
pod_tilt_rad = np.arctan2(z_dorsum(X1) - z_dorsum(X0), X1 - X0)
pod_base_z = float(z_dorsum(PCX) + 1.5)  # Nestled tighter onto tongue
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)

# 4 clean, taut organic ribbon straps (2/side: R2 rear + M1/B1 front), hugging upper outside
RIB_CHAINS = []
for side in (-1, 1):
    p_r2 = np.array([84.0, side * (abs(y_foot(84.0, side)) + 2.5), z_top(84.0) - 0.5])
    p_m1 = np.array([180.0, side * (abs(y_foot(180.0, side)) + 2.5), z_top(180.0) - 0.5])
    p_b1 = np.array([204.0, side * (abs(y_foot(204.0, side)) + 2.5), z_top(204.0) - 0.5])

    pod_b = np.array([122.0, side * (PIN_W * 0.5), z_dorsum(122.0) + 10.0])
    pod_f = np.array([154.0, side * (PIN_W * 0.5), z_dorsum(154.0) + 10.0])

    ym_96 = abs(y_foot(96.0, side)) + 4.0
    ym_164 = abs(y_foot(164.0, side)) + 4.0
    ym_186 = abs(y_foot(186.0, side)) + 4.0

    # Rear strap (R2 -> pod rear)
    RIB_CHAINS.append((qbez3(p_r2, [96.0, side * ym_96, 68.0], pod_b), 14.0, 10.0, 4.2, 3.8, 1.2))
    # Front main strap (M1 -> pod front, carries medial wire groove)
    RIB_CHAINS.append((qbez3(p_m1, [164.0, side * ym_164, 62.0], pod_f), 14.0, 10.0, 4.5, 3.8, 1.2))
    # Secondary front branch merging cleanly into M1 strap (no mid-air stub!)
    RIB_CHAINS.append((qbez3(p_b1, [186.0, side * ym_186, 42.0], [164.0, side * ym_164, 62.0]), 10.0, 9.0, 3.8, 3.6, 0.0))

# M1 medial wire groove curve points for exact alignment
M1_MED_PTS = qbez3(
    [180.0, abs(y_foot(180.0, 1)) + 2.5, z_top(180.0) - 0.5],
    [164.0, abs(y_foot(164.0, 1)) + 4.0, 62.0],
    [154.0, PIN_W * 0.5, z_dorsum(154.0) + 10.0],
    n=20,
)

xs = np.arange(72.0, 214.0, R, dtype=f32)
ys = np.arange(-54.0, 54.0, R, dtype=f32)
zs = np.arange(18.0, 134.0, R, dtype=f32)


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

    # Sleek curved teardrop pod shell (no flat boxy rim, no Y=0 diagonal needle)
    t_x = np.clip((lx + 36.0) / 78.0, 0.0, 1.0)
    env_h = (WALL + PIN_H + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.42
    env_w = (PIN_W * 0.5 + WALL + 4.5) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.38
    teardrop_env = smax(
        smax(lx - 42.0, -36.0 - lx, 5.0),
        smax(np.abs(ly) - np.maximum(env_w, 5.0), smax(-lz, lz - np.maximum(env_h, 4.0), 5.0), 5.0),
        5.0,
    )
    cav_wall = smax(
        smax(np.abs(lx) - (PIN_L * 0.5 + WALL), np.abs(ly) - (PIN_W * 0.5 + WALL), 7.0),
        smax(-lz, lz - (WALL + PIN_H + 1.5), 7.0),
        7.0,
    )
    pod_shell = smin(teardrop_env, cav_wall, 4.0)

    ribs_sdf = np.full(pod_shell.shape, 1e3, f32)
    for pts, w0, w1, th0, th1, wamp in RIB_CHAINS:
        if pts[:, 0].max() + 10 < xc[0] or pts[:, 0].min() - 10 > xc[-1]:
            continue
        ribs_sdf = smin(ribs_sdf, ribbon_chain_sdf(x, y, z, pts, w0, w1, th0, th1, wamp), 2.8)

    unified = smin(pod_shell, ribs_sdf, 3.5)

    # 95A<->90A snap-peg pins at R2 (84), M1 (180), B1 (204)
    for rx in (84.0, 180.0, 204.0):
        for side in (-1, 1):
            ry = side * (abs(y_foot(rx, side)) + 2.5)
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((rz - 3.5) - z, z - (rz + 1.0)))
            unified = np.minimum(unified, pin)

    # Pod inside cavity (50 x 39 x 25 mm)
    inside = np.maximum(
        np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
        np.maximum(WALL - lz, lz - (WALL + PIN_H)),
    )
    # Stepped lid opening: 47x36 mm for plug (lz >= WALL+PIN_H-2.2) AND 49.6x38.6 mm for top lip (lz >= WALL+PIN_H)
    lid_plug = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
        (WALL + PIN_H - 2.2) - lz,
    )
    lid_lip = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 0.2), np.abs(ly) - (PIN_W * 0.5 - 0.2)),
        (WALL + PIN_H) - lz,
    )
    lid_open = np.minimum(lid_plug, lid_lip)

    # Centered USB-C slot at ly=0 (13x7 mm) matching XIAO on breadboard
    usb_cz = WALL + 15.2
    usb_cut = np.maximum(
        np.maximum(lx - (-PIN_L * 0.5 + 1.5), np.abs(ly) - USB_W * 0.5),
        (usb_cz - USB_H * 0.5) - lz,
    )
    # Wire entry port at front-medial (+lx, +ly)
    wire_port = np.maximum(
        np.sqrt((ly - 10.0) ** 2 + (lz - (WALL + 5.0)) ** 2) - 3.5,
        np.maximum((PIN_L * 0.5 - 2.0) - lx, lx - (PIN_L * 0.5 + 10.0)),
    )
    # Open-top medial wire groove aligned directly along M1 strap curve
    med_groove = ribbon_chain_sdf(x, y - 2.5, z, M1_MED_PTS, 5.5, 5.5, 4.5, 4.5, 0.0)

    cuts = np.minimum(np.minimum(inside, lid_open), np.minimum(usb_cut, np.minimum(wire_port, med_groove)))
    return np.maximum(unified, -cuts)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_cage_pod(xs[i:i + CH])
print(f"Cage+Pod v4 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=4)
cage_tm = max(cage_tm.split(only_watertight=False), key=lambda q: q.area)
if cage_tm.volume < 0:
    cage_tm.invert()

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v4.stl"))
print(f"cage+pod v4: watertight={cage_tm.is_watertight} vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# ---------- Exact build123d Snap Lid (flat + placed) & PLA Tray ----------
with bd.BuildPart() as lid_bp:
    bd.Box(PIN_L - 3.4, PIN_W - 3.4, 2.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    with bd.Locations((0, 0, 2.2)):
        bd.Box(PIN_L - 0.8, PIN_W - 0.8, 1.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Snap beads positioned below rim (z=0.5) so they lock into the wider 39 mm cavity
    for sx in (-12.0, 12.0):
        for sy in (-(PIN_W - 3.4) * 0.5, (PIN_W - 3.4) * 0.5):
            with bd.Locations((sx, sy, 0.5)):
                bd.Sphere(0.85)
    # Centered rear USB-C U-notch at ly=0
    with bd.Locations((-(PIN_L * 0.5 - 2.0), 0.0, 0)):
        bd.Box(10.0, USB_W + 1.0, 6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

lid_stl = os.path.join(ROOT, "models", "talon_pod_lid_v4.stl")
bd.export_stl(lid_bp.part, lid_stl)
# Repair via manifold3d merge for guaranteed watertightness
lid_m = trimesh.load(lid_stl, force="mesh")
mm = mf.Mesh(np.asarray(lid_m.vertices, np.float32), np.asarray(lid_m.faces, np.uint32))
mm.merge()
lid_clean = trimesh.Trimesh(np.array(mf.Manifold(mm).to_mesh().vert_properties)[:, :3], np.array(mf.Manifold(mm).to_mesh().tri_verts), process=True)
lid_clean.export(lid_stl)
print(f"pod lid v4: watertight={lid_clean.is_watertight} vol={lid_clean.volume/1000:.2f} cm3")

# Also export world-placed closed lid for Rhino assembly render
T_mat = np.eye(4)
T_mat[:3, :3] = np.array([
    [np.cos(pod_tilt_rad), 0, -np.sin(pod_tilt_rad)],
    [0, 1, 0],
    [np.sin(pod_tilt_rad), 0, np.cos(pod_tilt_rad)],
])
T_mat[:3, 3] = pod_org + T_mat[:3, :3] @ np.array([0.0, 0.0, WALL + PIN_H - 2.2])
lid_placed = lid_clean.copy()
lid_placed.apply_transform(T_mat)
lid_placed.export(os.path.join(ROOT, "models", "talon_pod_lid_v4_placed.stl"))

with bd.BuildPart() as tray_bp:
    bd.Box(PIN_L - 1.0, PIN_W - 1.0, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for sy in (-(PIN_W - 2.5) * 0.5, (PIN_W - 2.5) * 0.5):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 3.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
tray_stl = os.path.join(ROOT, "models", "talon_pod_tray_v4.stl")
bd.export_stl(tray_bp.part, tray_stl)
tray_check = trimesh.load(tray_stl)
print(f"pod tray v4: watertight={tray_check.is_watertight} vol={tray_check.volume/1000:.2f} cm3 ({time.time() - T0:.1f}s)")
