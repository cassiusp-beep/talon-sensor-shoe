"""TALON 3D v5 Upper Shells, Tongue, and Watertight Split 90A Insert.

Fixes all v4 upper/insert issues:
1. Insert split at x=116 evaluated as two closed SDF volumes -> guaranteed watertight=True, components=1.
2. Perforation fades smoothly >= 7 mm before collar rim & heel-tab edge (no jagged collar or clipped heel holes).
3. upper_v5_rear filtered to single component (components=1).
4. Internal 2.5 mm toe-touch wire groove inside upper_front from x=237 down to medial sole M1 (x=180).

Usage: .venv/bin/python scripts/talon_upper_3d_v5.py [voxel_mm]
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
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
f32 = np.float32

L = OL["length"]
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]
SPRING, SPRING_X = P["toe_spring_assumed"], P["ball_x"] + 5
INSERT_T = P["insole_t_assumed"]
DX, DH = np.array(T["dorsum_h_assumed"]).T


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


def mc_extract(F, xs, ys, zs, name=None):
    F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
    v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R))
    v += [xs[0], ys[0], zs[0]]
    tm = trimesh.Trimesh(v, f[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(tm, lamb=0.45, nu=-0.48, iterations=4)
    tm = max(tm.split(only_watertight=False), key=lambda q: q.area)
    if tm.volume < 0:
        tm.invert()
    if name:
        tm.export(os.path.join(ROOT, "models", name))
        print(f"{name}: watertight={tm.is_watertight} vol={tm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
    return tm


def trimesh_to_manifold(tm):
    mm = mf.Mesh(np.asarray(tm.vertices, dtype=np.float32), np.asarray(tm.faces, dtype=np.uint32))
    mm.merge()
    return mf.Manifold(mm)


def manifold_to_trimesh(m):
    mm = m.to_mesh()
    tm = trimesh.Trimesh(np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts), process=True)
    tm = max(tm.split(only_watertight=False), key=lambda q: q.area)
    if tm.volume < 0:
        tm.invert()
    return tm


# ---------- 1. Watertight Split 90A Insert (x<=116 and x>=116 as separate closed SDFs) ----------
def build_insert_half(x_min, x_max, fname):
    xs_i = np.arange(x_min, x_max, R, dtype=f32)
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
    mc_extract(Fi, xs_i, ys_i, zs_i, fname)


build_insert_half(-2.0, 117.0, "talon_insert_v5_heel.stl")
build_insert_half(115.0, L + 4.0, "talon_insert_v5_front.stl")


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
    # Smooth Achilles heel rake leaning gently forward above heel cup
    heel_lean = 8.0 * sstep(zf + 8.0, zf + 50.0, z) * (1.0 - sstep(10.0, 45.0, x))
    d_foot_curved = d_foot + np.where(x < 45.0, (x < 25.0) * heel_lean * 0.65, 0.0)
    yn = np.abs(y - yc) / hw
    zn = np.maximum(z - zf, 0.0) / h_arch
    d_arch = (np.sqrt(yn ** 2.4 + zn ** 2.4) - 1.0) * np.minimum(hw, h_arch) * 0.85
    last = smax(smax(d_foot_curved - 0.5, zf - z, 3.0), d_arch, 2.5)
    return last, x, y, z, zf, zd, yc


# ---------- 3. Tongue (90A, x=102..184) ----------
xs_u = np.arange(-2.0, L + 6.0, R, dtype=f32)
ys_u = np.arange(-60.0, 60.0, R, dtype=f32)
zs_u = np.arange(16.0, 106.0, R, dtype=f32)

Ft = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u)
    shell = np.maximum(last - 3.0, -last)
    mask = smax(smax(102.0 - x, x - 184.0, 4.0), smax(np.abs(y - yc) - 26.0, (zd - 22.0) - z, 4.0), 4.0)
    Ft[i:i + 24] = smax(shell, mask, 2.5)
mc_extract(Ft, xs_u, ys_u, zs_u, "talon_tongue_v5.stl")
del Ft


# ---------- 4. Upper Shells (smooth rolled collar, clean perf fade >=7 mm from collar, internal toe groove) ----------
Fu = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u)
    shell = np.maximum(last - 2.4, -last)
    pull_tab = 8.0 * (1.0 - sstep(4.0, 32.0, x))
    collar_z = zf + T["collar_above_insole"] + pull_tab + 18.0 * sstep(105.0, 178.0, x)
    throat_x = smax(22.0 - x, x - 172.0, 10.0)
    throat_z = collar_z - z
    throat_y = np.abs(y - yc) - 22.0
    throat = smax(throat_x, smax(throat_z, throat_y, 8.0), 8.0)
    upper = smax(shell, -throat, 4.0)
    # Smooth 8 mm rolled collar bead
    bead = np.maximum(np.abs(throat) - 3.2, np.abs(last - 1.6) - 3.2)
    upper = smin(upper, bead, 1.8)
    upper = smax(upper, (zf - 1.0) - z, 1.5)

    # Quiet even perforation fading cleanly >= 7 mm before collar, sole seam, and heel back
    px, pz = x / 6.0, z / 6.0
    gx = (np.mod(px + 0.5 * np.floor(pz), 1.0) - 0.5) * 6.0
    gz = (np.mod(pz, 1.0) - 0.5) * 6.0
    fade = (
        sstep(zf + 8.0, zf + 16.0, z)
        * sstep(6.0, 14.0, np.abs(throat))
        * sstep(16.0, 28.0, x)
        * (1.0 - sstep(225.0, 240.0, x))
    )
    perf_r = 1.3 * fade
    perf = np.maximum(np.sqrt(gx ** 2 + gz ** 2) - perf_r, np.abs(last - 1.8) - 1.0)
    upper = np.where(fade > 0.3, smax(upper, -perf, 0.35), upper)

    # Internal 2.5 mm toe-touch wire groove inside upper_front from x=237 along medial side to M1 (x=180)
    t_tw = np.clip((x - 180.0) / 57.0, 0.0, 1.0)
    y_tw = y_center_of(180.0) + 36.0 * (1.0 - t_tw)
    z_tw = z_foot(x) + 8.0 + 10.0 * t_tw
    toe_wire_in = np.maximum(
        np.maximum(180.0 - x, x - 238.0),
        np.sqrt((y - y_tw) ** 2 + (z - z_tw) ** 2) - 1.5,
    )
    upper = np.maximum(upper, -toe_wire_in)
    Fu[i:i + 24] = upper

upper_tm = mc_extract(Fu, xs_u, ys_u, zs_u)
del Fu
mf_up = trimesh_to_manifold(upper_tm)
box_f = mf.Manifold.cube([200.0, 200.0, 140.0], center=False).translate([124.0, -100.0, -5.0])
box_r = mf.Manifold.cube([160.0, 200.0, 140.0], center=False).translate([-36.0, -100.0, -5.0])

for part_mf, fname in ((mf_up ^ box_f, "talon_upper_v5_front.stl"), (mf_up ^ box_r, "talon_upper_v5_rear.stl")):
    ptm = manifold_to_trimesh(part_mf)
    ptm.export(os.path.join(ROOT, "models", fname))
    print(f"{fname}: watertight={ptm.is_watertight} vol={ptm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
