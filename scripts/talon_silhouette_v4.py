"""TALON 2D silhouette v4 (was v3; v4 adds parts, wiring, materials, scoop, pinched waist, ~20 cells).
v3 notes follow.

TALON 2D silhouette v3: side elevation (lateral) + top view, right shoe, men's 9.

v2 failed review (design-critic 2/5, antislop FAIL, good-quality FAIL). v3 changes:
  - scales are relief, not stickers: ONE outline around body + scales together; each scale gets only
    a tight occlusion under its head, a shade on its underside and one crest highlight
  - slimmer scales (~2.4:1) shingled ~40%: drawn toe -> heel so each tail tucks under the next head
  - heel scales H1-H3 follow the heel curve; T2 lies back on the toe cap
  - arch clearance 12 mm so the roof over it is ~10 mm (design-critic)
  - pod sized from pod_inside (50x39x20) + walls, seated on the tongue (MISTAKES.md 2026-12-03)
  - cells: authored third level of detail above the scale row, fading toward the arch
  - every table lives in params.json -> shoe.talon (antislop)
Tails point to the heel (Cassius). Tilt: + = tail down, - = tail up.
Writes renders/talon/talon_silhouette_v3.png, talon_vs_F3_v4.png, talon_silhouette_v4_scales.txt
Run: python3 scripts/talon_silhouette_v3.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
from shapely import affinity

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T = PJ["shoe"], PJ["shoe"]["talon"]
FSR_D = PJ["electronics"]["fsr402_pad_dia"]
OL = json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))
OUT = os.path.join(ROOT, "renders", "talon"); os.makedirs(OUT, exist_ok=True)

L = OL["length"]
H_HEEL, H_FORE, SPRING = P["stack_heel"], P["stack_forefoot"], P["toe_spring_assumed"]
BEVEL, BEVEL_LEN = P["heel_bevel_assumed"], P["heel_bevel_len_assumed"]
BULGE = T["bulge"]; ARCH = T["arch_x_assumed"]; CLEAR = T["arch_clear_assumed"]
SPLIT_X, TOF_X = T["split_x_assumed"], T["tof_x_assumed"]
SPRING_X = P["ball_x"] + 5          # toe spring starts just in front of the ball (assumed)

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def arch_lift(x):
    return CLEAR * smooth((x - ARCH[0]) / 30) * (1 - smooth((x - (ARCH[1] - 30)) / 30))

def z_bottom(x):
    return BEVEL * (1 - smooth(x / BEVEL_LEN)) ** 1.6 + SPRING * smooth((x - SPRING_X) / (L + 6 - SPRING_X)) ** 1.4

def z_foot(x):
    return H_HEEL - (H_HEEL - H_FORE) * smooth((x - 55) / 120) + SPRING * smooth((x - SPRING_X) / (L - SPRING_X)) ** 1.4

def z_top(x):
    return z_foot(x) + 3 + T["heel_climb_assumed"] * (1 - smooth((x - 4) / 62)) + T["toe_climb_assumed"] * smooth((x - 228) / 36)

U = T["upper"]
def z_tongue(x):
    return z_foot(x) + U["tongue_h"] * np.exp(-((x - U["tongue_x"]) / U["tongue_w"]) ** 2) + 6 * smooth((x - 60) / 30) * (1 - smooth((x - 238) / 26))

xs = np.linspace(8, L - 8, 500)
body = Polygon([(x, z_top(x) - 8) for x in xs] + [(x, z_bottom(x) + arch_lift(x) + 8) for x in xs[::-1]]).buffer(8, 64)
# round heel back: the heel counter curves instead of ending in a flat wall
body = unary_union([body, affinity.scale(Point(16, 24).buffer(1, 64), 17, 21)]).buffer(3).buffer(-3)

def teardrop(x, z, length, width, ang):
    head = Point(0, 0).buffer(width / 2, 64)
    tail = Point(-(length - width / 2 - width * 0.12), 0).buffer(width * 0.12, 24)
    return affinity.translate(affinity.rotate(unary_union([head, tail]).convex_hull, ang, origin=(0, 0)), x, z)

BG = "#8d8f91"; BODY = "#e9e7e1"; WHITE = "#f8f7f3"; LINE = "#2a2b2d"; OCC = "#55575a"; SHADE = "#cfccc3"

def fill(ax, geom, fc, ec="none", lw=0, z=1, alpha=1):
    for g in getattr(geom, "geoms", [geom]):
        if g.is_empty or g.geom_type != "Polygon": continue
        ax.add_patch(MPoly(np.array(g.exterior.coords), closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha))
        for h in g.interiors:
            ax.add_patch(MPoly(np.array(h.coords), closed=True, fc=BG, ec=ec, lw=lw, zorder=z + 0.01))

def stroke(ax, line, c, lw, z, alpha=1):
    for g in getattr(line, "geoms", [line]):
        if g.is_empty or g.geom_type not in ("LineString", "LinearRing"): continue
        a = np.array(g.coords); ax.plot(a[:, 0], a[:, 1], color=c, lw=lw, zorder=z, alpha=alpha, solid_capstyle="round")

def relief_scale(ax, x, z, ln, w, ang, zo, light=(-0.45, 0.9), host=None):
    """A scale as relief on the body: occlusion under the head, shaded underside, one crest highlight. No outline."""
    s = teardrop(x, z, ln, w, ang)
    if host is not None:   # the tail grows out of the body: only the head may stand proud of the silhouette
        s = s.intersection(unary_union([host.buffer(1.0), Point(x, z).buffer(w * 0.62)]))
        s = max(getattr(s, "geoms", [s]), key=lambda g: g.area)
    head_zone = Point(x, z).buffer(w * 0.5 + ln * 0.3)
    lx, lz = light
    occ = affinity.translate(s, -lx * 0.10 * w, -lz * 0.10 * w).difference(s).intersection(head_zone)
    fill(ax, occ, OCC, z=zo, alpha=0.55)                                           # tight contact shadow: deep relief
    fill(ax, s, WHITE, z=zo + 0.1)
    under = s.difference(affinity.translate(s, -lx * 0.16 * w, -lz * 0.16 * w))     # side away from the light
    fill(ax, under.intersection(head_zone), SHADE, z=zo + 0.15)
    crest = s.buffer(-0.14 * w).exterior.intersection(affinity.translate(s, lx * 0.2 * w, lz * 0.2 * w).buffer(0).difference(s.buffer(-0.3 * w)))
    stroke(ax, crest.intersection(head_zone), "#ffffff", 0.6 + 0.09 * w, zo + 0.2)  # crisp rounded crest
    stroke(ax, s.exterior.intersection(head_zone).difference(Point(x, z).buffer(0.3 * w)), "#a9a69d", 0.5, zo + 0.18, 0.8)  # hairline where head meets body
    return s

def side_geometry():
    clip = lambda r: teardrop(*r[1:6]).intersection(unary_union([body.buffer(1.0), Point(r[1], r[2]).buffer(r[4] * 0.62)]))
    big = [clip(s) for s in T["side_big"]]
    fil = [clip(s) for s in T["side_fill"]]
    return big, fil

M90 = "#eef1f4"          # 90A parts: a cool white, so the two materials read apart
COUNTS = {}
WIRE = "#c0392b"; TUBE = "#e67e22"; FSRC = "#3a7bd5"; INS = "#8e44ad"
WALL = T["pod_wall_assumed"]
PIN_L, PIN_W, PIN_H = P["pod_inside"]
BB_L, BB_W, BB_H = PJ["electronics"]["breadboard_mini"]
SC = T["scoop_assumed"]
_sx = np.linspace(SC["x"][0], SC["x"][1], 80)
_lo = [(x, z_bottom(x) + arch_lift(x) + 3.6 + 2.4 * arch_lift(x) / CLEAR) for x in _sx]
_hi = [(x, min(z_top(x) - 4.5, _lo[i][1] + 2 + 9 * np.sin(np.pi * (x - SC["x"][0]) / (SC["x"][1] - SC["x"][0])))) for i, x in enumerate(_sx)]
scoop = Polygon(_lo + _hi[::-1]).buffer(0)
scoop = max(getattr(scoop, "geoms", [scoop]), key=lambda g: g.area).buffer(-1.5).buffer(1.5)
scoop = max(getattr(scoop, "geoms", [scoop]), key=lambda g: g.area)

POD_BASE = [0.0]
def pod_side():
    """Pod = one big scale: a rounded box that holds pod_inside, with a short tail toward the heel. Returns pod, inside box, breadboard, tilt."""
    cx = T["pod_center_x_assumed"]
    x0, x1 = cx - PIN_L / 2, cx + PIN_L / 2
    tilt = np.degrees(np.arctan2(z_tongue(x0) - z_tongue(x1), x1 - x0))      # follow the tongue's rise toward the ankle
    base = max(z_tongue(x) for x in np.linspace(x0, x1, 30)) - 6              # sunk ~6 mm into the tongue
    inside = Polygon([(x0, base + WALL), (x1, base + WALL), (x1, base + WALL + PIN_H), (x0, base + WALL + PIN_H)])
    oh = PIN_H / 2 + WALL                                         # outer half-height
    mid = base + WALL + PIN_H / 2
    head = Point(x1 - oh * 0.35, mid).buffer(oh + 0.8, 64)          # round scale head, toe end
    tailp = Polygon([(x0 - WALL, mid - oh), (x0 - WALL, mid + oh), (x0 - 12, mid + 5.5), (x0 - 12, mid - 5.5)])  # tapers to the USB-C sleeve
    shell = unary_union([inside.buffer(WALL, 48), head, tailp]).buffer(3, 48).buffer(-3, 48)
    bbx = cx - BB_L / 2
    bb = Polygon([(bbx, base + WALL), (bbx + BB_L, base + WALL), (bbx + BB_L, base + WALL + BB_H), (bbx, base + WALL + BB_H)])
    POD_BASE[0] = base
    rot = lambda g: affinity.rotate(g, tilt, origin=(cx, base))
    shell, inside, bb = rot(shell), rot(inside), rot(bb)
    COUNTS["pod_holds_inside"] = bool(shell.buffer(-WALL + 0.01).contains(inside))
    COUNTS["pod_holds_breadboard"] = bool(inside.buffer(0.01).contains(bb))
    COUNTS["pod_outer_side_mm"] = [round(shell.bounds[2] - shell.bounds[0], 1), round(shell.bounds[3] - shell.bounds[1], 1)]
    return shell, inside, bb, tilt

def tube(ax, pts, d, z=9.6, c=TUBE, ls="-"):
    line = LineString(pts)
    fill(ax, line.buffer(d / 2, cap_style=1), c, z=z, alpha=0.22)
    stroke(ax, line, c, 0.9, z + 0.01)
    if ls != "-":
        pass
    return line

def internals_side(ax, pod_in, bb, tilt):
    """X-ray layer: what lives inside, so cavities and tubes can be checked before 3D."""
    xs_ = np.linspace(6, L - 6, 240)
    ins = Polygon([(x, z_foot(x)) for x in xs_] + [(x, z_foot(x) + P["insole_t_assumed"]) for x in xs_[::-1]])
    fill(ax, ins, INS, z=9.4, alpha=0.12); stroke(ax, ins.exterior, INS, 0.8, 9.41, 0.8)
    for fx in (P["fsr_heel_xy_assumed"][0], P["fsr_ball_xy_assumed"][0]):
        ax.plot([fx - FSR_D / 2, fx + FSR_D / 2], [z_foot(fx) - 0.6] * 2, color=FSRC, lw=3.2, zorder=9.7, solid_capstyle="butt")
    jx0 = SPLIT_X - T["junction_cavity_assumed"][0] / 2 - 2
    jl, jh = T["junction_cavity_assumed"]
    jz = (z_bottom(SPLIT_X) + arch_lift(SPLIT_X) + z_foot(SPLIT_X)) / 2
    junction = affinity.scale(Point(jx0 + jl / 2, jz).buffer(1, 48), jl / 2, jh / 2)
    junction = unary_union([junction, Point(jx0 + 4, jz + 0.6).buffer(jh * 0.45), Point(jx0 + jl - 5, jz - 0.4).buffer(jh * 0.42)])
    fill(ax, junction, TUBE, z=9.55, alpha=0.45); stroke(ax, junction.exterior, TUBE, 1.0, 9.56)
    d = T["wire_tube_id_assumed"]; zt = lambda x: z_foot(x) - 3
    hx = P["fsr_heel_xy_assumed"][0] + FSR_D / 2; bx = P["fsr_ball_xy_assumed"][0] - FSR_D / 2
    tube(ax, [(hx, zt(hx))] + [(x, zt(x)) for x in np.linspace(hx + 10, jx0 - 4, 8)] + [(jx0 + 2, jz)], d)
    tube(ax, [(bx, zt(bx))] + [(x, zt(x)) for x in np.linspace(bx - 10, jx0 + jl + 4, 8)] + [(jx0 + jl - 2, jz)], d)
    tof = (TOF_X, z_bottom(TOF_X) + arch_lift(TOF_X) + 1.5)
    ax.add_patch(Circle(tof, 2.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=9.8))
    tube(ax, [tof, (jx0 + jl - 4, jz)], 2.5)
    # toe-touch wire: open port on T2's crest, tube back to the junction (fabric is applied by Cassius, outside)
    t2 = [r for r in T["side_big"] if r[0].startswith("T2")][0]
    port = (t2[1] - 2, t2[2] + t2[4] * 0.45)
    ax.add_patch(Circle(port, 1.6, fc=BG, ec=WIRE, lw=1.0, zorder=9.85))
    tube(ax, [port, (port[0] - 6, z_foot(port[0] - 6) - 1)] + [(x, zt(x) - 1.5) for x in np.linspace(port[0] - 16, jx0 + jl + 6, 10)] + [(jx0 + jl, jz + 1)], 2.5, c=WIRE)
    # medial tube (hidden side, dashed): junction -> up the medial wall -> into the pod tail
    toe_end = (pod_in.bounds[2] + 1, pod_in.bounds[1] + 5)
    ex = toe_end[0] + 14
    mt = LineString([(jx0 + jl / 2, jz + 1), (jx0 + jl / 2 + 6, z_foot(jx0 + jl / 2 + 6) + 4)] +
                    [(x, z_foot(x) + 4 + (z_tongue(x) - z_foot(x) - 4) * smooth((x - (jx0 + jl / 2 + 6)) / (ex - jx0 - jl / 2 - 6)) - 3) for x in np.linspace(jx0 + jl / 2 + 10, ex, 10)] + [toe_end])
    fill(ax, mt.buffer(T["medial_tube_id_assumed"] / 2, cap_style=1), TUBE, z=9.5, alpha=0.18)
    stroke(ax, mt, TUBE, 1.0, 9.51)
    ax.plot(*np.array(mt.coords).T, color=TUBE, lw=1.0, ls=(0, (2, 2)), zorder=9.52)
    fill(ax, pod_in, "none", "#2c3e50", 0.9, z=9.6); stroke(ax, pod_in.exterior, "#2c3e50", 0.9, 9.6)
    fill(ax, bb, "#27ae60", z=9.65, alpha=0.55); stroke(ax, bb.exterior, "#1e8449", 0.9, 9.66)
    XL, XW, XH = PJ["electronics"]["xiao_esp32c6"]; ML, MW = PJ["electronics"]["mpu6050_gy521"]
    cx = T["pod_center_x_assumed"]; bbx = cx - BB_L / 2
    base = pod_in.bounds[1]  # approx (tilt is small); exact placement below uses the same rotation
    def onbb(x0, length, z0, h):
        r = Polygon([(x0, z0), (x0 + length, z0), (x0 + length, z0 + h), (x0, z0 + h)])
        return affinity.rotate(r, tilt, origin=(cx, POD_BASE[0]))
    zb = POD_BASE[0] + WALL + BB_H
    xiao = onbb(bbx + 1, XL, zb, XH); mpu = onbb(bbx + BB_L - ML - 1, ML, zb + 6, 3)
    fill(ax, xiao, "#2980b9", z=9.67, alpha=0.6); stroke(ax, xiao.exterior, "#1f618d", 0.8, 9.68)
    fill(ax, mpu, "#16a085", z=9.67, alpha=0.6); stroke(ax, mpu.exterior, "#117864", 0.8, 9.68)
    usb = onbb(cx - PIN_L / 2 - 13.5, 3, POD_BASE[0] + WALL + PIN_H / 2 - 3.5, 7)
    fill(ax, usb, "#1b1c1d", z=9.69)
    COUNTS["pod_holds_xiao_mpu"] = bool(pod_in.buffer(0.01).contains(xiao) and pod_in.buffer(0.01).contains(mpu))

def side_view(ax, mirror=True, xray=False):
    ax.set_facecolor(BG)
    ux = np.linspace(4, L, 260)
    up_top = [(x, z_tongue(x) + U["collar_h"] * (1 - smooth((x - 6) / 48)) * smooth((x - 4) / 14)) for x in ux]   # collar rolls down into H3, no cut edge
    upper = Polygon([(x, z_foot(x)) for x in ux[::-1]] + up_top).buffer(9, 48).buffer(-9, 48)
    upper = upper.difference(body.buffer(-1))
    fill(ax, upper, "#c9cdd1", "#9a9b98", 0.8, z=0.5)
    pod, pod_in, bb, pod_tilt = pod_side()
    for gx in np.arange(10, L, 4.5):                                             # fine even perforation
        for gz in np.arange(z_foot(gx) + 5, 120, 4.5):
            pt = Point(gx + (2.25 if int(gz / 4.5) % 2 else 0), gz)
            if upper.buffer(-3).contains(pt) and not pod.buffer(3).contains(pt):
                ax.add_patch(Circle((pt.x, pt.y), 0.65, fc="#a7a8a5", ec="none", zorder=0.55))
    bw = T["strap_band_w_assumed"]
    for (rx, rz, ex) in T["straps"]:
        ez = z_tongue(ex) - 2
        band = LineString([(rx, rz), ((rx + ex) / 2, (rz + ez) / 2 + 4), (ex, ez)]).buffer(bw / 2, cap_style=1).difference(body.buffer(-2))
        fill(ax, band, M90, "none", 0, z=0.7)
        stroke(ax, band.exterior, "#a4a5a2", 0.5, 0.71)
    fill(ax, pod, M90, "#6d6e6c", 0.9, z=0.8)

    big, fil = side_geometry()
    whole = unary_union([body] + big + fil)
    fill(ax, affinity.translate(whole, 0.5, -1.0), OCC, z=0.9, alpha=0.3)        # floor shadow
    fill(ax, whole, BODY, z=0.95)
    fill(ax, body, BODY, z=1.0)
    # rolled bead along the top edge: a light band just under the edge
    top_line = LineString([(x, z_top(x) - 1.3) for x in np.linspace(14, L - 14, 220)])
    stroke(ax, top_line.intersection(body.buffer(-0.8)), "#fbfaf7", 2.2, 1.05)
    stroke(ax, LineString([(x, z_top(x) - 3.0) for x in np.linspace(14, L - 14, 220)]).intersection(body.buffer(-2)), SHADE, 1.0, 1.05)
    # side scoop above the arch: concave, darkest at its deepest, with a rolled rim
    fill(ax, scoop, "#cdcac2", z=1.06)
    fill(ax, scoop.buffer(-2.2), "#bdbab1", z=1.061)
    fill(ax, scoop.buffer(-4.5), "#aeaba2", z=1.062)
    stroke(ax, scoop.exterior, "#fbfaf7", 1.6, 1.063)
    # arch: bead thicker at the ceiling, then the shadow inside the arch
    ax_ = np.linspace(ARCH[0] + 2, ARCH[1] - 2, 180)
    lo = [(x, z_bottom(x) + arch_lift(x)) for x in ax_]
    hi = [(x, z_bottom(x) + arch_lift(x) + 1.0 + 2.4 * arch_lift(x) / CLEAR) for x in ax_[::-1]]
    fill(ax, Polygon(lo + hi).intersection(body), SHADE, z=1.08)
    stroke(ax, LineString([(x, z_bottom(x) + arch_lift(x) + 0.6) for x in ax_]).intersection(body), "#fbfaf7", 1.2, 1.09)
    scales_u = unary_union(big + fil).buffer(1.0)
    shown = 0
    for (cx, cz, a, b, t) in T["side_cells"]:
        e = affinity.rotate(affinity.scale(Point(cx, cz).buffer(1, 32), a / 2, b / 2), t)
        if body.buffer(-1.5).contains(e) and not e.intersects(scales_u) and not e.intersects(scoop.buffer(1)):
            shown += 1
            fill(ax, e, "#b3b0a8", z=1.07)
            stroke(ax, LineString(np.array(e.exterior.coords)[: len(e.exterior.coords) // 2]), "#fbfaf7", 0.5, 1.071)
    COUNTS["cells_visible_side"] = shown

    ax.plot([SPLIT_X, SPLIT_X], [z_bottom(SPLIT_X) + arch_lift(SPLIT_X), z_foot(SPLIT_X)], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=1.35)
    for k, s in enumerate(T["side_fill"]):
        relief_scale(ax, *s[1:6], 1.5 + k * 0.05, host=body)
    for k, s in enumerate(T["side_big"]):                                       # toe -> heel: tails tuck under the next head
        relief_scale(ax, *s[1:6], 2 + k * 0.5, host=body)
    stroke(ax, whole.exterior, LINE, 1.3, 9)                                     # ONE outline: body and scales are one thing
    if xray:
        internals_side(ax, pod_in, bb, pod_tilt)
    else:
        ax.add_patch(Circle((TOF_X, z_bottom(TOF_X) + arch_lift(TOF_X) + 1.5), 2.2, fc="#ffcc33", ec=LINE, lw=0.6, zorder=9.8))
    ax.plot(ux, [z_foot(x) for x in ux], color="#e05a3a", lw=0.9, ls="--", zorder=9.5, alpha=0.75)
    ax.plot([-20, L + 20], [0, 0], color="#555", lw=0.8, zorder=0.2)
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-8, 112)
    if mirror: ax.invert_xaxis()
    ax.axis("off")
    return whole

def edge_point(poly, x, side):
    b = poly.exterior
    cut = LineString([(x, 0), (x, side * 120)]).intersection(b)
    p = max(list(getattr(cut, "geoms", [cut])), key=lambda q: abs(q.y))
    d = b.project(p); a, c = b.interpolate(d - 2), b.interpolate(d + 2)
    tan = np.array([c.x - a.x, c.y - a.y]); tan /= np.linalg.norm(tan)
    if tan[0] > 0: tan = -tan
    return np.array([p.x, p.y]), tan, np.array([0, -side])

def plan_place(sole, at, side, w):
    if at == "heel":
        return np.array([sole.bounds[0] + w * 0.75, 0.0]), 0.0     # heel tip: tail points back to the heel like every scale (Cassius)
    if at == "toe":
        return np.array([sole.bounds[2] - w * 0.45, 0.0]), 0.0     # toe tip: head forward, tail back toward the heel
    p, tan, nrm = edge_point(sole, at, side)
    head = p + nrm * w * 0.30                                   # head stays within ~2 mm of the edge: a bulge of the body, not a tab
    td = tan * 0.8 + nrm * 0.2; td /= np.linalg.norm(td)
    return head, np.degrees(np.arctan2(-td[1], -td[0]))

def top_view(ax):
    ax.set_facecolor(BG)
    foot = Polygon(OL["points"]); sole = foot.buffer(BULGE, 64)
    pin = T["waist_pinch_assumed"]; wmid = (ARCH[0] + ARCH[1]) / 2; whalf = (ARCH[1] - ARCH[0]) / 2
    def pinch(x, y):
        k = np.exp(-((x - wmid) / (whalf * 0.75)) ** 2)
        return x, y - np.sign(y) * pin * k
    sole = Polygon([pinch(x, y) for x, y in np.array(sole.exterior.coords)])
    sole = sole.union(foot.buffer(1.0)).buffer(2).buffer(-2)
    placed = []
    for side, rows in ((-1, T["plan_lat"]), (1, T["plan_med"])):
        for (_, at, w, ln) in rows:
            h, ang = plan_place(sole, at, side, w)
            placed.append((h, ln, w, ang))
    scales = [teardrop(h[0], h[1], ln, w, ang).intersection(unary_union([sole.buffer(1.0), Point(h[0], h[1]).buffer(w * 0.62)])) for (h, ln, w, ang) in placed]
    whole = unary_union([sole] + scales)
    fill(ax, affinity.translate(whole, 0.5, -1.0), OCC, z=0.9, alpha=0.3)
    fill(ax, whole, BODY, z=0.95)
    arch = sole.intersection(Polygon([(ARCH[0], -90), (ARCH[1], -90), (ARCH[1], 90), (ARCH[0], 90)])).buffer(-BULGE - 4).buffer(4)
    ax.add_patch(MPoly(np.array(arch.exterior.coords), fill=False, ec="#26282a", lw=1, ls="--", zorder=1.3))
    order = sorted(range(len(placed)), key=lambda i: -placed[i][0][0])        # toe -> heel
    for k, i in enumerate(order):
        h, ln, w, ang = placed[i]
        relief_scale(ax, h[0], h[1], ln, w, ang, 2 + k * 0.2, light=(-0.45, 0.9), host=sole)
    stroke(ax, whole.exterior, LINE, 1.2, 9)
    fill(ax, foot, "none", "#e05a3a", 0.9, z=9.2)
    for (fx, fy) in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        ax.add_patch(Circle((fx, fy), FSR_D / 2, fc="none", ec="#3a7bd5", lw=1.1, zorder=9.3))
    ax.add_patch(Circle((TOF_X, 0), 3.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=9.8))
    ax.plot([SPLIT_X, SPLIT_X], [-58, 58], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=9.3)
    # pod and breadboard in plan (they sit on the tongue, above the foot)
    cx = T["pod_center_x_assumed"]
    pin_r = Polygon([(cx - PIN_L / 2, -PIN_W / 2), (cx + PIN_L / 2, -PIN_W / 2), (cx + PIN_L / 2, PIN_W / 2), (cx - PIN_L / 2, PIN_W / 2)])
    pod_p = pin_r.buffer(WALL + 2, 48).buffer(-2, 48)
    fill(ax, pod_p, M90, "#6d6e6c", 0.9, z=9.45, alpha=0.55)
    stroke(ax, pin_r.exterior, "#2c3e50", 0.9, 9.6)
    bbp = Polygon([(cx - BB_L / 2, -BB_W / 2), (cx + BB_L / 2, -BB_W / 2), (cx + BB_L / 2, BB_W / 2), (cx - BB_L / 2, BB_W / 2)])
    fill(ax, bbp, "#27ae60", z=9.62, alpha=0.5); stroke(ax, bbp.exterior, "#1e8449", 0.9, 9.63)
    COUNTS["plan_pod_holds_breadboard"] = bool(pin_r.buffer(0.01).contains(bbp))
    XL, XW, XH = PJ["electronics"]["xiao_esp32c6"]; ML, MW = PJ["electronics"]["mpu6050_gy521"]
    xr = Polygon([(cx - BB_L / 2 + 1, -XW / 2), (cx - BB_L / 2 + 1 + XL, -XW / 2), (cx - BB_L / 2 + 1 + XL, XW / 2), (cx - BB_L / 2 + 1, XW / 2)])
    mr = Polygon([(cx + BB_L / 2 - 1 - ML, -MW / 2), (cx + BB_L / 2 - 1, -MW / 2), (cx + BB_L / 2 - 1, MW / 2), (cx + BB_L / 2 - 1 - ML, MW / 2)])
    fill(ax, xr, "#2980b9", z=9.64, alpha=0.6); fill(ax, mr, "#16a085", z=9.64, alpha=0.6)
    ux0 = cx - PIN_L / 2 - WALL - 0.5
    fill(ax, Polygon([(ux0 - 1, -6.5), (ux0 + WALL + 1, -6.5), (ux0 + WALL + 1, 6.5), (ux0 - 1, 6.5)]), "#1b1c1d", z=9.66)
    COUNTS["plan_pod_holds_xiao_mpu"] = bool(pin_r.buffer(0.01).contains(xr) and pin_r.buffer(0.01).contains(mr))
    # tubes in plan: FSR tails -> junction in the arch roof -> medial tube up to the pod
    jl, jh = T["junction_cavity_assumed"]; jx = SPLIT_X - 2
    junction = affinity.scale(Point(jx, 6).buffer(1, 48), jl / 2, 7)
    fill(ax, junction, TUBE, z=9.55, alpha=0.45); stroke(ax, junction.exterior, TUBE, 1.0, 9.56)
    hf, bf = P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]
    d4 = T["wire_tube_id_assumed"]
    tube(ax, [(hf[0] + FSR_D / 2, hf[1]), (jx - jl / 2 + 1, 4)], d4)
    tube(ax, [(bf[0] - FSR_D / 2, bf[1] - 2), (jx + jl / 2 - 1, 4)], d4)
    tube(ax, [(L - 22, -8), (200, -10), (jx + jl / 2 - 2, 1)], 2.5, c=WIRE)
    tube(ax, [(TOF_X, 0), (jx + 8, 3)], 2.5)
    med_edge = max([q.y for q in [sole.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, 1200)] if abs(q.x - jx) < 3 and q.y > 0])
    tube(ax, [(jx, 12), (jx + 3, med_edge - 4), (cx + PIN_L / 2 + 12, PIN_W / 2 + 6), (cx + PIN_L / 2 + 6, PIN_W / 2 - 8)], T["medial_tube_id_assumed"])
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-75, 75); ax.invert_xaxis(); ax.axis("off")

def label(fig, x, y, t, s=10, c="#f0f0f0", w="normal"):
    fig.text(x, y, t, fontsize=s, color=c, weight=w, family="DejaVu Sans")

W_IN = 15.0; MM = W_IN / (L + 44)                      # inches per mm, shared by all three views
SIDE_H, TOP_H = 120 * MM, 150 * MM
FIG_W = 16.0; GAP = 0.45; HEAD = 2.2
FIG_H = HEAD + 2 * SIDE_H + TOP_H + 3 * GAP + 0.3
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=150, facecolor=BG)
y_top = 0.3 / FIG_H
ax2 = fig.add_axes([0.5 / FIG_W, y_top, W_IN / FIG_W, TOP_H / FIG_H]); top_view(ax2)
y_x = (0.3 + TOP_H + GAP) / FIG_H
ax3 = fig.add_axes([0.5 / FIG_W, y_x, W_IN / FIG_W, SIDE_H / FIG_H]); side_view(ax3, xray=True)
y_s = (0.3 + TOP_H + SIDE_H + 2 * GAP) / FIG_H
ax1 = fig.add_axes([0.5 / FIG_W, y_s, W_IN / FIG_W, SIDE_H / FIG_H]); side_view(ax1)
yt = 1 - 0.35 / FIG_H
label(fig, 0.03, yt, "TALON silhouette v4 (2D draft, for approval before 3D)", 16, w="bold")
label(fig, 0.03, yt - 0.28 / FIG_H, f"1 exterior side (lateral, toe left as in the F3 photo)   2 X-ray side: parts and wiring   3 top view with parts.  All drawn at {1/MM:.1f} mm per inch (checked in code).", 10)
label(fig, 0.03, yt - 0.50 / FIG_H, "Footbed (red dash): 30 heel / 20 forefoot (approved), toe spring 15 (assumed). Red dash vertical = arch split.", 9)
items = [(BODY, "95A: whole sole incl. talons"), (M90, "90A: upper, tongue, straps, pod shell"), (INS, "90A insert (hides the FSRs)"),
         (FSRC, "FSR pads"), ("#ffcc33", "ToF in the arch ceiling (~14 mm up, assumed)"), (TUBE, "printed wire tubes + junction cavity at the bridge"),
         (WIRE, "toe-touch wire port + tube (fabric applied outside by Cassius)"), ("#27ae60", f"breadboard {BB_L:g}x{BB_W:g}x{BB_H:g}; pod inside {PIN_L}x{PIN_W}x{PIN_H}"),
         ("#2980b9", "XIAO ESP32-C6, heel end; USB-C opening (black) in the pod tail"), ("#16a085", "MPU-6050 on right-angle header (flat)")]
for i, (c, t) in enumerate(items):
    xx = 0.03 + (i % 3) * 0.32; yy = yt - (0.85 + 0.25 * (i // 3)) / FIG_H
    fig.patches.append(plt.Rectangle((xx, yy - 0.002), 0.010, 0.007, transform=fig.transFigure, fc=c, ec="#333", lw=0.5))
    label(fig, xx + 0.014, yy - 0.001, t, 8.5)
label(fig, 0.03, (0.3 + TOP_H + 0.05) / FIG_H, f"3  Top: lateral at the bottom. Red = scaled foot (v7c insole x{P['last_scale']}). Waist pinched {T['waist_pinch_assumed']} mm (assumed). Medial tube runs bridge -> along the tongue edge -> pod toe end.", 9)
label(fig, 0.03, (0.3 + TOP_H + GAP + SIDE_H + 0.05) / FIG_H, "2  X-ray: medial tube is on the hidden (inner) side.", 9)
fig.savefig(os.path.join(OUT, "talon_silhouette_v4.png"), facecolor=BG); plt.close(fig)
COUNTS["mm_per_inch_side_xray_top"] = [round((L + 44) / (a.get_window_extent().width / fig.dpi), 2) for a in (ax1, ax3, ax2)]
COUNTS["aspect_equal_all"] = all(a.get_aspect() == 1.0 for a in (ax1, ax3, ax2))

f3 = plt.imread(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png"))
fig = plt.figure(figsize=(18, 6.5), dpi=150, facecolor=BG)
a = fig.add_axes([0.01, 0.06, 0.40, 0.84]); a.imshow(f3); a.axis("off")
b = fig.add_axes([0.43, 0.06, 0.56, 0.84]); side_view(b)
label(fig, 0.01, 0.93, "F3 (3/4 photo)", 13, w="bold")
label(fig, 0.43, 0.93, "TALON v4 (flat side elevation): toe left in both; orientation matched, not camera angle", 13, w="bold")
fig.savefig(os.path.join(OUT, "talon_vs_F3_v4.png"), facecolor=BG); plt.close(fig)

with open(os.path.join(OUT, "talon_silhouette_v4_scales.txt"), "w") as f:
    f.write("TALON v4 authored scales, side view, lateral (from params.json shoe.talon).\n")
    f.write("name | head x, z (mm) | length x width (mm) | tilt (deg, + = tail down) | job\n")
    for s in T["side_big"] + T["side_fill"]:
        f.write(f"{s[0]:16s} | {s[1]}, {s[2]} | {s[3]} x {s[4]} | {s[5]} | {s[6]}\n")
    f.write("\nTop view, lateral (width x length mm): " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in T["plan_lat"]))
    f.write("\nTop view, medial (width x length mm):  " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in T["plan_med"]) + "\n")
    f.write(f"\nChecks (computed, not claimed): {json.dumps(COUNTS)}\n")
    f.write(f"Arch clearance {CLEAR} mm; footbed above it ~{z_foot(TOF_X):.1f} mm, so the roof over the arch is ~{z_foot(TOF_X) - CLEAR:.1f} mm (before the 4 mm insert).\n")
print("wrote v4; roof over arch:", round(z_foot(TOF_X) - CLEAR, 1), "mm; checks:", COUNTS)
