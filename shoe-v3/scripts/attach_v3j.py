"""Shoe V3 strap-on attachment v3j = v3i + review round 4 (design-critic 3.0/5, ergonomics 8/10, ...). Changes:
  - root flare below the cradle: TRIED, fillet failed (r 8/6/4); not in v3j (root as v3i)
  - leg grown into the pocket: R9 plant blend, foot outline margin 11 (design-critic must-fix 2)
  - good-quality v3i: rim-exit cutter overshoots (no fin); bay entry edge rounded r1.2; fit mark moved to the pocket's outer face, probed
  - NO tunnels (Cassius): open foot channel 6 x 4 with a 45 deg outer wall replaces v3i's round tunnel; leg lips end 6 above the pocket
  - crease gate on surface samples, not only vertices (ergonomics)
v3i notes follow.
Shoe V3 strap-on attachment v3i: build123d B-rep. v3h plus Cassius's form fixes (2026-12-06, "do the form fixes in v3i")
and the round-3 review findings.
  Form (design-critic v3h):
    - The arm is one path: vertical inside a 10 mm root grown out of the lateral wall (R5.5 flanks; cradle plan corners R4
      so the straight wall is long enough), then an R16 arc out over the shoulder, one tangent diagonal, and an R16 arc into
      the vertical leg on the sensor line.
    - The build searches the arcs and the landing height for >= 2 mm to the upper.
    - The cradle base fillet runs after the root joins, so the flanks roll into the underside (no cusp).
    - Arm 16 x 7, constant: a multisection taper was tried and morphed the thickness 2.6-11.9 mm (not buildable).
  Wires (electronics + good-quality):
    - walled channel with 0.8 lips (mouth 3.5), running down the leg into an open foot channel into the bay (v3j; v3i had a tunnel);
    - the rim exit edge rounded r1.5;
    - rim wire slot cut after the root joins.
  Fit (electronics):
    - bay corners r1.3 inside R3.3 pocket corners (a square 26 x 19 board drops in; even 2 mm wall);
    - USB-C notch 16.5 wide (13 overmold + the board's +-1.7 play);
    - board and plug fit probes.
  Fit (ergonomics):
    - cradle tilt 6 deg (was 11) on wedge runners, runners stop 6 mm short at the front;
    - toe-off checked on the OBLIQUE flex hinge (168 / 191) at the MTP height, 40 and 50 deg, plus a static crease gate.
  Hooks: curved hooks on the front and back walls (Cassius). The back tip ~x 110 is behind the throat rule (115), accepted by Cassius.
  Pocket 9.5 tall (room for the open foot channel); fit mark on the flat.
Rules from docs/MISTAKES.md applied:
  - B-rep, required fillets raise, V2 export gate on the written file, volume > 0 after the mirror;
  - every claimed feature and fit probed on the written file;
  - one value per quantity (params.json via derive_placement.py);
  - all gates are summarised as PASS/FAIL in the log and frame.json.
Frame: params.json (y + = lateral) = LEFT foot; the _R file is the mirror in y.
Run: "../Shoe V2/.venv/bin/python" scripts/derive_placement.py && "../Shoe V2/.venv/bin/python" scripts/attach_v3i.py
"""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import memguard; memguard.guard(8)                                                         # MISTAKES 2026-12-06: never freeze the machine
import json, math, os, time
import numpy as np
import build123d as bd
import manifold3d as m3
import trimesh
from shapely.geometry import Polygon as SPoly, LineString, MultiPoint, Point
from shapely.ops import unary_union
from scipy.spatial import cKDTree

VER = "v3j"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "models"); TMP = "/private/tmp/claude-501/s/207018258442/scratchpad"
os.makedirs(TMP, exist_ok=True)
V2 = os.path.join(os.path.dirname(ROOT), "Shoe V2", "models")
p = json.load(open(os.path.join(ROOT, "params.json")))
S, C, A, SEN, H = p["shoe_assumed"], p["cradle"], p["arm"], p["sensor"], p["hooks"]
T0 = time.time()
log = lambda *a: print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)
R_L, R_M, R_S, R_XS = 6.0, 2.5, 1.5, 1.0                                  # one radius family
R_CR = 4.0                                                                 # v3i: cradle plan corners R6 -> R4 (straight lateral wall long enough for the R5.5 root flanks)
R_FLANK = 5.5                                                              # root flanks (v3i): 10 mm root, 8.5 mm stand-off, 6 mm straight side
R_PLANT, R_UNDER = 8.5, 8.0                                                # v3j: leg-to-pocket and root-under-cradle blends
R_BEND = 13.0                                                              # slope-to-vertical bend (design-critic: R12-15)
SIDE_CLEAR = 10.5                                                          # leg 2 / pocket inner face off the shoe side (toe-off >= 10)
F = S["flex_line_x_lateral"]
SHOE = trimesh.load(os.path.join(MOD, "shoe_v3e_paramsframe.stl"), force="mesh")
assert SHOE.is_watertight and SHOE.volume > 0


def must_fillet(shape, edges, r, what):
    edges = list(edges)
    assert edges, f"no edges selected for {what}"
    for rr in (r, r * 0.75, r * 0.5):
        try:
            out = shape.fillet(rr, edges)
            if not out.is_valid: raise ValueError("invalid")
            log(f"  fillet {what}: r {rr} on {len(edges)} edges")
            return out
        except Exception:
            continue
    raise RuntimeError(f"required fillet failed: {what} (r {r})")


def new_edges(result, *inputs, tol=0.02):
    """Edges of a boolean result that lie on no edge of the inputs: the seams the boolean created."""
    old = [e for s in inputs for e in s.edges()]
    pts = np.array([[e.position_at(t).X, e.position_at(t).Y, e.position_at(t).Z] for e in old for t in (0.25, 0.5, 0.75)])
    kd = cKDTree(pts)
    out = []
    for e in result.edges():
        c = e.position_at(0.5)
        if kd.query([c.X, c.Y, c.Z])[0] > tol:
            out.append(e)
    return out


def sharp_edges(shape, keep=lambda c: True, min_deg=20.0):
    """Edges whose two faces meet at more than min_deg; tangent (smooth) seams are skipped so the fillet never sees them."""
    emap = {}
    for f in shape.faces():
        for e in f.edges():
            emap.setdefault(hash(e), [e, []])[1].append(f)
    out = []
    for e, fl in emap.values():
        if len(fl) != 2: continue
        c = e.position_at(0.5)
        if not keep(c): continue
        f1, f2 = fl
        try:
            n1, n2 = f1.normal_at(c), f2.normal_at(c)
        except Exception:
            continue
        if math.degrees(math.acos(max(-1.0, min(1.0, n1.dot(n2))))) > min_deg: out.append(e)
    return out


def flared_cut(face, z_floor, z_mouth, flare=0.5, above=3.0):
    """Cutter from a planar outline at z_floor up to z_mouth, then widening at 45 deg (a 0.5 mm chamfer at the mouth)."""
    lower = bd.extrude(face.moved(bd.Location((0, 0, z_floor))), z_mouth - z_floor + 0.01)
    upper = bd.extrude(face.moved(bd.Location((0, 0, z_mouth))), above, taper=-45)
    return lower + upper


