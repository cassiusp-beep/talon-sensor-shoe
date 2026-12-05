"""TALON cage v13e = v13d with the rear round r 8 -> 6.5 + inside fillet to a 1.6 mm wall (v13d's r 6.4 fill hit the tray: 23.55 mm3; the tray leaves 0.5 mm at the heel). v13d = v13c + print-engineer CRITICAL: the r 8 rear lower round left 0.29 mm at the cradle's inside heel corner; an inside fillet keeps the r 8 outside (ankle) and >= 1.6 mm PLA along it. v13c = v13b + design-critic fixes: (1) wrap surface smoothed in the turn under the cradle (concave radius 0.30 -> 7.0 mm on the 6 mm medial leg: the offset folded = torn channel wall); (2) medial front leg foot swept up from x 174 over the wire exit instead of a square stub. v13b = v13 with the rear two ribs bent back/slimmed so the lateral slot window returns. v13 = v12 with v11's panel layout restored (Cassius 2026-12-05: "talon_3d_v11_34_rear_lateral.png looks good to me"; v12's stance change merged v8's two windows into one and read as a door frame). Front feet x 176 (metatarsal limit), wire channel inside v11's own front leg, no ankle box cut (the cradle's 4 mm shift + shorter top band clear it).
v12 header follows.
TALON cage v12 = v11 (scripts/talon_cage_v11.py) with the review round 2 fixes (docs/LOG.md 2026-12-05). Decisions as
v11 (docs/decisions.md 2026-12-04 23:00): v9 open cradle, clean CAD, PLA rail + heel counter, instep ease, free forefoot,
edges off the foot, no test print. World: x heel->toe, y medial +, z up (mm). NOTE: AGENTS.md drawings use y up; this
builder does not.

Changes from v11 (reviewer in brackets):
  cradle   4 mm toward the toe + rear lower edge r 8 (ankle: no PLA behind x 112 above z 105) [ergonomics]; tongue ease
           7.5 so the panels turn in >= 3.5 mm off the tongue shoulders [ergonomics]; belt ledges + rim notches replaced by
           one rim lip on each long wall (2 proud, the hair tie hooks under it, 3 mm clear below) [electronics, antislop];
           USB notch ly -13..+10, wire notch lx 15-27, both with r 1.5 rounded cutters [electronics]
  panels   v8 stance: feet at x 84 and 172 (90 mm apart) [design-critic, ergonomics x <= 174]; legs end inside the rail
           (no blade below it) [design-critic, antislop]; medial wire channel (8 wide x 4.5 deep) runs INSIDE the front
           leg, which is 18 wide x 6 thick on the medial side, not a second strip [antislop, design-critic, electronics];
           tie-slot pairs only where the foot clearance is >= 2.5 mm, incl. one at the exit (strain relief) [electronics,
           ergonomics]; >= 3 mm off the v7j interior at every height for x >= 140 [ergonomics: roof contact]; top band
           starts at cradle lx -19.6 (ankle) and stops 5 mm below the rim (room for the tie under the lip)
  rail     one flat band, 3 thick, top footbed + 7 (sides) / + 16 (heel), leaning out 12 deg [ergonomics heel], pushed
           2.5 mm out at the lateral metatarsals x 125-176 [ergonomics]; ends at x 174 medial (wire exit x 174-184 open)
           [electronics] and x 176 lateral with a low tab to the x 180 pin; cut by the sole's TOP ENVELOPE, not the sole
           volume, so it no longer drops into the sole's slots (no fins) [print-engineer]; panel base uses the same
           surface so legs and rail are one face [design-critic]
  pins     collar r 4.2 from the socket top to footbed - 1.5 (x 84) / - 0.5 (x 180) + 1 mm flare at the root [print-eng]
Checks (on the written file): watertight / 1 body / manifold; x sole (pins excluded), inserts, tongue, strap, tray;
pin grip; wire exit clear; ankle line; forefoot + roof clearance; tongue shoulder clearance; min wall (inward rays).
Writes models/talon_cage_v13e.stl (+ _L), models/talon_cage_v13e_frame.json. Run: .venv/bin/python scripts/talon_cage_v13e.py
"""
import json, os, time
import numpy as np
import trimesh
import manifold3d as mf
import shapely
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
import build123d as bd

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
TMP = "/private/tmp/claude-501/s/748541526613/scratchpad/v13e"; os.makedirs(TMP, exist_ok=True)
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P_ = PJ["shoe"]
OL = json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))
OUT = Polygon(OL["points"])
PIN_L, PIN_W, PIN_H = P_["pod_inside"]
f32 = np.float32


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, f32), tri_verts=np.asarray(tm.faces, np.uint32)))


def load(n):
    return to_mf(trimesh.load(os.path.join(M, n), force="mesh"))


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)


def smax(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0, 1); return a * h + b * (1 - h) + k * h * (1 - h)


