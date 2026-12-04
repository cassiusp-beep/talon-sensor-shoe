"""TALON cage v9e = cage v9d for PLA (Cassius 2026-12-04: cage in PLA to win ~9-10 h of printer time; risks accepted:
rigid across the forefoot bend x 180-215 where it is pinned into the sole, no stretch for step-in).
Frozen-mesh edit of models/talon_cage_pod_v9d.stl:
  - wire groove: the press-in lips cannot flex in PLA (~80x stiffer than 95A), so the 1 mm mouth is opened to a 1.8 mm
    slot along the groove path (models/frames/talon_cage_v9b_frame_b.pkl), from 1 mm above the pocket floor outward.
    Wires drop in; retention = the two tie posts + hand ties (docs/LOG.md, electronics-integration).
  - rail: the snap bump is removed (a rigid bump cannot snap); the housing is held by the lock pin.
Pocket floor y along the path = first hit of a ray from +y on the centreline (probed on cage v9b, renders/talon/wiring/groove.json).
Writes models/talon_cage_pod_v9e.stl and _L (Y mirror). Run: .venv/bin/python scripts/talon_cage_pla_v9e.py
"""
import json, os, pickle
import numpy as np
import trimesh
import manifold3d as mf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
H = json.load(open(os.path.join(M, "talon_pod_housing_v9d.json")))
FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))
o = np.array(FR["pod_org"]); t = FR["tilt_rad"]; ct, st = np.cos(t), np.sin(t)
POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
MOUTH, Z0, Z1 = 1.8, 38.0, 70.0


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False); keep = [b for b in parts if abs(b.volume) > 0.01 and len(b.faces) > 3]
    if len(keep) < len(parts): print(f"  dropped {len(parts) - len(keep)} sliver(s)")
    return trimesh.util.concatenate(keep)


cage = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9d.stl")))
G = np.array(pickle.load(open(os.path.join(M, "frames", "talon_cage_v9b_frame_b.pkl"), "rb"))["groove"])   # (x, z) path
probe = [p for p in json.load(open(os.path.join(ROOT, "renders", "talon", "wiring", "groove.json")))["groove"] if p[2] < 80 and np.isfinite(p[1])]
pz, py = np.array([p[2] for p in probe]), np.array([p[1] for p in probe])
floor_y = lambda z: float(np.interp(z, pz, py))
slab = mf.Manifold()
for (xa, za), (xb, zb) in zip(G[:-1], G[1:]):
    if max(za, zb) < Z0 or min(za, zb) > Z1:
        continue
    d = np.array([xb - xa, zb - za]); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]]) * MOUTH / 2
    pts = []
    for (x, z) in ((xa, za), (xb, zb)):
        y0 = floor_y(z) + 1.0
        for s in (-1, 1):
            for y in (y0, y0 + 14.0):
                pts.append([x + s * n[0], y, z + s * n[1]])
    slab = slab + mf.Manifold.hull_points(pts)
bx0, bx1 = H["bump_lx"]
bump_cut = mf.Manifold.cube([bx1 - bx0 + 2.0, 8.0, 3.0]).translate([bx0 - 1.0, -4.0, H["saddle_lz"] + H["rail"][2]]).transform(POD)
removed_lips = (cage ^ slab).volume(); removed_bump = (cage ^ bump_cut).volume()
v9e = cage - slab - bump_cut
T = to_tm(v9e); T.export(os.path.join(M, "talon_cage_pod_v9e.stl"))
L = T.copy(); L.vertices[:, 1] *= -1; L.invert(); L.export(os.path.join(M, "talon_cage_pod_v9e_L.stl"))
print(f"cage v9e: watertight {T.is_watertight}, bodies {len(T.split(only_watertight=False))}, removed lips {removed_lips:.0f} mm3, bump {removed_bump:.1f} mm3")
hp = to_mf(trimesh.load(os.path.join(M, "talon_pod_housing_v9d_placed.stl")))
print(f"housing v9d x cage v9e {(hp ^ v9e).volume():.3f} mm3; L: {(to_mf(trimesh.load(os.path.join(M, 'talon_pod_housing_v9d_L_placed.stl'))) ^ to_mf(L)).volume():.3f} mm3")
# mouth width after the cut, measured across the groove at three heights (gap between solid hits at the outer lip layer)
for z0 in (45.0, 55.0, 62.0):
    x0 = float(np.interp(z0, G[:, 1], G[:, 0])); y = floor_y(z0) + 4.5
    loc, _, _ = T.ray.intersects_location([[x0 - 10, y, z0]], [[1, 0, 0]], multiple_hits=True)
    xs = sorted(v for v in loc[:, 0] if x0 - 6 < v < x0 + 6) if len(loc) else []
    gaps = [round(b - a, 2) for a, b in zip(xs[1::2][:-1], xs[2::2])] if len(xs) > 2 else []
    print(f"z {z0}: lip-layer hits {np.round(xs, 2).tolist()} -> openings {gaps}")
