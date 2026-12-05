"""TALON cage v11: PLA cage rebuilt clean (Cassius 2026-12-04 23:00, docs/decisions.md: v9 open cradle, rebuilt as clean CAD;
PLA rail + heel counter because pair 1 has no upper; +4-5 mm instep ease; forefoot bend freed; edges off the foot; no test
print). Replaces the voxel/SDF-on-the-upper cages (v9a..v10): NOTHING here is sampled from the (absent) upper.

Parts (world: x heel->toe, y medial +, z up; mm):
  PANELS  v8 A-frame side panels (v8 sheet / talon_v8.py integrated_cage_and_pod ribs, without the B1 toe rib: the forefoot
          bend stays free). Modelled FLAT in (x, z) as an exact rounded slab (3.0 thick, 1.2 edge radius; analytic field from
          the shapely outline, marched at 0.2 mm, no smoothing), then WRAPPED onto a smooth surface y = W(x, z) that stays off
          the foot: v7j last interior (references/v7j/last_interior_s1.06.npz) + 2.5 mm from 12 mm above the footbed up,
          insole outline + 1.5 mm at the footbed, blending into the cradle sides at the top.
          Medial panel: raised band + open wire channel (6 wide, 3 deep) along the M1 rib to the cradle's medial notch, with
          4 pairs of tie slots (2 x 3.5 mm) for zip/thread ties (electronics-integration v10).
  CRADLE  build123d B-rep, v9a open cradle: inside 50 x 39 (PLA tray v9b + breadboard), floor 2.5, walls 2.6, outer corners
          r 6 (walls >= 2.5 at the corners, print-engineer v10), rim 14 above the floor bottom with a 1.0 bead, USB-C notch in
          the heel wall, wire notch in the medial wall (lx 16-26), a belt ledge along each long wall for the hair tie over the
          board, rim notches at lx -2. Lifted so the floor clears the tongue v9b top by >= 4.5 mm (ergonomics-fit v10).
  RAIL    swept band (as strap v9h) along the insole outline + 1.5..4.5 mm from x 186 lateral, round the heel, to x 186 medial;
          top 5 mm above the footbed on the sides, rising to a heel counter 16 mm above the footbed behind x 40; sits on the
          sole shoulder (sole subtracted).
  PINS    exact cylinders d 5.6 (sockets d 5.40 measured: 0.1 mm interference into TPU 95A) on the measured socket axes
          (84, 33.5), (84, -33.25), (180, -48); 0.3 mm short of the socket floor, 0.5 mm lead-in chamfer. M1 medial dropped
          (no socket: wire exit), B1 dropped (forefoot bend).
  POSTS   heel-strap posts at x 88, z 53 on the rear legs: shank d 4.0, 1 mm root fillet, head d 5.6 (print-engineer v10).
Writes models/talon_cage_v11.stl (+ _L mirror), models/talon_cage_v11_frame.json. Checks are printed and run on the
written file (reloaded). Run: .venv/bin/python scripts/talon_cage_v11.py
"""
import json, os, sys, time
import numpy as np
import trimesh
import manifold3d as mf
import shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
import build123d as bd

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
TMP = "/private/tmp/claude-501/s/748541526613/scratchpad/v11"; os.makedirs(TMP, exist_ok=True)
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P_, T_ = PJ["shoe"], PJ["shoe"]["talon"]
OL = json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))
OUT = Polygon(OL["points"])
L = OL["length"]
PIN_L, PIN_W, PIN_H = P_["pod_inside"]
f32 = np.float32


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def to_mf(tm):
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices, f32), tri_verts=np.asarray(tm.faces, np.uint32)))


def to_tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


def load(n):
    return to_mf(trimesh.load(os.path.join(M, n), force="mesh"))


# ---------------- side-view functions (same as talon_cage_pod_3d_v9a.py) ----------------
def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)


H_HEEL, H_FORE = P_["stack_heel"], P_["stack_forefoot"]
SPRING, SPRING_X = P_["toe_spring_assumed"], P_["ball_x"] + 5


def z_foot(x):
    return H_HEEL - (H_HEEL - H_FORE) * sstep(55.0, 175.0, x) + SPRING * sstep(SPRING_X, L, x) ** 1.4