# ---------------- cradle, crosswise (local: x along the foot, y lateral +, z up from the floor underside) ----------------
IL, IW = C["inside"]; WALL, FLOOR, RIM = C["wall"], C["floor"], C["rim_height"]
OL, OW, OH = IL + 2 * WALL, IW + 2 * WALL, RIM + FLOOR
with bd.BuildPart() as cp:
    with bd.BuildSketch():
        bd.RectangleRounded(OL, OW, R_CR)
    bd.extrude(amount=OH)
    with bd.BuildSketch(bd.Plane.XY.offset(FLOOR)):
        bd.RectangleRounded(IL, IW, R_CR - WALL)
    bd.extrude(amount=OH, mode=bd.Mode.SUBTRACT)
shell = cp.part


def rounded_cut(cx_, cy_, w, d, z0, h=40.0, r=R_S):
    with bd.BuildPart() as c:
        with bd.Locations((cx_, cy_, z0)):
            bd.Box(w, d, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.fillet(c.edges().group_by(bd.Axis.Z)[0].filter_by(bd.Axis.Z, reverse=True), r)
    return c.part


tilt = C["tilt_deg"]; Z0 = C["z0_runner_underside"]; cx = C["centre_x"]; run = C["runners"]
WEDGE = math.radians(C["runner_wedge_deg"]); RUN_L = IL - 4                                     # v3i: 6 deg cradle on wedge runners (ergonomics-fit)
OFF = run["height"] - 0.6 + RUN_L / 2 * math.tan(WEDGE)
RUN_FRONT_CUT = 6.0                                         # cradle underside above the runner underside, at the centre
place = bd.Location((cx, 0, Z0)) * bd.Location((0, 0, 0), (0, tilt, 0)) * bd.Location((0, 0, OFF))
INV = place.inverse()


def world(lx, ly, lz):
    v = place * bd.Location((lx, ly, lz)); return v.position


def local(X, Y, Z):
    return (INV * bd.Location((X, Y, Z))).position


ARM_W = 16.0                                                                                  # width at the root (v3g 20 x 8; Veruzka spec 20)
T_ROOT, t = 10.0, 7.0                                                                         # v3i: 10 at the root (grown out of the wall) -> 7 below
xm = sum(A["x_root"]) / 2; x0, x1 = xm - ARM_W / 2, xm + ARM_W / 2
yW = OW / 2 - 1.5 + T_ROOT - t / 2                                                             # path = outer face - 3.5; root inner face 1.5 into the wall
xl = local(xm, OW / 2, world(0, 0, OH / 2).Z).X                                              # local x of the arm centre at mid wall
rim_lo = min(world(local(X, 0, Z0 + 8.0).X, OW / 2, OH).Z for X in (x0, x1))                         # tilted rim over the arm
rim_hi = max(world(local(X, 0, Z0 + 8.0).X, OW / 2, OH).Z for X in (x0, x1))
# the wall grows the arm: a vertical (world) prism = the arm's exact section + R6 concave flanks onto the lateral wall,
# clipped to the cradle's height slab, so the rim runs flush over the arm root and the arm sweep continues it below
def arm_section(sk, sign, w=ARM_W, th=T_ROOT):
    """Arm section w x th, outer face fixed at +t/2 from the path, inner face at t/2 - th: r2.5 outer corners, r0.5 inner.
    Same construction (8 edges) for every section, so the multisection sweep morphs cleanly."""
    with bd.Locations((0, sign * (t / 2 - th / 2))):
        bd.Rectangle(w, th)
    vs = sk.vertices()
    bd.fillet([v for v in vs if v.Y * sign > t / 2 - 1e-6], R_M)
    bd.fillet([v for v in sk.vertices() if v.Y * sign < t / 2 - th + 1e-6], 0.5)


with bd.BuildSketch() as bk:
    with bd.Locations((xm, yW)):
        with bd.BuildSketch() as _as:
            arm_section(_as, +1)
        bd.add(_as.sketch)
    with bd.Locations((xm, OW / 2 - 1.0)):
        bd.Rectangle(ARM_W + 2 * R_FLANK + 3.2, 2.0)                                       # strip ends 1.6 mm past the flanks: on the straight wall at every height
    conc = [v for v in bk.vertices() if abs(v.Y - OW / 2) < 0.5 and min(abs(v.X - x0), abs(v.X - x1)) < 0.1]
    assert len(conc) == 2, [(round(v.X, 2), round(v.Y, 2)) for v in bk.vertices()]
    bd.fillet(conc, R_FLANK)
bump_face = bk.sketch.faces()[0]
prism = bd.extrude(bump_face.moved(bd.Location((0, 0, 60.0))), 80.0)
slab = bd.Box(300, 300, OH, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)).moved(place)
# the strip must stay on the straight lateral wall over the whole (tilted) height
_a = math.radians(tilt); _half = ARM_W / 2 + R_FLANK + 1.6
_lo = cx - (OL / 2 - R_CR) * math.cos(_a) + (OH + run["height"]) * math.sin(_a); _hi = cx + (OL / 2 - R_CR) * math.cos(_a)
assert _lo <= xm - _half and xm + _half <= _hi, (round(_lo, 1), round(xm - _half, 1), round(xm + _half, 1), round(_hi, 1))
bump = prism & slab
cradle_w = (shell.moved(place) + bump).clean()
cradle_w = must_fillet(cradle_w, sharp_edges(cradle_w, lambda q: local(q.X, q.Y, q.Z).Z < 0.3), R_S, "cradle base, root flanks included (rolls the flanks into the underside)")
USB_W = 13.0 + (IW - C["breadboard"][0]) + 0.1                                                # 13 x 7 overmold + the board's full sideways play in the 2 mm-per-side cradle
cuts = {
    "usb": rounded_cut(0, -OW / 2, USB_W, 12.0, OH - 5.5),                                     # USB-C, medial wall: USB_W along the wall, 12 through it
    "wire": rounded_cut(xl, OW / 2, 6.0 + 1.0, 2 * (T_ROOT - 1.5 - t / 2 + (h2_ := t / 2) - 4.0 + 1.0), 12.0),   # rim wire slot: reaches 1 mm into the channel floor, 3 mm short of the root's outer face
}
for k, c in cuts.items():
    cradle_w = cradle_w - c.moved(place)
cradle_w = cradle_w.clean()
_cut_zone = lambda q: local(q.X, q.Y, q.Z).Z > OH - 6.0                                        # every slot reaches down to local z >= 11
cradle_w = must_fillet(cradle_w, sharp_edges(cradle_w, _cut_zone), 0.8, "cradle slot + rim edges (after the cuts)")
# curved band hooks (Cassius 2026-12-06: "hooks / curved edge extension for the rubber bands"): a 12 x 3.5 band sweeps out of
# the front and back walls and curls up (R5), leaving a 3.25 mm crook against the wall where the band sits
HK_W, HK_T, HK_R, HK_Z = 12.0, 3.5, 5.0, OH - 7.5


