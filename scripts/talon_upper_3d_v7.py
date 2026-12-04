"""TALON 3D v7 Upper Shells, Tongue, and Split 90A Insert.

Locks Cassius's v6 pre-round answers:
- 1A: Generous 135 x 65 mm min throat opening (x=18..154, |y-yc|<=32.5) with smooth 8 mm rolled collar bead.
- 2A: Sculpted 26 mm rear Achilles heel cup tapering smoothly to 20 mm under ankle bones (no jagged ears).
- Smooth continuous graded upper perforation (no framed blocks, no vamp slits, >=8 mm solid margin at edges).
- Toe-touch 6.5x0.4 mm outer pad + 2.4 mm hole + internal wire groove to M1 (x=180).
- Split 90A insert at x=116 with 1 mm overlapping lip + 1.5 mm FSR domes + 1.5 mm ToF stiffening bridge.

Usage: .venv/bin/python scripts/talon_upper_3d_v7.py [voxel_mm]
"""
import json
import os
import sys
import time
import numpy as np
from matplotlib.path import Path
from scipy import ndimage
from shapely.geometry import Polygon
from skimage.measure import marching_cubes
import trimesh
import manifold3d as mf

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T = PJ["shoe"], PJ["shoe"]["talon"]
OL = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s1.06.json")))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.45
f32 = np.float32

L = OL["length"]
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]
SPRING, SPRING_X = P["toe_spring_assumed"], P["ball_x"] + 5
INSERT_T = P["insole_t_assumed"]
DX, DH = np.array(T["dorsum_h_assumed"]).T
UPPER = T["upper"]
THROAT_X0 = UPPER["throat_x_start_assumed"]
THROAT_X1 = THROAT_X0 + UPPER["throat_length_decided"]
THROAT_HALF_WIDTH = UPPER["throat_width_decided"] * 0.5
SPLIT_X = float(T["split_x_assumed"])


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


def z_dorsum(x):
    return z_foot(x) + INSERT_T + np.interp(x, DX, DH, left=DH[0], right=DH[-1])


foot_poly = Polygon(OL["points"])
insole_poly = foot_poly.buffer(-1.0, 48)

r2 = 0.25
X2 = np.arange(-10, L + 10, r2)
Y2 = np.arange(-70, 70, r2)
GX, GY = np.meshgrid(X2, Y2, indexing="ij")
pts_grid = np.c_[GX.ravel(), GY.ravel()]
inside_foot = Path(np.array(foot_poly.exterior.coords)).contains_points(pts_grid).reshape(GX.shape)
inside_ins = Path(np.array(insole_poly.exterior.coords)).contains_points(pts_grid).reshape(GX.shape)

D_FOOT = np.where(
    inside_foot,
    -ndimage.distance_transform_edt(inside_foot),
    ndimage.distance_transform_edt(~inside_foot),
).astype(f32) * r2
D_INS = np.where(
    inside_ins,
    -ndimage.distance_transform_edt(inside_ins),
    ndimage.distance_transform_edt(~inside_ins),
).astype(f32) * r2

X_PROF = np.arange(0, L + 1, 1.0)
Y_LAT = np.zeros_like(X_PROF)
Y_MED = np.zeros_like(X_PROF)
for i, xv in enumerate(X_PROF):
    ix = int(np.clip(round((xv - X2[0]) / r2), 0, len(X2) - 1))
    ys_ = Y2[inside_foot[ix]]
    if len(ys_):
        Y_LAT[i], Y_MED[i] = ys_.min(), ys_.max()
    elif i > 0:
        Y_LAT[i], Y_MED[i] = Y_LAT[i - 1], Y_MED[i - 1]


def y_center_of(x):
    return 0.5 * (np.interp(x, X_PROF, Y_LAT) + np.interp(x, X_PROF, Y_MED))


def y_halfw_of(x):
    return 0.5 * (np.interp(x, X_PROF, Y_MED) - np.interp(x, X_PROF, Y_LAT))


def mc_extract(F, xs, ys, zs, name=None, smooth_iters=5):
    F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
    v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
    v += [xs[0], ys[0], zs[0]]
    tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
    if smooth_iters > 0:
        trimesh.smoothing.filter_taubin(tm, lamb=0.45, nu=-0.48, iterations=smooth_iters)
    tm = require_single_component(tm, name or "unnamed marching-cubes mesh")
    if tm.volume < 0:
        tm.invert()
    if name:
        tm.export(os.path.join(ROOT, "models", name))
        print(f"{name}: watertight={tm.is_watertight} components=1 vol={tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
    return tm


def trimesh_to_manifold(tm):
    mm = mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32))
    mm.merge()
    return mf.Manifold(mm)


def manifold_to_trimesh(m):
    mm = m.to_mesh()
    tm = trimesh.Trimesh(np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts), process=True)
    tm = require_single_component(tm, "manifold conversion v7")
    if tm.volume < 0:
        tm.invert()
    return tm


