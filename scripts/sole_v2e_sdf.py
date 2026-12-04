"""Sole v2e (REJECTED by Cassius 2026-12-03 as slop; design-critic, antislop FAIL): claws + cavities. Implicit model, evaluated in X slices.

Form: 30/20 stack, toe spring, heel bevel, raised arch, dished footbed, flare (bold at toe/heel),
cage wall with graded whole-cell hex, small-cell hex mesh on the sole sidewall, tilted claw lugs
(row 1 all round, row 2 at toe and heel) that fan toward the ends.
Cavities: FSR pockets heel + ball with tail channels, medial wire groove heel->toe, ToF pocket with
a 27-degree viewing hole and a channel to the groove.
Not yet: material split (90A/95A), arch split, joints, strap roots (v2f).
Frame: Rhino X heel->toe, Y = -z (lateral -Y, medial +Y), Z up, floor 0. Output models/sole_v2e.stl
Usage: python3 scripts/sole_v2e_sdf.py [voxel_mm]
"""
import json, os, sys, time
import numpy as np
from matplotlib.path import Path
from scipy import ndimage
from shapely.geometry import LineString, Point
from skimage.measure import marching_cubes
import trimesh

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "params.json")))["shoe"]
O = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s%g.json" % S["last_scale"])))
R = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
f32 = np.float32
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

# ---------- 2D plan fields ----------
L = O["length"]; m = S["sole_margin_assumed"]
pts = np.array(O["points"]); poly = np.vstack([pts, pts[:1]])
i0 = int(np.argmin(pts[:, 0])); ring = np.vstack([pts[i0:], pts[:i0], pts[i0:i0 + 1]])
line = LineString(ring); PER = line.length
r2 = 0.25
X2 = np.arange(-45, L + 45, r2); Y2 = np.arange(-95, 95, r2)
GX, GY = np.meshgrid(X2, Y2, indexing="ij")
inside = Path(poly).contains_points(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape)
D2 = np.where(inside, -ndimage.distance_transform_edt(inside), ndimage.distance_transform_edt(~inside)).astype(f32) * r2
edge = inside & ~ndimage.binary_erosion(inside)
_, (ix, iy) = ndimage.distance_transform_edt(~edge, return_indices=True)
ex, ey = np.nonzero(edge)
SM = np.zeros(GX.shape, f32); SM[ex, ey] = [line.project(Point(X2[a], Y2[b])) for a, b in zip(ex, ey)]
ANG = 2 * np.pi * SM[ix, iy] / PER
# which way does +s run relative to +X? (+1 on one side of the foot, -1 on the other)
dang = np.angle(np.exp(1j * (np.roll(ANG, -1, 0) - np.roll(ANG, 1, 0))))
SGN = np.sign(ndimage.uniform_filter(dang.astype(f32), 9)).astype(f32)
# centre line Y(X) of the outline, for medial/lateral and pocket placement
def yc_of(x):
    sec = [Y2[j] for j in range(len(Y2)) if inside[min(max(int((x - X2[0]) / r2), 0), len(X2) - 1), j]]
    return 0.5 * (min(sec) + max(sec)) if sec else 0.0
print(f"plan fields ready, perimeter {PER:.0f} mm, {time.time()-T0:.1f}s")

# ---------- grid ----------
xs = np.arange(-32, L + 32, R, dtype=f32) + f32(R * 0.29)
ys = np.arange(-84, 84, R, dtype=f32) + f32(R * 0.23)
zs = np.arange(-3, 82, R, dtype=f32) + f32(R * 0.37)
ball, x0, x1 = S["ball_x"], -m, L + m
bl, bev, sp = S["heel_bevel_len_assumed"], S["heel_bevel_assumed"], S["toe_spring_assumed"]
def profiles(x):
    xc = np.clip(x, x0, x1)
    zb = np.where(xc < bl, bev * ((bl - xc) / (bl - x0)) ** 2, 0) + np.where(xc > ball, sp * ((xc - ball) / (x1 - ball)) ** 2, 0)
    a0, a1 = S["arch_x_assumed"]; ar = S["arch_ramp_assumed"]
    zba = zb + S["arch_lift_assumed"] * sstep(a0, a0 + ar, xc) * (1 - sstep(a1 - ar, a1, xc))
    u = np.clip((xc - S["heel_flat_until_assumed"]) / (ball - S["heel_flat_until_assumed"]), 0, 1)
    zt = zb + S["stack_forefoot"] + (S["stack_heel"] - S["stack_forefoot"]) * 0.5 * (1 + np.cos(np.pi * u))
    H = S["cage_H_base_assumed"] + S["cage_H_peak_assumed"] * np.exp(-((xc - S["cage_peak_x_assumed"]) / S["cage_peak_width_assumed"]) ** 2)
    ea, eb = S["end_zone_x_assumed"]
    endness = 1 - sstep(ea - 25, ea + 15, xc) * (1 - sstep(eb - 15, eb + 25, xc))      # 1 at heel and toe, 0 mid-foot
    return [a.astype(f32) for a in (zb, zba, zt, H, endness)]

