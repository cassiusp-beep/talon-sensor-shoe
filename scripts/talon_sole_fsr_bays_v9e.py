"""TALON v9e = v9d re-routed for the LONG FSR 402 tail (Cassius 2026-12-04: 56 mm overall -> tail ~37.7 mm from the
pad edge). A tail cannot bend in-plane, so each FSR gets a straight 9 mm channel of TAIL_RUN = 37.7 + 10 (joint) from
the pad edge, then a 6 mm wire channel into an existing lane: ball tail at -125 deg -> joint ends ~(157, -17.5) ->
wires along y -17 into the ch_b lane at x 140 (-> junction); heel tail straight +x to x ~92 -> joins ch_h.
Unused splice pocket (157-167, 5-11) filled (the new channel passes ~0.7 mm from it); fills are shaped to the v9a
insert underside (no dish where the footbed slopes). Channel floors follow the local top - 4 in 2.5 mm steps.
(v9d header follows)
TALON v9e: FSR bays (frozen-mesh edit of the v9a sole halves + both inserts). v9a/v9c files untouched.
v9e = v9c + review fixes (2026-12-04): ergonomics-fit: ball bay extended rearward (centres x179-193; 2 mm wall to the
splice pocket), heel bay extended rearward (centres x30.8-42.8) and heel FSR + heel insert puck moved to x35 (also fixes
a 1.3 mm puck offset); electronics-integration: plates keyed (chamfered bay corner -> one-way fit), heel ch_h start
widened to y +6 (7.6 mm tail fits), dead old ch_b stub filled under the plate, 1 x 45 deg chamfer at each plate slot exit.

Decision (Cassius 2026-12-04 09:20): keep the heel FSR under the heel bone; move the ball FSR to the 1st metatarsal
head (big-toe joint); make the sole pockets oversized "bays" so the exact FSR spot is set by a small 95A frame plate
(through-hole = the old 19.0 x 1.8 pocket) and the insert puck. Moving an FSR later = reprint plate + insert, not sole.

Edits (manifold3d booleans on the v9a meshes, so nothing else in the sole changes):
  sole front: ball bay = rounded rect, centres x 190+-3, y yc+12 .. yc+33, r 10, floor = old pocket floor (top - 1.8);
              tail channel 9 wide, floor top - 4 (same as ch_b) from the bay to the splice pocket at (162, 8).
  sole heel:  heel bay = rounded rect, centres x 40+-4, y yc+-4, r 9.5, same floor.
  insert front: old ball puck removed (cut below the insert underside), new 0.8 mm dome puck r 5 at the new spot.
  plates (95A): bay - 0.25 mm, 1.8 thick, through-hole dia 19.3 at the FSR spot, tail slot 8.5 wide x 0.7 deep.
Left foot = everything mirrored in Y (as talon_sole_v9a_L_*).
The pocket centres are re-measured on the v9a mesh (ray probe), not taken from params.
Run: .venv/bin/python scripts/talon_sole_fsr_bays_v9e.py
"""
import json, os
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
BALL_DY = 29.0          # new ball FSR: y offset from the outline centre (1st MT head; medial edge at +48.6, x190)
BALL_X = 190.0
POCKET_D, POCKET_DEPTH = 19.0, 1.8
TAIL_W_SLOT, TAIL_SLOT_D = 8.5, 0.7
SPLICE = (162.0, 8.0)
TAIL_LEN, JOINT_LEN = 37.7, 10.0          # measured by Cassius: 56 mm overall - 18.3 pad
TAIL_RUN = TAIL_LEN + JOINT_LEN
BALL_TAIL_DEG = -125.0
HEEL_TAIL_DEG = -6.0                      # heel tail runs into ch_h instead of beside it (keeps the open span under the insert ~10 mm)
CHB_LANE = (140.0, -17.0)                 # params wire_lanes_x140_assumed.ch_b_y


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, np.float32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh()
    tm = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)
    parts = tm.split(only_watertight=False)
    keep = [b for b in parts if abs(b.volume) > 0.01 and len(b.faces) > 3]
    if len(keep) < len(parts):
        print(f"  dropped {len(parts) - len(keep)} degenerate sliver(s): " + ", ".join(f"{len(b.faces)} faces at {np.round(b.bounds.mean(0), 1).tolist()}" for b in parts if b not in keep))
        tm = trimesh.util.concatenate(keep)
    return tm


def prism(poly, z0, z1):
    tm = trimesh.creation.extrude_polygon(poly, height=z1 - z0)
    tm.apply_translation([0, 0, z0])
    return to_mf(tm)