def hook(sign):
    xw = sign * OL / 2
    p0, p1 = bd.Vector(xw - sign * 2.0, 0, HK_Z), bd.Vector(xw, 0, HK_Z)
    pm = bd.Vector(xw + sign * HK_R * (1 - math.cos(math.pi / 4)), 0, HK_Z + HK_R * (1 - math.sin(math.pi / 4)))
    pm = bd.Vector(xw + sign * HK_R * math.sin(math.pi / 4), 0, HK_Z + HK_R * (1 - math.cos(math.pi / 4)))
    p2 = bd.Vector(xw + sign * HK_R, 0, HK_Z + HK_R); p3 = p2 + bd.Vector(0, 0, 1.5)
    w = bd.Wire([bd.Edge.make_line(p0, p1), bd.Edge.make_three_point_arc(p1, pm, p2), bd.Edge.make_line(p2, p3)])
    with bd.BuildPart() as hp:
        with bd.BuildLine():
            bd.add(w)
        with bd.BuildSketch(bd.Plane(origin=p0, x_dir=(0, 1, 0), z_dir=(sign, 0, 0))):
            bd.RectangleRounded(HK_W, HK_T, 1.2)
        bd.sweep()
    h = hp.part
    tip = [f for f in h.faces() if (f.center() - p3).length < 0.5]
    assert len(tip) == 1, len(tip)
    return must_fillet(h, tip[0].edges(), 1.2, "hook tip cap")


for sgn, nm in ((1, "front"), (-1, "back")):
    hk = hook(sgn).moved(place)
    _b = (cradle_w + hk).clean()
    cradle_w = must_fillet(_b, new_edges(_b, cradle_w, hk), R_S, f"{nm} hook root seam")
seat_front = world(OL / 2 + 0.2, 0, HK_Z + 1.5); seat_back = world(-OL / 2 - 0.2, 0, HK_Z + 1.5)          # band sits in the crook against the wall
hook_tip_front = world(OL / 2 + HK_R + HK_T / 2, 0, HK_Z + HK_R + 1.5); hook_tip_back = world(-OL / 2 - HK_R - HK_T / 2, 0, HK_Z + HK_R + 1.5)
# ---------------- arm: ONE curve (v3i, design-critic): vertical in the root, a single cubic Bezier, vertical into the pocket ----------------
GAP_MIN, GAP_MAX = 2.0, 4.0
sx, sy, lz = A["sensor_centre"]["x"], A["sensor_centre"]["y"], A["lens_z"]
zb, zt = lz - 1.5, lz + 8.0                                                                    # pocket 9.5 tall: 4 deep open foot channel above the bay floor
_band = SHOE.vertices[(SHOE.vertices[:, 0] > x0 - 5) & (SHOE.vertices[:, 0] < sx + 20) & (SHOE.vertices[:, 2] > zb - 3) & (SHOE.vertices[:, 2] < zt + 20)]
Y_SIDE = float(_band[:, 1].max())
yL2 = max(Y_SIDE + SIDE_CLEAR + t / 2, sy)                                                    # the leg sits on the sensor line (no pocket jog)
_sy_min = sy; sy = yL2
log(f"shoe side to clear: y {Y_SIDE:.1f} -> leg centre y {yL2:.1f}; sensor y: params minimum (cone) {_sy_min:.1f} -> built {sy:.1f}")
Z_TOP = rim_lo - 0.3                                                                           # inside the wall-grown root (coincident faces)
z_cb = min(world(local(X, 0, Z0 + 8.0).X, OW / 2, 0).Z for X in (x0 - R_FLANK, x1 + R_FLANK)) - 0.5   # below the cradle underside at the root
secs = []
for X in np.linspace(x0, x1, 5):
    sc = SHOE.section(plane_origin=[X, 0, 0], plane_normal=[1, 0, 0])
    secs.append(max((SPoly(np.asarray(d)[:, 1:]) for d in sc.discrete if len(d) > 10), key=lambda q: q.area))
UPPER = unary_union(secs).simplify(0.2)
_OFFC = {}                                                                     # the upper across the arm's width (y-z)


# the arm path (design-critic: "one continuous curve, two control points: leaving the rim, landing on the pocket"):
# vertical in the root -> arc RA out over the shoulder -> one tangent diagonal -> arc RB down into the vertical leg.
# The build searches RA, RB and the landing height for >= 2 mm to the upper (the arm's real, tapered thickness), bends >= 6.
V = lambda q: bd.Vector(xm, float(q[0]), float(q[1]))
TAPER = 4.0


def inner_off(s_mm):                                                                          # inner face offset from the path: 6.5 in the root -> 3.5 after TAPER
    return t / 2 + (T_ROOT - t) * max(0.0, 1.0 - s_mm / TAPER)


def corner_path(pts, radii):
    """Lines + tangent circular arcs through corner points (G1). Returns (edges, sampled (y, z) points with arc length)."""
    pts = [np.array(q, float) for q in pts]; edges = []; cur = pts[0]
    for i_ in range(1, len(pts) - 1):
        a_, b_, c_ = pts[i_ - 1], pts[i_], pts[i_ + 1]
        u_, v_ = (a_ - b_) / np.linalg.norm(a_ - b_), (c_ - b_) / np.linalg.norm(c_ - b_)
        phi = math.acos(np.clip(u_ @ v_, -1, 1))
        rr = radii[i_ - 1]; d = rr / math.tan(phi / 2)
        if d > 0.98 * min(np.linalg.norm(a_ - b_) - (0 if i_ == 1 else 0), np.linalg.norm(c_ - b_)): raise ValueError("arc does not fit")
        p1, p2 = b_ + u_ * d, b_ + v_ * d
        bis = (u_ + v_) / np.linalg.norm(u_ + v_); mid = b_ + bis * (rr / math.sin(phi / 2) - rr)
        if np.linalg.norm(p1 - cur) > 1e-3: edges.append(bd.Edge.make_line(V(cur), V(p1)))
        edges.append(bd.Edge.make_three_point_arc(V(p1), V(mid), V(p2))); cur = p2
    edges.append(bd.Edge.make_line(V(cur), V(pts[-1])))
    return edges


def sample(edges, n=6):
    out, s0 = [], 0.0
    for e in edges:
        for f_ in np.linspace(0, 1, max(3, int(e.length / 1.0))):
            q = e @ f_; out.append((q.Y, q.Z, s0 + f_ * e.length))
        s0 += e.length
    return np.array(out)


Z_ROOT_END = z_cb
best = None
for RA in (6.0, 8.0, 10.0, 13.0, 16.0):
    for RB in (6.0, 8.0, 10.0, 13.0, 16.0):
        for zA in (z_cb + 1.0, z_cb - 1.0, z_cb - 3.0):
            for zB in np.arange(zt + 10.0, zt + 34.0, 2.0):
                try:
                    eds = corner_path([(yW, Z_TOP), (yW, zA), (yL2, zB), (yL2, zt - 1.0)], [RA, RB])
                except Exception:
                    continue
                sm = sample(eds)
                s_root = eds[0].length
                g = np.array([UPPER.exterior.distance(Point(q[:2])) * (-1.0 if UPPER.contains(Point(q[:2])) else 1.0) - inner_off(max(0.0, q[2] - s_root))
                              for q in sm if q[1] < z_cb - 0.5])
                if not len(g): continue
                gmin = g.min(); near = g[g < 6.0]
                score = 100 * max(0.0, GAP_MIN - gmin) + (np.abs(near - 3.0).mean() if len(near) else 5.0) - 0.02 * (RA + RB)
                if best is None or score < best[0]: best = (score, RA, RB, zA, zB, float(gmin), near, eds)