def hexlocal(qx, qy):
    ax = np.mod(qx, 1.0) - 0.5; ay = np.mod(qy, np.sqrt(3)) - np.sqrt(3) / 2
    bx = np.mod(qx - 0.5, 1.0) - 0.5; by = np.mod(qy - np.sqrt(3) / 2, np.sqrt(3)) - np.sqrt(3) / 2
    ua = ax * ax + ay * ay < bx * bx + by * by
    return np.where(ua, ax, bx), np.where(ua, ay, by)
def hexdist(lx, ly):
    return np.maximum(np.abs(lx), np.maximum(np.abs(0.5 * lx + 0.866 * ly), np.abs(0.5 * lx - 0.866 * ly)))

def roundcone(ps, pn, pz, a, b, ra, rb):
    """Tapered capsule from a to b (each (s, n, z)), radius ra -> rb."""
    bas, ban, baz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    qs, qn, qz = ps - a[0], pn - a[1], pz - a[2]
    t = np.clip((qs * bas + qn * ban + qz * baz) / (bas * bas + ban * ban + baz * baz + 1e-9), 0, 1)
    return np.sqrt((qs - t * bas) ** 2 + (qn - t * ban) ** 2 + (qz - t * baz) ** 2) - (ra + (rb - ra) * t)

def field(xc):
    X, Y = np.meshgrid(xc, ys, indexing="ij")
    cx = (X - X2[0]) / r2; cy = (Y - Y2[0]) / r2
    d2 = ndimage.map_coordinates(D2, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]
    c_ = ndimage.map_coordinates(np.cos(ANG), [cx, cy], order=1, mode="nearest")
    s_ = ndimage.map_coordinates(np.sin(ANG), [cx, cy], order=1, mode="nearest")
    s2 = (np.mod(np.arctan2(s_, c_), 2 * np.pi) * PER / (2 * np.pi)).astype(f32)[:, :, None]
    sg = np.sign(ndimage.map_coordinates(SGN, [cx, cy], order=1, mode="nearest")).astype(f32)[:, :, None]
    x = xc[:, None, None]; z = zs[None, None, :]; Yb = ys[None, :, None]
    zb, zba, zt, H, end = (a[:, None, None] for a in profiles(xc))
    cup = S["footbed_cup_assumed"]; k1, k2 = S["body_blend_r_assumed"]

    # body with flare: full flare at the bottom, none at the rim
    flare = (S["flare_side_assumed"] + (S["flare_end_assumed"] - S["flare_side_assumed"]) * end) * (1 - sstep(zba + 2, zt - 3, z))
    d_side = d2 - m
    n = d_side - flare                                         # outward distance from the flared surface
    rim = zt + cup * sstep(-12, 0, d2)
    body = smax(smax(n, zba - z, k1), z - rim, k2)

    # small-cell hex on the sole sidewall: blind cells, whole cells only
    p, bar, dep = S["side_hex_pitch_assumed"], S["side_hex_bar"], S["side_hex_depth_assumed"]
    qx, qy = s2 / p, (z - zba) / p
    lx, ly = hexlocal(qx, qy); hc = (qy - ly) * p + zba        # cell-centre height
    gs = sstep(zba + 3.5, zba + 6, hc) * (1 - sstep(zt - 6, zt - 3, hc))
    gs = np.where(gs < 0.6, 0, gs)
    cell = (hexdist(lx, ly) - gs * (1 - bar / p) / 2) * p
    pocket = np.maximum(cell, -(n + dep))
    body = np.where(gs > 0, np.maximum(body, -pocket), body)

    # cage wall with graded whole-cell hex (as v2d)
    tw = S["cage_wall_t"]
    wall = smax(np.maximum(d_side, -(d_side + tw)), z - (zt + cup + H), 1.2)
    wall = np.maximum(wall, zb + 2 - z)
    P2 = S["cage_hex_pitch_assumed"]; h = z - (zt + cup)
    lx, ly = hexlocal(s2 / P2, h / P2); hc = (h / P2 - ly) * P2
    g = sstep(4, 10, hc) * (1 - sstep(H - 11, H - 5, hc)) * (0.55 + 0.45 * np.exp(-((x - S["cage_peak_x_assumed"]) / 70) ** 2))
    g = np.where(g < S["hex_min_fraction_assumed"], 0, g)
    hole = (hexdist(lx, ly) - g * (1 - S["cage_hex_bar_min"] / P2) / 2) * P2
    wall = np.where((g > 0) & (h > 0), np.maximum(wall, -hole), wall)
    shape = smin(body, wall, 2.0)

    # claws: row 1 all round, row 2 at the ends; tips lean toward the nearest end and fan out
    pc = S["claw_pitch_assumed"]; la, lb = S["claw_lean_assumed"]
    lean = sg * np.where(x > L / 2, 1.0, -1.0) * (la + (lb - la) * end)
    claws = np.full(shape.shape, 1e3, f32)
    for row, off, w in (("claw_row1", 0.0, 1.0), ("claw_row2", pc / 2, None)):
        c = S[row]; scale = sstep(0.35, 0.8, end) if w is None else 1.0
        for k in (-1, 0, 1):
            sl = np.mod(s2 - off, pc) - pc / 2 + k * pc
            d = roundcone(sl, n, z - zba, (0, c["root"][0], c["root"][1]), (lean, c["tip"][0], c["tip"][1]),
                          c["r"][0] * scale, c["r"][1] * scale)
            claws = np.minimum(claws, np.where(scale > 0.05, d, 1e3))
    claws = smax(claws, zba - z, 0.6)                          # flat contact on the ground
    shape = smin(shape, claws, 2.2)

    # ---- cavities (sharp) ----
    cut = np.full(shape.shape, 1e3, f32)
    def ycen(xv): return f32(yc_of(xv))
    for key in ("fsr_heel_xy_assumed", "fsr_ball_xy_assumed"):
        fx, fy = S[key]; fy = ycen(fx) + fy; dia, dp = S["fsr_pocket"]; ztp = float(profiles(np.array([fx], f32))[2][0])
        cyl = np.maximum(np.sqrt((x - fx) ** 2 + (Yb - fy) ** 2) - dia / 2, (ztp - dp) - z)
        cut = np.minimum(cut, cyl)
        tw_, td = S["fsr_tail_channel"]                          # tail channel toward the medial groove
        ch = np.maximum(np.maximum(np.abs(x - fx) - tw_ / 2, np.maximum(fy - Yb, Yb - (fy + 60))), (ztp - td) - z)
        cut = np.minimum(cut, np.maximum(ch, d2 + S["wire_groove_offset_assumed"] - 3))
    # medial wire groove (+Y side), constant offset inside the outline
    gx0, gx1 = S["wire_groove_x_assumed"]; off = S["wire_groove_offset_assumed"]; gw, gd = S["wire_channel_assumed"]
    medial = Yb > np.array([ycen(v) for v in xc], f32)[:, None, None]
    groove = np.maximum(np.abs(d2 + off) - gw / 2, np.maximum((zt - gd) - z, np.maximum(gx0 - x, x - gx1)))
    cut = np.minimum(cut, np.where(medial, groove, 1e3))
    # ToF: board pocket from the top, floor with a viewing hole that opens in a 27-degree cone
    tx = S["tof_x_assumed"]; ty = ycen(tx); bw, bd = S["tof_board_pocket_assumed"]
    zf = float(profiles(np.array([tx], f32))[1][0]); ft = S["tof_floor_t"]
    board = np.maximum(np.maximum(np.abs(x - tx) - bw / 2, np.abs(Yb - ty) - bd / 2), (zf + ft) - z)
    rr = S["tof_hole_d"] / 2 + np.clip(zf + ft - z, 0, None) * np.tan(np.radians(S["tof_fov_deg"] / 2))
    cone = np.maximum(np.sqrt((x - tx) ** 2 + (Yb - ty) ** 2) - rr, z - (zf + ft + 0.5))
    link = np.maximum(np.maximum(np.abs(x - tx) - gw / 2, np.maximum(ty - Yb, Yb - (ty + 60))), (zf + ft + 4) - z)
    link = np.maximum(link, d2 + off - gw / 2)
    cut = np.minimum(cut, np.minimum(np.minimum(board, cone), link))
    shape = np.maximum(shape, -cut)
    return np.maximum(shape, -z)