# ---------------- measured references ----------------
sole_tm = trimesh.util.concatenate([trimesh.load(os.path.join(M, f"talon_sole_v9e_{p}.stl")) for p in ("heel", "front")])
sole = to_mf(sole_tm)
inserts_tm = trimesh.util.concatenate([trimesh.load(os.path.join(M, f"talon_insert_v9e_{p}.stl")) for p in ("heel", "front")])
inserts = to_mf(inserts_tm)
tongue_tm = trimesh.load(os.path.join(M, "talon_tongue_v9b.stl")); tongue = to_mf(tongue_tm)
strap = load("talon_heel_strap_v9h.stl")
XF = np.arange(0.0, 271.0, 2.0)
_loc, _ri, _ = inserts_tm.ray.intersects_location(np.c_[XF, np.zeros_like(XF), np.full_like(XF, 200.0)], np.tile([0, 0, -1.0], (len(XF), 1)))
FB = np.full(len(XF), np.nan)
for (p, r) in zip(_loc, _ri):
    FB[r] = np.nanmax([FB[r], p[2]])
FB = np.interp(XF, XF[np.isfinite(FB)], FB[np.isfinite(FB)])
footbed = lambda x: np.interp(x, XF, FB)

# sole TOP ENVELOPE: everything below the sole's top surface (slots/holes filled), so the rail sits on it
EX = np.arange(-12.0, 196.0, 0.5); EY = np.arange(-66.0, 66.0, 0.5)
EXX, EYY = np.meshgrid(EX, EY, indexing="ij")
_o = np.c_[EXX.ravel(), EYY.ravel(), np.full(EXX.size, 200.0)]
_l, _r, _ = sole_tm.ray.intersects_location(_o, np.tile([0, 0, -1.0], (len(_o), 1)), multiple_hits=False)
EH = np.full(EXX.size, -2.0); EH[_r] = _l[:, 2]; EH = EH.reshape(EXX.shape)
EH = ndimage.grey_closing(EH, size=(9, 9))                     # fill slots / holes narrower than ~4 mm in the top
nx_, ny_ = EH.shape
V = np.vstack([np.c_[EXX.ravel(), EYY.ravel(), EH.ravel()], np.c_[EXX.ravel(), EYY.ravel(), np.full(EXX.size, -4.0)]])
idx = np.arange(EXX.size).reshape(EXX.shape); off = EXX.size
Fq = []
a, b, c, d = idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()
Fq += [np.c_[a, b, c], np.c_[a, c, d], np.c_[a + off, c + off, b + off], np.c_[a + off, d + off, c + off]]
for e in (idx[0, :], idx[:, -1], idx[-1, ::-1], idx[::-1, 0]):
    p0, p1 = e[:-1], e[1:]
    Fq += [np.c_[p0, p1, p0 + off], np.c_[p1, p1 + off, p0 + off]]
env_tm = trimesh.Trimesh(V, np.vstack(Fq), process=True)
if env_tm.volume < 0: env_tm.invert()
ENV = to_mf(env_tm)
log(f"sole top envelope: watertight {env_tm.is_watertight}, manifold {ENV.status()}")
assert ENV.status() == mf.Error.NoError

# ---------------- cradle placement ----------------
FR = json.load(open(os.path.join(M, "talon_cage_pod_v10b_frame.json")))
o0 = np.array(FR["pod_org"]) + [4.0, 0.0, 0.0]                  # 4 mm toward the toe (ankle)
tilt = FR["tilt_rad"]; ct, st = np.cos(tilt), np.sin(tilt)
WALL, FLOOR, RIM, BEAD = 2.6, 2.5, 14.0, 1.0
OUTX, OUTY = PIN_L / 2 + WALL, PIN_W / 2 + WALL
EASE = 7.5
lxs, lys = np.meshgrid(np.linspace(-OUTX, OUTX, 23), np.linspace(-OUTY, OUTY, 15))
need = []
for lx, ly in zip(lxs.ravel(), lys.ravel()):
    wx, wz0 = o0[0] + ct * lx, o0[2] + st * lx
    loc, _, _ = tongue_tm.ray.intersects_location([[wx, ly, 300.0]], [[0, 0, -1.0]])
    if len(loc):
        need.append(loc[:, 2].max() + EASE - wz0)
DZ = max(0.0, max(need)); o = o0 + [0.0, 0.0, DZ]
POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
log(f"cradle: +4 mm toward the toe, lifted {DZ:.2f} mm ({EASE} mm ease); origin {np.round(o, 2).tolist()}")


def pod_w(lx, lz):
    return o[0] + ct * lx - st * lz, o[2] + st * lx + ct * lz


# ---------------- rail geometry (shared with the panel base) ----------------
RT, LEAN = 3.0, np.tan(np.radians(12.0))
X_END = {1: 174.0, -1: 176.0}


def rail_extra(x, side):
    """extra outward offset of the rail / leg face over outline + 1.5 (ergonomics r2 + own clearance check):
    rear legs x 60-110 +1.5 both sides; lateral metatarsals x >= 130 +2.5; medial 1st metatarsal x >= 145 +2.0"""
    x = np.asarray(x, float)
    rear = 1.5 * sstep(55.0, 70.0, x) * (1 - sstep(110.0, 125.0, x))
    front = 2.5 * sstep(110.0, 130.0, x) if side < 0 else 2.0 * sstep(130.0, 145.0, x)
    return np.maximum(rear, front)


def rail_inner(x, h, side):                                      # |y| of the rail's inner face at height h over the footbed
    ol = np.array([(lambda seg: (seg[:, 1].max() if side > 0 else -seg[:, 1].min()))(np.array(LineString([(xx, -99), (xx, 99)]).intersection(OUT).coords)) for xx in np.atleast_1d(x)])
    return ol + 1.5 + rail_extra(np.atleast_1d(x), side) + np.maximum(np.atleast_1d(h), 0) * LEAN