_, RA, RB, zA, zB, GMIN, _near, PATH_EDGES = best
CTRL = [(yW, Z_TOP), (yW, zA), (yL2, zB), (yL2, zt - 1.0)]
RMIN = min(RA, RB)
log(f"arm path: leaves the root at z {zA:.1f} on R{RA:.0f}, one diagonal, lands on R{RB:.0f} at z {zB:.1f}; inner face to the upper min {GMIN:.1f} mm "
    f"(want >= {GAP_MIN}); hugging stretch {np.round(_near.min(), 1) if len(_near) else '-'}-{np.round(_near.max(), 1) if len(_near) else '-'}")
path = bd.Wire(PATH_EDGES)
L_all = path.length
_cum = np.cumsum([e.length for e in PATH_EDGES])
L_top = PATH_EDGES[0].length
def u_of(s_mm):
    return min(max(s_mm / L_all, 0.0), 1.0)


def plane_at(u):
    return bd.Plane(origin=path @ u, x_dir=(1, 0, 0), z_dir=path % u)


pl0 = plane_at(0.0)
so = 1.0 if pl0.y_dir.Y > 0 else -1.0                                                          # sketch-y sign of "outward" (+world y)
# constant 16 x 7 section along the one-curve path (the multisection taper morphed the thickness 2.6-11.9 mm: not buildable).
# The 10 mm root thickness comes from the wall-grown prism; the arm's outer face and sides coincide with it, its inner face lies inside it.
with bd.BuildPart() as ap:
    with bd.BuildLine():
        bd.add(path)
    with bd.BuildSketch(pl0) as _sk:
        arm_section(_sk, so, ARM_W, t)
    bd.sweep(transition=bd.Transition.ROUND)
arm = ap.part
assert arm.is_valid and len(arm.solids()) == 1, "arm sweep"
# channel: same path, extended up through the rim; runs down the leg into the open foot channel
Z_GEND = zt - 1.0                                                                              # the arm channel runs down into the open foot channel
gpath = bd.Wire(corner_path([(yW, rim_hi + 4.0), (yW, zA), (yL2, zB), (yL2, Z_GEND)], [RA, RB]))
d_ = 4.0; h2 = t / 2; LIP = 0.8; MOUTH = 3.5                                                   # channel 6 x 3.2 under 0.8 lips, roof 3
gprof = [(-3.0, h2 - d_), (3.0, h2 - d_), (3.0, h2 - LIP), (MOUTH / 2 + 0.3, h2 - LIP), (MOUTH / 2, h2 - LIP + 0.3), (MOUTH / 2, h2 - 0.4), (MOUTH / 2 + 0.4, h2), (MOUTH / 2 + 1.4, h2 + 1.0),
         (-MOUTH / 2 - 1.4, h2 + 1.0), (-MOUTH / 2 - 0.4, h2), (-MOUTH / 2, h2 - 0.4), (-MOUTH / 2, h2 - LIP + 0.3), (-MOUTH / 2 - 0.3, h2 - LIP), (-3.0, h2 - LIP)]
pg0 = bd.Plane(origin=(xm, yW, rim_hi + 4.0), x_dir=(1, 0, 0), z_dir=(0, 0, -1))
with bd.BuildPart() as gp:
    with bd.BuildLine():
        bd.add(gpath)
    with bd.BuildSketch(pg0):
        bd.Polygon(*[(u, so * v) for u, v in gprof], align=None)
    bd.sweep(transition=bd.Transition.ROUND)
groove = gp.part
clean = CTRL

# ---------------- pocket + foot: one hull outline (no neck, no notch) ----------------
pw, (pl_, pwd), led = SEN["pocket_wall"], SEN["pocket"], SEN["ledge"]
from shapely.geometry import Point as SPt
FOOT = 9.8                                                                                    # pocket outline clears the leg by 7: room for the R6 plant blend
X0p, X1p, Y0p, Y1p = sx - pl_ / 2 - pw, sx + pl_ / 2 + pw, sy - pwd / 2 - pw, sy + pwd / 2 + pw
BAY_R = 1.3                                                                                   # bay corners: a square 26 x 19 board must drop in (electronics-integration)
R_PC = pw + BAY_R                                                                             # pocket outer corners concentric with the bay corners: even 2 mm wall
circ = [SPt(X0p + R_PC, Y0p + R_PC).buffer(R_PC, 128), SPt(X1p - R_PC, Y0p + R_PC).buffer(R_PC, 128), SPt(X1p - R_PC, Y1p - R_PC).buffer(R_PC, 128),
        SPt(X0p + R_PC, Y1p - R_PC).buffer(R_PC, 128), SPt(x0 + R_M, yL2 - t / 2 + R_M).buffer(R_M + FOOT, 128), SPt(x0 + R_M, yL2 + t / 2 - R_M).buffer(R_M + FOOT, 128)]
outline = unary_union(circ).convex_hull                                                       # hull of corner circles: G1, tangent lines from slide to pocket
assert outline.bounds[1] >= Y_SIDE + SIDE_CLEAR - 0.01, (outline.bounds, Y_SIDE + SIDE_CLEAR)
ring = outline.exterior
oc = np.array([ring.interpolate(d, normalized=False).coords[0] for d in np.arange(0, ring.length, 1.0)])
face = bd.Face(bd.Wire([bd.Edge.make_spline([bd.Vector(x, y, 0) for x, y in oc], periodic=True)]))
pocket = bd.extrude(face.moved(bd.Location((0, 0, zb))), amount=zt - zb, dir=(0, 0, 1))
pocket = must_fillet(pocket, pocket.edges().group_by(bd.Axis.Z)[0], R_S, "pocket outline bottom")
pocket = must_fillet(pocket, pocket.edges().group_by(bd.Axis.Z)[-1], R_XS, "pocket outline top (r1: leaves a 0.6 flat beside the bay chamfer)")
with bd.BuildSketch() as _bk:
    with bd.Locations((sx, sy)):
        bd.RectangleRounded(pl_, pwd, BAY_R)                                                  # r1.3 bay corners (board fit) inside R3.3 pocket corners (even wall)
bay_face = _bk.sketch.faces()[0]
win_face = bd.Face(bd.Wire.make_rect(pl_ - 2 * led, pwd - 2 * led)).moved(bd.Location((sx, sy, 0)))
bay = flared_cut(bay_face, zb + 3.0, zt - 0.4)                                                # bay, chamfered rim
_ww, _wd = pl_ - 2 * led, pwd - 2 * led
win = bd.loft([bd.Face(bd.Wire.make_rect(_ww + 7.0, _wd + 7.0)).moved(bd.Location((sx, sy, zb - 3.0))),
               bd.Face(bd.Wire.make_rect(_ww, _wd)).moved(bd.Location((sx, sy, zb + 0.5))),
               bd.Face(bd.Wire.make_rect(_ww, _wd)).moved(bd.Location((sx, sy, zb + 4.5)))], ruled=True)   # lens window, 0.5 chamfer underneath (one ruled loft)