def z_top(x):
    return z_foot(x) + 3.0 + T_["heel_climb_assumed"] * (1.0 - sstep(4.0, 66.0, x)) + T_["toe_climb_assumed"] * sstep(228.0, 264.0, x)


# ---------------- measured references ----------------
sole = load("talon_sole_v9e_heel.stl") + load("talon_sole_v9e_front.stl")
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
footbed = lambda x: np.interp(x, XF, FB)                       # insert top on the centreline (measured)
log(f"footbed z at x 20/84/130/180: {footbed(20):.1f} {footbed(84):.1f} {footbed(130):.1f} {footbed(180):.1f}")

# ---------------- cradle placement: v10 pod frame, lifted for >= 4.5 mm over the tongue ----------------
FR = json.load(open(os.path.join(M, "talon_cage_pod_v10b_frame.json")))
o0 = np.array(FR["pod_org"]); tilt = FR["tilt_rad"]; ct, st = np.cos(tilt), np.sin(tilt)
WALL, FLOOR, RIM, BEAD = 2.6, 2.5, 14.0, 1.0
OUTX, OUTY = PIN_L / 2 + WALL, PIN_W / 2 + WALL                  # 27.6, 22.1
EASE = 4.5
# cradle underside (local lz 0) over its footprint: need world z >= tongue top + EASE
lxs, lys = np.meshgrid(np.linspace(-OUTX, OUTX, 23), np.linspace(-OUTY, OUTY, 15))
need = []
for lx, ly in zip(lxs.ravel(), lys.ravel()):
    wx, wz0 = o0[0] + ct * lx, o0[2] + st * lx
    loc, _, _ = tongue_tm.ray.intersects_location([[wx, ly, 300.0]], [[0, 0, -1.0]])
    if len(loc):
        need.append(loc[:, 2].max() + EASE - wz0)
DZ = max(0.0, max(need))
o = o0 + [0.0, 0.0, DZ]
POD = [[ct, 0, -st, o[0]], [0, 1, 0, o[1]], [st, 0, ct, o[2]]]
log(f"cradle lifted {DZ:.2f} mm for {EASE} mm ease over the tongue (v10 had 0); origin {np.round(o, 2).tolist()}, tilt {np.degrees(tilt):.2f} deg")


def pod_w(lx, lz):                                               # pod local (lx, lz) on ly = 0 -> world (x, z)
    return o[0] + ct * lx - st * lz, o[2] + st * lx + ct * lz


# ---------------- PANELS: v8 outline (x, z) ----------------
def qbez2(p0, p1, p2, n=40):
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


# rib roots on the rail (rail top 5 mm above the footbed) and heads on the cradle's lower side edge (pod lx, lz 0)
RAIL_TOP_SIDE = 5.0
p_r2 = (84.0, footbed(84) + 2.0)
p_m1 = (180.0, footbed(180) + 2.0)
pod_b, pod_m, pod_f = pod_w(-22.0, 3.0), pod_w(4.0, 3.0), pod_w(24.0, 3.0)
RIBS = [rib(qbez2(p_r2, (92, p_r2[1] + 30), pod_b), 14.0, 10.0),
        rib(qbez2(p_r2, (108, p_r2[1] + 18), pod_m), 11.0, 8.0),
        rib(qbez2(p_m1, (168, p_m1[1] + 28), pod_m), 13.0, 9.0),
        rib(qbez2(p_m1, (178, p_m1[1] + 18), pod_f), 11.0, 8.0),
        rib(qbez2((104.0, p_r2[1] + 22), (138.0, p_r2[1] + 12), (170.0, p_m1[1] + 26)), 8.0, 8.0)]
