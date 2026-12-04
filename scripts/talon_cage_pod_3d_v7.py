"""TALON 3D Cage + Teardrop Pod + build123d Domed Snap Lid & PLA Tray v7.

Locks Cassius's v6 decisions & fixes all v5 blockers:
- Pod height +2.2 mm (PIN_H_CAV = 27.2 mm -> full 25.0 mm usable height under 2.2 mm lid plug).
- 6A: Stepped 52.4x41.4 mm ledge + 52.0x41.0 mm domed teardrop lid + 4 undercut snap beads + top 90A retention band.
- Open-top M1 wire groove + separately generated snap-on cover strip.
- Snap-peg pins at R2=84, M1=180, B1=208 aligned to sole sockets (y_edge - side*4.5).
- Widened PLA pod_tray_v6 rail gap (36.0 mm for 35.0 mm breadboard).
- Zero torn medial strap boolean, zero corrugated pipe, smooth Taubin(6) outer shell.

Usage: .venv/bin/python scripts/talon_cage_pod_3d_v7.py [voxel_mm]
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


# Use sole_plan edge so peg Y matches talon_sole_3d_v7.py exactly!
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

RIB_CHAINS = []
for side in (-1, 1):
    # Roots match sole snap-peg positions (y_edge - side*4.5) cleanly!
    r2_x, m1_x, b1_x = PEG_XS
    p_r2 = np.array([r2_x, y_edge(r2_x, side) - side * PEG_Y_INSET, z_top(r2_x) - 0.5])
    p_m1 = np.array([m1_x, y_edge(m1_x, side) - side * PEG_Y_INSET, z_top(m1_x) - 0.5])
    p_b1 = np.array([b1_x, y_edge(b1_x, side) - side * PEG_Y_INSET, z_top(b1_x) - 0.5])

    pod_b = np.array([124.0, side * (PIN_W * 0.5), z_dorsum(124.0) + 10.0])
    pod_f = np.array([156.0, side * (PIN_W * 0.5), z_dorsum(156.0) + 10.0])

    ym_96 = abs(y_edge(96.0, side)) + 2.5
    ym_164 = abs(y_edge(164.0, side)) + 2.0
    ym_190 = abs(y_edge(190.0, side)) + 1.5

    RIB_CHAINS.append((qbez3(p_r2, [96.0, side * ym_96, 68.0], pod_b), 14.0, 10.0, 5.0, 4.5))
    # Medial M1 strap thickened to 16 x 7 mm to carry open-top wire groove cleanly
    th_m = 7.5 if side > 0 else 5.0
    RIB_CHAINS.append((qbez3(p_m1, [164.0, side * ym_164, 62.0], pod_f), 16.0, 12.0, th_m, th_m - 1.0))
    RIB_CHAINS.append((qbez3(p_b1, [190.0, side * ym_190, 42.0], [164.0, side * ym_164, 62.0]), 11.0, 9.5, 4.2, 4.0))

# Open-top medial M1 wire groove curve (aligned to main_ch at x=180, entering pod above tray rail lz>6.5)
M1_MED_PTS = qbez3(
    [PEG_XS[1], y_edge(PEG_XS[1], 1) - 1.0, z_top(PEG_XS[1]) + 1.0],
    [164.0, abs(y_edge(164.0, 1)) + 1.5, 62.0],
    [156.0, PIN_W * 0.5 - 1.0, z_dorsum(156.0) + 11.5],
    n=24,
)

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
        smax(-lz, lz - (WALL + PIN_H_CAV + 1.5), 7.0),
        7.0,
    )
    pod_shell = smin(teardrop_env, cav_wall, 4.0)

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

    ribs_sdf = np.full(pod_shell.shape, 1e3, f32)
    for pts, w0, w1, th0, th1 in RIB_CHAINS:
        if pts[:, 0].max() + 10 < xc[0] or pts[:, 0].min() - 10 > xc[-1]:
            continue
        ribs_sdf = smin(ribs_sdf, ribbon_chain_sdf(x, y, z, pts, w0, w1, th0, th1), 2.8)

    unified = smin(pod_shell, ribs_sdf, 3.5)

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
    # Open-top 6x4 mm groove along outer face of medial M1 strap (stops 4 mm above sole rim so no bottom notch!)
    wire_groove = np.maximum(
        ribbon_chain_sdf(x, y - 3.5, z, M1_MED_PTS, 5.5, 5.5, 3.2, 3.2),
        (z_top(PEG_XS[1]) + 4.0) - z,
    )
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
print(f"Cage+Pod v7 SDF {F.shape} at {R} mm ({time.time() - T0:.1f}s)")

F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
del F
v += [xs[0], ys[0], zs[0]]
cage_tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(cage_tm, lamb=0.45, nu=-0.48, iterations=6)
cage_tm = require_single_component(cage_tm, "cage/pod v7")
if cage_tm.volume < 0:
    cage_tm.invert()

cage_tm.export(os.path.join(ROOT, "models", "talon_cage_pod_v7.stl"))
print(f"cage+pod v7: watertight={cage_tm.is_watertight} components=1 vol={cage_tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")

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

lid_stl = os.path.join(ROOT, "models", "talon_pod_lid_v7.stl")
bd.export_stl(lid_bp.part, lid_stl)
lid_m = trimesh.load(lid_stl, force="mesh")
mm = mf.Mesh(np.asarray(lid_m.vertices, np.float32), np.asarray(lid_m.faces, np.uint32))
mm.merge()
lid_manifold = mf.Manifold(mm)
lid_mesh = lid_manifold.to_mesh()
lid_clean = trimesh.Trimesh(np.array(lid_mesh.vert_properties)[:, :3], np.array(lid_mesh.tri_verts), process=True)
lid_clean = require_single_component(lid_clean, "pod lid v7")
lid_clean.export(lid_stl)
print(f"pod lid v7: watertight={lid_clean.is_watertight} components=1 vol={lid_clean.volume/1000:.2f} cm3")

T_mat = np.eye(4)
T_mat[:3, :3] = np.array([
    [np.cos(pod_tilt_rad), 0, -np.sin(pod_tilt_rad)],
    [0, 1, 0],
    [np.sin(pod_tilt_rad), 0, np.cos(pod_tilt_rad)],
])
T_mat[:3, 3] = pod_org + T_mat[:3, :3] @ np.array([0.0, 0.0, WALL + PIN_H_CAV - 2.2])
lid_placed = lid_clean.copy()
lid_placed.apply_transform(T_mat)
lid_placed.export(os.path.join(ROOT, "models", "talon_pod_lid_v7_placed.stl"))

# Widened 36.0 mm rail-to-rail PLA tray (38.4 mm outer <= 39.0 mm inside)
with bd.BuildPart() as tray_bp:
    bd.Box(PIN_L - 1.0, 38.4, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    for sy in (-18.6, 18.6):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 3.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
tray_stl = os.path.join(ROOT, "models", "talon_pod_tray_v7.stl")
bd.export_stl(tray_bp.part, tray_stl)
tray_check = require_single_component(trimesh.load(tray_stl, force="mesh"), "pod tray v7")
print(f"pod tray v7: watertight={tray_check.is_watertight} components=1 vol={tray_check.volume/1000:.2f} cm3 ({time.time() - T0:.1f}s)")

cover_path = M1_MED_PTS.copy()
cover_path[:, 1] += 3.5
cover_profile = Polygon([
    (0.6, -6.0), (0.6, 6.0), (-2.0, 6.0), (-2.0, 4.8),
    (-0.6, 4.8), (-0.6, -4.8), (-2.0, -4.8), (-2.0, -6.0),
])
cover_tm = trimesh.creation.sweep_polygon(cover_profile, cover_path)
cover_tm = require_single_component(cover_tm, "M1 cover v7")
cover_tm.export(os.path.join(ROOT, "models", "talon_m1_cover_v7.stl"))
print(f"M1 cover v7: watertight={cover_tm.is_watertight} components=1 vol={cover_tm.volume/1000:.2f} cm3")