assert len(win.solids()) == 1 and win.bounding_box().max.Z > zb + 4
# open foot channel (Cassius 2026-12-06: "no tunnels whatsoever"): the arm channel runs down the leg into an OPEN channel
# along the pocket top into the bay's heel wall. 6 x 4, no lips; the outer (+y) wall slopes 45 deg so it prints medial-wall-down
# without support; the leg's lips stop 6 mm above the pocket so the wires lie open where they turn.
FS_W, FS_D = 6.0, 4.0
gy = yL2 + h2 - LIP - (d_ - LIP) / 2                                                           # channel centre y on the leg
xb = sx - pl_ / 2 + 1.0
_prof = [(gy - FS_W / 2, zt - FS_D), (gy + FS_W / 2, zt - FS_D), (gy + FS_W / 2 + FS_D + 2.0, zt + 2.0), (gy - FS_W / 2, zt + 2.0)]
_pf = bd.Face(bd.Wire.make_polygon([bd.Vector(xm - FS_W / 2, y_, z_) for y_, z_ in _prof], close=True))
foot_ch = bd.extrude(_pf, amount=xb - (xm - FS_W / 2), dir=(1, 0, 0))
lip_cut = bd.Box(FS_W + 0.4, h2 - (h2 - d_) + 1.5, 6.0, align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MIN)).moved(bd.Location((xm, yL2 + (h2 - d_), zt)))
slot_line = LineString([(xm, gy), (xb, gy)])
_bx0, _bz0, _br = sx - pl_ / 2, zt - FS_D, 1.2                                                 # bay heel wall x, channel floor z
with bd.BuildPart() as _bp:                                                                   # round the edge the wires turn over into the bay, r1.2
    with bd.Locations((_bx0 - _br / 2, gy, _bz0 - _br / 2)):
        bd.Box(_br, FS_W + 4.0, _br)
    with bd.Locations((_bx0 - _br, gy, _bz0 - _br)):
        bd.Cylinder(_br, FS_W + 5.0, rotation=(90, 0, 0), mode=bd.Mode.SUBTRACT)
bay_round = _bp.part
# rim exit: round the edge the wires bend over (rim slot floor -> channel), r1.5, in the cradle frame
_ey, _ez, _rr = yW - (h2 - (h2 - d_)) + 0.0, 12.0, 1.5
_ey = yW + (h2 - d_)                                                                          # channel floor (shoe side) at the root
with bd.BuildPart() as rp:
    with bd.Locations((xl, _ey - _rr / 2, _ez - _rr / 2 + 0.2)):
        bd.Box(8.0, _rr, _rr + 0.4)                                                           # overshoots the slot floor by 0.4: no fin (good-quality v3i)
    with bd.Locations((xl, _ey - _rr, _ez - _rr)):
        bd.Cylinder(_rr, 9.0, rotation=(0, 90, 0), mode=bd.Mode.SUBTRACT)
rim_round = rp.part.moved(place)
ytop = float(oc[:, 1].max())
YMK = Y1p                                                                                     # the pocket's outer face at the flex line (ytop is the leg foot, 1.4 further out)
mark = bd.Cylinder(2.0, zt - zb - 4.0).moved(bd.Location((F, YMK + 1.6, (zb + zt) / 2)))  # fit mark: vertical U groove 0.4 deep on the pocket's outer face at the flex line

# ---------------- assemble: unions, seam fillets, cuts ----------------
for ry in run["y"]:                                                                           # full-length runners, filleted all round
    _zu = lambda x_: -(run["height"] - 0.6) - (x_ + RUN_L / 2) * math.tan(WEDGE)               # wedge: underside follows the instep, back end as before
    _xf = RUN_L / 2 - RUN_FRONT_CUT                                                            # runners stop short of the crease zone (ergonomics-fit crease gate)
    _pf = bd.Face(bd.Wire.make_polygon([bd.Vector(-RUN_L / 2, 0, 1.5), bd.Vector(_xf, 0, 1.5), bd.Vector(_xf, 0, _zu(_xf)),
                                         bd.Vector(-RUN_L / 2, 0, _zu(-RUN_L / 2))], close=True))
    rb = bd.extrude(_pf, amount=run["width"] / 2, both=True).moved(bd.Location((0, ry, 0)))       # 1.5 into the base (past its r1.5)
    rb = must_fillet(rb, [e for e in rb.edges() if e.center().Z < 1.2], 1.2, "runner (exposed edges; top edges buried in the base)")
    cradle_w = cradle_w + rb.moved(place)
body = (cradle_w + arm).clean()
# root flare below the cradle (R8) was tried and failed at r 8/6/4 on the 6 underside seam edges: not in v3j
log(f"arm + wall-grown root: solids {len(body.solids())}, faces {len(body.faces())}")
body2 = body + pocket
body2 = must_fillet(body2, new_edges(body2, body, pocket), R_PLANT, "leg plants into the pocket (R9 blend)")
part = body2
for nm, c in (("groove", groove), ("open foot channel", foot_ch), ("leg lips end", lip_cut), ("rim wire slot (after the root joins)", cuts["wire"].moved(place)), ("rim exit round", rim_round), ("bay entry round", bay_round), ("bay", bay), ("lens window", win), ("fit mark", mark)):
    part = (part - c).clean()
    assert part.is_valid and len(part.solids()) == 1, f"cut {nm}: valid {part.is_valid}, solids {len(part.solids())}"
# channel exits (rim top, leg-to-foot-slot turn) keep square edges: B-rep fillets there fail edge by edge (lip/chamfer facets); measured below
log("B-rep: valid", part.is_valid, "solids", len(part.solids()), "volume %.1f cm3" % (part.volume / 1000))
for i, s_ in enumerate(part.solids()):
    bb = s_.bounding_box(); log("  solid", i, round(s_.volume, 1), [round(v, 1) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)])
assert part.is_valid and len(part.solids()) == 1
bd.export_step(part, os.path.join(MOD, f"talon_v3_attach_{VER}_LEFT.step"))


# ---------------- export gate (Shoe V2 helpers) ----------------
def to_mf(tm):
    return m3.Manifold(m3.Mesh(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces, np.uint32)))


def export_f32_safe(man, path):
    g = man.to_mesh(); v = np.asarray(g.vert_properties)[:, :3].astype(np.float64); f = np.asarray(g.tri_verts)
    for _ in range(3):
        _, inv, cnt = np.unique(v.astype(np.float32), axis=0, return_inverse=True, return_counts=True)
        dup = np.where(cnt[inv.ravel()] > 1)[0]
        if not len(dup): break
        tm = trimesh.Trimesh(v, f, process=False)
        for i in dup:
            fc_ = tm.vertex_faces[i]; fc_ = fc_[fc_ >= 0]; c = tm.triangles_center[fc_].mean(0); dd = c - v[i]
            v[i] += 1e-4 * dd / (np.linalg.norm(dd) + 1e-12)
        log(f"  nudged {len(dup)} float32-coincident vertices by 0.1 um")
    trimesh.Trimesh(v, f, process=False).export(path)


