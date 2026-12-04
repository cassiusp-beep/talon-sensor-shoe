"""TALON v9d = v9c + review fixes (2026-12-04): electronics-integration 6.5/10 (wire path, lock, retention) and
print-engineer (cage READY; housing: no brim + elephant-foot comp, bump ramps, slot entrance chamfer, test the slide):
  - wire notch moved from the toe-medial corner to the MEDIAL LONG WALL (lx 16-26, down to the floor), and a 6 x 3 mm
    guide groove cut into the cage saddle from the groove side to it (a groove, not a post)
  - positive lock: 1.8 mm cross-hole through the housing base and the rail at lx 12, rail mid-height; PLA lock pins
    (1.2 mm square, fits the hole on its diagonal) print with the housings
  - snap bump: capsule (rounded ends), 0.55 mm above the slot ceiling, recess 0.8 deep
  - slot: 0.5 mm entrance flare at the open end, 0.4 mm chamfer on its bottom edges (first-layer flare)
  - clearance kept 0.3 (reviewers split 0.15 vs test-then-0.4; the housing reprints in ~0.5 h, test-fit decides)
  - ASSEMBLY DIRECTION (print-engineer, measured): the housing slides on from the HEEL side toward the toe until the
    blind end of its slot meets the rail end; it comes off toward the heel.
(v9c header follows)
TALON v9d electronics housing (PLA, separate part) + the cage saddle/rail it slides onto.

Decisions (Cassius 2026-12-04): the cradle becomes a separate hard-edged housing (design-critic option b): PLA, open top
+ elastic cord (hooks moulded on the housing, no posts on the cage), slides onto a dovetail rail on a flat cage saddle from
the toe end and clicks against a stop. The housing replaces the PLA tray.

Pod frame (models/talon_cage_pod_v9b_frame.json): lx along the pod toward the toe, ly medial (+), lz up from the pod
origin; world = o + R(tilt) @ local. In v9b the cradle floor is flat at lz = 2.5 (= WALL) over the whole board area and
the cage covers about lx -32..34, ly -28..30 at that height (measured on the mesh, 2026-12-04).

Housing (built in its own frame, base at z = 0, printed base down):
  cavity 47.8 x 35.8 (breadboard 47 x 35 + 0.4 per side; bom.md), walls 2.2, rim at half the board height (4.25 mm
  above the floor, decision 2026-12-04 "low rim + elastic"), floor 1.6 over a dovetail slot; vertical corners chamfered
  2.0, outer top edges 0.6 (hard-edged). Slot: rail profile + 0.3 clearance, open at the toe end, blind at the heel end (stop),
  0.6 mm recess for the rail's snap bump. Two fins with mushroom posts at lx -2 (strap lane, electronics r4) for a hair
  tie / elastic cord; one more post at the heel-lateral corner for the USB-C cable tie-down. Wire notch at the
  toe-medial corner (bundle arrives from the medial groove). XIAO + USB at the heel end: the right-angle plug sits above
  the rim, so no USB opening is needed (checked below).
Cage v9d = cage v9b with everything above lz 2.5 removed inside the old cradle footprint, plus a male dovetail rail
  (TPU 95A) with a 0.5 mm snap bump near its toe end.
Writes models/talon_pod_housing_v9d.stl (print orientation), talon_pod_housing_v9d_placed.stl, talon_cage_pod_v9d.stl.
Run: .venv/bin/python scripts/talon_pod_housing_v9d.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from build123d import (Location, BuildPart, BuildSketch, Box, Cylinder, Cone, Polygon, Locations, Plane, Mode, Align, Axis,
                       extrude, chamfer, export_stl)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
FR = json.load(open(os.path.join(M, "talon_cage_pod_v9b_frame.json")))
o = np.array(FR["pod_org"]); t = FR["tilt_rad"]; ct, st = np.cos(t), np.sin(t)
POD = np.array([[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]])

SADDLE = FR["wall"]                       # 2.5: flat cradle floor of v9b (measured)
GAP = 0.1                                 # housing underside above the saddle
CL = 0.3                                  # dovetail clearance
BOARD = (47.0, 35.0, 8.5)                 # bom.md
CAV = (BOARD[0] + 0.8, BOARD[1] + 0.8)
WALLT, FLOOR = 2.2, 1.6
RAIL_B, RAIL_T, RAIL_H = 10.0, 14.0, 3.0  # male rail: base width, top width, height (dovetail, flanks ~34 deg)
OUT = (CAV[0] + 2 * WALLT, CAV[1] + 2 * WALLT)
SLOT_TOP = RAIL_H + CL                    # slot height in the housing frame (housing z0 = saddle + GAP)
FLOOR_TOP = SLOT_TOP + FLOOR - GAP        # housing frame
RIM = FLOOR_TOP + BOARD[2] / 2            # half the board height
X0, X1 = -OUT[0] / 2, OUT[0] / 2          # housing spans lx X0..X1 (heel..toe)
RAIL_X0, RAIL_X1 = X0 + 2.5 + CL, X1 - 1.0
BUMP = (RAIL_X1 - 6.0, RAIL_X1 - 3.0)     # lx range of the rail's snap bump (near its toe end)
STRAP_LX = -2.0
LOCK_X, LOCK_D = 12.0, 1.8
LOCK_Z = RAIL_H / 2 + SADDLE - (SADDLE + GAP)   # rail mid-height, in the housing frame
NOTCH_X = 21.0

with BuildPart() as hp:
    Box(OUT[0], OUT[1], RIM, align=(Align.CENTER, Align.CENTER, Align.MIN))
    chamfer(hp.edges().filter_by(Axis.Z), 2.0)
    chamfer(hp.edges().group_by(Axis.Z)[-1], 0.6)          # outer top edges (before the cavity: inner/corner chamfers fail)
    with Locations((0, 0, FLOOR_TOP)):
        Box(CAV[0], CAV[1], 40, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    # dovetail slot: open at the toe end (lx = X1), blind at the heel end (stop at X0 + 2.5)
    with BuildSketch(Plane.YZ.offset(X0 + 2.5)):
        hb, ht = RAIL_B / 2 + CL, RAIL_T / 2 + CL
        Polygon((-hb, -1.0), (hb, -1.0), (ht, SLOT_TOP), (-ht, SLOT_TOP), align=None)
    extrude(amount=OUT[0], mode=Mode.SUBTRACT)
    with BuildSketch(Plane.YZ.offset(X0 + 2.5)):                    # 0.4 chamfer on the slot's bottom edges
        Polygon((-hb - 0.4, -1.0), (hb + 0.4, -1.0), (hb, 0.4), (-hb, 0.4), align=None)
    extrude(amount=OUT[0], mode=Mode.SUBTRACT)
    with BuildSketch(Plane.YZ.offset(X1 - 1.2)):                     # 0.5 entrance flare at the open (toe) end
        Polygon((-hb - 0.5, -1.0), (hb + 0.5, -1.0), (ht + 0.5, SLOT_TOP + 0.5), (-ht - 0.5, SLOT_TOP + 0.5), align=None)
    extrude(amount=3.0, mode=Mode.SUBTRACT)
    with Locations(((BUMP[0] + BUMP[1]) / 2, 0, SLOT_TOP)):          # recess for the rail bump (0.8 deep)
        Box(BUMP[1] - BUMP[0] + 1.0, RAIL_T * 0.6, 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    with Locations(Location((LOCK_X, 0, LOCK_Z), (90, 0, 0))):        # lock cross-hole (housing frame)
        Cylinder(LOCK_D / 2, OUT[1] + 30, mode=Mode.SUBTRACT)
    # cord fins + mushroom posts (both long sides, strap lane) and the USB-C tie-down post (heel-lateral corner)
    posts = []
    for sy in (1, -1):
        with Locations((STRAP_LX, sy * (OUT[1] / 2 + 2.5), 0)):
            Box(6.0, 5.0, RIM - 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        posts.append((STRAP_LX, sy * (OUT[1] / 2 + 3.0), RIM - 1.0))
    with Locations((X0 + 6.0, -(OUT[1] / 2 + 2.5), 0)):
        Box(6.0, 5.0, RIM - 1.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    posts.append((X0 + 6.0, -(OUT[1] / 2 + 3.0), RIM - 1.0))
    for (px, py, pz) in posts:
        with Locations((px, py, pz)):
            Cylinder(1.6, 4.0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations((px, py, pz + 2.6)):
            Cone(1.6, 2.8, 1.2, align=(Align.CENTER, Align.CENTER, Align.MIN))    # 45 deg underside: no support
        with Locations((px, py, pz + 3.8)):
            Cylinder(2.8, 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    # wire notch in the MEDIAL long wall at lx 16-26, down to the floor (electronics-integration v9c review)
    with Locations((NOTCH_X, OUT[1] / 2 - WALLT / 2, FLOOR_TOP)):
        Box(10.0, WALLT + 2.0, 20, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

os.makedirs(M, exist_ok=True)
hp_path = os.path.join(M, "talon_pod_housing_v9d.stl")
export_stl(hp.part, hp_path)
H = trimesh.load(hp_path)
print(f"housing: {OUT[0]:.1f} x {OUT[1]:.1f} x {RIM:.2f} mm (+ posts), watertight {H.is_watertight}, bodies {len(H.split(only_watertight=False))}, "
      f"volume {H.volume / 1000:.2f} cm3; floor top {FLOOR_TOP:.2f}, rim {RIM:.2f} above the housing base")


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False)
    keep = [b for b in parts if abs(b.volume) > 0.01 and len(b.faces) > 3]
    if len(keep) < len(parts):
        print(f"  dropped {len(parts) - len(keep)} sliver(s)")
    return trimesh.util.concatenate(keep)


def place(m, dz):                      # housing/local frame -> world
    return m.translate([0, 0, dz]).transform(POD.tolist())


Hp = place(to_mf(H), SADDLE + GAP)
to_tm(Hp).export(os.path.join(M, "talon_pod_housing_v9d_placed.stl"))

# ---------------- cage v9d ----------------
cage = to_mf(trimesh.load(os.path.join(M, "talon_cage_pod_v9b.stl")))
cut = mf.Manifold.cube([90.0, 90.0, 40.0]).translate([-45.0, -45.0, SADDLE]).transform(POD.tolist())
prof = mf.CrossSection([[(-RAIL_B / 2, -1.0), (RAIL_B / 2, -1.0), (RAIL_T / 2, RAIL_H), (-RAIL_T / 2, RAIL_H)]])
PERM = lambda x0, z0: [[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, z0]]   # profile (u, v, w) -> (ly, lz, lx)
rail = mf.Manifold.extrude(prof, RAIL_X1 - RAIL_X0).transform(PERM(RAIL_X0, 0.0))
bz = RAIL_H - 0.05                                             # capsule bump: top 0.55 above the slot ceiling, rounded ends
bump = (mf.Manifold.sphere(0.9, 32).translate([BUMP[0] + 0.9, 0, bz]) + mf.Manifold.sphere(0.9, 32).translate([BUMP[1] - 0.9, 0, bz])).hull()
lock = mf.Manifold.cylinder(80.0, LOCK_D / 2, LOCK_D / 2, 32).rotate([90, 0, 0]).translate([LOCK_X, 40.0, RAIL_H / 2])
rail_w = place(rail + bump - lock, SADDLE)
from shapely.geometry import LineString
gpoly = LineString([(NOTCH_X, 18.5), (NOTCH_X - 4.0, 31.0)]).buffer(3.0, cap_style=2)
gtm = trimesh.creation.extrude_polygon(gpoly, height=3.6); gtm.apply_translation([0, 0, SADDLE - 3.0])
groove = to_mf(gtm).transform(POD.tolist())                     # 6 wide, floor 3 below the saddle, from the notch to the medial edge
cage_c = (cage - cut) + rail_w - groove
Cc = to_tm(cage_c)
Cc.export(os.path.join(M, "talon_cage_pod_v9d.stl"))
print(f"cage v9d: watertight {Cc.is_watertight}, bodies {len(Cc.split(only_watertight=False))}, volume {Cc.volume / 1000:.1f} cm3 "
      f"(v9b {trimesh.load(os.path.join(M, 'talon_cage_pod_v9b.stl')).volume / 1000:.1f})")

# ---------------- checks ----------------
print(f"housing x cage v9d overlap {(Hp ^ cage_c).volume():.3f} mm3")
for nm in ("talon_tongue_v9b", "talon_upper_v9a_front", "talon_upper_v9a_rear", "talon_insert_v9e_front"):
    print(f"housing x {nm}: {(Hp ^ to_mf(trimesh.load(os.path.join(M, nm + '.stl')))).volume():.3f} mm3")
board = mf.Manifold.cube(list(BOARD)).translate([-BOARD[0] / 2, -BOARD[1] / 2, SADDLE + GAP + FLOOR_TOP]).transform(POD.tolist())
print(f"board (47 x 35 x 8.5 on the floor) x housing {(board ^ Hp).volume():.3f} mm3")
# rail fully engaged: rail inside slot with clearance (overlap must be 0 except the snap bump, which is meant to press 0.4 into the recess edge)
print(f"rail without bump x housing {(place(rail - lock, SADDLE) ^ Hp).volume():.3f} mm3; bump x housing {(place(bump, SADDLE) ^ Hp).volume():.3f} mm3")
# lock hole aligned through housing + rail: a 1.2 mm square pin along ly at LOCK_X must touch neither
pin = mf.Manifold.cube([1.2, 70.0, 1.2]).translate([LOCK_X - 0.6, -35.0, SADDLE + RAIL_H / 2 - 0.6]).transform(POD.tolist())
print(f"lock pin x housing {(pin ^ Hp).volume():.3f} mm3, x cage {(pin ^ cage_c).volume():.3f} mm3 (both must be 0)")
# slide path: housing moved toward the heel by d must stay clear of the cage (it comes off that way)
for d in (2, 10, 30, 60):
    print(f"housing shifted {d} mm heelward x cage: {(place(to_mf(H).translate([-d, 0, 0]), SADDLE + GAP) ^ cage_c).volume():.2f} mm3")
usb_c = SADDLE + GAP + FLOOR_TOP + BOARD[2] + 2.5 + 3.5   # board top + 2.5 spacer + ~half of the XIAO/USB height (electronics estimate)
print(f"USB-C port centre ~lz {usb_c:.1f} vs housing rim lz {SADDLE + GAP + RIM:.1f}: plug bottom clears the rim by ~{usb_c - 3.3 - (SADDLE + GAP + RIM):.1f} mm (assumed plug half-height 3.3)")
json.dump({"saddle_lz": SADDLE, "housing_z0_lz": SADDLE + GAP, "floor_top_lz": SADDLE + GAP + FLOOR_TOP, "rim_lz": SADDLE + GAP + RIM,
           "outer": OUT, "cavity": CAV, "rail": [RAIL_B, RAIL_T, RAIL_H, RAIL_X0, RAIL_X1], "bump_lx": BUMP, "posts": posts},
          open(os.path.join(M, "talon_pod_housing_v9d.json"), "w"), indent=1)
