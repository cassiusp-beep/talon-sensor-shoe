"""Sole v2d (v2c + whole-cell hex grading, Taubin smoothing; v2b + smooth arc-length field, F3-style lugs, sidewall bulge, no tiny holes): one continuous TPU sole as an implicit (distance-field) model.

Body (30/20 stack, toe spring, heel bevel, dished footbed, raised arch void), the cage wall that
climbs the sides with graded hex openings fading to solid, and rounded perimeter lugs (F3).
All numbers from params.json -> shoe. Output: models/sole_v2d.stl (Rhino frame: X heel->toe,
Y = -z lateral(-Y), Z up, floor Z = 0). Usage: python3 scripts/sole_v2b_sdf.py [voxel_mm]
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
R = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
f32 = np.float32

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)
def smax(a, b, k): return -smin(-a, -b, k)
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

# ---------- 2D plan fields on a fine raster: signed distance to the footbed outline, and arc length s ----------
L = O["length"]; m = S["sole_margin_assumed"]
pts = np.array(O["points"]); poly = np.vstack([pts, pts[:1]])
# start the arc length at the heel back (min X) so the seam sits where the wall is low
i0 = int(np.argmin(pts[:, 0])); ring = np.vstack([pts[i0:], pts[:i0], pts[i0:i0 + 1]])
line = LineString(ring); PER = line.length
r2 = 0.25
X2 = np.arange(-20, L + 20, r2); Y2 = np.arange(-70, 70, r2)
GX, GY = np.meshgrid(X2, Y2, indexing="ij")
inside = Path(poly).contains_points(np.c_[GX.ravel(), GY.ravel()]).reshape(GX.shape)
d_in = ndimage.distance_transform_edt(inside) * r2
d_out = ndimage.distance_transform_edt(~inside) * r2
D2 = np.where(inside, -d_in, d_out).astype(f32)
edge = inside & ~ndimage.binary_erosion(inside)
_, (ix, iy) = ndimage.distance_transform_edt(~edge, return_indices=True)
ex, ey = np.nonzero(edge)
s_edge = np.array([line.project(Point(X2[a], Y2[b])) for a, b in zip(ex, ey)], dtype=f32)
SMAP = np.zeros(GX.shape, f32); SMAP[ex, ey] = s_edge
S2 = SMAP[ix, iy]
print(f"plan fields {GX.shape}, perimeter {PER:.0f} mm, {time.time()-T0:.1f}s")

# ---------- 3D grid ----------
xs = np.arange(-14, L + 16, R, dtype=f32) + f32(R * 0.29); ys = np.arange(-66, 66, R, dtype=f32) + f32(R * 0.23)
zs = np.arange(-3, 82, R, dtype=f32) + f32(R * 0.37)   # no grid plane exactly on the floor (Z = 0)
X, Y = np.meshgrid(xs, ys, indexing="ij")
cx = (X - X2[0]) / r2; cy = (Y - Y2[0]) / r2
d2 = ndimage.map_coordinates(D2, [cx, cy], order=1, mode="nearest").astype(f32)[:, :, None]
ang = 2 * np.pi * S2 / PER
c_ = ndimage.map_coordinates(np.cos(ang), [cx, cy], order=1, mode="nearest")
s_ = ndimage.map_coordinates(np.sin(ang), [cx, cy], order=1, mode="nearest")
s2 = (np.mod(np.arctan2(s_, c_), 2 * np.pi) * PER / (2 * np.pi)).astype(f32)[:, :, None]
x = xs[:, None, None]; z = zs[None, None, :]

# ---------- profiles along X ----------
ball, x0, x1 = S["ball_x"], -m, L + m
bl, bev, sp = S["heel_bevel_len_assumed"], S["heel_bevel_assumed"], S["toe_spring_assumed"]
xc = np.clip(xs, x0, x1)
zb = np.where(xc < bl, bev * ((bl - xc) / (bl - x0)) ** 2, 0) + np.where(xc > ball, sp * ((xc - ball) / (x1 - ball)) ** 2, 0)
a0, a1 = S["arch_x_assumed"]; ar = S["arch_ramp_assumed"]
zb_arch = zb + S["arch_lift_assumed"] * sstep(a0, a0 + ar, xc) * (1 - sstep(a1 - ar, a1, xc))
u = np.clip((xc - S["heel_flat_until_assumed"]) / (ball - S["heel_flat_until_assumed"]), 0, 1)
zt = zb + S["stack_forefoot"] + (S["stack_heel"] - S["stack_forefoot"]) * 0.5 * (1 + np.cos(np.pi * u))
H = S["cage_H_base_assumed"] + S["cage_H_peak_assumed"] * np.exp(-((xc - S["cage_peak_x_assumed"]) / S["cage_peak_width_assumed"]) ** 2)
ZB, ZBA, ZT, HH = (a.astype(f32)[:, None, None] for a in (zb, zb_arch, zt, H))

# ---------- body ----------
cup = S["footbed_cup_assumed"]; k1, k2 = S["body_blend_r_assumed"]
d_side = d2 - m
bulge = S["sidewall_bulge_assumed"] * np.exp(-((z - (ZBA + 10)) / 8) ** 2)
rim = ZT + cup * sstep(-12, 0, d2)
body = smax(smax(d_side - bulge, ZBA - z, k1), z - rim, k2)

# ---------- cage wall: shell of the outer surface, rising H above the rim ----------
tw = S["cage_wall_t"]
wall = smax(np.maximum(d_side, -(d_side + tw)), z - (ZT + cup + HH), 1.2)
wall = np.maximum(wall, ZB + 2 - z)
shape = smin(body, wall, 2.0)
del body, wall

# ---------- lugs around the bottom edge ----------
lp = S["lug_pitch_assumed"]; rs_, rn, rz = S["lug_radii_assumed"]
sl = np.mod(s2, lp) - lp / 2
ends = 1 + (S["lug_end_scale_assumed"] - 1) * (1 - np.exp(-((x - L / 2) / (L / 3)) ** 4))   # bigger at heel and toe
zc = ZBA + rz * 0.6
q = np.sqrt((sl / (rs_ * ends)) ** 2 + ((d_side - bulge - S["lug_out_assumed"]) / rn) ** 2 + ((z - zc) / (rz * ends)) ** 2)
lug = smax((q - 1) * min(rs_, rn, rz), ZBA - z, 0.8)
shape = smin(shape, lug, S["lug_blend_assumed"])
del lug, q

# ---------- graded hex openings in the wall ----------
p = S["cage_hex_pitch_assumed"]; bar = S["cage_hex_bar_min"]
h = z - (ZT + cup)                                        # height above the rim
qx, qy = s2 / p, h / p
def hexlocal(qx, qy):
    sx, sy = 1.0, np.sqrt(3)
    ax = np.mod(qx, sx) - 0.5; ay = np.mod(qy, sy) - sy / 2
    bx = np.mod(qx - 0.5, sx) - 0.5; by = np.mod(qy - sy / 2, sy) - sy / 2
    use_a = ax * ax + ay * ay < bx * bx + by * by
    return np.where(use_a, ax, bx), np.where(use_a, ay, by)
lx, ly = hexlocal(qx, qy)
hexd = np.maximum(np.abs(lx), np.maximum(np.abs(0.5 * lx + 0.866 * ly), np.abs(0.5 * lx - 0.866 * ly)))
hc = (qy - ly) * p                                          # height of this cell's centre: every opening is a whole hex
g = sstep(4, 10, hc) * (1 - sstep(HH - 11, HH - 5, hc)) * (0.55 + 0.45 * np.exp(-((x - S["cage_peak_x_assumed"]) / 70) ** 2))
g = np.where(g < S["hex_min_fraction_assumed"], 0, g)
hole = (hexd - g * (1 - bar / p) / 2) * p                  # < 0 inside an opening
in_wall = (d_side > -tw - 3) & (h > 0)
shape = np.where(in_wall & (g > 0), np.maximum(shape, -hole), shape)
del hole, hexd, lx, ly, qx, qy
shape = np.maximum(shape, -z)                              # nothing below the floor
print(f"field {shape.shape} at {R} mm, {time.time()-T0:.1f}s")

# ---------- mesh ----------
shape[0], shape[-1], shape[:, 0], shape[:, -1], shape[:, :, 0], shape[:, :, -1] = 1, 1, 1, 1, 1, 1
v, f, _, _ = marching_cubes(shape, 0.0, spacing=(R, R, R))
v += [xs[0], ys[0], zs[0]]
mesh = trimesh.Trimesh(v, f[:, ::-1], process=True)
trimesh.smoothing.filter_taubin(mesh, lamb=0.5, nu=-0.53, iterations=8)
parts = mesh.split(only_watertight=False)
mesh = max(parts, key=lambda q: q.area)
if mesh.volume < 0: mesh.invert()
out = os.path.join(ROOT, "models", "sole_v2d.stl"); mesh.export(out)
b = mesh.bounds
print(f"sole_v2d: watertight={mesh.is_watertight} pieces={len(parts)} faces={len(mesh.faces)} "
      f"bbox X {b[0][0]:.1f}..{b[1][0]:.1f} Y {b[0][1]:.1f}..{b[1][1]:.1f} Z {b[0][2]:.1f}..{b[1][2]:.1f} "
      f"vol {mesh.volume/1000:.0f} cm3 -> {out}  ({time.time()-T0:.1f}s)")
print("arch underside at X=120: %.1f mm; footbed rim top at X=120: %.1f mm" % (np.interp(120, xs, zb_arch), np.interp(120, xs, zt) + cup))