def clean_write(path):
    R2 = trimesh.load(path)
    bs_ = R2.split(only_watertight=False)
    if len(bs_) > 1:
        main = max(bs_, key=lambda b_: len(b_.faces)); junk = [b_ for b_ in bs_ if b_ is not main]
        assert all(abs(b_.volume) < 0.01 and len(b_.faces) < 50 for b_ in junk), "a real piece is detached"
        log(f"  dropped {len(junk)} zero-volume sliver shell(s)"); main.export(path); R2 = trimesh.load(path)
    m = to_mf(R2)
    log(f"{os.path.basename(path)} (as written, reloaded): watertight {R2.is_watertight}, bodies {len(R2.split(only_watertight=False))}, "
        f"manifold {m.status()}, volume {R2.volume / 1000:.2f} cm3 (> 0: {R2.volume > 0}), bounds {np.round(R2.bounds, 1).tolist()}")
    assert R2.is_watertight and m.status() == m3.Error.NoError and len(R2.split(only_watertight=False)) == 1 and R2.volume > 0
    return R2, m


raw = os.path.join(TMP, f"{VER}_raw.stl")
for tol, ang in ((0.02, 0.05), (0.015, 0.04), (0.03, 0.06), (0.025, 0.08)):
    bd.export_stl(part, raw, tolerance=tol, angular_tolerance=ang)
    _t = trimesh.load(raw, force="mesh"); _t.merge_vertices()
    man = to_mf(_t)
    log(f"  tessellation tol {tol} / {ang}: {man.status()}")
    if man.status() == m3.Error.NoError: break
assert man.status() == m3.Error.NoError, man.status()
L_PATH, R_PATH = os.path.join(MOD, f"talon_v3_attach_{VER}_L.stl"), os.path.join(MOD, f"talon_v3_attach_{VER}_R.stl")
export_f32_safe(man, L_PATH); export_f32_safe(man.mirror([0, 1, 0]), R_PATH)
mL, _ = clean_write(L_PATH); mR, _ = clean_write(R_PATH)
_g = to_mf(mL).simplify(0.02).to_mesh()                                                        # checks run on a 0.02 mm check mesh (the 684k-face mesh hit the 8 GB guard)
mL = trimesh.Trimesh(np.asarray(_g.vert_properties)[:, :3], np.asarray(_g.tri_verts), process=False); assert mL.is_watertight and mL.volume > 0
mL.export(os.path.join(MOD, f"talon_v3_attach_{VER}_L_check.stl"))
log(f"checks use the check mesh: {len(mL.faces)} faces")

# ---------------- checks on the written left file (params frame) ----------------
RES = {}
pts = mL.vertices
sd = np.concatenate([trimesh.proximity.signed_distance(SHOE, pts[i:i + 2000]) for i in range(0, len(pts), 2000)])
arm_sel = pts[:, 1] > OW / 2 * math.cos(math.radians(0)) + 0.5
RES["inside_shoe_max_mm"] = float(sd.max()); log("part inside the shoe anywhere: %.2f mm (want <= 0)" % sd.max())
near = -sd[arm_sel & (pts[:, 2] > zt + 2)]
RES["arm_upper_gap_min"] = float(near.min()); log("arm over the shoulder: min gap to the upper %.1f mm (target 2-4, hug)" % near.min())
RES["cradle_gap_min"] = float(-sd[~arm_sel].max()); log("cradle vs shoe: min gap %.1f mm (runners on 2-3 mm foam)" % (-sd[~arm_sel].max()))
for th in (14, 30, 50):
    a = math.radians(th); zz = -(pts[:, 0] - F) * math.sin(a) + pts[:, 2] * math.cos(a)
    log(f"gait floor: heel lift {th} deg -> part lowest {zz.min():.1f} mm above the floor (want >= 10 at 50)")
# toe-off (ergonomics-fit v3h): OBLIQUE hinge through the lateral (F) and medial (FM) flex points at the MTP height (z 30),
# forefoot rotated about it; gates 40 deg: cradle >= 10, arm/pocket >= 8; 50 deg: both >= 4 (no contact).
# Plus the static crease gate: vertical gap under the cradle within 25 mm behind the flex line >= 6.
FM = S["flex_line_x_medial"]
lat_y = float(SHOE.vertices[np.abs(SHOE.vertices[:, 0] - F) < 2][:, 1].max()); med_y = float(SHOE.vertices[np.abs(SHOE.vertices[:, 0] - FM) < 2][:, 1].min())
xh = lambda y_: F + (FM - F) * (lat_y - y_) / (lat_y - med_y)                                  # hinge x at lateral position y
HA, HB = np.array([F, lat_y, 30.0]), np.array([FM, med_y, 30.0]); HU = (HB - HA) / np.linalg.norm(HB - HA)
fore = SHOE.vertices[SHOE.vertices[:, 0] > xh(SHOE.vertices[:, 1]) + 2.0]


def rot_about(P, ang):
    v = P - HA; c, s_ = math.cos(ang), math.sin(ang)
    return HA + v * c + np.cross(HU, v) * s_ + np.outer(v @ HU, HU) * (1 - c)


_toe = fore[np.argmax(fore[:, 0])][None]
SGN = 1.0 if rot_about(_toe, math.radians(10))[0, 2] > _toe[0, 2] else -1.0                  # toes go up
GATES = {}
for th, (gc, ga) in ((40, (10.0, 8.0)), (50, (4.0, 4.0))):
    rf = rot_about(fore, SGN * math.radians(th)); kd = cKDTree(rf)
    _qc, _qa = kd.query(pts[~arm_sel])[0], kd.query(pts[arm_sel])[0]
    dc, da = float(_qc.min()), float(_qa.min())
    RES[f"toeoff_oblique_{th}"] = [dc, da]
    GATES[f"toe-off {th} deg cradle >= {gc}"] = dc >= gc; GATES[f"toe-off {th} deg arm/pocket >= {ga}"] = da >= ga
    log(f"toe-off, oblique hinge {F}/{FM} at z 30, {th} deg: cradle {dc:.1f} mm (want >= {gc}) at {np.round(pts[~arm_sel][_qc.argmin()], 1).tolist()}; "
        f"arm/pocket {da:.1f} mm (want >= {ga}) at {np.round(pts[arm_sel][_qa.argmin()], 1).tolist()}")
_sv = trimesh.sample.sample_surface_even(mL, 60000)[0]                                      # surface samples (ergonomics: vertices alone over-read 8.3 vs 6.7)
_cu = np.vstack([pts, _sv]); _cu = _cu[(_cu[:, 1] <= OW / 2 + 0.5) & (_cu[:, 2] < Z0 + 8.0)]
_cu = _cu[_cu[:, 0] > xh(_cu[:, 1]) - 25.0]
if len(_cu):
    _loc, _ri, _ = SHOE.ray.intersects_location(_cu, np.tile([0, 0, -1.0], (len(_cu), 1)), multiple_hits=False)
    _vg = _cu[_ri][:, 2] - _loc[:, 2]
    CREASE = float(_vg.min()); RES["crease_gap_min"] = CREASE; GATES["crease gap under the cradle >= 6"] = CREASE >= 6.0
    log(f"crease: vertical gap under the cradle within 25 mm of the flex line min {CREASE:.1f} mm (want >= 6) at {np.round(_cu[_ri][_vg.argmin()], 1).tolist()}")
