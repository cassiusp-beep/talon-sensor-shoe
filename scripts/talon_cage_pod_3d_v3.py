"""TALON 3D Cage + Teardrop Pod + build123d Snap Lid & PLA Tray v3.

Fixes all v2 review issues:
1. Pod shifted back to PCX=134 (front tip <= 178 mm, clear of ball_x=190 flex line).
2. True smooth curved teardrop outer shell (no boxy rectangular outer lip, no floating specks).
3. Ribbon cage hugs the foot last/tongue + includes wave/accordion stretch relief + 95A snap-peg pins at R2/M1/B1.
4. Lateral-angled 90-deg upward USB-C throat + soft rear strain-relief hood (clears ankle crease).
5. Open-top wire groove along medial M1 strap into pod front-medial wire_port.
6. build123d B-Rep snap-fit pod lid (flat for printing, with snap beads + rear USB-C U-notch) & PLA tray.

Usage: .venv/bin/python scripts/talon_cage_pod_3d_v3.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from skimage.measure import marching_cubes
import trimesh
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
PCX = 134.0  # Shifted back 6 mm from 140 so front tip <= 178 mm (clears ball_x=190)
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
        # Subtle wave/accordion stretch relief along mid-span of strap
        wave = wave_amp * np.sin(5.0 * np.pi * tt) * np.sin(np.pi * tt)
        th = (th0 + (th1 - th0) * tt) * 0.5
        dx = px - a[0] - t * ba[0]
        dy = py - a[1] - t * ba[1] - np.sign(py) * wave
        dz = pz - a[2] - t * ba[2]
        dist = np.sqrt((dx / w) ** 2 + (dy / th) ** 2 + (dz / w) ** 2) - 1.0
        d = np.minimum(d, dist * th)
    return d


X0, X1 = PCX - PIN_L * 0.5, PCX + PIN_L * 0.5
pod_tilt_rad = np.arctan2(z_dorsum(X1) - z_dorsum(X0), X1 - X0)
pod_base_z = float(z_dorsum(PCX) + T["pod_seat_t"])
pod_org = np.array([PCX, 0.0, pod_base_z], dtype=np.float32)

RIB_CHAINS = []
for side in (-1, 1):
    # Roots sit right on top of sole rim (R2=84, M1=180, B1=208)
    p_r2 = np.array([84.0, side * (abs(y_foot(84.0, side)) + 1.5), z_top(84.0) - 0.5])
    p_m1 = np.array([180.0, side * (abs(y_foot(180.0, side)) + 1.5), z_top(180.0) - 0.5])
    p_b1 = np.array([208.0, side * (abs(y_foot(208.0, side)) + 1.5), z_top(208.0) - 0.5])

    pod_b = np.array([116.0, side * (PIN_W * 0.5), z_dorsum(116.0) + 10.0])
    pod_m = np.array([138.0, side * (PIN_W * 0.5), z_dorsum(138.0) + 10.0])
    pod_f = np.array([162.0, side * (PIN_W * 0.5 - 1.0), z_dorsum(162.0) + 8.0])

    # Hug the foot closely (y_foot + 2.5 mm, z following dorsum)
    ym_92 = abs(y_foot(92.0, side)) + 2.5
    ym_104 = abs(y_foot(104.0, side)) + 2.5
    ym_162 = abs(y_foot(162.0, side)) + 2.5
    ym_175 = abs(y_foot(175.0, side)) + 2.5
    ym_194 = abs(y_foot(194.0, side)) + 2.5

    RIB_CHAINS.append((qbez3(p_r2, [94.0, side * ym_92, 68.0], pod_b), 13.0, 9.5, 4.2, 3.6, 1.4))
    RIB_CHAINS.append((qbez3(p_r2, [106.0, side * ym_104, 56.0], pod_m), 10.5, 8.0, 3.8, 3.4, 1.2))
    RIB_CHAINS.append((qbez3(p_m1, [162.0, side * ym_162, 62.0], pod_m), 12.0, 8.5, 4.2, 3.6, 1.4))
    RIB_CHAINS.append((qbez3(p_m1, [174.0, side * ym_175, 50.0], pod_f), 10.5, 8.0, 3.8, 3.4, 1.2))
    RIB_CHAINS.append((qbez3(p_b1, [194.0, side * ym_194, 42.0], pod_f), 9.5, 7.0, 3.6, 3.2, 1.0))

xs = np.arange(70.0, 218.0, R, dtype=f32)
ys = np.arange(-54.0, 54.0, R, dtype=f32)
zs = np.arange(18.0, 136.0, R, dtype=f32)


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

    # True smooth curved teardrop outer shell (no boxy rectangular outer corner!)
    t_x = np.clip((lx + 38.0) / 82.0, 0.0, 1.0)
    env_h = (WALL + PIN_H + 3.5) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.42
    env_w = (PIN_W * 0.5 + WALL + 5.0) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.38
    teardrop_env = smax(
        smax(lx - 44.0, -38.0 - lx, 6.0),
        smax(np.abs(ly) - np.maximum(env_w, 6.0), smax(-lz, lz - np.maximum(env_h, 4.0), 6.0), 6.0),
        6.0,
    )
    # Soft local wall around internal cavity, heavily rounded so it stays inside teardrop silhouette
    cav_wall = smax(
        smax(np.abs(lx) - (PIN_L * 0.5 + WALL), np.abs(ly) - (PIN_W * 0.5 + WALL), 8.0),
        smax(-lz, lz - (WALL + PIN_H + 1.5), 8.0),
        8.0,
    )
    pod_shell = smin(teardrop_env, cav_wall, 4.5)

    ribs_sdf = np.full(pod_shell.shape, 1e3, f32)
    for pts, w0, w1, th0, th1, wamp in RIB_CHAINS:
        if pts[:, 0].max() + 10 < xc[0] or pts[:, 0].min() - 10 > xc[-1]:
            continue
        ribs_sdf = smin(ribs_sdf, ribbon_chain_sdf(x, y, z, pts, w0, w1, th0, th1, wamp), 3.0)

    unified = smin(pod_shell, ribs_sdf, 4.0)

    # 95A<->90A snap-peg pins (dia 5.0 mm, 3.5 mm deep) at R2 (84), M1 (180), B1 (208)
    for rx in (84.0, 180.0, 208.0):
        for side in (-1, 1):
            ry = side * (abs(y_foot(rx, side)) + 0.5)
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((rz - 3.5) - z, z - (rz + 1.0)))
            unified = np.minimum(unified, pin)

    # Clear inside foot dorsum under pod seat
    dors_cl = np.interp(x, DX, DH, left=DH[0], right=DH[-1]).astype(f32) + z_foot(x).astype(f32) + INSERT_T + 2.0
    foot_clear = smax(np.abs(y) - 24.0, z - dors_cl, 2.0)
    unified = smax(unified, -foot_clear, 1.5)

    # Pod inside cavity (50 x 39 x 25 mm)
    inside = np.maximum(
        np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
        np.maximum(WALL - lz, lz - (WALL + PIN_H)),
    )
    # Clean top lid opening (all the way up)
    lid_open = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
        (WALL + PIN_H - 2.2) - lz,
    )
    # Lateral-angled 90-deg upward USB-C throat (shifted y=-6 mm lateral to clear anterior ankle crease)
    usb_cz = WALL + 15.2
    usb_cut = np.maximum(
        np.maximum(lx - (-PIN_L * 0.5 + 1.5), np.abs(ly - (-6.0)) - USB_W * 0.5),
        (usb_cz - USB_H * 0.5) - lz,
    )
    # Wire entry port at front-medial
    wire_port = np.maximum(
        np.sqrt((ly - 10.0) ** 2 + (lz - (WALL + 5.0)) ** 2) - 3.2,
        np.maximum((PIN_L * 0.5 - 2.0) - lx, lx - (PIN_L * 0.5 + 10.0)),
    )
    # Open-top wire groove along medial M1 strap (y > 0, x=142..166)
    med_groove = np.maximum(
        np.maximum(np.maximum(140.0 - x, x - 166.0), np.abs(y - (abs(y_foot(150.0, 1)) + 3.0)) - 3.0),
        np.abs(z - (z_foot(x) + 18.0 + (x - 140.0) * 1.2)) - 3.0,
    )

    cuts = np.minimum(np.minimum(inside, lid_open), np.minimum(usb_cut, np.minimum(wire_port, med_groove)))
    return np.maximum(unified, -cuts)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_cage_pod(xs[i:i + CH])
print(f"Cage+Pod v3 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=4)
cage_tm = max(cage_tm.split(only_watertight=False), key=lambda q: q.area)
if cage_tm.volume < 0:
    cage_tm.invert()

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v3.stl"))
print(f"cage+pod v3: watertight={cage_tm.is_watertight} vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# ---------- Exact build123d B-Rep Snap Lid (laid flat for printing) + PLA Tray ----------
with bd.BuildPart() as lid_bp:
    # Base plug that drops into 47x36 opening
    bd.Box(PIN_L - 3.4, PIN_W - 3.4, 2.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Top lip with rounded corners
    with bd.Locations((0, 0, 2.2)):
        bd.Box(PIN_L - 0.8, PIN_W - 0.8, 1.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # 4 snap-fit beads on lateral/medial sides of plug
    for sx in (-12.0, 12.0):
        for sy in (-(PIN_W - 3.4) * 0.5, (PIN_W - 3.4) * 0.5):
            with bd.Locations((sx, sy, 1.0)):
                bd.Sphere(0.9)
    # Rear USB-C cable U-notch (at -X, Y=-6 mm lateral)
    with bd.Locations((-(PIN_L * 0.5 - 2.0), -6.0, 0)):
        bd.Box(10.0, USB_W + 1.0, 6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

lid_stl = os.path.join(ROOT, "models", "talon_pod_lid_v3.stl")
bd.export_stl(lid_bp.part, lid_stl)
lid_check = trimesh.load(lid_stl)
print(f"pod lid v3 (build123d): watertight={lid_check.is_watertight} vol={lid_check.volume/1000:.2f} cm3")

with bd.BuildPart() as tray_bp:
    bd.Box(PIN_L - 1.0, PIN_W - 1.0, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Side retention rails for 170-pt breadboard (47x35)
    for sy in (-(PIN_W - 2.5) * 0.5, (PIN_W - 2.5) * 0.5):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 3.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

tray_stl = os.path.join(ROOT, "models", "talon_pod_tray_v3.stl")
bd.export_stl(tray_bp.part, tray_stl)
tray_check = trimesh.load(tray_stl)
print(f"pod tray v3 (build123d): watertight={tray_check.is_watertight} vol={tray_check.volume/1000:.2f} cm3 ({time.time() - T0:.1f}s)")