cb0, cb1 = pod_w(-OUTX + 2, -2.0), pod_w(OUTX - 2, -2.0)
POD_BAND = LineString([cb0, cb1]).buffer(7.0, cap_style=1)       # the panels' top edge runs under the cradle sides
PANEL = unary_union(RIBS + [POD_BAND]).buffer(5.0, 48).buffer(-5.0, 48)        # v8: close into one panel with windows
PANEL = PANEL.buffer(-2.5, 48).buffer(2.5, 48)                                  # round the convex tips (r 2.5)
PANEL = PANEL.intersection(box(70.0, footbed(180) - 8, 186.0, 200.0))           # nothing past x 186 (forefoot bend)
log(f"panel: area {PANEL.area:.0f} mm2, windows {len(PANEL.interiors)}, bounds {np.round(PANEL.bounds, 1).tolist()}")
GROOVE = LineString(qbez2((178.0, p_m1[1] + 3.0), (170.0, p_m1[1] + 26.0), pod_w(21.0, 4.0), 48))
PANEL_MED = unary_union([PANEL, GROOVE.buffer(8.0, 32)]).buffer(4.0, 48).buffer(-4.0, 48).intersection(box(70.0, footbed(180) - 8, 186.0, 200.0))

# ---------------- wrapper surface W(x, z) per side: off the foot, nothing from the upper ----------------
LI = np.load(os.path.join(ROOT, "references", "v7j", "last_interior_s1.06.npz"))
GX = np.arange(66.0, 196.0, 0.5); GZ = np.arange(10.0, 150.0, 0.5)
XX, ZZ = np.meshgrid(GX, GZ, indexing="ij")
H = ZZ - footbed(XX)                                             # height above the footbed


def wall_half(side):
    arr = LI["y_med"] if side > 0 else -LI["y_lat"]              # |y| of the v7j interior wall at (x, h)
    out = np.full(XX.shape, np.nan)
    hi = np.clip(H, 0, 90)
    xi = np.clip(XX, 0, 270)
    a = ndimage.map_coordinates(np.nan_to_num(arr, nan=-1.0), [xi, hi], order=1, mode="nearest")
    out[:] = a
    out[a < 0] = np.nan
    return out


def wrapper(side):
    """fair surface (no clamps): side target = outline + 1.5 at the footbed blending to v7j wall + 2.5 from 12 mm up,
    smoothed hard (sigma 6 mm), then shifted outward by one constant until the clearance (v7j wall + 2.5, h 12-52, x 80-186)
    holds everywhere; above h 52 it blends smoothly into the cradle side (|y| 20.5) at the cradle underside."""
    w = wall_half(side)
    ol = np.array([(lambda seg: (seg[:, 1].max() if side > 0 else -seg[:, 1].min()))(np.array(LineString([(x, -99), (x, 99)]).intersection(OUT).coords)) for x in GX])
    base = np.broadcast_to(ol[:, None] + 1.5, XX.shape)
    wf = np.where(np.isfinite(w), w, np.nan)
    # extend the wall table above its last valid height by holding the value (smooth target, no NaNs)
    for i in range(wf.shape[0]):
        ok = np.isfinite(wf[i])
        if ok.any():
            idx = np.arange(wf.shape[1]); wf[i] = np.interp(idx, idx[ok], wf[i][ok])
        else:
            wf[i] = base[i]
    tb = sstep(4.0, 12.0, H)
    target = np.where(H < 0, base, base * (1 - tb) + (wf + 2.5) * tb)
    Ws = ndimage.gaussian_filter(target, 12.0, mode="nearest")            # sigma 6 mm
    zone = (H > 12.0) & (H < 52.0) & np.isfinite(w) & (XX > 80.0) & (XX < 186.0)
    shift = max(0.0, float(np.max((w + 2.5 - Ws)[zone])))
    Ws = Ws + shift
    log(f"wrapper {'medial' if side > 0 else 'lateral'}: fair surface, constant outward shift {shift:.2f} mm for the clearance")
    # stay >= 1.5 mm outside the tongue (soft max, no kink) up to its top, then turn in under the cradle (|y| 20.5)
    Tq = TONGUE_HALF[side]
    k_ = 2.0; b_ = np.where(np.isfinite(Tq), Tq + 1.5, -50.0)
    h_ = np.clip(0.5 + 0.5 * (Ws - b_) / k_, 0, 1); Ws = Ws * h_ + b_ * (1 - h_) + k_ * h_ * (1 - h_)
    zc_under = o[2] + st * np.clip((XX - o[0]) / ct, -OUTX, OUTX)
    z_turn = np.where(np.isfinite(TONGUE_TOP)[:, None], TONGUE_TOP[:, None] + 1.0, zc_under - 4.0)
    z_turn = np.minimum(z_turn, zc_under - 1.0)
    tt = sstep(0.0, 1.0, (ZZ - z_turn) / np.maximum(zc_under + 2.0 - z_turn, 2.5))
    W = Ws * (1 - tt) + 20.5 * tt
    return ndimage.gaussian_filter(W, 2.0, mode="nearest")


