"""TALON cage v10 finish: small functional features on the clean v10 field cages (scripts/talon_cage_pod_3d_v10.py).
Input models/talon_cage_pod_v10{a,b}_raw.stl. For each:
  - pins trimmed to the v9e sole sockets (subtract the printed sole; v9a's pins overlapped it 6 + 9.5 mm3)
  - rear-leg root trim inside the insole outline (as v9g: ergonomics, x 76-96, 0.5-5 mm above the footbed; inner face only)
  - heel-strap mushroom posts at x 88, z 53 (as v9f/v9g, same size; hair tie to the v9h strap eyelet)
  - v10b only (open cradle): 3 cord posts on the cradle's outer walls (lx -2 both sides, lx -21 lateral) for an elastic
    cord over the board (PLA cannot snap)
Writes models/talon_cage_pod_v10{a,b}.stl + _L mirrors, and prints the interference / fit checks.
Run: .venv/bin/python scripts/talon_cage_v10_finish.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def load(n):
    return to_mf(trimesh.load(os.path.join(M, n), force="mesh"))


def to_tm(m):
    parts = sorted(m.decompose(), key=lambda p: -p.volume())
    for p in parts[1:]:
        print(f"  dropped piece {p.volume():.3f} mm3")
        assert p.volume() < 5.0
    g = parts[0].to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


def mushroom(L):
    return mf.Manifold.cylinder(L, 1.6, 1.6, 32) + mf.Manifold.cylinder(1.2, 1.6, 2.8, 32).translate([0, 0, L]) \
        + mf.Manifold.cylinder(0.8, 2.8, 2.8, 32).translate([0, 0, L + 1.2])


def heel_posts():
    out = mf.Manifold()
    for sy in (1, -1):
        L = (42.6 + 0.5 + 2.5 + 0.6) - 39.5
        out = out + mushroom(L).rotate([-90 if sy > 0 else 90, 0, 0]).translate([88.0, sy * 39.5, 53.0])
    return out


P = Polygon(json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))["points"])
tp = trimesh.creation.extrude_polygon(P.buffer(1.0).intersection(box(76.0, -60.0, 96.0, 60.0)), height=4.5)
zf = 30.0 - 10.0 * (lambda u: u * u * (3 - 2 * u))(np.clip((86.0 - 55.0) / 120.0, 0, 1)) + 4.0
LEG_TRIM = to_mf(tp).translate([0, 0, zf + 0.5])
# v10: the v9a builder reads the upper it slotted for the root pads, so the pads grow into the slots (inward, into the foot
# space: 39 mm3 into the v9e inserts, measured). Keep the whole foot space clear: insole outline + 0.5, z 18-42 (slots end
# at z 42). Inner face only, below the sole rim.
FOOT = to_mf(trimesh.creation.extrude_polygon(P.buffer(0.5), height=24.0)).translate([0, 0, 18.0])

sole = load("talon_sole_v9e_heel.stl") + load("talon_sole_v9e_front.stl")
tongue = load("talon_tongue_v9b.stl")
strap = load("talon_heel_strap_v9h.stl")
inserts = load("talon_insert_v9e_heel.stl") + load("talon_insert_v9e_front.stl")

for tag in ("v10a", "v10b"):
    FR = json.load(open(os.path.join(M, f"talon_cage_pod_{tag}_frame.json")))
    o = np.array(FR["pod_org"]); t = FR["tilt_rad"]; ct, st = np.cos(t), np.sin(t)
    POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
    raw = load(f"talon_cage_pod_{tag}_raw.stl")
    print(f"{tag}: raw x sole {(raw ^ sole).volume():.1f}, x leg-trim {(raw ^ LEG_TRIM).volume():.1f} mm3")
    print(f"  x foot space (outline+0.5, z 18-42; v9a 1088, v9g 1003 = pins + M1 groove base) {(raw ^ FOOT).volume():.0f} mm3")
    cg = raw - sole - inserts - LEG_TRIM + heel_posts()   # inserts: 9 mm3 at the pad inner faces (hidden)
    if tag == "v10b":
        wall_y = FR["pin"][1] / 2 + FR["wall"]                 # cradle outer wall |ly|
        posts = mf.Manifold()
        for lx, sy in ((-2.0, 1), (-2.0, -1), (-21.0, -1)):
            posts = posts + mushroom(4.0).rotate([-90 if sy > 0 else 90, 0, 0]).translate([lx, sy * (wall_y - 1.5), 8.0]).transform(POD)
        cg = cg + posts
        tray = load("talon_pod_tray_v9b.stl").translate([0, 0, FR["wall"]]).transform(POD)
        print(f"  tray v9b seated in the v10b cradle: x cage {(cg ^ tray).volume():.2f} mm3")
    out = to_tm(cg)
    out.export(os.path.join(M, f"talon_cage_pod_{tag}.stl"))
    L = out.copy(); L.vertices[:, 1] *= -1; L.invert(); L.export(os.path.join(M, f"talon_cage_pod_{tag}_L.stl"))
    print(f"  {tag}: watertight {out.is_watertight}, volume {out.volume / 1000:.1f} cm3, bounds {np.round(out.bounds, 1).tolist()}")
    print(f"  x sole {(cg ^ sole).volume():.2f}, x tongue v9b {(cg ^ tongue).volume():.2f}, x strap v9h {(cg ^ strap).volume():.2f}, x inserts {(cg ^ inserts).volume():.2f} mm3")
    # pins still reach into the sole sockets: depth of cage material below the sole top at each pin xy
    for (px, py) in ((84, 33.5), (84, -33.5), (180, 49), (180, -49), (208, -49)):
        col = cg ^ mf.Manifold.cylinder(80.0, 3.0, 3.0, 24).translate([px, py, 0.0])
        b = col.bounding_box() if col.volume() > 0 else None
        print(f"  pin ({px},{py}): {'%.1f-%.1f z' % (b[2], b[5]) if b else 'MISSING'}")