def top_z(mesh, x, y):
    loc, _, _ = mesh.ray.intersects_location([[x, y, 200.0]], [[0, 0, -1.0]], multiple_hits=False)
    return float(loc[0, 2]) if len(loc) else np.nan


def pocket_centre(mesh, x0, y0, top):
    """centroid of the old FSR pocket (cells > 1 mm below the surrounding top) near (x0, y0)"""
    xs, ys = np.arange(x0 - 13, x0 + 13, 0.5), np.arange(y0 - 13, y0 + 13, 0.5)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    o = np.c_[X.ravel(), Y.ravel(), np.full(X.size, 200.0)]
    loc, ri, _ = mesh.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(o), 1)), multiple_hits=False)
    z = np.full(len(o), np.nan); z[ri] = loc[:, 2]
    sel = (np.abs(z - (top - POCKET_DEPTH)) < 0.15) & (np.hypot(o[:, 0] - x0, o[:, 1] - y0) < 11)
    return float(o[sel, 0].mean()), float(o[sel, 1].mean()), int(sel.sum())


def rrect(xa, xb, ya, yb, r):
    return LineString([(xa, ya), (xb, ya), (xb, yb), (xa, yb), (xa, ya)]).buffer(r) if (xa != xb or ya != yb) else Point(xa, ya).buffer(r)


sole_f = trimesh.load(os.path.join(M, "talon_sole_v9a_front.stl"))
sole_h = trimesh.load(os.path.join(M, "talon_sole_v9a_heel.stl"))
ins_f = trimesh.load(os.path.join(M, "talon_insert_v9a_front.stl"))
ins_h = trimesh.load(os.path.join(M, "talon_insert_v9a_heel.stl"))

top_b = top_z(sole_f, BALL_X, 40.0)    # flat forefoot top away from the pocket
top_h = top_z(sole_h, 40.0, -20.0)
bx, by, nb = pocket_centre(sole_f, 190.0, 12.0, top_b)
hx, hy, nh = pocket_centre(sole_h, 40.0, 0.0, top_h)
yc_b, yc_h = by - 12.0, hy - 0.0
print(f"measured: forefoot top z {top_b:.2f}, heel top z {top_h:.2f}; old ball pocket centre ({bx:.2f}, {by:.2f}) [{nb} cells], "
      f"heel ({hx:.2f}, {hy:.2f}) [{nh}]; outline centre y at x190 {yc_b:.2f}, x40 {yc_h:.2f}")

ball_new = (BALL_X, yc_b + BALL_DY)
heel_fsr = (35.0, hy)          # ergonomics-fit: peak heel load x~33; was the v9a pocket at x~39-40
floor_b, floor_h = top_b - POCKET_DEPTH, top_h - POCKET_DEPTH

def keyed(bay, corner, leg=14.0):
    """cut a right triangle off one bounding-box corner: sole keeps it, plate fits one way only"""
    cx, cy = corner; sx = 1 if cx > bay.centroid.x else -1; sy = 1 if cy > bay.centroid.y else -1
    tri = Polygon([(cx + sx, cy + sy), (cx - sx * leg, cy + sy), (cx + sx, cy - sy * leg)])
    return bay.difference(tri)


from shapely.geometry import Polygon
_bb = rrect(179.0, 193.0, yc_b + 12.0, yc_b + 33.0, 10.0)
ball_bay = keyed(_bb, (_bb.bounds[2], _bb.bounds[1]))          # toe-lateral corner
_hb = rrect(30.8, 42.8, yc_h - 4, yc_h + 4, 9.5)
heel_bay = keyed(_hb, (_hb.bounds[0], _hb.bounds[1]), leg=10.0)   # heel-lateral corner; leg 10 keeps >=1 mm ring wall at the x35 hole
d = np.array([np.cos(np.radians(BALL_TAIL_DEG)), np.sin(np.radians(BALL_TAIL_DEG))])
tail_start = np.array(ball_new) + d * (POCKET_D / 2 - 1.0)
ball_end = np.array(ball_new) + d * (9.15 + TAIL_RUN)


def z_top(x):
    """sole top (= insert underside) on the plan: smoothstep 30 -> 20 over x 55..175 (check_3d_gate.py z_foot; no toe spring before x 195)"""
    t = np.clip((x - 55.0) / 120.0, 0.0, 1.0)
    return 30.0 - 10.0 * t * t * (3.0 - 2.0 * t)


def stepped_channel(pts, width, depth, step=2.5):
    line = LineString(pts); out = mf.Manifold()
    n = max(int(np.ceil(line.length / step)), 1)
    for k in range(n):
        a, b = line.interpolate(k * step), line.interpolate(min((k + 1) * step, line.length))
        seg = LineString([a, b]).buffer(width / 2, cap_style=2, join_style=2).buffer(0.05)
        zf = min(z_top(a.x), z_top(b.x)) - depth
        out = out + prism(seg, zf, 60.0)
    return out