# tongue v9b half width per side at every (x, z) of the wrapper grid (ray from outside along y), and its top z per x
TONGUE_HALF = {}
for sd in (1, -1):
    org = np.c_[XX.ravel(), np.full(XX.size, sd * 90.0), ZZ.ravel()]
    loc, ri, _ = tongue_tm.ray.intersects_location(org, np.tile([0, -sd, 0.0], (XX.size, 1)), multiple_hits=False)
    th = np.full(XX.size, np.nan); th[ri] = np.abs(loc[:, 1]); TONGUE_HALF[sd] = th.reshape(XX.shape)
_has = np.isfinite(TONGUE_HALF[1]) | np.isfinite(TONGUE_HALF[-1])
TONGUE_TOP = np.array([GZ[np.where(_has[i])[0].max()] if _has[i].any() else np.nan for i in range(len(GX))])
log(f"tongue map: x {GX[np.isfinite(TONGUE_TOP)].min():.0f}-{GX[np.isfinite(TONGUE_TOP)].max():.0f}, top z {np.nanmin(TONGUE_TOP):.1f}-{np.nanmax(TONGUE_TOP):.1f}, half width max {np.nanmax(TONGUE_HALF[1]):.1f}")
WR = {s: wrapper(s) for s in (1, -1)}
for s in (1, -1):
    w = wall_half(s); Wd = WR[s] - w
    m = (H > 12) & (H < 52) & np.isfinite(w) & (XX > 80) & (XX < 186)
    log(f"wrapper {'medial' if s > 0 else 'lateral'}: clearance to the v7j wall at h 12-52 (x 80-186): min {np.nanmin(Wd[m]):.2f} mm")
np.savez(os.path.join(TMP, "wrapper.npz"), GX=GX, GZ=GZ, Wm=WR[1], Wl=WR[-1])


def warp(V, side):
    """flat (x, z, w) -> world: point on the wrapper + w along its outward normal"""
    W = WR[side]
    gx, gz = np.gradient(W, 0.5, 0.5)
    ix = (V[:, 0] - GX[0]) / 0.5; iz = (V[:, 1] - GZ[0]) / 0.5
    s = lambda A: ndimage.map_coordinates(A, [ix, iz], order=3, mode="nearest")
    w0, wx, wz = s(W), s(gx), s(gz)
    n = np.c_[-wx, np.full_like(wx, 1.0), -wz]; n /= np.linalg.norm(n, axis=1)[:, None]
    P = np.c_[V[:, 0], w0, V[:, 1]] + V[:, 2:3] * n
    P[:, 1] *= side
    nn = n.copy(); nn[:, 1] *= side
    return P


# ---------------- flat panel slab (exact rounded edges) ----------------
TH, RE, DV = 3.0, 1.2, 0.2


def sdf2(poly, U, Vv):
    pts = shapely.points(U.ravel(), Vv.ravel())
    d = shapely.distance(poly.boundary, pts).reshape(U.shape)
    inside = shapely.contains_xy(poly, U.ravel(), Vv.ravel()).reshape(U.shape)
    return np.where(inside, -d, d).astype(f32)


def round_isect(a, b, r):
    return (np.sqrt(np.maximum(a + r, 0) ** 2 + np.maximum(b + r, 0) ** 2) + np.minimum(np.maximum(a + r, b + r), 0) - r).astype(f32)


