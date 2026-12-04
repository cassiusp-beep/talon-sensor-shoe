"""TALON heel strap v9g + cage v9g (ergonomics-fit review of v9f: FAIL 5/10).
  - v9f band (z 46-60, 12-26 mm above the footbed) sat at/below the heel bulge and could not stop heel lift; its keyholes ran
    the wrong way (holes 2/3 loosened it). v9g: SLINGBACK band, 14 mm tall, centre height zc(x) = 74 at the back (x <= 10,
    ~33-47 mm above the footbed, into the hollow above the heel) sloping to 62 at x 35, 57 at x 60, 53 at x 80; rounded
    edges (hull of r 1.0 spheres per segment); inner face 1 mm outside the insole outline.
  - no keyholes: each end has one 4.2 mm eyelet at x 74; a hair tie runs from the eyelet to the cage's mushroom post
    (x 88, z 53), pulling the strap forward: self-adjusting and stretchy enough to step in.
  - cage v9g = cage v9f with the rear-leg roots trimmed where they were 0-0.4 mm inside the insole outline: material inside
    the outline + 1.0 mm, x 76-96, from 0.5 to 5 mm above the footbed (pins below stay joined through the outer leg).
Writes models/talon_heel_strap_v9g.stl / _L, talon_cage_pod_v9g.stl / _L. Run: .venv/bin/python scripts/talon_heel_strap_v9g.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon, LineString, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
T, GAP, H = 2.5, 1.0, 14.0
FOOTBED = 34.0                                    # heel insert top (measured)
P = Polygon(json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))["points"])
zc = lambda x: float(np.interp(x, [0, 10, 35, 60, 80, 100], [74, 74, 62, 57, 53, 53]))


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False); keep = [b for b in parts if abs(b.volume) > 0.01 and len(b.faces) > 3]
    return trimesh.util.concatenate(keep)


ring = np.array(P.buffer(GAP + T / 2, 64).exterior.coords)
arc = [tuple(p) for p in ring if p[0] < 70.0]
arc = sorted(arc, key=lambda p: np.arctan2(p[1], -(p[0] - 40.0)))[::-1]              # medial -> heel back -> lateral
ym = float(np.interp(70.0, [a[0] for a in arc if a[1] > 0][::-1], [a[1] for a in arc if a[1] > 0][::-1]))
path = [(80.0, ym + 1.0)] + arc + [(80.0, -(ym + 1.0))]
L = LineString(path).segmentize(3.0); pts = np.array(L.coords)
sph = mf.Manifold.sphere(1.0, 16)
band = mf.Manifold()
for a, b in zip(pts[:-1], pts[1:]):
    d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * (T / 2 - 1.0)
    corners = []
    for p in (a, b):
        z0, z1 = zc(p[0]) - H / 2 + 1.0, zc(p[0]) + H / 2 - 1.0
        for s in (-1, 1):
            for z in (z0, z1):
                corners.append(sph.translate([p[0] + s * n[0], p[1] + s * n[1], z]))
    seg = corners[0]
    for c in corners[1:]:
        seg = seg + c
    band = band + seg.hull()
eyelets = mf.Manifold()
for sy in (1, -1):
    eyelets = eyelets + mf.Manifold.cylinder(30.0, 2.1, 2.1, 32).rotate([-90, 0, 0]).translate([74.0, 30.0 if sy > 0 else -60.0, zc(74.0)])
strap = band - eyelets
S = to_tm(strap); S.export(os.path.join(M, "talon_heel_strap_v9g.stl"))
SL = S.copy(); SL.vertices[:, 1] *= -1; SL.invert(); SL.export(os.path.join(M, "talon_heel_strap_v9g_L.stl"))
print(f"strap v9g: watertight {S.is_watertight}, bodies {len(S.split(only_watertight=False))}, z {S.bounds[0][2]:.1f}-{S.bounds[1][2]:.1f}, "
      f"back height above footbed {zc(0) - H / 2 - FOOTBED:.0f}-{zc(0) + H / 2 - FOOTBED:.0f} mm, at x 35 top {zc(35) + H / 2 - FOOTBED:.0f} mm")

cage = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9f.stl")))
trim_poly = P.buffer(1.0).intersection(box(76.0, -60.0, 96.0, 60.0))
t = trimesh.creation.extrude_polygon(trim_poly, height=4.5); t.apply_translation([0, 0, 0])
zf = 30.0 - 10.0 * (lambda u: u * u * (3 - 2 * u))(np.clip((86.0 - 55.0) / 120.0, 0, 1)) + 4.0      # insert top at x ~86
trim = to_mf(t).translate([0, 0, zf + 0.5])
removed = (cage ^ trim).volume()
cg = cage - trim
CG = to_tm(cg); CG.export(os.path.join(M, "talon_cage_pod_v9g.stl"))
CL = CG.copy(); CL.vertices[:, 1] *= -1; CL.invert(); CL.export(os.path.join(M, "talon_cage_pod_v9g_L.stl"))
print(f"cage v9g: watertight {CG.is_watertight}, bodies {len(CG.split(only_watertight=False))}, leg-root trim {removed:.0f} mm3 at z {zf + 0.5:.1f}-{zf + 5:.1f}")
st = to_mf(S)
for nm in ("talon_sole_v9e_heel", "talon_sole_v9e_front", "talon_insert_v9e_heel", "talon_insert_v9e_front", "talon_tongue_v9b", "talon_pod_housing_v9d_placed"):
    print(f"strap x {nm}: {(st ^ to_mf(trimesh.load(os.path.join(M, nm + '.stl')))).volume():.2f} mm3")
print(f"strap x cage v9g: {(st ^ cg).volume():.2f} mm3; cage v9g x sole heel {(cg ^ to_mf(trimesh.load(os.path.join(M, 'talon_sole_v9e_heel.stl')))).volume():.2f} mm3 (v9f pins are trimmed to the sole: expect ~0)")
inside = to_mf(trimesh.creation.extrude_polygon(P.buffer(-0.01).intersection(box(76, -60, 96, 60)), height=5.0)).translate([0, 0, zf])
print(f"cage material inside the insole outline at the leg roots (z {zf:.1f}-{zf + 5:.1f}): v9f {(cage ^ inside).volume():.2f} -> v9g {(cg ^ inside).volume():.2f} mm3")
