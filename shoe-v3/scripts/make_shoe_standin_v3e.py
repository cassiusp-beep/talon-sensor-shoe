"""Sneaker stand-in v3e for Shoe V3 context renders and checks: clean lofted B-rep (build123d), no voxels.
Widths come from the measured v7j last (Shoe V2 references/v7j/last_interior_s1.06.npz, ~men's US 9) + 3 mm upper;
the dorsum is a normal sneaker line (v7j is a roomy bubble shoe, open behind x 45, so its roof/heel are not used);
midsole 25 mm under the ball with 10 mm toe spring; collar opening cut at the ankle. RIGHT foot, right-handed frame
(x heel->toe, lateral = -y, z up). Also writes the params-frame mirror (lateral +y) for the attachment checks.
v3d (voxel) was rejected on sight: tall throat fill, open heel (MISTAKES 2026-12-05).
"""
import json, math, os
import numpy as np
import build123d as bd
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(os.path.dirname(ROOT), "Shoe V2")
d = np.load(os.path.join(V2, "references/v7j/last_interior_s1.06.npz"))
ylat, ymed, ins = d["y_lat"], d["y_med"], d["ins_top"]
UP, SOLE, SPRING, L = 3.0, 25.0, 10.0, 270.0


def half_widths(x):                                   # lateral (as positive), medial at h ~ 10 above the footbed, + upper
    xi = int(np.clip(round(x), 45, 268))
    for hh in (10, 8, 12, 6, 14, 4):
        if not np.isnan(ylat[xi, hh]) and not np.isnan(ymed[xi, hh]):
            wl, wm = -ylat[xi, hh] + UP, ymed[xi, hh] + UP
            break
    if x < 45:                                        # synthetic rounded heel (v7j is open-backed behind x 45)
        k = math.sqrt(max(0.0, 1 - ((45 - x) / 47.0) ** 2))
        wl, wm = wl * (0.55 + 0.45 * k), wm * (0.55 + 0.45 * k)
    return wl, wm


dorsum = lambda x: float(np.interp(x, [0, 30, 70, 105, 140, 175, 205, 235, 255, 266, 270], [50, 54, 63, 67, 61, 51, 42, 32, 22, 14, 8]))
spring = lambda x: 0.0          # v3e-c: flat sole, no toe spring
fb = lambda x: SOLE + 0.0 * x   # flat footbed on the flat extruded sole (v3e-c)