def panel_mesh(side):
    cache = os.path.join(TMP, f"panel_{side}.npz")
    x0, z0, x1, z1 = (PANEL_MED if side > 0 else PANEL).bounds
    U = np.arange(x0 - 2, x1 + 2, DV); Vz = np.arange(z0 - 2, z1 + 2, DV)
    UU, VV = np.meshgrid(U, Vz, indexing="ij")
    d2 = sdf2(PANEL_MED if side > 0 else PANEL, UU, VV)
    ws = np.arange(-1.0, TH + 3.6, DV)
    gd = None
    if side > 0:
        gd = sdf2(GROOVE.buffer(0.01), UU, VV) + 0.01          # distance to the groove centreline
        gd = np.maximum(gd, 0)
    F = np.empty((len(U), len(Vz), len(ws)), f32)
    for k, w in enumerate(ws):
        slab = np.abs(w - TH / 2) - TH / 2
        if side > 0:                                             # medial: raised band (+2.5) around the groove
            band_th = TH + 2.0
            band = np.abs(w - band_th / 2) - band_th / 2
            band2 = round_isect(band, gd - 7.0, 1.5)
            k_ = 2.0; h_ = np.clip(0.5 + 0.5 * (band2 - slab) / k_, 0, 1)
            slab = band2 * (1 - h_) + slab * h_ - k_ * h_ * (1 - h_)      # smooth union: the band grows out of the panel
        f = round_isect(d2, slab, RE)
        if side > 0:                                             # open channel 6 wide x 3 deep from the band's outer face
            ch = round_isect(gd - 3.0, (TH + 2.0 - 3.0) - w, 0.8)
            f = np.maximum(f, -ch)
        F[:, :, k] = f
    if side > 0:                                                 # 4 tie-slot pairs (2 x 3.5) through the panel beside the channel
        Lg = GROOVE.length
        for s_ in (0.12, 0.38, 0.62, 0.86):
            p = np.array(GROOVE.interpolate(s_ * Lg).coords[0]); p2 = np.array(GROOVE.interpolate(min(s_ * Lg + 1, Lg)).coords[0])
            t = (p2 - p) / np.linalg.norm(p2 - p); n = np.array([-t[1], t[0]])
            for sg in (1, -1):
                c = p + sg * n * 5.0
                du = (UU - c[0]) * t[0] + (VV - c[1]) * t[1]; dn = (UU - c[0]) * n[0] + (VV - c[1]) * n[1]
                slot = (np.sqrt(np.maximum(np.abs(du) - 0.75, 0) ** 2 + np.maximum(np.abs(dn) - 1.0, 0) ** 2) - 1.0).astype(f32)
                F = np.maximum(F, -slot[:, :, None])
    F[0], F[-1], F[:, 0], F[:, -1], F[:, :, 0], F[:, :, -1] = 1, 1, 1, 1, 1, 1
    v, fc, _, _ = marching_cubes(F, 1e-4, spacing=(DV, DV, DV))
    v += [U[0], Vz[0], ws[0]]
    P3 = warp(v, side)
    tm = trimesh.Trimesh(P3, fc[:, ::-1] if side > 0 else fc, process=True)
    tm.update_faces(tm.nondegenerate_faces()); tm.remove_unreferenced_vertices(); tm.merge_vertices()
    tm = max(tm.split(only_watertight=False), key=lambda b: len(b.faces))
    if tm.volume < 0: tm.invert()
    log(f"panel {'medial' if side > 0 else 'lateral'}: {len(tm.faces)} faces, watertight {tm.is_watertight}, volume {tm.volume / 1000:.1f} cm3")
    return tm


panels = {s: panel_mesh(s) for s in (1, -1)}
for s in (1, -1):
    panels[s].export(os.path.join(TMP, f"panel_{'med' if s > 0 else 'lat'}.stl"))
log("panels done")

