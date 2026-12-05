"""Two PLA cage options built from the v9a cage form (Cassius 2026-12-04: v9g "looks torn"; he liked the v9a cage; "show me
renders first"). Both reuse: heel-strap posts (x 88, z 53) and rear-leg-root trim from v9g; v9a's open-top M1 groove (no lips,
so nothing has to flex in PLA). Pod frame = models/talon_cage_pod_v9b_frame.json (v9a's cradle floor is at lz 2.5 in it,
cavity +-25 x +-19.5, measured).
  A (talon_cage_pod_v9iA): v9a's built-in cradle kept. Snap lips removed (cavity prism cut), cord posts on both long walls at
    lx -2 + a USB tie-down post at the heel-lateral corner, wire notch in the medial wall at lx 16-26, USB notch in the
    heel-end wall. PLA tray v9b sits inside; no separate housing.
  B (talon_cage_pod_v9iB): v9a's cradle removed and replaced by a modelled saddle: rounded slab (r 10 plan corners, r 2 top
    edge) with its flat top at lz 2.5 and the tongue + 0.5 mm cut from its underside; dovetail rail + lock hole as v9d (no
    bump, PLA); the v9d housing slides on.
Run: .venv/bin/python scripts/talon_cage_options_v9i.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from build123d import BuildPart, Box, Locations, Align, Axis, fillet, export_stl
from shapely.geometry import Polygon, box

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))
o = np.array(FR["pod_org"]); t = FR["tilt_rad"]; ct, st = np.cos(t), np.sin(t)
POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
HJ = json.load(open(os.path.join(M, "talon_pod_housing_v9d.json")))
FLOOR = 2.5


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False); keep = [b for b in parts if abs(b.volume) > 1.0 and len(b.faces) > 3]
    if len(keep) < len(parts): print(f"  dropped {len(parts) - len(keep)} small piece(s)")
    return trimesh.util.concatenate(keep)


def L(m):                                  # local pod frame -> world
    return m.transform(POD)


def mushroom(axis_dir, base, length):
    """post along +axis_dir (unit, in the pod frame), shank r 1.6 then a 45 deg cone to a r 2.8 cap"""
    p = mf.Manifold.cylinder(length, 1.6, 1.6, 32) + mf.Manifold.cylinder(1.2, 1.6, 2.8, 32).translate([0, 0, length]) \
        + mf.Manifold.cylinder(0.8, 2.8, 2.8, 32).translate([0, 0, length + 1.2])
    if axis_dir == "+y": p = p.rotate([-90, 0, 0])
    if axis_dir == "-y": p = p.rotate([90, 0, 0])
    return p.translate(base)


# shared: heel-strap posts + leg-root trim (same geometry as v9f/v9g)
def heel_posts():
    out = mf.Manifold()
    for sy in (1, -1):
        Lp = (42.6 + 0.5 + 2.5 + 0.6) - 39.5
        p = mf.Manifold.cylinder(Lp, 1.6, 1.6, 32) + mf.Manifold.cylinder(1.2, 1.6, 2.8, 32).translate([0, 0, Lp]) \
            + mf.Manifold.cylinder(0.8, 2.8, 2.8, 32).translate([0, 0, Lp + 1.2])
        out = out + p.rotate([-90 if sy > 0 else 90, 0, 0]).translate([88.0, sy * 39.5, 53.0])
    return out


P = Polygon(json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))["points"])
tp = trimesh.creation.extrude_polygon(P.buffer(1.0).intersection(box(76.0, -60.0, 96.0, 60.0)), height=4.5)
zf = 30.0 - 10.0 * (lambda u: u * u * (3 - 2 * u))(np.clip((86.0 - 55.0) / 120.0, 0, 1)) + 4.0
LEG_TRIM = to_mf(tp).translate([0, 0, zf + 0.5])

v9a = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9a.stl")))
sole = to_mf(trimesh.load(os.path.join(M, "talon_sole_v9e_heel.stl"))) + to_mf(trimesh.load(os.path.join(M, "talon_sole_v9e_front.stl")))
tongue = to_mf(trimesh.load(os.path.join(M, "talon_tongue_v9b.stl")))
base = v9a - LEG_TRIM + heel_posts() - sole            # pins trimmed to the v9e sole sockets (v9a had 6 + 9.5 mm3 interference)

# ---------------- option A: built-in cradle ----------------
cav = L(mf.Manifold.cube([50.0, 39.0, 30.0]).translate([-25.0, -19.5, FLOOR - 0.1]))           # removes the inward snap lips (floor bumps to 2.57 measured)
posts = mf.Manifold()
for sy, d in ((1, "+y"), (-1, "-y")):
    posts = posts + L(mushroom(d, [-2.0, sy * 20.5, 8.0], 4.5))
posts = posts + L(mushroom("-y", [-21.0, -20.5, 8.0], 4.5))
notch = L(mf.Manifold.cube([10.0, 8.0, 30.0]).translate([16.0, 17.0, FLOOR + 1.0]))
usb = L(mf.Manifold.cube([6.0, 20.0, 30.0]).translate([-30.0, -10.0, FLOOR + 10.2]))
A = (base - cav - notch - usb) + posts
TA = to_tm(A); TA.export(os.path.join(M, "talon_cage_pod_v9iA.stl"))
print(f"A: watertight {TA.is_watertight}, bodies {len(TA.split(only_watertight=False))}, lips/inner removed {(base ^ cav).volume():.0f} mm3")

# ---------------- option B: modelled saddle + rail ----------------
cut = L(mf.Manifold.cube([90.0, 90.0, 40.0]).translate([-45.0, -45.0, FLOOR]))
with BuildPart() as sp:
    Box(70.0, 60.0, 12.0, align=(Align.CENTER, Align.CENTER, Align.MAX))
    fillet(sp.edges().filter_by(Axis.Z), 10.0)
    fillet(sp.edges().group_by(Axis.Z)[-1], 2.0)
export_stl(sp.part, "/private/tmp/claude-501/s/748541526613/scratchpad/saddle.stl")
saddle = L(to_mf(trimesh.load("/private/tmp/claude-501/s/748541526613/scratchpad/saddle.stl")).translate([2.0, 0.0, FLOOR]))
tongue_off = to_mf(trimesh.load(os.path.join(M, "talon_tongue_v9b.stl")))
# 0.5 mm clearance above the tongue: subtract the tongue shifted up 0.5 and the tongue itself
saddle = saddle - tongue_off - tongue_off.translate([0, 0, 0.5])
rb, rt, rh, rx0, rx1 = HJ["rail"]
prof = mf.CrossSection([[(-rb / 2, -1.0), (rb / 2, -1.0), (rt / 2, rh), (-rt / 2, rh)]])
PERM = lambda x0, z0: [[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, z0]]
rail = mf.Manifold.extrude(prof, rx1 - rx0).transform(PERM(rx0, 0.0))
lock = mf.Manifold.cylinder(80.0, 0.9, 0.9, 32).rotate([90, 0, 0]).translate([12.0, 40.0, rh / 2])
rail_w = L((rail - lock).translate([0, 0, FLOOR]))
B = (base - cut) + saddle + rail_w
TB = to_tm(B); TB.export(os.path.join(M, "talon_cage_pod_v9iB.stl"))
print(f"B: watertight {TB.is_watertight}, bodies {len(TB.split(only_watertight=False))}")

hp = to_mf(trimesh.load(os.path.join(M, "talon_pod_housing_v9d_placed.stl")))
tray = to_mf(trimesh.load(os.path.join(M, "talon_pod_tray_v9b.stl"))).translate([0, 0, FR["wall"]]).transform(POD)
strap = to_mf(trimesh.load(os.path.join(M, "talon_heel_strap_v9h.stl")))
for nm, m in (("A", A), ("B", B)):
    print(f"{nm}: x sole {(m ^ sole).volume():.2f}, x tongue {(m ^ tongue).volume():.2f}, x strap {(m ^ strap).volume():.2f} mm3"
          + (f", x tray {(m ^ tray).volume():.2f}" if nm == "A" else f", x housing v9d {(m ^ hp).volume():.2f}"))