def section(x, wl, wm, z0, H, n=2.7, k=18):
    pts = []
    for t in np.linspace(0, 2 * math.pi, k, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        w = wm if c > 0 else wl
        y = w * math.copysign(abs(c) ** (2 / n), c)
        z = z0 + H / 2 + H / 2 * math.copysign(abs(s) ** (2 / (n if s > 0 else 4.0)), s)
        pts.append((x, y, z))
    return bd.Wire([bd.Edge.make_spline([bd.Vector(*q) for q in pts], periodic=True)])


XST = [1.5, 2.6, 5.0, 9.5, 18, 32, 55, 85, 115, 145, 175, 200, 222, 242, 254, 261, 265.5, 268.2, 269.5]
TAPER_SOLE = {1.5: 0.75, 2.6: 0.85, 5.0: 0.92, 9.5: 0.97, 261: 0.97, 265.5: 0.92, 268.2: 0.85, 269.5: 0.75}
TAPER = {1.5: 0.08, 2.6: 0.35, 5.0: 0.6, 9.5: 0.85, 261: 0.85, 265.5: 0.6, 268.2: 0.35, 269.5: 0.08}   # rounded nose + heel
secs = []
for x in XST:
    wl, wm = half_widths(x)
    sc = TAPER.get(x, 1.0)
    z0 = fb(x) - 1.0
    H = (dorsum(x) + UP + 1.0) * (0.4 + 0.6 * TAPER.get(x, 1.0))
    secs.append(section(x, wl * sc, wm * sc, z0, H))
_zt = fb(XST[-1]) - 1.0 + (dorsum(XST[-1]) + UP) * 0.35
_zh = fb(XST[0]) - 1.0 + (dorsum(XST[0]) + UP) * 0.45
upper = bd.Solid.make_loft(secs, ruled=False)

# collar opening: tilted elliptical cut at the ankle
with bd.BuildPart() as cc:
    with bd.BuildSketch(bd.Plane.XY.offset(0)):
        with bd.Locations((62, 0)):
            bd.Ellipse(44, 27)
    bd.extrude(amount=200)
collar_cut = cc.part.moved(bd.Location((-62, 0, 0))).moved(bd.Location((62, 0, SOLE + 47), (0, -9, 0)))
upper = upper - collar_cut
secs = []
for x in XST:
    wl, wm = half_widths(x)
    sc = TAPER_SOLE.get(x, 1.0)
    z0, z1 = spring(x), fb(x) + 2.0
    pts = []
    for t in np.linspace(0, 2 * math.pi, 16, endpoint=False):
        c, s_ = math.cos(t), math.sin(t)
        w = (wm if c > 0 else wl) * sc + 2.5
        pts.append((x, w * math.copysign(abs(c) ** (2 / 5.0), c), (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(s_) ** (2 / 5.0), s_)))
    secs.append(bd.Wire([bd.Edge.make_spline([bd.Vector(*q) for q in pts], periodic=True)]))
# sole v3e-c: extruded smooth footprint (spline through the measured half-widths + 3 mm welt), filleted; flat (no toe spring)
_fx = np.linspace(4, 266, 40)
_lat = [(x, -(half_widths(x)[0] + 3.0)) for x in _fx]
_med = [(x, half_widths(x)[1] + 3.0) for x in _fx[::-1]]
_ring = [(0.0, 0.0)] + _lat + [(270.0, 0.0)] + _med
_fp = bd.Wire([bd.Edge.make_spline([bd.Vector(x, y, 0) for x, y in _ring], periodic=True)])
sole = bd.extrude(bd.Face(_fp), amount=SOLE + 1.0)
for _r in (6.0, 4.0, 2.5):
    try:
        sole = sole.fillet(_r, sole.edges()); print("sole edges filleted r", _r); break
    except Exception:
        print("sole fillet r", _r, "failed")

M = os.path.join(ROOT, "models")
for part, name in ((upper, "shoe_v3e_R_upper"), (sole, "shoe_v3e_R_sole")):
    bd.export_stl(part, os.path.join(M, name + ".stl"), tolerance=0.05, angular_tolerance=0.15)
both = None  # the B-rep union of upper + sole failed once the ends were closed; the check mesh is united with manifold3d below
import manifold3d as m3
_mf = lambda q: m3.Manifold(m3.Mesh(np.asarray(q.vertices, np.float32), np.asarray(q.faces, np.uint32)))
_u = _mf(trimesh.load(os.path.join(M, "shoe_v3e_R_upper.stl"), force="mesh")) + _mf(trimesh.load(os.path.join(M, "shoe_v3e_R_sole.stl"), force="mesh"))
_g = _u.to_mesh(); trimesh.Trimesh(np.asarray(_g.vert_properties)[:, :3], np.asarray(_g.tri_verts)).export("/private/tmp/claude-501/s/748541526613/scratchpad/shoe_v3e_R.stl")
m = trimesh.load("/private/tmp/claude-501/s/748541526613/scratchpad/shoe_v3e_R.stl", force="mesh")
pf = m.copy(); pf.apply_transform(np.diag([1, -1, 1, 1])); pf.export(os.path.join(M, "shoe_v3e_paramsframe.stl"))
print("valid", upper.is_valid, sole.is_valid, "| watertight", m.is_watertight, "bounds", np.round(m.bounds, 1).tolist())
for x in (115, 142, 168, 177, 180):
    rays_o = np.array([[x, yy, 300.0] for yy in (0, -18, 18)]); dirs = np.tile([0, 0, -1.0], (3, 1))
    loc, ri, _ = m.ray.intersects_location(rays_o, dirs, multiple_hits=False)
    zz = {int(i): l[2] for l, i in zip(loc, ri)}
    yl = m.vertices[np.abs(m.vertices[:, 0] - x) < 1.5][:, 1].min()
    print(f"x {x}: top z at y 0 / lateral 18 / medial 18 = {zz.get(0, 0):.0f} / {zz.get(1, 0):.0f} / {zz.get(2, 0):.0f}; lateral edge |y| {abs(yl):.0f}")
