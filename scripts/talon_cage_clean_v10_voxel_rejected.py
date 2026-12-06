"""TALON cage v10: clean rebuild in PLA with the cradle built in (Cassius 2026-12-04: patched cages "look awful"; "let me see
a version from v8 and v9"; electronics "built into the cage"). Nothing is patched from an old cage mesh except the five
sole pins (copied so they still fit the printed sole's sockets).

Shell: a smooth band 0.5..3.1 mm outside the outer surface of (upper v9a front + rear + tongue v9b), from a voxel
distance field (0.6 mm), clipped to a side-view outline per side with a smooth max (rounded edges), marching cubes +
Taubin smoothing. Outlines:
  v10a: the approved v8 sheet's cage+pod outline (scripts/talon_v8.py integrated_cage_and_pod, lateral and medial)
  v10b: v9a's cage layout (models/talon_cage_pod_v9a.stl projected onto the side plane per side, closed + smoothed)
Cradle (both): crisp build123d box in the pod frame (models/talon_cage_pod_v9b_frame.json): inner 50 x 39 (PLA tray v9b +
  board), floor 2.5 thick under the tray, rim at half the board height, 3 mm vertical / 0.8 mm top chamfers, cord posts at
  lx -2 on both long walls, USB tie-down post at the heel-lateral corner, wire notch in the medial wall at lx 16-26;
  the tongue + 0.5 mm is cut from its underside. Heel-strap posts at x 88, z 53 on the rear legs.
Writes models/talon_cage_pod_v10a.stl, _v10b.stl. Run: .venv/bin/python scripts/talon_cage_clean_v10.py
"""
import json, os, sys
import numpy as np
import trimesh
import manifold3d as mf
from scipy import ndimage
from skimage import measure
from shapely.geometry import Point
from shapely import vectorized
from build123d import BuildPart, Box, Cylinder, Cone, Locations, Align, Axis, Mode, chamfer, export_stl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
TMP = "/private/tmp/claude-501/s/748541526613/scratchpad/v10"; os.makedirs(TMP, exist_ok=True)
VOX, GAP, T = 0.6, 0.5, 2.6
X0, X1, Y0, Y1, Z0, Z1 = 60.0, 228.0, -64.0, 64.0, 14.0, 136.0
xs, ys, zs = np.arange(X0, X1, VOX), np.arange(Y0, Y1, VOX), np.arange(Z0, Z1, VOX)


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False); keep = [b for b in parts if abs(b.volume) > 2.0]
    if len(keep) < len(parts): print(f"  dropped {len(parts) - len(keep)} small piece(s)")
    return trimesh.util.concatenate(keep)


def occupancy(meshes):
    occ = np.zeros((len(xs), len(ys), len(zs)), bool)
    for m in meshes:
        v = m.voxelized(VOX).fill()
        pts = v.points
        idx = np.round((pts - [X0, Y0, Z0]) / VOX).astype(int)
        ok = np.all((idx >= 0) & (idx < occ.shape), axis=1)
        occ[tuple(idx[ok].T)] = True
    return ndimage.binary_closing(occ, iterations=1)


cache = os.path.join(TMP, "dist.npy")
if os.path.exists(cache):
    D = np.load(cache)
else:
    body = [trimesh.load(os.path.join(M, f)) for f in ("talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl", "talon_tongue_v9b.stl")]
    occ = occupancy(body)
    D = (ndimage.distance_transform_edt(~occ) * VOX).astype(np.float32)      # distance outside the upper/tongue
    D = ndimage.gaussian_filter(D, 0.8)
    np.save(cache, D)
shell = np.abs(D - (GAP + T / 2)) - T / 2                                    # band GAP..GAP+T outside the surface
print("distance field ready", D.shape)


def sdf2d(mask):
    inside = ndimage.distance_transform_edt(mask) * VOX; outside = ndimage.distance_transform_edt(~mask) * VOX
    return ndimage.gaussian_filter((outside - inside).astype(np.float32), 1.0)


XZ = np.meshgrid(xs, zs, indexing="ij")


def v8_profiles():
    src = open(os.path.join(ROOT, "scripts", "talon_v8.py")).read().split("\nfig = plt.figure(")[0]
    ns = {"__file__": os.path.join(ROOT, "scripts", "talon_v8.py"), "__name__": "talon_v8_geom"}
    exec(compile(src, "talon_v8.py", "exec"), ns)
    out = {}
    for side, body in (("lat", ns["body_lat"]), ("med", ns["body_med"])):
        poly = ns["integrated_cage_and_pod"](body)
        out[side] = sdf2d(vectorized.contains(poly, XZ[0], XZ[1]))
    return out


def v9a_profiles():
    cage = trimesh.load(os.path.join(M, "talon_cage_pod_v9a.stl"))
    pts = cage.voxelized(VOX).points
    out = {}
    for side, sel in (("lat", pts[:, 1] < 0), ("med", pts[:, 1] >= 0)):
        p = pts[sel]; ix = np.round((p[:, 0] - X0) / VOX).astype(int); iz = np.round((p[:, 2] - Z0) / VOX).astype(int)
        ok = (ix >= 0) & (ix < len(xs)) & (iz >= 0) & (iz < len(zs))
        m = np.zeros((len(xs), len(zs)), bool); m[ix[ok], iz[ok]] = True
        m = ndimage.binary_closing(m, iterations=3); m = ndimage.binary_opening(m, iterations=2)
        out[side] = sdf2d(m)
    return out


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return a * (1 - h) + b * h + k * h * (1 - h)


FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))
o = np.array(FR["pod_org"]); t = FR["tilt_rad"]; ct, st = np.cos(t), np.sin(t)
POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
FLOOR_TOP = FR["wall"]; RIM = FLOOR_TOP + 1.6 + 4.25; IN = (50.0, 39.0); W = 2.4

with BuildPart() as cp:
    Box(IN[0] + 2 * W, IN[1] + 2 * W, RIM, align=(Align.CENTER, Align.CENTER, Align.MIN))
    chamfer(cp.edges().filter_by(Axis.Z), 3.0)
    chamfer(cp.edges().group_by(Axis.Z)[-1], 0.8)
    with Locations((0, 0, FLOOR_TOP)):
        Box(IN[0], IN[1], 30, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    with Locations((21.0, IN[1] / 2 + W / 2, FLOOR_TOP + 1.0)):
        Box(10.0, W + 2.0, 30, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
export_stl(cp.part, os.path.join(TMP, "cradle.stl"))
cradle = to_mf(trimesh.load(os.path.join(TMP, "cradle.stl"))).transform(POD)


def mushroom(base, d, L):
    p = mf.Manifold.cylinder(L, 1.6, 1.6, 32) + mf.Manifold.cylinder(1.2, 1.6, 2.8, 32).translate([0, 0, L]) \
        + mf.Manifold.cylinder(0.8, 2.8, 2.8, 32).translate([0, 0, L + 1.2])
    return p.rotate([-90 if d > 0 else 90, 0, 0]).translate(base)


posts = mf.Manifold()
for sy in (1, -1):
    posts = posts + mushroom([-2.0, sy * (IN[1] / 2 + W - 0.6), RIM - 3.0], sy, 4.0).transform(POD)
posts = posts + mushroom([-21.0, -(IN[1] / 2 + W - 0.6), RIM - 3.0], -1, 4.0).transform(POD)
tongue = to_mf(trimesh.load(os.path.join(M, "talon_tongue_v9b.stl")))
sole = to_mf(trimesh.load(os.path.join(M, "talon_sole_v9e_heel.stl"))) + to_mf(trimesh.load(os.path.join(M, "talon_sole_v9e_front.stl")))
v9g = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9g.stl")))
pins = mf.Manifold()
for (px, py) in ((84, 33.5), (84, -33.5), (180, 49), (180, -49), (208, -49)):
    pins = pins + (v9g ^ mf.Manifold.cylinder(12.0, 6.0, 6.0, 32).translate([px, py, 12.0]))
strap = to_mf(trimesh.load(os.path.join(M, "talon_heel_strap_v9h.stl")))

Yg = ys[None, :, None]
for tag, prof in (("v10a", v8_profiles()), ("v10b", v9a_profiles())):
    P = np.where(Yg < 0, prof["lat"][:, None, :], prof["med"][:, None, :])
    F = smax(shell, P, 0.9)
    vs, fs, _, _ = measure.marching_cubes(F, 0.0, spacing=(VOX, VOX, VOX))
    tm = trimesh.Trimesh(vs + [X0, Y0, Z0], fs[:, ::-1], process=True)
    trimesh.smoothing.filter_taubin(tm, iterations=12)
    parts = sorted(tm.split(only_watertight=True), key=lambda b: -abs(b.volume))
    tm = trimesh.util.concatenate([b for b in parts if abs(b.volume) > 200.0])
    if tm.volume < 0: tm.invert()
    body = to_mf(tm)
    # heel-strap posts on the rear legs: post base at the shell's outer face (ray probe at x 88, z 53)
    hp = mf.Manifold()
    for sy in (1, -1):
        loc, _, _ = tm.ray.intersects_location([[88.0, sy * 80.0, 53.0]], [[0, -sy, 0]], multiple_hits=False)
        if len(loc):
            yo = abs(loc[0, 1]); hp = hp + mushroom([88.0, sy * (yo - 1.5), 53.0], sy, 1.5 + 2.5 + 1.1)
        else:
            print(f"  {tag}: no rear-leg shell at x 88, z 53 on {'medial' if sy > 0 else 'lateral'} side")
    cg = (body + cradle + posts + pins + hp) - (tongue + tongue.translate([0, 0, 0.5])) - sole
    out = to_tm(cg); out.export(os.path.join(M, f"talon_cage_pod_{tag}.stl"))
    print(f"{tag}: watertight {out.is_watertight}, bodies {len(out.split(only_watertight=False))}, volume {out.volume / 1000:.1f} cm3, bounds {np.round(out.bounds, 0).tolist()}")
    print(f"  x tongue {(cg ^ tongue).volume():.2f}, x sole {(cg ^ sole).volume():.2f}, x strap {(cg ^ strap).volume():.2f} mm3")
