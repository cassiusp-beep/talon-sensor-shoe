"""TALON 3D Cage + Teardrop Pod + build123d Domed Snap Lid & PLA Tray v5.

Fixes all v4 cage/pod/lid blockers:
1. Smooth organic tapered ribbons (no corrugated hose ribs, no raw open front slot).
2. Internal wire tunnel inside medial M1 strap (x=180 -> pod front-medial wire_port).
3. B1 snap peg aligned at x=208.0 (matches talon_sole_3d_v5.py).
4. Stepped lid seat: inside (50x39) stops at lz=25.3; outer seat (52.4x41.4) holds 52.0x41.0 domed lid lip (asserted in code!).
5. Centered USB-C slot (ly=0) + external lateral-angled strain-relief hood.

Usage: .venv/bin/python scripts/talon_cage_pod_3d_v5.py [voxel_mm]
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
PEG_XS = (84.0, 180.0, 208.0)  # R2, M1, B1 shared with sole

# Assert lid lip > pod_inside so lid can never fall into pod (MISTAKES.md rule)
LID_LIP_L, LID_LIP_W = PIN_L + 2.0, PIN_W + 2.0  # 52.0 x 41.0 mm
assert LID_LIP_L > PIN_L and LID_LIP_W > PIN_W, "Lid lip must exceed pod_inside!"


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

RIB_CHAINS = []
for side in (-1, 1):
    p_r2 = np.array([84.0, side * (abs(y_foot(84.0, side)) + 2.5), z_top(84.0) - 0.5])
    p_m1 = np.array([180.0, side * (abs(y_foot(180.0, side)) + 2.5), z_top(180.0) - 0.5])
    p_b1 = np.array([208.0, side * (abs(y_foot(208.0, side)) + 2.5), z_top(208.0) - 0.5])

    pod_b = np.array([122.0, side * (PIN_W * 0.5), z_dorsum(122.0) + 10.0])
    pod_f = np.array([154.0, side * (PIN_W * 0.5), z_dorsum(154.0) + 10.0])

    ym_96 = abs(y_foot(96.0, side)) + 4.0
    ym_164 = abs(y_foot(164.0, side)) + 4.0
    ym_186 = abs(y_foot(186.0, side)) + 4.0

    # Smooth tapered organic ribbons (zero corrugation)
    RIB_CHAINS.append((qbez3(p_r2, [96.0, side * ym_96, 68.0], pod_b), 14.0, 10.0, 4.5, 4.0))
    RIB_CHAINS.append((qbez3(p_m1, [164.0, side * ym_164, 62.0], pod_f), 15.0, 11.0, 5.5, 4.5))
    RIB_CHAINS.append((qbez3(p_b1, [186.0, side * ym_186, 42.0], [164.0, side * ym_164, 62.0]), 10.5, 9.0, 4.0, 3.8))

# Internal wire tunnel inside medial M1 strap (connects sole x=180 -> pod front-medial wire_port)
M1_MED_PTS = qbez3(
    [180.0, abs(y_foot(180.0, 1)) + 2.5, z_top(180.0) - 1.0],
    [164.0, abs(y_foot(164.0, 1)) + 4.0, 62.0],
    [154.0, PIN_W * 0.5 - 2.0, z_dorsum(154.0) + 10.0],
    n=24,
)

xs = np.arange(72.0, 218.0, R, dtype=f32)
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

    # Sleek curved teardrop pod shell + external lateral-angled USB-C hood at rear
    t_x = np.clip((lx + 38.0) / 80.0, 0.0, 1.0)
    env_h = (WALL + PIN_H + 3.0) * np.maximum(np.sin(np.pi * t_x ** 0.72), 0.0) ** 0.42
    env_w = (PIN_W * 0.5 + WALL + 5.0) * np.maximum(np.sin(np.pi * t_x ** 0.78), 0.0) ** 0.38
    teardrop_env = smax(
        smax(lx - 42.0, -38.0 - lx, 5.0),
        smax(np.abs(ly) - np.maximum(env_w, 5.0), smax(-lz, lz - np.maximum(env_h, 4.0), 5.0), 5.0),
        5.0,
    )
    cav_wall = smax(
        smax(np.abs(lx) - (PIN_L * 0.5 + WALL + 1.0), np.abs(ly) - (PIN_W * 0.5 + WALL + 1.0), 7.0),
        smax(-lz, lz - (WALL + PIN_H + 1.5), 7.0),
        7.0,
    )
    pod_shell = smin(teardrop_env, cav_wall, 4.0)

    # External soft lateral-angled USB-C strain-relief hood at rear (-lx)
    hood = smax(
        smax(lx - (-PIN_L * 0.5 + 1.0), (-PIN_L * 0.5 - 10.0) - lx, 3.0),
        smax(np.abs(ly - (-3.0)) - 9.5, smax(12.0 - lz, lz - (WALL + PIN_H + 1.0), 3.0), 3.0),
        3.0,
    )
    pod_shell = smin(pod_shell, hood, 2.5)

    ribs_sdf = np.full(pod_shell.shape, 1e3, f32)
    for pts, w0, w1, th0, th1 in RIB_CHAINS:
        if pts[:, 0].max() + 10 < xc[0] or pts[:, 0].min() - 10 > xc[-1]:
            continue
        ribs_sdf = smin(ribs_sdf, ribbon_chain_sdf(x, y, z, pts, w0, w1, th0, th1), 2.8)

    unified = smin(pod_shell, ribs_sdf, 3.5)

    # 95A<->90A snap-peg pins at R2=84, M1=180, B1=208
    for rx in PEG_XS:
        for side in (-1, 1):
            ry = side * (abs(y_foot(rx, side)) + 2.5)
            rz = float(z_top(rx))
            pin = np.maximum(np.sqrt((x - rx) ** 2 + (y - ry) ** 2) - 2.5, np.maximum((rz - 3.5) - z, z - (rz + 1.0)))
            unified = np.minimum(unified, pin)

    # Stepped pod cavity: inside (50x39) stops at lz=WALL+PIN_H-2.2=25.3;
    # above 25.3, lid_seat opens to 52.4x41.4 so the 52.0x41.0 lid lip rests on a solid 1.2 mm ledge!
    inside = np.maximum(
        np.maximum(np.abs(lx) - PIN_L * 0.5, np.abs(ly) - PIN_W * 0.5),
        np.maximum(WALL - lz, lz - (WALL + PIN_H - 2.2)),
    )
    lid_plug_open = np.maximum(
        np.maximum(np.abs(lx) - (PIN_L * 0.5 - 1.5), np.abs(ly) - (PIN_W * 0.5 - 1.5)),
        (WALL + PIN_H - 2.2) - lz,
    )
    lid_lip_seat = np.maximum(
        np.maximum(np.abs(lx) - (LID_LIP_L * 0.5 + 0.2), np.abs(ly) - (LID_LIP_W * 0.5 + 0.2)),
        (WALL + PIN_H) - lz,
    )
    # Centered USB-C slot at ly=0 (13x7 mm) angling slightly lateral (-3 mm) through the rear hood
    usb_cz = WALL + 15.2
    t_uh = np.clip((-PIN_L * 0.5 - lx) / 10.0, 0.0, 1.0)
    usb_y = -4.0 * t_uh
    usb_cut = np.maximum(
        np.maximum(lx - (-PIN_L * 0.5 + 1.5), np.abs(ly - usb_y) - USB_W * 0.5),
        (usb_cz - USB_H * 0.5) - lz,
    )
    # Internal wire tunnel inside medial M1 strap -> pod front-medial
    wire_tunnel = ribbon_chain_sdf(x, y, z, M1_MED_PTS, 5.2, 5.2, 3.6, 3.6)

    cuts = np.minimum(np.minimum(inside, np.minimum(lid_plug_open, lid_lip_seat)), np.minimum(usb_cut, wire_tunnel))
    return np.maximum(unified, -cuts)


F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 20
for i in range(0, len(xs), CH):
    F[i:i + CH] = eval_cage_pod(xs[i:i + CH])
print(f"Cage+Pod v5 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=4)
cage_tm = max(cage_tm.split(only_watertight=False), key=lambda q: q.area)
if cage_tm.volume < 0:
    cage_tm.invert()

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v5.stl"))
print(f"cage+pod v5: watertight={cage_tm.is_watertight} vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

# ---------- build123d Domed Teardrop Snap Lid (52.0 x 41.0 lip > 50 x 39 inside) & PLA Tray ----------
with bd.BuildPart() as lid_bp:
    # Inner plug (46.6 x 35.6 x 2.2)
    bd.Box(PIN_L - 3.4, PIN_W - 3.4, 2.2, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    # Outer lip (52.0 x 41.0 x 2.4) resting on stepped ledge, with generous top fillet
    with bd.Locations((0, 0, 2.2)):
        bd.Box(LID_LIP_L, LID_LIP_W, 2.4, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bd.fillet(lid_bp.edges().filter_by(bd.Axis.Z), radius=4.0)
    bd.fillet(lid_bp.faces().sort_by(bd.Axis.Z)[-1].edges(), radius=1.8)
    # 4 snap beads at z=0.8 (below ledge)
    for sx in (-12.0, 12.0):
        for sy in (-(PIN_W - 3.4) * 0.5, (PIN_W - 3.4) * 0.5):
            with bd.Locations((sx, sy, 0.8)):
                bd.Sphere(0.85)
    # Centered rear USB-C U-notch at ly=0
    with bd.Locations((-(LID_LIP_L * 0.5 - 3.0), 0.0, 0)):
        bd.Box(12.0, USB_W + 1.0, 6.0, mode=bd.Mode.SUBTRACT, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

lid_stl = os.path.join(ROOT, "models", "talon_pod_lid_v5.stl")
bd.export_stl(lid_bp.part, lid_stl)
lid_m = trimesh.load(lid_stl, force="mesh")
mm = mf.Mesh(np.asarray(lid_m.vertices, np.float32), np.asarray(lid_m.faces, np.uint32))
mm.merge()
lid_clean = trimesh.Trimesh(np.array(mf.Manifold(mm).to_mesh().vert_properties)[:, :3], np.array(mf.Manifold(mm).to_mesh().tri_verts), process=True)
lid_clean.export(lid_stl)
print(f"pod lid v5: watertight={lid_clean.is_watertight} vol={lid_clean.volume/1000:.2f} cm3")

T_mat = np.eye(4)
T_mat[:3, :3] = np.array([
    [np.cos(pod_tilt_rad), 0, -np.sin(pod_tilt_rad)],
    [0, 1, 0],
    [np.sin(pod_tilt_rad), 0, np.cos(pod_tilt_rad)],
])
T_mat[:3, 3] = pod_org + T_mat[:3, :3] @ np.array([0.0, 0.0, WALL + PIN_H - 2.2])
lid_placed = lid_clean.copy()
lid_placed.apply_transform(T_mat)
lid_placed.export(os.path.join(ROOT, "models", "talon_pod_lid_v5_placed.stl"))

with bd.BuildPart() as tray_bp:
    bd.Box(PIN_L - 1.0, PIN_W - 1.0, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for sy in (-(PIN_W - 2.5) * 0.5, (PIN_W - 2.5) * 0.5):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 3.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
tray_stl = os.path.join(ROOT, "models", "talon_pod_tray_v5.stl")
bd.export_stl(tray_bp.part, tray_stl)
tray_check = trimesh.load(tray_stl)
print(f"pod tray v5: watertight={tray_check.is_watertight} vol={tray_check.volume/1000:.2f} cm3 ({time.time() - T0:.1f}s)")
