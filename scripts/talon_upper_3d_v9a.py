"""TALON 3D v9 Upper Shells, Tongue, and Split 90A Insert (derived from talon_upper_3d_v9.py).

v9 changes (docs/talon_v7_visual_diagnosis.md, decisions.md 2026-12-03, Cassius):
- Last = inside of Veruzka's v7j shoe x1.06 (references/v7j/last_interior_s1.06.npz, scripts/prep_last_v7j_interior.py)
  from x~50 forward, blended into v7's synthetic heel cup behind it (v7j is open-backed). The v7j roof is used only over
  the toe box (x>=185); behind that its tall instep loop is not a foot surface, so the dorsum table is used there.
- Topline follows v8's z_upper: decision 2A collar (26 mm Achilles -> 20 mm under the ankle), rising to the instep
  between x 40-95 (v7 left the side walls at full last height: 50-70 mm above the insole).
- Fine, even perforation (direction.md), 3.0 mm holes on a 5.0 mm staggered pitch (~29% open; ASSUMED until swatch A3),
  fading solid at the collar, throat, sole join, pod seat and toe pad. Rear upper perforated too.
- Taubin smoothing retried (3 iterations) and kept only if the single-component check still passes.
- Insert and tongue unchanged from v7 apart from file names.

Usage: .venv/bin/python scripts/talon_upper_3d_v9.py [voxel_mm]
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
    """v9a: instep = H_EFF (v7j centre roof from x 145, never below the dorsum table, held level back to x 90)."""
    return z_foot(x) + INSERT_T + np.interp(x, HX_EFF, HH_EFF)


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
    tm = require_single_component(tm, "manifold conversion v9")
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
        dome_z = zf - 0.8 * np.maximum(1.0 - (r_p / 5.0) ** 2, 0.0)   # v9a: preload <= 1 mm (decision); was 1.5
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
heel_ins = require_single_component(heel_ins, "insert heel v9")
front_ins = require_single_component(front_ins, "insert forefoot v9")
heel_ins.export(os.path.join(ROOT, "models", "talon_insert_v9a_heel.stl"))
front_ins.export(os.path.join(ROOT, "models", "talon_insert_v9a_front.stl"))
print(f"insert_v9a_heel: watertight={heel_ins.is_watertight} components=1 vol={heel_ins.volume/1000:.1f}")
print(f"insert_v9a_front: watertight={front_ins.is_watertight} components=1 vol={front_ins.volume/1000:.1f}")


# ---------- 2. Last SDF: v7j interior (x >= ~50) blended into v7's synthetic heel cup ----------
LJ = np.load(os.path.join(ROOT, "references", "v7j", f"last_interior_s{PJ['shoe']['last_scale']:g}.npz"))
LX, LY, LH = LJ["XS"], LJ["YS"], LJ["HS"]


def _fill(a):
    """NaN-fill v7j wall tables: along h from the nearest valid height (vertical walls above v7j's opening),
    then along x from the nearest valid row (rows behind x~45 are empty: v7j has no heel)."""
    a = a.copy()
    for i in range(a.shape[0]):
        ok = ~np.isnan(a[i])
        if ok.any():
            idx = np.where(ok, np.arange(a.shape[1]), 0)
            np.maximum.accumulate(idx, out=idx)
            r = a[i][idx]
            r[:np.argmax(ok)] = a[i][np.argmax(ok)]
            a[i] = r
    rows = np.where(~np.isnan(a).all(axis=1))[0]
    a[:rows[0]] = a[rows[0]]
    a[rows[-1] + 1:] = a[rows[-1]]
    return a


# v9a instep (MISTAKES 2026-12-03): v9 kept the assumed dorsum table here and sat the tongue ~17 mm below the v7j
# interior that is known to fit. H_EFF = max(dorsum table, v7j centre-line roof for x >= 145), then made non-increasing
# from x 90 to the toe (reverse running max) so the instep is never a forward bump; behind x 70 the table is kept.
HX_EFF = np.arange(0.0, L + 1.0, 1.0)
_dt = np.interp(HX_EFF, DX, DH, left=DH[0], right=DH[-1])
_jc = np.array([LJ["roof"][int(np.argmin(abs(LJ["XS"] - xv))), int(np.argmin(abs(LJ["YS"] - LJ["yc"][int(np.argmin(abs(LJ["XS"] - xv)))])))] for xv in HX_EFF])
_jc = ndimage.median_filter(np.where(np.isnan(_jc), -1.0, _jc), 7)
_cand = np.maximum(_dt, np.where(HX_EFF >= 145.0, _jc, -1.0))
_rev = np.maximum.accumulate(_cand[::-1])[::-1]
HH_EFF = _dt + (np.where(HX_EFF >= 90.0, _rev, _rev) - _dt) * sstep(70.0, 90.0, HX_EFF)
json.dump({"x": HX_EFF.tolist(), "h_above_insert": HH_EFF.tolist(), "source": "talon_upper_3d_v9a.py H_EFF"},
          open(os.path.join(ROOT, "references", "v7j", "instep_eff_v9a.json"), "w"))
for _xv in (90, 120, 150, 180, 210, 240):
    _i = int(_xv)
    print(f"instep x{_xv}: table {_dt[_i]:.0f}  v7j {_jc[_i]:.0f}  used {HH_EFF[_i]:.0f} mm above insert")

YLAT_J = ndimage.gaussian_filter(_fill(LJ["y_lat"]), (3.0, 2.0), mode="nearest").astype(f32)  # walls are +-2 mm ragged
YMED_J = ndimage.gaussian_filter(_fill(LJ["y_med"]), (3.0, 2.0), mode="nearest").astype(f32)
# roof above the footbed: dorsum table (v8's +2 mm) behind x 150, v7j vamp/toe-box roof from x 170, blended between.
# Off the foot's top (no measurement) the roof is extended from the nearest measured y, not dropped to the dorsum.
DORS_H = np.interp(LX, HX_EFF, HH_EFF) + 2.0
ROOF_J = LJ["roof"].copy()
for i in range(ROOF_J.shape[0]):
    ok = ~np.isnan(ROOF_J[i])
    ROOF_J[i] = np.interp(LY, LY[ok], ROOF_J[i][ok]) if ok.sum() > 3 else np.nan
ROOF_J = _fill(ROOF_J)
ROOF_J = ndimage.gaussian_filter(ROOF_J, 2.5, mode="nearest")
wj = sstep(150.0, 170.0, LX)[:, None]
ROOF_H = (DORS_H[:, None] * (1.0 - wj) + ROOF_J * wj).astype(f32)


def _grid(arr, i0, i1):
    return ndimage.map_coordinates(arr, [i0, i1], order=1, mode="nearest").astype(f32)


def eval_last_sdf(xc, ys, zs, use_v7j=True):
    X, Y = np.meshgrid(xc, ys, indexing="ij")
    d_foot = ndimage.map_coordinates(D_FOOT, [(X - X2[0]) / r2, (Y - Y2[0]) / r2], order=1, mode="nearest").astype(f32)[:, :, None]
    x = xc[:, None, None]
    y = ys[None, :, None]
    z = zs[None, None, :]
    zf = z_foot(x).astype(f32) + INSERT_T
    zd = z_dorsum(x).astype(f32)
    yc = y_center_of(x).astype(f32)
    # synthetic heel cup (v7)
    hw = np.maximum(y_halfw_of(x), 12.0).astype(f32)
    h_arch = np.maximum(zd - zf, 10.0)
    heel_lean = 8.0 * sstep(zf + 8.0, zf + 50.0, z) * (1.0 - sstep(10.0, 45.0, x))
    d_foot_curved = d_foot + np.where(x < 45.0, (x < 25.0) * heel_lean * 0.65, 0.0)
    yn = np.abs(y - yc) / hw
    zn = np.maximum(z - zf, 0.0) / h_arch
    d_arch = (np.sqrt(yn ** 2.4 + zn ** 2.4) - 1.0) * np.minimum(hw, h_arch) * 0.85
    synth = smax(smax(d_foot_curved - 0.5, zf - z, 3.0), d_arch, 2.5)
    # v7j interior: side walls at height h above the footbed, roof, insole plan outline (+1 mm v7c gap)
    h = np.clip(z - zf, 0.0, LH[-1])
    xi = np.broadcast_to(np.clip(x - LX[0], 0, len(LX) - 1), h.shape)
    yl = _grid(YLAT_J, xi, h)
    ym = _grid(YMED_J, xi, h)
    Xb, Yb = np.broadcast_arrays(x[:, :, 0], Y)
    roof = _grid(ROOF_H, np.clip(Xb - LX[0], 0, len(LX) - 1), np.clip(Yb - LY[0], 0, len(LY) - 1))[:, :, None]
    v7j = smax(smax(yl - y, y - ym, 3.0), smax(zf - z, z - (zf + roof), 3.0), 3.0)
    v7j = smax(v7j, d_foot - 1.0, 2.0)
    w = sstep(50.0, 75.0, x) if use_v7j else 0.0
    last = synth * (1.0 - w) + v7j * w
    return last, x, y, z, zf, zd, yc


def z_topline(x):
    """v8 z_upper with decision 2A at the heel; no trim forward of the instep (x > ~110)."""
    collar = 20.0 + 6.0 * (1.0 - sstep(14.0, 52.0, x))                   # 26 mm Achilles -> 20 mm ankle (2A)
    dors = np.interp(x, DX, DH, left=DH[0], right=DH[-1]) + 6.0
    top = collar + (dors - collar) * sstep(40.0, 95.0, x)
    return z_foot(x) + INSERT_T + top + 200.0 * sstep(95.0, 112.0, x)


# ---------- 3. Tongue (90A, 52 mm wide, x=96..178) ----------
xs_u = np.arange(-2.0, L + 6.0, R, dtype=f32)
ys_u = np.arange(-60.0, 60.0, R, dtype=f32)
zs_u = np.arange(16.0, 130.0, R, dtype=f32)   # v9a: instep raised; 106 clipped the tongue

Ft = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u, use_v7j=False)  # tongue: v7 last (instep = dorsum table either way)
    shell = np.maximum(last - 3.0, -last)
    mask = smax(smax(smax(96.0 - x, np.abs(y - yc) - 26.0, 16.0), x - 168.0, 5.0), (zd - 22.0) - z, 4.0)   # v9a: rounded heel-side corners (v9 read as a square block)
    Ft[i:i + 24] = smax(shell, mask, 2.5)
mc_extract(Ft, xs_u, ys_u, zs_u, "talon_tongue_v9a.stl", smooth_iters=6)
del Ft


# ---------- 4. Upper Shells (135x65 throat, v8/2A topline, fine even perforation, toe pad + hole) ----------
PERF_D, PERF_PITCH = 3.0, 5.0      # ASSUMED until swatch A3 (spec-pair1: bars 1.2-2.0 mm)
Fu = np.empty((len(xs_u), len(ys_u), len(zs_u)), f32)
for i in range(0, len(xs_u), 24):
    xc = xs_u[i:i + 24]
    last, x, y, z, zf, zd, yc = eval_last_sdf(xc, ys_u, zs_u)
    shell = np.maximum(last - 2.4, -last)
    achilles = 6.0 * (1.0 - sstep(14.0, 52.0, x))
    collar_z = zf + 20.0 + achilles + 20.0 * sstep(100.0, 165.0, x)
    throat_x = smax(THROAT_X0 - x, x - THROAT_X1, 12.0)
    throat_z = collar_z - z
    throat_y = np.abs(y - yc) - THROAT_HALF_WIDTH
    throat = smax(throat_x, smax(throat_z, throat_y, 10.0), 10.0)
    # v9a: ONE opening = everything above the topline (v8 z_upper, 2A heel) + the 135x65 instep throat.
    # v7 ran its bead along every face of the throat box, so beads climbed the last's walls to the grid top
    # (the vertical heel tab and the 50-70 mm side walls). Here the bead follows only the opening's rim.
    top_d = (z_topline(x) - z).astype(f32)                 # >0 below the topline
    opening = smin(top_d, throat, 4.0)                    # <0 inside the opening
    upper = smax(shell, -opening, 2.5)
    bead = np.sqrt(opening ** 2 + (last - 1.2) ** 2) - 3.2              # round rolled rim, ~6.4 mm
    bead_top = bead
    upper = smin(upper, bead, 1.5)
    upper = smax(upper, (zf - 1.0) - z, 1.5)
    # v9a: no upper floor inside the insole outline (v9's 1 mm floor sat inside the 4 mm insert: ~15 cm3 overlap);
    # the foot stands on the insert, the insert on the sole; the upper keeps its walls and a ~1 mm lasting margin.
    Xg, Yg = np.meshgrid(xc, ys_u, indexing="ij")
    d_ins_xy = ndimage.map_coordinates(D_INS, [(Xg - X2[0]) / r2, (Yg - Y2[0]) / r2], order=1, mode="nearest").astype(f32)[:, :, None]
    upper = smax(upper, -smax(d_ins_xy, z - (zf + 0.6), 0.5), 0.5)

    # Fine, even perforation: staggered 3.0 mm holes on a 5.0 mm pitch, fading solid near every edge.
    # Holes run along the surface normal's main axis: sideways (Y) on the walls, vertical (Z) on the roof; the
    # transition band stays solid so no hole grazes the surface (v7's toe-top slots and islands came from that).
    gyl, gzl = np.gradient(last, R, axis=(1, 2))
    gxl = np.gradient(last, R, axis=0) if last.shape[0] > 1 else np.zeros_like(last)
    nrm = np.sqrt(gxl ** 2 + gyl ** 2 + gzl ** 2) + 1e-6
    side_w = sstep(0.72, 0.85, np.abs(gyl) / nrm)
    roof_w = sstep(0.80, 0.90, np.abs(gzl) / nrm)
    fade = (
        sstep(zf + 7.0, zf + 12.0, z)                      # solid at the sole join
        * sstep(6.0, 11.0, smin(top_d, throat + 15.0 * side_w, 4.0))  # solid near the rim; the throat only cuts the roof, so walls ignore it
        * sstep(6.0, 14.0, x)                              # solid at the very heel back (pull tab zone)
        * (1.0 - sstep(226.0, 236.0, x))                   # solid at the toe pad
        * sstep(1.5, 4.0, bead)                            # never inside the thick rolled bead (sealed voids)
    )
    band = np.abs(last - 1.2) - 1.6
    def holes(u, v, wgt):
        pu, pv = u / PERF_PITCH, v / PERF_PITCH
        du = (np.mod(pu + 0.5 * np.floor(pv), 1.0) - 0.5) * PERF_PITCH
        dv = (np.mod(pv, 1.0) - 0.5) * PERF_PITCH
        r = 0.5 * PERF_D * fade * wgt
        return np.where(r > 0.45, np.maximum(np.sqrt(du ** 2 + dv ** 2) - r, band), 1e3)
    perf = np.minimum(holes(x, z, side_w), holes(x, y, roof_w))
    upper = smax(upper, -perf, 0.3)

    # Toe-touch 6.5x0.4 mm outer landing pad + 2.4 mm wire entry hole + internal groove to M1 (x=180)
    touch_pad = smax(smax(236.0 - x, x - 256.0, 1.2), np.abs(y - yc) - 3.25, 0.5)
    touch_pad = smax(touch_pad, 2.0 - last, 0.4)            # v9a: 0.4 mm recess in the outer skin (v9 cut through)
    touch_hole = np.maximum(np.sqrt((x - 237.0) ** 2 + (y - yc) ** 2) - 1.2, (zd - 5.0) - z)
    t_tw = np.clip((x - 180.0) / 57.0, 0.0, 1.0)
    y_tw = y_center_of(180.0) + 36.0 * (1.0 - t_tw)
    z_tw = z_foot(x) + 8.0 + 10.0 * t_tw
    toe_wire_in = np.maximum(np.maximum(180.0 - x, x - 238.0), np.sqrt((y - y_tw) ** 2 + (z - z_tw) ** 2) - 1.5)
    upper = np.maximum(upper, -np.minimum(touch_pad, np.minimum(touch_hole, toe_wire_in)))
    Fu[i:i + 24] = upper

# v9a: try a light Taubin pass; keep it only if the single-component check passes (v7 MISTAKES entry).
SMOOTH = int(sys.argv[2]) if len(sys.argv) > 2 else 3
try:
    if SMOOTH == 0:
        raise RuntimeError("smoothing disabled on the command line")
    upper_tm = mc_extract(Fu.copy(), xs_u, ys_u, zs_u, name=None, smooth_iters=SMOOTH)
    print("upper v9a: Taubin(3) kept, single component")
except RuntimeError as exc:
    print(f"upper v9a: Taubin(3) rejected ({str(exc)[:120]}); using the raw field surface")
    upper_tm = mc_extract(Fu, xs_u, ys_u, zs_u, smooth_iters=0)
del Fu
mf_up = trimesh_to_manifold(upper_tm)
box_f = mf.Manifold.cube([200.0, 200.0, 140.0], center=False).translate([SPLIT_X, -100.0, -5.0])
box_r = mf.Manifold.cube([SPLIT_X + 36.0, 200.0, 140.0], center=False).translate([-36.0, -100.0, -5.0])

for part_mf, fname in ((mf_up ^ box_f, "talon_upper_v9a_front.stl"), (mf_up ^ box_r, "talon_upper_v9a_rear.stl")):
    ptm = manifold_to_trimesh(part_mf)
    ptm.export(os.path.join(ROOT, "models", fname))
    print(f"{fname}: watertight={ptm.is_watertight} components=1 vol={ptm.volume/1000:.1f} cm3 ({time.time() - T0:.1f}s)")