ball_ch = stepped_channel([tuple(tail_start), tuple(ball_end)], 9.0, 4.0) + stepped_channel([tuple(ball_end - d * 3.0), CHB_LANE, (130.0, CHB_LANE[1])], 6.0, 4.0)
print(f"ball FSR centre ({ball_new[0]:.1f}, {ball_new[1]:.1f}); tail heading {BALL_TAIL_DEG:.0f} deg; straight run {TAIL_RUN:.1f} mm from the pad edge")

# ---------- sole edits ----------
_ins_cut = to_mf(ins_f)
_tof = box(126.8, -3.7, 153.2, 15.7)     # ToF board pocket (x140 +-13, y6 +-9.5) + 0.2: never filled
_dead_chb = LineString([(141.0, -16.5), (152.0, -8.0), (162.0, 8.0)]).buffer(4.9, join_style=2).difference(_tof)
stub_fill = (prism(box(166.8, 3.0, 191.0, 15.5), 15.9, 23.0) + prism(box(156.8, 4.8, 167.2, 11.2), 15.9, 23.0)
             + prism(_dead_chb, 15.9, 23.0)) - _ins_cut   # dead ch_b (ball wires now come along y -17) + old stub + unused splice   # old ch_b stub + unused splice pocket; top = insert underside
mf_sf = (to_mf(sole_f) + stub_fill) - prism(ball_bay, floor_b, 60.0) - ball_ch
dh = np.array([np.cos(np.radians(HEEL_TAIL_DEG)), np.sin(np.radians(HEEL_TAIL_DEG))])
heel_end = np.array(heel_fsr) + dh * (9.15 + TAIL_RUN); heel_end_x = heel_end[0]
heel_widen = stepped_channel([tuple(np.array(heel_fsr) + dh * 8.0), tuple(heel_end)], 9.0, 4.0)   # long tail runs straight
mf_sh = to_mf(sole_h) - prism(heel_bay, floor_h, 60.0) - heel_widen

# ---------- insert: move the ball puck ----------
r_p = np.linspace(0, 5.0, 26)
prof = [(float(r), float(-0.8 * (1 - (r / 5.0) ** 2))) for r in r_p] + [(5.0, 0.3), (0.0, 0.3)]   # CCW in (r, z)
puck = mf.Manifold.revolve(mf.CrossSection([prof]), 64)
ins_bottom = top_b       # insert underside sits on the sole top (carved from it)
mf_if = (to_mf(ins_f) - mf.Manifold.cylinder(ins_bottom + 0.03 - (ins_bottom - 1.5), 6.5, 6.5, 64).translate([bx, by, ins_bottom - 1.5])
         ) + puck.translate([ball_new[0], ball_new[1], ins_bottom])
OLD_HEEL_PUCK = (40.0, 1.1)      # v9a heel insert puck centre (measured by ergonomics-fit)
mf_ih = (to_mf(ins_h) - mf.Manifold.cylinder(1.53, 6.8, 6.8, 64).translate([OLD_HEEL_PUCK[0], OLD_HEEL_PUCK[1], top_h - 1.5])
         ) + puck.translate([heel_fsr[0], heel_fsr[1], top_h])

# ---------- frame plates (95A) ----------
def plate(bay, fsr_xy, tail_dir, floor, through_from=None):
    outline = bay.buffer(-0.25)
    p = prism(outline, 0.0, POCKET_DEPTH)
    p = p - prism(Point(fsr_xy).buffer(19.3 / 2, 64), -1.0, 3.0)
    far = np.array(fsr_xy) + np.array(tail_dir) * 60.0
    slot = LineString([fsr_xy, tuple(far)]).buffer(TAIL_W_SLOT / 2, cap_style=2).intersection(outline.buffer(1.0))
    p = p - prism(slot, POCKET_DEPTH - TAIL_SLOT_D, 3.0)
    # 1 x 45 deg chamfer where the slot leaves the plate (electronics-integration: no crease if the tail is taped low)
    ray = LineString([fsr_xy, tuple(far)]).intersection(outline.exterior)
    ex = np.array(ray.coords[0] if ray.geom_type == "Point" else list(ray.geoms)[0].coords[0])
    t = np.array(tail_dir, float); n = np.array([-t[1], t[0]])
    zf = POCKET_DEPTH - TAIL_SLOT_D
    pts = []
    for s in (-1, 1):
        w = n * s * (TAIL_W_SLOT / 2 + 0.5)
        pts += [[*(ex - t * 1.0 + w), zf + 0.01], [*(ex + t * 1.0 + w), zf + 0.01], [*(ex + t * 1.0 + w), zf - 1.0 - 1.0]]
    p = p - mf.Manifold.hull_points(pts)
    if through_from is not None:
        # tail + solder joint (~3 mm high) must drop into the 4 mm sole channel under the plate: slot cut through
        # from t = through_from, with a 45 deg ramp into it (no crease)
        t0 = np.array(fsr_xy) + t * through_from
        thr = LineString([tuple(t0), tuple(far)]).buffer(TAIL_W_SLOT / 2, cap_style=2)
        p = p - prism(thr, -1.0, 3.0)
        q = []
        for s in (-1, 1):          # 45 deg wedge: slot floor (zf) at t0 - zf  ->  plate bottom at t0
            w = n * s * (TAIL_W_SLOT / 2)
            q += [[*(t0 - t * zf + w), zf + 0.01], [*(t0 + t * 1.0 + w), zf + 0.01], [*(t0 + t * 1.0 + w), -1.0]]
        p = p - mf.Manifold.hull_points(q)
    return p