# ---------------- PANELS: v8 outline (x, z) ----------------
def qbez2(p0, p1, p2, n=48):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


def rib(pts, w0, w1):
    pl, pr = [], []
    for i in range(len(pts)):
        t = i / (len(pts) - 1); w = (w0 * (1 - t) + w1 * t) / 2.0
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / (np.linalg.norm(d) + 1e-9)
        nx, nz = -d[1], d[0]
        pl.append((pts[i][0] + nx * w, pts[i][1] + nz * w)); pr.append((pts[i][0] - nx * w, pts[i][1] - nz * w))
    return Polygon(pl + pr[::-1]).buffer(0)


p_r2 = (84.0, footbed(84) + 1.0)
p_m1 = (176.0, footbed(176) + 1.0)
pod_b, pod_m, pod_f = pod_w(-16.0, 3.0), pod_w(4.0, 3.0), pod_w(24.0, 3.0)       # v11 heads (rear head 6 mm forward: ankle)
LEG_F = qbez2(p_m1, (174.0, p_m1[1] + 18.0), pod_f)                              # v11 front leg; carries the wire channel
RIBS = [rib(qbez2(p_r2, (86, p_r2[1] + 30), pod_b), 12.0, 9.0),                  # v13b: bent back + slimmer = v11's slot window back (450 vs 423 mm2)
        rib(qbez2(p_r2, (108, p_r2[1] + 18), pod_m), 10.0, 7.0),
        rib(qbez2(p_m1, (164, p_m1[1] + 28), pod_m), 13.0, 9.0),
        rib(LEG_F, 11.0, 8.0),
        rib(qbez2((104.0, p_r2[1] + 22), (138.0, p_r2[1] + 12), (166.0, p_m1[1] + 26)), 8.0, 8.0)]
cb0, cb1 = pod_w(-OUTX + 8.0, 2.0), pod_w(OUTX - 2.0, 2.0)
POD_BAND = LineString([cb0, cb1]).buffer(7.0, cap_style=1)
ZCLIP = lambda xs_: footbed(xs_) + 3.0                          # legs end inside the rail band (rail top footbed + 7)
_xs = np.arange(60.0, 200.0, 1.0)
CLIP = Polygon(list(zip(_xs, ZCLIP(_xs))) + [(200.0, 300.0), (60.0, 300.0)])


def finish(poly):
    poly = poly.buffer(5.0, 48).buffer(-5.0, 48).buffer(-2.5, 48).buffer(2.5, 48)
    return poly.intersection(CLIP).intersection(box(60.0, 0.0, 186.0, 300.0))


PANEL = finish(unary_union(RIBS + [POD_BAND]))
GROOVE = LineString(LEG_F)
PANEL_MED = finish(unary_union(RIBS + [POD_BAND, GROOVE.buffer(9.0, 32)]))
_xf = np.linspace(174.0, 190.0, 40)                                # v13c: leg foot swept up over the wire exit (no square stub)
FOOT_CUT = Polygon(list(zip(_xf, ZCLIP(_xf) + 12.0 * np.clip((_xf - 174.0) / 11.0, 0, None) ** 2)) + [(190.0, 0.0), (174.0, 0.0)])
PANEL_MED = PANEL_MED.difference(FOOT_CUT).buffer(-2.0, 48).buffer(2.0, 48)
log(f"panel: area {PANEL.area:.0f} mm2, windows {len(PANEL.interiors)}; medial {PANEL_MED.area:.0f} mm2; bounds {np.round(PANEL.bounds, 1).tolist()}")

# ---------------- wrapper surface W(x, z) ----------------
LI = np.load(os.path.join(ROOT, "references", "v7j", "last_interior_s1.06.npz"))
GX = np.arange(60.0, 196.0, 0.5); GZ = np.arange(10.0, 150.0, 0.5)
XX, ZZ = np.meshgrid(GX, GZ, indexing="ij")
H = ZZ - footbed(XX)


def wall_half(side):
    arr = LI["y_med"] if side > 0 else -LI["y_lat"]
    a = ndimage.map_coordinates(np.nan_to_num(arr, nan=-1.0), [np.clip(XX, 0, 270), np.clip(H, 0, 90)], order=1, mode="nearest")
    return np.where(a < 0, np.nan, a)


TONGUE_HALF = {}
for sd in (1, -1):
    org = np.c_[XX.ravel(), np.full(XX.size, sd * 90.0), ZZ.ravel()]
    loc, ri, _ = tongue_tm.ray.intersects_location(org, np.tile([0, -sd, 0.0], (XX.size, 1)), multiple_hits=False)
    th = np.full(XX.size, np.nan); th[ri] = np.abs(loc[:, 1]); TONGUE_HALF[sd] = th.reshape(XX.shape)
_has = np.isfinite(TONGUE_HALF[1]) | np.isfinite(TONGUE_HALF[-1])
TONGUE_TOP = np.array([GZ[np.where(_has[i])[0].max()] if _has[i].any() else np.nan for i in range(len(GX))])


