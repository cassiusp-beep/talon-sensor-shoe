"""TALON heel strap + cage v9f (Cassius 2026-12-04: uppers cut from pair 1, so nothing holds the heel; "add that heel strap").
The right heel sole is already printing, so the strap anchors to the cage (PLA, not printed yet), not the sole.
  strap (TPU 95A, one per foot): 14 mm band at z 46-60 (just above the sole heel rim, top z 45.2 measured), 2.5 mm thick,
    inner face 1.0 mm outside the insole outline around the heel (x < 72), stepping out past the cage's rear legs
    (legs at x 82-90, |y| 32-41.6, measured) to tabs along the legs' outer faces. Each tab has 3 keyhole slots (adjust
    in ~9 mm steps per side): big hole 6.0 mm (post head 5.6 passes), narrow slot 3.6 mm forward of it (shank 3.2);
    strap tension pulls the shank into the narrow end, so the head holds it.
  cage v9f = cage v9e + one sideways mushroom post per rear leg at x 88, z 53 (shank r 1.6, 45 deg cone, head r 2.8).
Writes models/talon_heel_strap_v9f.stl / _L.stl (assembly position), talon_cage_pod_v9f.stl / _L.stl.
Run: .venv/bin/python scripts/talon_heel_strap_v9f.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon, LineString, Point, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
Z0, Z1, T, GAP = 46.0, 60.0, 2.5, 1.0
LEG_Y = 42.6          # outermost leg face up to x 105 (measured 40.3-42.1 at x 82-100) + 0.5
POST_X, POST_Z = 88.0, 53.0
TAB_X1 = 105.0


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False); keep = [b for b in parts if abs(b.volume) > 0.01 and len(b.faces) > 3]
    return trimesh.util.concatenate(keep)


def prism(poly, z0, z1):
    t = trimesh.creation.extrude_polygon(poly, height=z1 - z0); t.apply_translation([0, 0, z0]); return to_mf(t)


P = Polygon(json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))["points"]) \
    if os.path.exists(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")) else None
ring = np.array(P.buffer(GAP + T / 2, 64).exterior.coords)
ring = ring[ring[:, 0] < 72.0]
# order the heel arc from medial (+y) to lateral (-y)
start = int(np.argmax(ring[:, 1])); ring = np.roll(ring, -start, axis=0)
if ring[1, 0] > ring[0, 0]:
    ring = ring[::-1]
arc = [tuple(p) for p in ring if p[0] < 72.0]
arc = sorted(arc, key=lambda p: np.arctan2(p[1], -(p[0] - 40.0)))[::-1]          # medial -> heel back -> lateral
yc = LEG_Y + 0.5 + T / 2
path = [(TAB_X1, yc), (80.0, yc)] + arc + [(80.0, -yc), (TAB_X1, -yc)]
band = LineString(path).buffer(T / 2, cap_style=2, join_style=1)
strap = prism(band, Z0, Z1)
holes = mf.Manifold()
# keyholes: big hole (r 3.0, the post head passes) then a 3.6 mm slot running forward; the post (x POST_X) sits at the slot's
# forward end in the loosest setting (hole 1); holes 2 and 3 tighten the strap by 6 and 12 mm per side
for sy in (1, -1):
    for k in range(3):
        xb = POST_X - 4.0 + 6.0 * k
        big = mf.Manifold.cylinder(30.0, 3.0, 3.0, 32).rotate([-90, 0, 0]).translate([xb, 30.0 if sy > 0 else -60.0, POST_Z])
        slot = mf.Manifold.cube([4.0 + 1.8, 30.0, 3.6]).translate([xb, 30.0 if sy > 0 else -60.0, POST_Z - 1.8])
        holes = holes + big + slot
strap = strap - holes
S = to_tm(strap); S.export(os.path.join(M, "talon_heel_strap_v9f.stl"))
SL = S.copy(); SL.vertices[:, 1] *= -1; SL.invert(); SL.export(os.path.join(M, "talon_heel_strap_v9f_L.stl"))
print(f"strap: watertight {S.is_watertight}, bodies {len(S.split(only_watertight=False))}, volume {S.volume:.0f} mm3, bounds {np.round(S.bounds, 1).tolist()}")


def post(sy):
    y0 = 39.5                                             # starts ~1.5 mm inside the leg (leg outer face 40.8-41.2 at x 86-90)
    L = (LEG_Y + 0.5 + T + 0.6) - y0                      # shank reaches 0.6 past the strap's outer face
    p = mf.Manifold.cylinder(L, 1.6, 1.6, 32) + mf.Manifold.cylinder(1.2, 1.6, 2.8, 32).translate([0, 0, L]) \
        + mf.Manifold.cylinder(0.8, 2.8, 2.8, 32).translate([0, 0, L + 1.2])
    p = p.rotate([-90 if sy > 0 else 90, 0, 0])
    return p.translate([POST_X, sy * y0, POST_Z])


cage = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9e.stl")))
cage_f = cage + post(1) + post(-1)
CF = to_tm(cage_f); CF.export(os.path.join(M, "talon_cage_pod_v9f.stl"))
CL = CF.copy(); CL.vertices[:, 1] *= -1; CL.invert(); CL.export(os.path.join(M, "talon_cage_pod_v9f_L.stl"))
print(f"cage v9f: watertight {CF.is_watertight}, bodies {len(CF.split(only_watertight=False))}")
st = to_mf(S)
for nm in ("talon_sole_v9e_heel", "talon_sole_v9e_front", "talon_insert_v9e_heel", "talon_insert_v9e_front", "talon_tongue_v9b", "talon_pod_housing_v9d_placed"):
    print(f"strap x {nm}: {(st ^ to_mf(trimesh.load(os.path.join(M, nm + '.stl')))).volume():.2f} mm3")
print(f"strap x cage v9f: {(st ^ cage_f).volume():.2f} mm3 (posts pass through the keyholes: must be ~0)")
# posts sit in the narrow slot ends? distance from post axis to strap material along the post line
print(f"post shank from y 39.5 to {LEG_Y + 0.5 + T + 0.6:.1f}; strap spans y {LEG_Y + 0.5:.1f}-{LEG_Y + 0.5 + T:.1f}")