F = np.empty((len(xs), len(ys), len(zs)), f32)
CH = 24
for i in range(0, len(xs), CH):
    F[i:i + CH] = field(xs[i:i + CH])
print(f"field {F.shape} at {R} mm, {time.time()-T0:.1f}s")
F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(F, 0.0, spacing=(R, R, R)); del F
v += [xs[0], ys[0], zs[0]]
mesh = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(mesh, lamb=0.5, nu=-0.53, iterations=6)
parts = mesh.split(only_watertight=False); mesh = max(parts, key=lambda q: q.area)
for q in sorted(parts, key=lambda q: -abs(q.volume))[1:8]: print("  dropped piece vol %.1f mm3 at %s" % (abs(q.volume), np.round(q.centroid, 0)))
if mesh.volume < 0: mesh.invert()
out = os.path.join(ROOT, "models", "sole_v2e.stl"); mesh.export(out)
b = mesh.bounds
print(f"sole_v2e: watertight={mesh.is_watertight} pieces={len(parts)} faces={len(mesh.faces)} bbox X {b[0][0]:.1f}..{b[1][0]:.1f} "
      f"Y {b[0][1]:.1f}..{b[1][1]:.1f} Z {b[0][2]:.1f}..{b[1][2]:.1f} vol {mesh.volume/1000:.0f} cm3 ({time.time()-T0:.0f}s)")