cr = pts[~arm_sel & (pts[:, 2] > Z0 - 3)]
RES["cradle_x"] = [float(cr[:, 0].min()), float(cr[:, 0].max())]
RES["band_seat_x"] = {"front": seat_front.X, "back": seat_back.X}
RES["hook_tip_x"] = {"front": hook_tip_front.X, "back": hook_tip_back.X, "front_z": hook_tip_front.Z, "back_z": hook_tip_back.Z}
log(f"hook tips: front x {hook_tip_front.X:.1f} (z {hook_tip_front.Z:.1f}), back x {hook_tip_back.X:.1f} (z {hook_tip_back.Z:.1f})")
log(f"cradle x {cr[:, 0].min():.1f}..{cr[:, 0].max():.1f} (back wall want >= 115: throat x ~100 + 15); band seats x front {seat_front.X:.1f} (want <= F-8 = {F - 8}), back {seat_back.X:.1f}")


def band_path(xb, seat):
    """A tensioned band around the shoe in the section x = xb: convex hull of the shoe section + the seat. Returns (y, z) ring."""
    sec_ = SHOE.section(plane_origin=[xb, 0, 0], plane_normal=[1, 0, 0])
    ring = np.vstack([np.asarray(d)[:, 1:] for d in sec_.discrete])
    hull = MultiPoint([tuple(q) for q in ring] + [(seat.Y, seat.Z)]).convex_hull
    return np.asarray(hull.exterior.coords)


_sp = trimesh.sample.sample_surface_even(mL, 300000)[0]
SURF_KD = cKDTree(_sp[_sp[:, 1] > OW / 2 + 2.0])                                               # arm + pocket only (bands rest on their cradle walls)
for name, seat in (("front", seat_front), ("back", seat_back)):
    ring = band_path(seat.X, seat)
    dense = np.vstack([np.linspace(ring[i], ring[i + 1], max(2, int(np.linalg.norm(ring[i + 1] - ring[i]) / 0.5))) for i in range(len(ring) - 1)])
    b3 = np.c_[np.full(len(dense), seat.X), dense]
    far = np.ones(len(dense), bool)
    dist = SURF_KD.query(b3[far])[0]                                                          # surface samples every ~0.3 mm
    lat_pts = dense[(dense[:, 0] > 30) & (dense[:, 1] < 70) & (dense[:, 1] > 20)]
    RES[f"band_{name}"] = {"x": seat.X, "min_gap_to_part_mm": float(dist.min()), "lateral_y_max": float(lat_pts[:, 0].max()) if len(lat_pts) else None}
    log(f"band {name} at x {seat.X:.1f}: hugs the shoe; min gap to the arm/pocket {dist.min():.1f} mm (want > 1); lateral crossing y {RES[f'band_{name}']['lateral_y_max']}")
    if name == "front": FRONT_BAND = b3
lens = np.array([sx, sy, lz + 1.0]); dirs = []
for r in np.linspace(0, 1, 6)[1:]:
    for ph in np.linspace(0, 2 * math.pi, 24, endpoint=False):
        a = math.radians(SEN["fov_deg"] / 2) * r
        dirs.append([math.sin(a) * math.cos(ph), math.sin(a) * math.sin(ph), -math.cos(a)])
dirs = np.array(dirs)
hit = trimesh.util.concatenate([mL, SHOE]).ray.intersects_any(np.repeat(lens[None], len(dirs), 0), dirs)
RES["cone_blocked"] = int(hit.sum()); log(f"cone: {hit.sum()} of {len(dirs)} rays blocked before the floor (want 0)")
# front band vs the cone: distance from the band polyline to the cone axis at the band's height
cone_r = lambda z: (lens[2] - z) * math.tan(math.radians(SEN["fov_deg"] / 2))
fb = FRONT_BAND[(FRONT_BAND[:, 2] < lens[2]) & (FRONT_BAND[:, 2] > 0)]
RES["band_front_vs_cone_mm"] = float(np.min(np.hypot(fb[:, 0] - lens[0], fb[:, 1] - lens[1]) - [cone_r(z) for z in fb[:, 2]]))
log(f"front band outside the sensor cone by {RES['band_front_vs_cone_mm']:.1f} mm (want > 0)")
# tray v9b turned 90 deg in the crosswise cradle (cradle-local frame)
tray = trimesh.load(os.path.join(V2, "talon_pod_tray_v9b.stl"), force="mesh")
tray.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
tray.apply_translation(-tray.bounds.mean(0) * [1, 1, 0] - [0, 0, tray.bounds[0][2]] + [0, 0, FLOOR + 0.05])
craw = os.path.join(TMP, f"{VER}_cradle.stl"); bd.export_stl(cradle_w.moved(INV), craw, tolerance=0.02, angular_tolerance=0.05)
RES["tray_overlap_mm3"] = float((to_mf(trimesh.load(craw, force="mesh")) ^ to_mf(tray)).volume())
log("tray v9b (turned 90 deg) in the cradle: overlap %.2f mm3 (want 0); tray %s" % (RES["tray_overlap_mm3"], np.round(tray.extents, 1).tolist()))


def W(lx, ly, lz):
    v = world(lx, ly, lz); return [v.X, v.Y, v.Z]


# probes on the written file: every claimed opening is open
probes = {
    "bay": [sx, sy, zb + 5.0], "lens window": [sx, sy, zb + 1.0], "bay corner": [sx + 8, sy + 5, zb + 5.0],
    "USB notch (medial wall, local z 14)": W(0, -OW / 2 + WALL / 2, 14.0),
    "rim wire slot (local z 14)": W(xl, OW / 2 - WALL / 2, 14.0),
    "front hook crook": W(OL / 2 + HK_R / 2, 0, HK_Z + 3.0),
    "back hook crook": W(-OL / 2 - HK_R / 2, 0, HK_Z + 3.0),
}
inside = mL.contains(np.array(list(probes.values())))
# part-fit probes (MISTAKES 2026-12-06): the real board in the bay, the USB-C overmold through the notch with the tray play
_bx = np.array([[sx + u_, sy + v_, z_] for u_ in np.linspace(-13.0, 13.0, 27) for v_ in np.linspace(-9.5, 9.5, 20) for z_ in (zb + 3.3, zb + 4.5)])
RES["board_fit_blocked_pts"] = int(mL.contains(_bx).sum())
_mk = mL.contains(np.array([[F, YMK - 0.15, (zb + zt) / 2], [F, YMK - 0.7, (zb + zt) / 2], [F + 4.0, YMK - 0.15, (zb + zt) / 2]]))
RES["fit_mark_ok"] = bool((not _mk[0]) and _mk[1] and _mk[2])
log(f"fit mark: groove void {not _mk[0]}, solid behind it {_mk[1]}, solid beside it {_mk[2]} (want True, True, True)")
_ub = np.array([W(xu, -OW / 2 + dy_, zu) for sh in (-(IW - C["breadboard"][0]) / 2, 0.0, (IW - C["breadboard"][0]) / 2) for xu in np.linspace(-6.5 + sh, 6.5 + sh, 14) for dy_ in (-1.0, WALL / 2, WALL + 0.5)
                for zu in np.linspace(14.0, 21.0, 8)])