plate_b = plate(ball_bay, ball_new, d, floor_b, through_from=13.0)
print(f"ball tail end + joint at ({ball_end[0]:.1f}, {ball_end[1]:.1f}); heel tail end + joint at x {heel_end_x:.1f}")   # hole edge at t 9.65
plate_h = plate(heel_bay, heel_fsr, tuple(dh), floor_h)

# ---------- checks ----------
def chk(name, m):
    tm = to_tm(m)
    bodies = tm.split(only_watertight=False)
    print(f"{name}: watertight {tm.is_watertight}, bodies {len(bodies)}, volume {tm.volume:.0f} mm3")
    return tm


out = {}
out["talon_sole_v9e_front"] = chk("sole front", mf_sf)
out["talon_sole_v9e_heel"] = chk("sole heel", mf_sh)
out["talon_insert_v9e_front"] = chk("insert front", mf_if)
out["talon_insert_v9e_heel"] = chk("insert heel", mf_ih)
print(f"removed from sole front {sole_f.volume - out['talon_sole_v9e_front'].volume:.0f} mm3, heel {sole_h.volume - out['talon_sole_v9e_heel'].volume:.0f} mm3; "
      f"insert front change {out['talon_insert_v9e_front'].volume - ins_f.volume:+.1f} mm3")
# plates seated in place (for interference) and at print position (on the bed)
pb_place = plate_b.translate([0, 0, floor_b]); ph_place = plate_h.translate([0, 0, floor_h])
for nm, pl, sole in (("ball", pb_place, mf_sf), ("heel", ph_place, mf_sh)):
    print(f"plate {nm} x sole overlap {(pl ^ sole).volume():.2f} mm3; plate x insert {(pl ^ (mf_if if nm == 'ball' else mf_ih)).volume():.2f} mm3")
print(f"new puck x sole front overlap {(puck.translate([ball_new[0], ball_new[1], ins_bottom]) ^ mf_sf).volume():.3f} mm3")

for nm, pl, c in (("ball", plate_b, ball_new), ("heel", plate_h, heel_fsr)):
    out[f"talon_fsr_plate_v9e_{nm}"] = chk(f"plate {nm}", pl.translate([-c[0], -c[1], 0]))
out["talon_fsr_plate_v9e_ball_placed"] = to_tm(pb_place)
out["talon_fsr_plate_v9e_heel_placed"] = to_tm(ph_place)

for nm, tm in out.items():
    tm.export(os.path.join(M, nm + ".stl"))
    if not nm.endswith("_placed"):
        L = tm.copy(); L.vertices[:, 1] *= -1; L.invert()
        L.export(os.path.join(M, nm.replace("_v9e_", "_v9e_L_") + ".stl"))
json.dump({"ball_fsr_xy": list(map(float, ball_new)), "heel_fsr_xy": list(map(float, heel_fsr)), "yc_ball": yc_b, "yc_heel": yc_h,
           "ball_bay_centres": [[BALL_X - 3, BALL_X + 3], [yc_b + 12, yc_b + 33], 10.0], "heel_bay_centres": [[30.8, 42.8], [yc_h - 4, yc_h + 4], 9.5], "ball_bay_centres_v9e": [[179.0, 193.0], [yc_b + 12, yc_b + 33], 10.0],
           "tail_dir_ball": d.tolist(), "tail_dir_heel": dh.tolist(), "tail_run_mm": TAIL_RUN, "floors": [floor_b, floor_h]}, open(os.path.join(M, "talon_fsr_v9e.json"), "w"), indent=1)
print("wrote", ", ".join(sorted(out)), "+ _L mirrors + talon_fsr_v9e.json")