def wrapper(side):
    w = wall_half(side)
    base0 = rail_inner(GX, 0.0, side)[:, None] + 0.0 * H
    base = base0 + np.clip(H, 0, 9.0) * LEAN                       # = the rail's inner face (lean only inside the rail band)
    wf = w.copy()
    for i in range(wf.shape[0]):
        ok = np.isfinite(wf[i]); idx_ = np.arange(wf.shape[1])
        wf[i] = np.interp(idx_, idx_[ok], wf[i][ok]) if ok.any() else base[i]
    tb = sstep(5.0, 13.0, H)
    target = np.where(H < 0, base, base * (1 - tb) + np.maximum(wf + 2.5, base0) * tb)
    Ws = ndimage.gaussian_filter(target, 12.0, mode="nearest")
    zone = (H > 12.0) & (H < 52.0) & np.isfinite(w) & (XX > 80.0) & (XX < 186.0)
    Ws = Ws + max(0.0, float(np.max((w + 2.5 - Ws)[zone])))
    lowz = H < 9.0                                                 # within the rail band the panel IS the rail face
    Ws = np.where(lowz, base, Ws * sstep(9.0, 15.0, H) + base * (1 - sstep(9.0, 15.0, H)))
    # forefoot: >= 3 mm off the v7j interior at every height (roof contact, ergonomics r2)
    allw = np.where(np.isfinite(w), w + 3.0, -50.0) * sstep(135.0, 145.0, XX) + (-50.0) * (1 - sstep(135.0, 145.0, XX))
    Ws = smax(Ws, allw, 1.5)
    # tongue shoulders: >= 4 mm sideways until 3.5 mm above its top, then turn in under the cradle
    b_ = np.where(np.isfinite(TONGUE_HALF[side]), TONGUE_HALF[side] + 4.0, -50.0)
    Ws = smax(Ws, ndimage.maximum_filter(b_, size=(1, 9)), 2.0)
    zc_under = o[2] + st * np.clip((XX - o[0]) / ct, -OUTX, OUTX)
    z_turn = np.where(np.isfinite(TONGUE_TOP)[:, None], TONGUE_TOP[:, None] + 3.5, zc_under - 3.0)
    z_turn = np.minimum(z_turn, zc_under - 0.5)
    tt = sstep(0.0, 1.0, (ZZ - z_turn) / np.maximum(zc_under + 3.0 - z_turn, 2.5))
    W = Ws * (1 - tt) + 20.5 * tt
    W = ndimage.gaussian_filter(W, 1.5, mode="nearest")
    _m = sstep(z_turn - 18.0, z_turn - 6.0, ZZ)                  # v13c: smooth the turn under the cradle (no offset folds)
    for _ in range(3):
        W = W * (1 - _m) + ndimage.gaussian_filter(W, 5.0, mode="nearest") * _m
    return np.where(H < 9.0, base, W)                              # exact rail face below h 9 (legs flush with the rail)


WR = {s: wrapper(s) for s in (1, -1)}


def warp(Vf, side):
    W = WR[side]
    gx, gz = np.gradient(W, 0.5, 0.5)
    ix = (Vf[:, 0] - GX[0]) / 0.5; iz = (Vf[:, 1] - GZ[0]) / 0.5
    s = lambda A: ndimage.map_coordinates(A, [ix, iz], order=3, mode="nearest")
    w0, wx, wz = s(W), s(gx), s(gz)
    n = np.c_[-wx, np.full_like(wx, 1.0), -wz]; n /= np.linalg.norm(n, axis=1)[:, None]
    P3 = np.c_[Vf[:, 0], w0, Vf[:, 1]] + Vf[:, 2:3] * n
    P3[:, 1] *= side
    return P3


# ---------------- flat panel slab ----------------
TH, RE, DV = 3.0, 1.2, 0.2
CH_W, CH_D, LEG_T = 8.0, 4.5, 6.0


def sdf2(poly, U, Vv):
    pts = shapely.points(U.ravel(), Vv.ravel())
    d = shapely.distance(poly.boundary, pts).reshape(U.shape)
    inside = shapely.contains_xy(poly, U.ravel(), Vv.ravel()).reshape(U.shape)
    return np.where(inside, -d, d).astype(f32)


def round_isect(a, b, r):
    return (np.sqrt(np.maximum(a + r, 0) ** 2 + np.maximum(b + r, 0) ** 2) + np.minimum(np.maximum(a + r, b + r), 0) - r).astype(f32)


def clearance_at(xz, side):                                      # foot clearance behind a panel point (inner face - wall)
    x, z = xz
    i = int(np.clip((x - GX[0]) / 0.5, 0, len(GX) - 1)); j = int(np.clip((z - GZ[0]) / 0.5, 0, len(GZ) - 1))
    w = wall_half(side)[i, j]; tq = TONGUE_HALF[side][i, j]
    c = [WR[side][i, j] - w] if np.isfinite(w) else []
    if np.isfinite(tq): c.append(WR[side][i, j] - tq)
    return min(c) if c else 99.0