RES["usb_plug_blocked_pts"] = int(mL.contains(_ub).sum())
log(f"fit: 26 x 19 board in the bay {RES['board_fit_blocked_pts']} blocked (want 0); 13 x 7 USB-C overmold +-1.7 through the notch {RES['usb_plug_blocked_pts']} blocked (want 0)")
RES["openings_blocked"] = {k: bool(v) for k, v in zip(probes, inside)}
log("openings blocked? %s (want all False)" % RES["openings_blocked"])
# wire path: groove centreline down the arm -> foot slot -> bay must be open all the way
gpts = []
for e in gpath.edges():
    for tt in np.linspace(0, 1, 12):
        q = e.position_at(tt); tan = e.tangent_at(tt)
        n_ = np.array([0.0, tan.Z, -tan.Y]); n_ /= np.linalg.norm(n_)
        if n_[1] < 0: n_ = -n_                                                              # outward = away from the shoe (+y side)
        if q.Y < OW / 2 + 1 and n_[2] < 0: n_ = -n_
        gpts.append(np.array([q.X, q.Y, q.Z]) + n_ * (h2 - d_ / 2))
gpts = np.array(gpts)
spts = np.array([[*np.asarray(slot_line.interpolate(f_, normalized=True).coords)[0], zt - FS_D / 2] for f_ in np.linspace(0, 1, 30)])
wire = np.vstack([gpts, spts])
blocked = mL.contains(wire)
RES["wire_path_blocked_points"] = int(blocked.sum()); RES["wire_path_points"] = len(wire)
log(f"wire path (channel centre {len(gpts)} pts + open foot channel {len(spts)} pts): {blocked.sum()} blocked (want 0)" + (f"; first blocked {np.round(wire[blocked][:3], 1).tolist()}" if blocked.any() else ""))
# groove roof and chamfer: ray from just inside the groove floor inward; chamfer probe at the mouth corner
roofs, chamf, lips = [], [], []
for e in gpath.edges():
    if e.length < 8 or e.position_at(0.5).Z < zt + 7.0: continue                              # skip the last 6 mm of the leg: lips removed there on purpose (open turn)
    q = e.position_at(0.5); tan = e.tangent_at(0.5)
    n_ = np.array([0.0, tan.Z, -tan.Y]); n_ /= np.linalg.norm(n_)
    if n_ @ np.array([0, 1.0, 0.3]) < 0: n_ = -n_
    c0 = np.array([q.X, q.Y, q.Z])
    start = c0 + n_ * (h2 - d_ - 0.05)
    loc, _, _ = mL.ray.intersects_location(start[None], -n_[None], multiple_hits=False)
    if len(loc): roofs.append(float(np.linalg.norm(loc[0] - start)) + 0.05)
    chamf.append(bool(mL.contains((c0 + n_ * (h2 - 0.15) + np.array([MOUTH / 2 + 0.1, 0, 0]))[None])[0]))  # inside the mouth chamfer: open
    lips.append(bool(mL.contains((c0 + n_ * (h2 - LIP / 2) + np.array([2.6, 0, 0]))[None])[0]))   # the lip itself: solid
RES["groove_roof_mm"] = roofs; RES["chamfer_probe_solid"] = chamf; RES["lip_probe_solid"] = lips
log(f"lips present (probe solid)? {lips} (want all True)")
log(f"groove roof along the arm: {[round(r_, 2) for r_ in roofs]} mm (want >= 3); chamfer probes solid? {chamf} (want all False)")
# sharp-edge probe (good-quality): convex mesh edges with a dihedral > 50 deg (a 0.5 chamfer is 45 deg)
ang = mL.face_adjacency_angles; cvx = mL.face_adjacency_convex
ev = mL.vertices[mL.face_adjacency_edges]; elen = np.linalg.norm(ev[:, 0] - ev[:, 1], axis=1)
sharp = cvx & (ang > math.radians(50))
RES["sharp_convex_edge_length_mm"] = float(elen[sharp].sum())
log(f"sharp convex edges (> 50 deg): {elen[sharp].sum():.1f} mm total (v3g ~1400; want ~0)")
if sharp.any():
    mids = ev[sharp].mean(1); kd_ = cKDTree(mids)
    groups = {}
    for i_, mp in enumerate(mids):
        key = tuple(np.round(mp / 10.0).astype(int)); groups.setdefault(key, 0.0); groups[key] += elen[sharp][i_]
    worst = sorted(groups.items(), key=lambda kv: -kv[1])[:8]
    log("  worst 10 mm cells (x, y, z ~ cell*10): " + ", ".join(f"{np.array(k) * 10}: {v:.1f}" for k, v in worst))
RES["volume_cm3"] = float(mL.volume / 1000)
json.dump({"sensor_centre_built": {"x": sx, "y": sy}, "arm_path_yz": clean, "x_arm": xm, "left": os.path.basename(L_PATH), "right": os.path.basename(R_PATH),
           "frame": "params frame (lateral +y) = LEFT foot; right file = mirror in y",
           "cradle_place": {"tilt_deg": tilt, "centre_x": cx, "z0": Z0, "orientation": "crosswise"},
           "front_band_path": FRONT_BAND.tolist(), "checks": RES}, open(os.path.join(MOD, f"talon_v3_attach_{VER}_frame.json"), "w"), indent=1)
GATES.update({
    "part outside the shoe": RES["inside_shoe_max_mm"] <= 0.0,
    "arm >= 2 mm off the upper": RES["arm_upper_gap_min"] >= 2.0,
    "front band seat <= F - 8": RES["band_seat_x"]["front"] <= F - 8 + 0.05,
    "sensor cone clear": RES["cone_blocked"] == 0,
    "tray fits (0 overlap)": RES["tray_overlap_mm3"] < 0.01,
    "all openings open": not any(RES["openings_blocked"].values()),
    "wire path open end to end": RES["wire_path_blocked_points"] == 0,
    "lips present": all(RES["lip_probe_solid"]),
    "channel roof >= 3": min(RES["groove_roof_mm"]) >= 2.95,
    "sensor board drops into the bay": RES["board_fit_blocked_pts"] == 0,
    "USB-C plug clears the notch": RES["usb_plug_blocked_pts"] == 0,
    "fit mark cuts the outer face": RES["fit_mark_ok"],
})
RES["gates"] = GATES
log("GATES: " + "; ".join(f"{'PASS' if v else 'FAIL'} {k}" for k, v in GATES.items()))
log(f"accepted by Cassius (not gated): back hook tip x {RES['hook_tip_x']['back']:.1f} (throat rule 115)")
json.dump({"sensor_centre_built": {"x": sx, "y": sy}, "x_arm": xm, "left": os.path.basename(L_PATH), "right": os.path.basename(R_PATH),
           "frame": "params frame (lateral +y) = LEFT foot; right file = mirror in y", "checks": RES},
          open(os.path.join(MOD, f"talon_v3_attach_{VER}_frame.json"), "w"), indent=1, default=float)
log("done")