# ---------- 1. Watertight Split 90A Insert (x=116 with 1 mm overlapping lip) ----------
xs_i = np.arange(-2.0, L + 4.0, R, dtype=f32)
ys_i = np.arange(-58.0, 58.0, R, dtype=f32)
zs_i = np.arange(14.0, 52.0, R, dtype=f32)
Fi = np.empty((len(xs_i), len(ys_i), len(zs_i)), f32)
for i in range(0, len(xs_i), 24):
    xc = xs_i[i:i + 24]
    X, Y = np.meshgrid(xc, ys_i, indexing="ij")
    d_ins = ndimage.map_coordinates(D_INS, [(X - X2[0]) / r2, (Y - Y2[0]) / r2], order=1, mode="nearest").astype(f32)[:, :, None]
    x = xc[:, None, None]
    y = ys_i[None, :, None]
    z = zs_i[None, None, :]
    zf = z_foot(x).astype(f32)
    ins = smax(d_ins, smax(zf - z, z - (zf + INSERT_T), 1.0), 1.0)
    for fx, fy in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        fy_abs = float(y_center_of(fx)) + fy
        r_p = np.sqrt((x - fx) ** 2 + (y - fy_abs) ** 2)
        dome_z = zf - 1.5 * np.maximum(1.0 - (r_p / 5.0) ** 2, 0.0)
        puck = smax(r_p - 5.0, smax(dome_z - z, z - (zf + 0.5), 0.5), 0.5)
        ins = smin(ins, puck, 0.6)
    tof_rib = smax(np.maximum(np.abs(x - 140.0) - 13.0, np.abs(y - 6.0) - 9.5), smax((zf - 1.5) - z, z - (zf + 0.5), 0.4), 0.4)
    ins = smin(ins, tof_rib, 0.5)
    Fi[i:i + 24] = ins

ins_tm = mc_extract(Fi, xs_i, ys_i, zs_i, smooth_iters=0)
del Fi
mf_ins = trimesh_to_manifold(ins_tm)
# 1 mm overlapping step-lap at x=116
z_mid_116 = float(z_foot(116.0)) + INSERT_T * 0.5
bh_lo = mf.Manifold.cube([126.0, 140.0, 80.0], center=False).translate([-10.0, -70.0, 0.0])
bh_lip = mf.Manifold.cube([3.0, 140.0, 80.0], center=False).translate([115.0, -70.0, z_mid_116])
heel_ins = manifold_to_trimesh(mf_ins ^ (bh_lo + bh_lip))
front_ins = manifold_to_trimesh(mf_ins - (bh_lo + bh_lip))
heel_ins = require_single_component(heel_ins, "insert heel v7")
front_ins = require_single_component(front_ins, "insert forefoot v7")
heel_ins.export(os.path.join(ROOT, "models", "talon_insert_v7_heel.stl"))
front_ins.export(os.path.join(ROOT, "models", "talon_insert_v7_front.stl"))
print(f"insert_v7_heel: watertight={heel_ins.is_watertight} components=1 vol={heel_ins.volume/1000:.1f}")
print(f"insert_v7_front: watertight={front_ins.is_watertight} components=1 vol={front_ins.volume/1000:.1f}")


# ---------- 2. Last SDF helper (smooth Achilles heel curve) ----------
def eval_last_sdf(xc, ys, zs):
    X, Y = np.meshgrid(xc, ys, indexing="ij")
    d_foot = ndimage.map_coordinates(D_FOOT, [(X - X2[0]) / r2, (Y - Y2[0]) / r2], order=1, mode="nearest").astype(f32)[:, :, None]
    x = xc[:, None, None]
    y = ys[None, :, None]
    z = zs[None, None, :]
    zf = z_foot(x).astype(f32) + INSERT_T
    zd = z_dorsum(x).astype(f32)
    yc = y_center_of(x).astype(f32)
    hw = np.maximum(y_halfw_of(x), 12.0).astype(f32)
    h_arch = np.maximum(zd - zf, 10.0)
    heel_lean = 8.0 * sstep(zf + 8.0, zf + 50.0, z) * (1.0 - sstep(10.0, 45.0, x))
    d_foot_curved = d_foot + np.where(x < 45.0, (x < 25.0) * heel_lean * 0.65, 0.0)
    yn = np.abs(y - yc) / hw
    zn = np.maximum(z - zf, 0.0) / h_arch
    d_arch = (np.sqrt(yn ** 2.4 + zn ** 2.4) - 1.0) * np.minimum(hw, h_arch) * 0.85
    last = smax(smax(d_foot_curved - 0.5, zf - z, 3.0), d_arch, 2.5)
    return last, x, y, z, zf, zd, yc


