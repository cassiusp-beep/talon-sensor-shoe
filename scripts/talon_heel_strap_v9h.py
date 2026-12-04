"""TALON heel strap v9h = v9g strap rebuilt as ONE continuous swept surface (v9g: union of per-segment hulls = visible vertical seams;
Cassius 2026-12-04 "smooth it out"): Chaikin-smoothed path, PCHIP height profile, rounded-rectangle section.
Cage unchanged (v9g). (v9g header follows)
TALON heel strap v9g + cage v9g (ergonomics-fit review of v9f: FAIL 5/10).
  - v9f band (z 46-60, 12-26 mm above the footbed) sat at/below the heel bulge and could not stop heel lift; its keyholes ran
    the wrong way (holes 2/3 loosened it). v9g: SLINGBACK band, 14 mm tall, centre height zc(x) = 74 at the back (x <= 10,
    ~33-47 mm above the footbed, into the hollow above the heel) sloping to 62 at x 35, 57 at x 60, 53 at x 80; rounded
    edges (hull of r 1.0 spheres per segment); inner face 1 mm outside the insole outline.
  - no keyholes: each end has one 4.2 mm eyelet at x 74; a hair tie runs from the eyelet to the cage's mushroom post
    (x 88, z 53), pulling the strap forward: self-adjusting and stretchy enough to step in.
  - cage v9g = cage v9f with the rear-leg roots trimmed where they were 0-0.4 mm inside the insole outline: material inside
    the outline + 1.0 mm, x 76-96, from 0.5 to 5 mm above the footbed (pins below stay joined through the outer leg).
Writes models/talon_heel_strap_v9h.stl / _L, talon_cage_pod_v9g.stl / _L. Run: .venv/bin/python scripts/talon_heel_strap_v9g.py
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
# v9h: one continuous swept surface (no per-segment hull seams): Chaikin-smoothed path, smooth height (PCHIP), rounded section
from scipy.interpolate import PchipInterpolator
zc = PchipInterpolator([0, 10, 35, 60, 80, 100], [74, 74, 62, 57, 53, 53])
pts = np.array(path, float)
for _ in range(4):                                          # Chaikin corner cutting
    q = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
    pts = np.array(q + [pts[-1]])
Ls = LineString(pts); pts = np.array([Ls.interpolate(d).coords[0] for d in np.arange(0, Ls.length, 0.8)] + [Ls.coords[-1]])
tang = np.gradient(pts, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
nrm = np.c_[-tang[:, 1], tang[:, 0]]
R, hw, hh = 1.0, T / 2, H / 2                               # rounded-rectangle section in (n, z)
sec = []
for cx, cz, a0 in ((hw - R, hh - R, 0), (-(hw - R), hh - R, 90), (-(hw - R), -(hh - R), 180), (hw - R, -(hh - R), 270)):
    for k in range(7):
        a = np.radians(a0 + 90 * k / 6); sec.append((cx + R * np.cos(a), cz + R * np.sin(a)))
sec = np.array(sec); ns = len(sec)
V = []
for p, n in zip(pts, nrm):
    z = float(zc(p[0]))
    for u, w in sec:
        V.append([p[0] + u * n[0], p[1] + u * n[1], z + w])
V = np.array(V); F = []
for i in range(len(pts) - 1):
    for k in range(ns):
        a, b = i * ns + k, i * ns + (k + 1) % ns; c, d = a + ns, b + ns
        F += [[a, b, d], [a, d, c]]
c0 = len(V); V = np.vstack([V, pts[0].tolist() + [float(zc(pts[0][0]))], pts[-1].tolist() + [float(zc(pts[-1][0]))]])
last = (len(pts) - 1) * ns
for k in range(ns):
    F += [[c0, (k + 1) % ns, k], [c0 + 1, last + k, last + (k + 1) % ns]]
tube = trimesh.Trimesh(V, np.array(F), process=True)
if tube.volume < 0: tube.invert()
band = to_mf(tube)
eyelets = mf.Manifold()
for sy in (1, -1):
    eyelets = eyelets + mf.Manifold.cylinder(30.0, 2.1, 2.1, 32).rotate([-90, 0, 0]).translate([74.0, 30.0 if sy > 0 else -60.0, float(zc(74.0))])
strap = band - eyelets
S = to_tm(strap); S.export(os.path.join(M, "talon_heel_strap_v9h.stl"))
SL = S.copy(); SL.vertices[:, 1] *= -1; SL.invert(); SL.export(os.path.join(M, "talon_heel_strap_v9h_L.stl"))
print(f"strap v9h: watertight {S.is_watertight}, bodies {len(S.split(only_watertight=False))}, z {S.bounds[0][2]:.1f}-{S.bounds[1][2]:.1f}, "
      f"back height above footbed {float(zc(0)) - H / 2 - FOOTBED:.0f}-{float(zc(0)) + H / 2 - FOOTBED:.0f} mm, at x 35 top {float(zc(35)) + H / 2 - FOOTBED:.0f} mm")

cg = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9g.stl")))
st = to_mf(S)
for nm in ("talon_sole_v9e_heel", "talon_sole_v9e_front", "talon_insert_v9e_heel", "talon_insert_v9e_front", "talon_tongue_v9b", "talon_pod_housing_v9d_placed"):
    print(f"strap x {nm}: {(st ^ to_mf(trimesh.load(os.path.join(M, nm + '.stl')))).volume():.2f} mm3")
print(f"strap x cage v9g: {(st ^ cg).volume():.2f} mm3")
#print(f"cage material inside the insole outline at the leg roots (z {zf:.1f}-{zf + 5:.1f}): v9f {(cage ^ inside).volume():.2f} -> v9g {(cg ^ inside).volume():.2f} mm3")