# ---------------- CRADLE (build123d B-rep, pod frame) ----------------
with bd.BuildPart() as cp:
    with bd.BuildSketch():
        bd.RectangleRounded(2 * OUTX, 2 * OUTY, 6.0)
    bd.extrude(amount=RIM)
    bd.fillet(cp.edges().group_by(bd.Axis.Z)[0], 1.5)                         # underside edge
    with bd.BuildSketch(bd.Plane.XY.offset(FLOOR)):
        bd.RectangleRounded(PIN_L, PIN_W, 4.0)
    bd.extrude(amount=RIM, mode=bd.Mode.SUBTRACT)
    bd.fillet(cp.edges().group_by(bd.Axis.Z)[-1], BEAD)                       # rim bead, inside + outside
    # belt ledges for the hair tie over the board: along both long outer walls, lz 4.5-7, 1.8 proud
    for sy in (1, -1):
        with bd.Locations((0.0, sy * (OUTY + 0.9 - 0.4), 5.75)):
            bd.Box(36.0, 1.8 + 0.8, 2.5)
    # USB-C notch in the heel wall (right-angle plug, cable down the lateral side), floor lz 11
    with bd.Locations((-OUTX, -4.0, 11.0)):
        bd.Box(8.0, 14.0, 20.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    # medial wire notch lx 16-26, floor lz 10
    with bd.Locations((21.0, OUTY, 10.0)):
        bd.Box(10.0, 8.0, 20.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
    # rim notches for the tie at lx -2 (2.6 wide, 1.4 deep), both long walls
    for sy in (1, -1):
        with bd.Locations((-2.0, sy * (OUTY - WALL / 2), RIM - 1.4)):
            bd.Box(2.6, WALL + 2.0, 4.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN), mode=bd.Mode.SUBTRACT)
bd.export_stl(cp.part, os.path.join(TMP, "cradle.stl"), tolerance=0.01, angular_tolerance=0.1)
cradle = load_tmp = to_mf(trimesh.load(os.path.join(TMP, "cradle.stl"), force="mesh")).transform(POD)
log(f"cradle: volume {cradle.volume() / 1000:.1f} cm3, genus {cradle.genus()}")

# ---------------- RAIL + heel counter (swept band, as strap v9h) ----------------
RT, RR = 3.0, 1.2                                                # thickness, top-edge radius
ring = np.array(OUT.buffer(1.5 + RT / 2, 96).exterior.coords)
sel = ring[ring[:, 0] < 186.0]
start = int(np.argmax(sel[:, 1] * (sel[:, 0] > 150)))           # order: medial x 186 -> heel -> lateral x 186
ang = np.arctan2(sel[:, 1], -(sel[:, 0] - 90.0))
sel = sel[np.argsort(-ang)]
pts = np.vstack([[186.0, np.interp(186.0, sel[sel[:, 1] > 0][:, 0][np.argsort(sel[sel[:, 1] > 0][:, 0])], sel[sel[:, 1] > 0][:, 1][np.argsort(sel[sel[:, 1] > 0][:, 0])])], sel,
                 [186.0, np.interp(186.0, sel[sel[:, 1] < 0][:, 0][np.argsort(sel[sel[:, 1] < 0][:, 0])], sel[sel[:, 1] < 0][:, 1][np.argsort(sel[sel[:, 1] < 0][:, 0])])]])
Ls = LineString(pts).simplify(0.05)
pts = np.array([Ls.interpolate(d).coords[0] for d in np.arange(0, Ls.length, 0.6)] + [Ls.coords[-1]])
tang = np.gradient(pts, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
nrm = np.c_[-tang[:, 1], tang[:, 0]]
if np.dot(nrm[len(nrm) // 2], pts[len(pts) // 2] - [90.0, 0.0]) < 0: nrm = -nrm   # outward
top_h = PchipInterpolator([0, 40, 70, 100, 186], [16.0, 16.0, 7.0, RAIL_TOP_SIDE, RAIL_TOP_SIDE])
sec = []
for cx, cz, a0, r in ((RT / 2 - RR, -RR, 0, RR), (-(RT / 2 - RR), -RR, 90, RR)):
    for k in range(9):
        a = np.radians(a0 + 90 * k / 8); sec.append((cx + r * np.cos(a), cz + r * np.sin(a)))
sec = [(RT / 2, -14.0)] + sec + [(-RT / 2, -14.0)]               # rounded top, long sides down (sole subtracted later)
sec = np.array(sec)[::-1]; ns = len(sec)
V = []
for p, n in zip(pts, nrm):
    zt = float(footbed(p[0]) + top_h(p[0]))
    for u, w in sec:
        V.append([p[0] + u * n[0], p[1] + u * n[1], zt + w])
V = np.array(V); Fc = []
for i in range(len(pts) - 1):
    for k in range(ns):
        a, b = i * ns + k, i * ns + (k + 1) % ns; c, d = a + ns, b + ns
        Fc += [[a, b, d], [a, d, c]]
c0 = len(V)
V = np.vstack([V, V[:ns].mean(0), V[-ns:].mean(0)]); last = (len(pts) - 1) * ns
for k in range(ns):
    Fc += [[c0, (k + 1) % ns, k], [c0 + 1, last + k, last + (k + 1) % ns]]
rt = trimesh.Trimesh(V, np.array(Fc), process=True)
if rt.volume < 0: rt.invert()
rail = to_mf(rt)
# round the rail ends (x 186): cap with a vertical half-round
log(f"rail: watertight {rt.is_watertight}, volume {rt.volume / 1000:.1f} cm3 before the sole cut")

# ---------------- PINS (exact, on the measured socket axes) ----------------
def pin(cx, cy, z_floor, z_top_):
    zb = z_floor + 0.3
    p = mf.Manifold.cylinder(0.5, 2.3, 2.8, 48).translate([0, 0, 0]) + mf.Manifold.cylinder(z_top_ - zb - 0.5, 2.8, 2.8, 48).translate([0, 0, 0.5])
    return p.translate([cx, cy, zb])


PINS = [(84.0, 33.5, 24.0), (84.0, -33.25, 24.0), (180.0, -48.0, 15.5)]
pins = mf.Manifold()
bosses = mf.Manifold()
for cx, cy, zf in PINS:
    pins = pins + pin(cx, cy, zf, footbed(cx) - 0.3)            # nothing above the footbed (ergonomics)
    zs_ = zf + 4.4                                               # socket top (measured depth 4.4)
    bosses = bosses + mf.Manifold.cylinder(footbed(cx) - 0.3 - zs_ + 1.0, 4.2, 4.2, 48).translate([cx, cy, zs_ - 1.0])   # pin -> rail, below the footbed

# ---------------- heel-strap posts (x 88, z 53) on the rear legs ----------------
def post(sy):
    # base inside the panel: find the panel outer surface at (88, 53)
    tm = panels[sy]
    loc, _, _ = tm.ray.intersects_location([[88.0, sy * 90.0, 53.0]], [[0, -sy, 0.0]])
    yo = abs(loc[:, 1]).max()
    Lsh = 5.2
    p = mf.Manifold.cylinder(1.0, 3.0, 2.0, 48) + mf.Manifold.cylinder(Lsh, 2.0, 2.0, 48) \
        + mf.Manifold.cylinder(1.0, 2.0, 2.8, 48).translate([0, 0, Lsh]) + mf.Manifold.cylinder(0.8, 2.8, 2.8, 48).translate([0, 0, Lsh + 1.0])
    return p.rotate([-90 if sy > 0 else 90, 0, 0]).translate([88.0, sy * (yo - 1.0), 53.0]), yo


posts = mf.Manifold()
for sy in (1, -1):
    pm, yo = post(sy); posts = posts + pm
    log(f"heel post {'medial' if sy > 0 else 'lateral'}: panel outer face |y| {yo:.1f} at x 88 z 53")

# ---------------- assemble ----------------
cage = to_mf(panels[1]) + to_mf(panels[-1]) + cradle + rail + bosses + pins + posts
inserts_clear = inserts + inserts.translate([0, 0, 0.3])
cage = cage - sole - inserts_clear - (tongue + tongue.translate([0, 0, 0.5]))
cage = cage + pins                                               # pins go back in (into the sockets: 0.1 mm interference by design)
cage = cage - inserts_clear                                      # but not into the inserts
parts = sorted(cage.decompose(), key=lambda m: -m.volume())
for p_ in parts[1:]:
    log(f"  separate piece {p_.volume():.2f} mm3 at {np.round(np.array(p_.bounding_box()), 1).tolist()}")
cage = parts[0].simplify(0.002)                                  # collapse boolean slivers below 2 um so the STL round-trip stays manifold
outp = os.path.join(M, "talon_cage_v11.stl")
_g = cage.to_mesh(); np.savez(os.path.join(TMP, "cage_raw.npz"), v=np.asarray(_g.vert_properties)[:, :3], f=np.asarray(_g.tri_verts))


def export_f32_safe(m, path):
    """manifold -> STL: boolean contact points leave distinct vertices that are equal in float32 (STL), which the reload
    welds into non-manifold edges. Nudge each such vertex 0.1 um toward the centroid of its own faces (geometry unchanged)."""
    g = m.to_mesh(); v = np.asarray(g.vert_properties)[:, :3].astype(np.float64); f = np.asarray(g.tri_verts)
    for _ in range(3):
        v32 = v.astype(f32); _, inv, cnt = np.unique(v32, axis=0, return_inverse=True, return_counts=True)
        dup = np.where(cnt[inv.ravel()] > 1)[0]
        if not len(dup): break
        tm = trimesh.Trimesh(v, f, process=False)
        for i in dup:
            fc = tm.vertex_faces[i]; fc = fc[fc >= 0]
            c = tm.triangles_center[fc].mean(0); d = c - v[i]
            v[i] += 1e-4 * d / (np.linalg.norm(d) + 1e-12)
        log(f"  nudged {len(dup)} float32-coincident vertices by 0.1 um")
    trimesh.Trimesh(v, f, process=False).export(path)


export_f32_safe(cage, outp)

# ---------------- checks on the written file ----------------
def clean_write(path):
    R2 = trimesh.load(path)
    bs = R2.split(only_watertight=False)
    if len(bs) > 1:
        main = max(bs, key=lambda b: len(b.faces)); junk = [b for b in bs if b is not main]
        assert all(abs(b.volume) < 0.01 and len(b.faces) < 50 for b in junk), "a real piece is detached"
        log(f"  dropped {len(junk)} zero-volume sliver shell(s) ({sum(len(b.faces) for b in junk)} faces)")
        main.export(path); R2 = trimesh.load(path)
    m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(R2.vertices, f32), tri_verts=np.asarray(R2.faces, np.uint32)))
    log(f"{os.path.basename(path)} (as written, reloaded): watertight {R2.is_watertight}, bodies {len(R2.split(only_watertight=False))}, "
        f"manifold {m.status()}, volume {R2.volume / 1000:.1f} cm3, bounds {np.round(R2.bounds, 1).tolist()}")
    assert R2.is_watertight and m.status() == mf.Error.NoError and len(R2.split(only_watertight=False)) == 1, "written file fails the gate"
    return R2, m


R2, C = clean_write(outp)

for nm, m in (("sole v9e (pins excluded)", sole - pins), ("inserts v9e", inserts), ("tongue v9b", tongue), ("strap v9h", strap)):
    log(f"  x {nm}: {(C ^ m).volume():.2f} mm3")
log(f"  x sole incl. pins (= pin interference in the sockets, by design): {(C ^ sole).volume():.2f} mm3")
tray = load("talon_pod_tray_v9b.stl").translate([0, 0, FLOOR + 0.05]).transform(POD)
log(f"  tray v9b in the cradle: x cage {(C ^ tray).volume():.2f} mm3")
# foot space: inside the outline + 0.5, footbed .. footbed + 10, x >= 150 must be empty (ergonomics fix 1)
fs = trimesh.creation.extrude_polygon(OUT.buffer(0.5).intersection(box(150, -80, 230, 80)), height=10.0)
fsm = to_mf(fs).translate([0, 0, footbed(170)])
log(f"  inside outline+0.5, x>=150, footbed..+10: {(C ^ fsm).volume():.2f} mm3 (target 0)")
export_f32_safe(cage.mirror([0, 1, 0]), os.path.join(M, "talon_cage_v11_L.stl")); clean_write(os.path.join(M, "talon_cage_v11_L.stl"))
json.dump({"pod_org": o.tolist(), "tilt_rad": float(tilt), "floor": FLOOR, "wall": WALL, "rim": RIM, "ease": EASE, "lift": DZ,
           "pins": PINS, "inside": [PIN_L, PIN_W]}, open(os.path.join(M, "talon_cage_v11_frame.json"), "w"), indent=1)
log("done")