# ---------- 3. Tongue (90A, 52 mm wide, x=96..178) ----------
xs_u = np.arange(-2.0, L + 6.0, R, dtype=f32)
ys_u = np.arange(-60.0, 60.0, R, dtype=f32)
zs_u = np.arange(16.0, 106.0, R, dtype=f32)

Ft = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u)
    shell = np.maximum(last - 3.0, -last)
    mask = smax(smax(96.0 - x, x - 178.0, 5.0), smax(np.abs(y - yc) - 26.0, (zd - 22.0) - z, 4.0), 4.0)
    Ft[i:i + 24] = smax(shell, mask, 2.5)
mc_extract(Ft, xs_u, ys_u, zs_u, "talon_tongue_v7.stl", smooth_iters=6)
del Ft


# ---------- 4. Upper Shells (135x65 throat, 26 mm Achilles -> 20 mm ankle, smooth perf, toe pad + hole) ----------
Fu = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u)
    shell = np.maximum(last - 2.4, -last)
    # 2A: 26 mm Achilles heel cup tapering smoothly to 20 mm under ankle bones
    achilles = 6.0 * (1.0 - sstep(14.0, 52.0, x))
    collar_z = zf + 20.0 + achilles + 20.0 * sstep(100.0, 165.0, x)
    # 1A: Generous 135 x 58 mm throat opening (x=18..154, |y-yc|<=29.0) with smooth 8 mm rolled collar bead
    throat_x = smax(THROAT_X0 - x, x - THROAT_X1, 12.0)
    throat_z = collar_z - z
    throat_y = np.abs(y - yc) - THROAT_HALF_WIDTH
    throat = smax(throat_x, smax(throat_z, throat_y, 10.0), 10.0)
    upper = smax(shell, -throat, 5.5)
    # Smooth 8 mm rolled collar bead (no jagged edges)
    bead = np.maximum(np.abs(throat) - 4.2, np.abs(last - 1.5) - 4.2)
    upper = smin(upper, bead, 2.0)
    upper = smax(upper, (zf - 1.0) - z, 1.5)

    # Continuous graded upper perforation (no framed blocks, no vamp slits, >= 8 mm from edges)
    px, pz = x / 6.2, z / 6.2
    gx = (np.mod(px + 0.5 * np.floor(pz), 1.0) - 0.5) * 6.2
    gz = (np.mod(pz, 1.0) - 0.5) * 6.2
    fade = (
        sstep(zf + 9.0, zf + 17.0, z)
        * sstep(8.0, 16.0, np.abs(throat))
        * sstep(22.0, 34.0, x)
        * (1.0 - sstep(218.0, 232.0, x))
    )
    perf_r = 1.25 * fade
    perf = np.maximum(np.sqrt(gx ** 2 + gz ** 2) - perf_r, np.abs(last - 1.8) - 1.0)
    upper = np.where(fade > 0.25, smax(upper, -perf, 0.35), upper)

    # Toe-touch 6.5x0.4 mm outer landing pad + 2.4 mm wire entry hole + internal groove to M1 (x=180)
    touch_pad = smax(smax(236.0 - x, x - 256.0, 1.2), np.abs(y - yc) - 3.25, 0.5)
    touch_pad = smax(touch_pad, (zd - 0.6) - z, 0.4)
    touch_hole = np.maximum(np.sqrt((x - 237.0) ** 2 + (y - yc) ** 2) - 1.2, (zd - 5.0) - z)
    t_tw = np.clip((x - 180.0) / 57.0, 0.0, 1.0)
    y_tw = y_center_of(180.0) + 36.0 * (1.0 - t_tw)
    z_tw = z_foot(x) + 8.0 + 10.0 * t_tw
    toe_wire_in = np.maximum(np.maximum(180.0 - x, x - 238.0), np.sqrt((y - y_tw) ** 2 + (z - z_tw) ** 2) - 1.5)
    upper = np.maximum(upper, -np.minimum(touch_pad, np.minimum(touch_hole, toe_wire_in)))
    Fu[i:i + 24] = upper

# Preserve the SDF surface; six Taubin iterations created a detached rear-split sliver.
upper_tm = mc_extract(Fu, xs_u, ys_u, zs_u, smooth_iters=0)
del Fu
mf_up = trimesh_to_manifold(upper_tm)
box_f = mf.Manifold.cube([200.0, 200.0, 140.0], center=False).translate([SPLIT_X, -100.0, -5.0])
box_r = mf.Manifold.cube([SPLIT_X + 36.0, 200.0, 140.0], center=False).translate([-36.0, -100.0, -5.0])

for part_mf, fname in ((mf_up ^ box_f, "talon_upper_v7_front.stl"), (mf_up ^ box_r, "talon_upper_v7_rear.stl")):
    ptm = manifold_to_trimesh(part_mf)
    ptm.export(os.path.join(ROOT, "models", fname))
    print(f"{fname}: watertight={ptm.is_watertight} components=1 vol={ptm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