def panel_mesh(side):
    poly = PANEL_MED if side > 0 else PANEL
    x0, z0, x1, z1 = poly.bounds
    U = np.arange(x0 - 2, x1 + 2, DV); Vz = np.arange(z0 - 2, z1 + 2, DV)
    UU, VV = np.meshgrid(U, Vz, indexing="ij")
    d2 = sdf2(poly, UU, VV)
    ws = np.arange(-1.0, LEG_T + 1.2, DV)
    gd = np.maximum(sdf2(GROOVE.buffer(0.01), UU, VV) + 0.01, 0) if side > 0 else None
    # channel runs from the leg's bottom end (open) to the cradle notch; along-groove parameter for slot placement
    F = np.empty((len(U), len(Vz), len(ws)), f32)
    for k, w in enumerate(ws):
        slab = np.abs(w - TH / 2) - TH / 2
        if side > 0:
            leg = round_isect(np.abs(w - LEG_T / 2) - LEG_T / 2, gd - 9.0, 1.5)
            h_ = np.clip(0.5 + 0.5 * (leg - slab) / 2.0, 0, 1); slab = leg * (1 - h_) + slab * h_ - 2.0 * h_ * (1 - h_)
        f = round_isect(d2, slab, RE)
        if side > 0:
            ch = round_isect(gd - CH_W / 2, (LEG_T - CH_D) - w, 1.0)
            f = np.maximum(f, -ch)
        F[:, :, k] = f
    slots = []
    if side > 0:
        Lg = GROOVE.length
        for s_ in (0.07, 0.3, 0.52, 0.74, 0.92):
            p = np.array(GROOVE.interpolate(s_ * Lg).coords[0]); p2 = np.array(GROOVE.interpolate(min(s_ * Lg + 1, Lg)).coords[0])
            t = (p2 - p) / np.linalg.norm(p2 - p); n = np.array([-t[1], t[0]])
            cs = [p + sg * n * 6.5 for sg in (1, -1)]
            clr = min(clearance_at(c, side) for c in cs)
            if clr < 2.5:
                log(f"  tie slots at s {s_:.2f} skipped: foot clearance {clr:.2f} mm < 2.5"); continue
            slots.append((s_, round(clr, 2)))
            for c in cs:
                du = (UU - c[0]) * t[0] + (VV - c[1]) * t[1]; dn = (UU - c[0]) * n[0] + (VV - c[1]) * n[1]
                slot = (np.sqrt(np.maximum(np.abs(du) - 0.75, 0) ** 2 + np.maximum(np.abs(dn) - 0.0, 0) ** 2) - 1.0).astype(f32)
                F = smax(F, -slot[:, :, None], 0.35).astype(f32)
        log(f"  tie-slot pairs kept (s, clearance mm): {slots}")
    F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
    v, fc, _, _ = marching_cubes(F, 1e-4, spacing=(DV, DV, DV))
    v += [U[0], Vz[0], ws[0]]
    tm = trimesh.Trimesh(warp(v, side), fc[:, ::-1] if side > 0 else fc, process=True)
    tm.update_faces(tm.nondegenerate_faces()); tm.remove_unreferenced_vertices(); tm.merge_vertices()
    tm = max(tm.split(only_watertight=False), key=lambda b_: len(b_.faces))
    if tm.volume < 0: tm.invert()
    log(f"panel {'medial' if side > 0 else 'lateral'}: watertight {tm.is_watertight}, volume {tm.volume / 1000:.1f} cm3")
    return tm, slots


panels, SLOTS = {}, None
for s in (1, -1):
    panels[s], sl = panel_mesh(s)
    if s > 0: SLOTS = sl

# ---------------- CRADLE (build123d B-rep) ----------------
def rounded_cutter(lx0, lx1, ly0, ly1, lz0, r=1.5):
    with bd.BuildPart() as c:
        with bd.Locations(((lx0 + lx1) / 2, (ly0 + ly1) / 2, lz0)):
            bd.Box(lx1 - lx0, ly1 - ly0, 40.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        bd.fillet(c.edges().group_by(bd.Axis.Z)[0], r)
    return c.part


with bd.BuildPart() as cp:
    with bd.BuildSketch():
        bd.RectangleRounded(2 * OUTX, 2 * OUTY, 6.0)
    bd.extrude(amount=RIM)
    bd.fillet(cp.edges().group_by(bd.Axis.Z)[0], 1.5)
    with bd.BuildSketch(bd.Plane.XY.offset(FLOOR)):
        bd.RectangleRounded(PIN_L, PIN_W, 4.0)
    bd.extrude(amount=RIM, mode=bd.Mode.SUBTRACT)
    # rim lip on both long walls (lx -16..16): 2 mm proud, lz 12-14; the hair tie over the board hooks under it
    for sy in (1, -1):
        with bd.Locations((0.0, sy * (OUTY + 1.0), RIM - 1.0)):
            bd.Box(32.0, 2.0 + 0.6, 2.0)
    bd.fillet(cp.edges().group_by(bd.Axis.Z)[-1], 0.9)
cradle_part = cp.part
cradle_part = cradle_part - rounded_cutter(-OUTX - 10, -OUTX + WALL + 0.5, -13.0, 10.0, 11.0)       # USB-C notch, heel wall
cradle_part = cradle_part - rounded_cutter(15.0, 27.0, OUTY - WALL - 0.5, OUTY + 6.0, 10.0)         # wire notch, medial wall
bd.export_stl(cradle_part, os.path.join(TMP, "cradle.stl"), tolerance=0.01, angular_tolerance=0.1)
cradle = to_mf(trimesh.load(os.path.join(TMP, "cradle.stl"), force="mesh"))
# rear lower edge round (r 8): remove the corner wedge lx < -OUTX + 8, lz < 8 outside an r 8 cylinder along y
RR, RW = 6.5, 1.6                                                # v13e: outside round r 6.5, wall 1.6 along it (tray-clear)
corner = mf.Manifold.cube([RR, 80.0, RR]).translate([-OUTX - 0.01, -40.0, -0.01]) - \
    mf.Manifold.cylinder(80.0, RR, RR, 96).rotate([90, 0, 0]).translate([-OUTX + RR, 40.0, RR])
# v13d: inside the pocket, fill the heel/floor corner outside an r 6.4 cylinder (same centre) -> wall >= 1.6 mm along the round
fill = mf.Manifold.cube([RR, 2 * OUTY, RR]).translate([-OUTX - 0.01, -OUTY, -0.01]) - \
    mf.Manifold.cylinder(80.0, RR - RW, RR - RW, 96).rotate([90, 0, 0]).translate([-OUTX + RR, 40.0, RR])
cradle = (cradle + fill - corner).transform(POD)
log(f"cradle: volume {cradle.volume() / 1000:.1f} cm3, genus {cradle.genus()}")

# ---------------- RAIL + heel counter ----------------
def rail_band(side_paths):
    out = mf.Manifold()
    ring = np.array(OUT.buffer(0.0, 128).exterior.coords)
    for side in (1, -1):
        # path along the outline, from x_end on this side round the heel to the heel centre (y 0)
        tab = 9.0 if side < 0 else 0.0                                              # low tab to the x 180 pin: lateral only
        pts = ring[(ring[:, 1] * side >= -1e-6) & (ring[:, 0] <= X_END[side] + tab)]
        pts = pts[np.argsort(np.arctan2(pts[:, 1] * side, pts[:, 0] - 90.0))]
        Ls = LineString(pts)
        P = np.array([Ls.interpolate(d_).coords[0] for d_ in np.arange(0, Ls.length, 0.6)])
        tang = np.gradient(P, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
        nrm = np.c_[-tang[:, 1], tang[:, 0]]
        nrm *= np.sign(np.sum(nrm * (P - [90.0, 0.0]), axis=1))[:, None]          # outward
        xe = X_END[side]
        top = PchipInterpolator([-10, 40, 66, 100, xe - 14, xe, xe + 0.01, xe + 9.0], [16.0, 16.0, 7.0, 7.0, 7.0, 0.5, -0.5, -0.5])
        Vv, Ff = [], []
        sec_u = np.array([0.0, 0.0, 0.3, 0.9, 1.5, 2.1, 2.7, 3.0, 3.0])               # 0 = inner face, 3 = outer
        sec_z = np.array([-14.0, -1.2, -0.35, -0.05, 0.0, -0.05, -0.35, -1.2, -14.0])
        ns = len(sec_u)
        for p, n in zip(P, nrm):
            fb = float(footbed(p[0])); ht = float(top(p[0]))
            d_out = 1.5 + float(rail_extra(p[0], side))
            # flat bottom at the sole's top height under the rail's inner face (no wedge down the shoulder = no thin spikes)
            pin_ = p + n * d_out
            zb_ = float(ndimage.map_coordinates(EH, [[(pin_[0] - EX[0]) / 0.5], [(pin_[1] - EY[0]) / 0.5]], order=1, mode="nearest")[0])
            zb_ = min(zb_, fb + ht - 2.5)
            for u, zz in zip(sec_u, sec_z):
                z = fb + ht + zz if zz > -14.0 else zb_
                lean = max(z - fb, 0.0) * LEAN
                Vv.append([p[0] + n[0] * (d_out + u + lean), p[1] + n[1] * (d_out + u + lean), z])
        Vv = np.array(Vv)
        for i in range(len(P) - 1):
            for k in range(ns):
                a_, b_ = i * ns + k, i * ns + (k + 1) % ns
                Ff += [[a_, b_, b_ + ns], [a_, b_ + ns, a_ + ns]]
        c0 = len(Vv); Vv = np.vstack([Vv, Vv[:ns].mean(0), Vv[-ns:].mean(0)]); last = (len(P) - 1) * ns
        for k in range(ns):
            Ff += [[c0, (k + 1) % ns, k], [c0 + 1, last + k, last + (k + 1) % ns]]
        tm = trimesh.Trimesh(Vv, np.array(Ff), process=True)
        if tm.volume < 0: tm.invert()
        log(f"rail {'medial' if side > 0 else 'lateral'}: watertight {tm.is_watertight}, x {tm.bounds[0][0]:.1f}..{tm.bounds[1][0]:.1f}")
        out = out + to_mf(tm)
    return out


rail = rail_band(None)

# ---------------- PINS + collars ----------------
PINS = [(84.0, 33.5, 24.0, -1.5), (84.0, -33.25, 24.0, -1.5), (180.0, -48.0, 15.5, -0.5)]
pins, collars, pin_cols = mf.Manifold(), mf.Manifold(), mf.Manifold()
for cx, cy, zf, top_off in PINS:
    zb = zf + 0.3; zt = float(footbed(cx)) + top_off; zs = zf + 4.4
    pins = pins + (mf.Manifold.cylinder(0.5, 2.3, 2.8, 48) + mf.Manifold.cylinder(zs - zb - 0.5, 2.8, 2.8, 48).translate([0, 0, 0.5])
                   + mf.Manifold.cylinder(1.0, 2.8, 3.8, 48).translate([0, 0, zs - zb])).translate([cx, cy, zb])
    collars = collars + mf.Manifold.cylinder(zt - zs + 0.01, 4.2, 4.2, 48).translate([cx, cy, zs])
    # upper collar into the rail, outside the foot only (|y| beyond the pin axis + 1.5)
    if cx < 100:                                                     # heel pins only: the x 180 pin joins through the low rail tab
        sg = np.sign(cy); yin = float(rail_inner(cx, 0.0, int(sg))[0])          # the rail's inner face: nothing inboard of it
        for ytop, yfrom in ((float(footbed(cx)) - 0.3, yin - 1.8), (float(footbed(cx)) + 2.0, yin)):   # inboard part stays below the footbed
            hi = mf.Manifold.cylinder(ytop - zs, 4.2, 4.2, 48).translate([cx, cy, zs])
            half = mf.Manifold.cube([20.0, 20.0, 60.0]).translate([cx - 10.0, sg * yfrom - (20.0 if sg < 0 else 0.0), zs - 5.0])
            collars = collars + (hi ^ half)
    pin_cols = pin_cols + mf.Manifold.cylinder(60.0, 4.3, 4.3, 48).translate([cx, cy, zb - 1.0])

# ---------------- heel-strap posts ----------------
posts = mf.Manifold()
for sy in (1, -1):
    loc, _, _ = panels[sy].ray.intersects_location([[88.0, sy * 90.0, 53.0]], [[0, -sy, 0.0]])
    yo = abs(loc[:, 1]).max()
    p = mf.Manifold.cylinder(1.0, 3.0, 2.0, 48) + mf.Manifold.cylinder(5.2, 2.0, 2.0, 48) \
        + mf.Manifold.cylinder(1.0, 2.0, 2.8, 48).translate([0, 0, 5.2]) + mf.Manifold.cylinder(0.8, 2.8, 2.8, 48).translate([0, 0, 6.2])
    posts = posts + p.rotate([-90 if sy > 0 else 90, 0, 0]).translate([88.0, sy * (yo - 1.0), 53.0])

# ---------------- assemble ----------------
cage = to_mf(panels[1]) + to_mf(panels[-1]) + cradle + rail + collars
ins_clear = inserts + inserts.translate([0, 0, 0.3])
ton_clear = tongue + tongue.translate([0, 0, 0.5])
cage = cage - (ENV - pin_cols) - sole - ins_clear - ton_clear     # sits on the sole's top envelope (no fins in its slots)
cage = cage + posts + (pins - ins_clear)
parts = sorted(cage.decompose(), key=lambda m: -m.volume())
for p_ in parts[1:]:
    log(f"  separate piece {p_.volume():.2f} mm3 at {np.round(np.array(p_.bounding_box()), 1).tolist()}")
    assert p_.volume() < 5.0, "a real piece came off"
cage = parts[0].simplify(0.002)
outp = os.path.join(M, "talon_cage_v13e.stl")


def export_f32_safe(m, path):
    g = m.to_mesh(); v = np.asarray(g.vert_properties)[:, :3].astype(np.float64); f = np.asarray(g.tri_verts)
    for _ in range(3):
        _, inv, cnt = np.unique(v.astype(f32), axis=0, return_inverse=True, return_counts=True)
        dup = np.where(cnt[inv.ravel()] > 1)[0]
        if not len(dup): break
        tm = trimesh.Trimesh(v, f, process=False)
        for i in dup:
            fc_ = tm.vertex_faces[i]; fc_ = fc_[fc_ >= 0]; c = tm.triangles_center[fc_].mean(0); d_ = c - v[i]
            v[i] += 1e-4 * d_ / (np.linalg.norm(d_) + 1e-12)
        log(f"  nudged {len(dup)} float32-coincident vertices by 0.1 um")
    trimesh.Trimesh(v, f, process=False).export(path)


def clean_write(path):
    R2 = trimesh.load(path)
    bs = R2.split(only_watertight=False)
    if len(bs) > 1:
        main = max(bs, key=lambda b_: len(b_.faces)); junk = [b_ for b_ in bs if b_ is not main]
        assert all(abs(b_.volume) < 0.01 and len(b_.faces) < 50 for b_ in junk), "a real piece is detached"
        log(f"  dropped {len(junk)} zero-volume sliver shell(s)")
        main.export(path); R2 = trimesh.load(path)
    m = to_mf(R2)
    log(f"{os.path.basename(path)} (as written, reloaded): watertight {R2.is_watertight}, bodies {len(R2.split(only_watertight=False))}, "
        f"manifold {m.status()}, volume {R2.volume / 1000:.1f} cm3, bounds {np.round(R2.bounds, 1).tolist()}")
    assert R2.is_watertight and m.status() == mf.Error.NoError and len(R2.split(only_watertight=False)) == 1
    return R2, m


export_f32_safe(cage, outp)
R2, C = clean_write(outp)

# ---------------- checks on the written file ----------------
log(f"  x sole v9e (pins excluded): {(C ^ (sole - pin_cols)).volume():.2f} mm3; pin grip in the sockets: {(C ^ sole ^ pin_cols).volume():.2f} mm3")
for nm, m_ in (("inserts v9e", inserts), ("tongue v9b", tongue), ("strap v9h", strap)):
    log(f"  x {nm}: {(C ^ m_).volume():.2f} mm3")
tray = load("talon_pod_tray_v9b.stl").translate([0, 0, FLOOR + 0.05]).transform(POD)
log(f"  tray v9b in the cradle: {(C ^ tray).volume():.2f} mm3")
exitbox = mf.Manifold.cube([10.0, 10.0, 9.0]).translate([174.0, 46.0, 14.0])
log(f"  medial wire exit (x 174-184, y 46-56, z 14-23): cage material {(C ^ exitbox).volume():.2f} mm3 (target 0)")
ank = mf.Manifold.cube([112.0 - 40.0, 160.0, 60.0]).translate([40.0, -80.0, 105.0])
log(f"  ankle line (x < 112, z > 105): {(C ^ ank).volume():.2f} mm3 (target 0)")
fs = to_mf(trimesh.creation.extrude_polygon(OUT.buffer(0.5).intersection(box(150, -80, 230, 80)), height=10.0)).translate([0, 0, float(footbed(170))])
log(f"  inside outline + 0.5, x >= 150, footbed..+10: {(C ^ fs).volume():.2f} mm3 (target 0)")
# clearance to the v7j interior and the tongue, sampled on the cage surface (inner side), panels region
pts = R2.sample(250000)
sel = (pts[:, 0] > 80) & (pts[:, 0] < 186)
pts = pts[sel]
hh = pts[:, 2] - footbed(pts[:, 0])
worst = {}
for side, arr in ((1, LI["y_med"]), (-1, -LI["y_lat"])):
    zcu = o[2] + st * np.clip((pts[:, 0] - o[0]) / ct, -OUTX, OUTX) - 0.5
    m_ = (np.sign(pts[:, 1]) == side) & (hh > 0.5) & (hh < 89) & (np.abs(pts[:, 1]) > 18.0) & (pts[:, 2] < zcu)
    q = pts[m_]; hq = hh[m_]
    wv = ndimage.map_coordinates(np.nan_to_num(arr, nan=-1.0), [np.clip(q[:, 0], 0, 270), np.clip(hq, 0, 90)], order=1)
    ok = wv > 0
    dclr = np.abs(q[ok, 1]) - wv[ok]
    near = q[ok][dclr < 30]
    roof_ok = dclr[dclr < 30]
    worst[side] = (float(np.min(dclr)) if len(dclr) else None, q[ok][np.argmin(dclr)].round(1).tolist() if len(dclr) else None)
    for lo, hi in ((80, 140), (140, 186)):
        mm_ = (q[ok, 0] >= lo) & (q[ok, 0] < hi)
        if mm_.any():
            log(f"  {'medial' if side > 0 else 'lateral'} x {lo}-{hi}: min clearance to the v7j wall {np.min(dclr[mm_]):.2f} mm at {q[ok][mm_][np.argmin(dclr[mm_])].round(1).tolist()}")
tp = R2.sample(200000); tp = tp[(tp[:, 0] > 90) & (tp[:, 0] < 175)]
_vg = tongue_tm.voxelized(0.4).fill(); _occ = _vg.matrix; _org = _vg.translate if hasattr(_vg, "translate") else _vg.transform[:3, 3]
_edt = ndimage.distance_transform_edt(~np.pad(_occ, 20)) * 0.4
_ij = np.round((tp - (_vg.transform[:3, 3] - 20 * 0.4)) / 0.4).astype(int)
_ok = np.all((_ij >= 0) & (_ij < _edt.shape), axis=1)
_d = _edt[tuple(_ij[_ok].T)]
log(f"  closest cage surface to the tongue (0.4 mm voxel field): {np.min(_d):.2f} mm; samples < 3.5 mm: {(_d < 3.5).sum()} at {tp[_ok][_d < 3.5][:3].round(1).tolist()}")
# min wall: inward rays from sampled surface points
sp, fi = trimesh.sample.sample_surface(R2, 40000, seed=1)
nrm_ = R2.face_normals[fi]
th = np.full(len(sp), np.nan)
for b0 in range(0, len(sp), 2000):                              # batches: 40k rays at once was killed (exit 137, out of memory)
    loc, ri, _ = R2.ray.intersects_location(sp[b0:b0 + 2000] - nrm_[b0:b0 + 2000] * 0.01, -nrm_[b0:b0 + 2000], multiple_hits=False)
    th[b0 + ri] = np.linalg.norm(loc - sp[b0 + ri], axis=1)
thin = np.isfinite(th) & (th < 1.0)
log(f"  wall thickness (inward rays): median {np.nanmedian(th):.2f} mm, {100 * thin.mean():.2f}% of samples < 1.0 mm")
if thin.any():
    tq = sp[thin]
    H2, xe, ye = np.histogram2d(tq[:, 0], tq[:, 2], bins=[np.arange(-10, 200, 20), np.arange(10, 140, 20)])
    log("  thin-sample clusters (x bin, z bin, n): " + str([(int(xe[i]), int(ye[j]), int(H2[i, j])) for i in range(H2.shape[0]) for j in range(H2.shape[1]) if H2[i, j] > 20]))
export_f32_safe(C.mirror([0, 1, 0]), os.path.join(M, "talon_cage_v13e_L.stl")); clean_write(os.path.join(M, "talon_cage_v13e_L.stl"))
json.dump({"pod_org": o.tolist(), "tilt_rad": float(tilt), "floor": FLOOR, "wall": WALL, "rim": RIM, "ease": EASE, "lift": DZ,
           "pins": PINS, "inside": [PIN_L, PIN_W], "tie_slot_pairs": SLOTS, "axes": "x heel->toe, y medial +, z up"},
          open(os.path.join(M, "talon_cage_v13e_frame.json"), "w"), indent=1)
log("done")
