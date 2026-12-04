"""TALON 2D silhouette v3: side elevation (lateral) + top view, right shoe, men's 9.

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
Writes renders/talon/talon_silhouette_v3.png, talon_vs_F3_v3.png, talon_silhouette_v3_scales.txt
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

def side_view(ax, mirror=True):
    ax.set_facecolor(BG)
    ux = np.linspace(4, L, 260)
    up_top = [(x, z_tongue(x) + U["collar_h"] * (1 - smooth((x - 6) / 48)) * smooth((x - 4) / 14)) for x in ux]   # collar rolls down into H3, no cut edge
    upper = Polygon([(x, z_foot(x)) for x in ux[::-1]] + up_top).buffer(9, 48).buffer(-9, 48)
    upper = upper.difference(body.buffer(-1))
    fill(ax, upper, "#c6c7c4", "#9a9b98", 0.8, z=0.5)
    px, plen, ph, ptilt = T["pod_side"]
    span = np.linspace(px - plen, px, 20)
    pod_z = float(np.mean([z_tongue(x) for x in span])) - ph * 0.12          # underside sits on the tongue
    pod = teardrop(px, pod_z, plen, ph, ptilt)
    for gx in np.arange(10, L, 4.5):                                             # fine even perforation
        for gz in np.arange(z_foot(gx) + 5, 120, 4.5):
            pt = Point(gx + (2.25 if int(gz / 4.5) % 2 else 0), gz)
            if upper.buffer(-3).contains(pt) and not pod.buffer(3).contains(pt):
                ax.add_patch(Circle((pt.x, pt.y), 0.65, fc="#a7a8a5", ec="none", zorder=0.55))
    bw = T["strap_band_w_assumed"]
    for (rx, rz, ex) in T["straps"]:
        ez = z_tongue(ex) - 2
        band = LineString([(rx, rz), ((rx + ex) / 2, (rz + ez) / 2 + 4), (ex, ez)]).buffer(bw / 2, cap_style=1).difference(body.buffer(-2))
        fill(ax, band, "#e2e1dc", "none", 0, z=0.7)
        stroke(ax, band.exterior, "#a4a5a2", 0.5, 0.71)
    fill(ax, pod, WHITE, "#6d6e6c", 0.9, z=0.8)
    stroke(ax, pod.buffer(-ph * 0.14).exterior.intersection(affinity.translate(pod, -3, 5).difference(pod.buffer(-ph * 0.3))), "#ffffff", 2.2, 0.82)

    big, fil = side_geometry()
    whole = unary_union([body] + big + fil)
    fill(ax, affinity.translate(whole, 0.5, -1.0), OCC, z=0.9, alpha=0.3)        # floor shadow
    fill(ax, whole, BODY, z=0.95)
    fill(ax, body, BODY, z=1.0)
    # rolled bead along the top edge: a light band just under the edge
    top_line = LineString([(x, z_top(x) - 1.3) for x in np.linspace(14, L - 14, 220)])
    stroke(ax, top_line.intersection(body.buffer(-0.8)), "#fbfaf7", 2.2, 1.05)
    stroke(ax, LineString([(x, z_top(x) - 3.0) for x in np.linspace(14, L - 14, 220)]).intersection(body.buffer(-2)), SHADE, 1.0, 1.05)
    # arch: bead thicker at the ceiling, then the shadow inside the arch
    ax_ = np.linspace(ARCH[0] + 2, ARCH[1] - 2, 180)
    lo = [(x, z_bottom(x) + arch_lift(x)) for x in ax_]
    hi = [(x, z_bottom(x) + arch_lift(x) + 1.0 + 2.4 * arch_lift(x) / CLEAR) for x in ax_[::-1]]
    fill(ax, Polygon(lo + hi).intersection(body), SHADE, z=1.08)
    stroke(ax, LineString([(x, z_bottom(x) + arch_lift(x) + 0.6) for x in ax_]).intersection(body), "#fbfaf7", 1.2, 1.09)
    for (cx, cz, a, b, t) in T["side_cells"]:
        e = affinity.rotate(affinity.scale(Point(cx, cz).buffer(1, 32), a / 2, b / 2), t)
        if body.buffer(-1.5).contains(e):
            fill(ax, e, "#b3b0a8", z=1.07)
            stroke(ax, LineString(np.array(e.exterior.coords)[: len(e.exterior.coords) // 2]), "#fbfaf7", 0.5, 1.071)
    ax.add_patch(Circle((TOF_X, z_bottom(TOF_X) + arch_lift(TOF_X) + 1.5), 2.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=1.4))
    ax.plot([SPLIT_X, SPLIT_X], [z_bottom(SPLIT_X) + arch_lift(SPLIT_X), z_foot(SPLIT_X)], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=1.35)
    for k, s in enumerate(T["side_fill"]):
        relief_scale(ax, *s[1:6], 1.5 + k * 0.05, host=body)
    for k, s in enumerate(T["side_big"]):                                       # toe -> heel: tails tuck under the next head
        relief_scale(ax, *s[1:6], 2 + k * 0.5, host=body)
    stroke(ax, whole.exterior, LINE, 1.3, 9)                                     # ONE outline: body and scales are one thing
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
        return np.array([sole.bounds[0] + w * 0.45, 0.0]), 180.0   # heel spur: head out at the back, tail tucked inward
    if at == "toe":
        return np.array([sole.bounds[2] - w * 0.45, 0.0]), 0.0     # toe tip: head forward, tail back toward the heel
    p, tan, nrm = edge_point(sole, at, side)
    head = p + nrm * w * 0.30                                   # head stays within ~2 mm of the edge: a bulge of the body, not a tab
    td = tan * 0.8 + nrm * 0.2; td /= np.linalg.norm(td)
    return head, np.degrees(np.arctan2(-td[1], -td[0]))

def top_view(ax):
    ax.set_facecolor(BG)
    foot = Polygon(OL["points"]); sole = foot.buffer(BULGE, 64)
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
    ax.add_patch(Circle((TOF_X, 0), 3.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=9.3))
    ax.plot([SPLIT_X, SPLIT_X], [-58, 58], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=9.3)
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-75, 75); ax.invert_xaxis(); ax.axis("off")

def label(fig, x, y, t, s=10, c="#f0f0f0", w="normal"):
    fig.text(x, y, t, fontsize=s, color=c, weight=w, family="DejaVu Sans")

fig = plt.figure(figsize=(16, 12), dpi=170, facecolor=BG)
ax1 = fig.add_axes([0.03, 0.46, 0.94, 0.45]); side_view(ax1)
ax2 = fig.add_axes([0.03, 0.03, 0.94, 0.38]); top_view(ax2)
label(fig, 0.03, 0.955, "TALON silhouette v3 (2D draft, for approval before 3D)", 16, w="bold")
label(fig, 0.03, 0.93, "Side: lateral, right shoe, toe left as in the F3 photo. Both views at the same scale.", 10)
label(fig, 0.03, 0.91, f"Red dash curve = footbed: 30 heel / 20 forefoot (approved), toe spring 15 (assumed). Red dash vertical = arch split. Yellow = ToF in the arch ceiling, ~{CLEAR + 1.5:.0f} mm above floor (assumed).", 9)
label(fig, 0.03, 0.42, f"Top: lateral at the bottom. Red = scaled foot (v7c insole x{P['last_scale']}). Body = +{BULGE:g} mm bulge. Blue = FSR pads. Black dash = open arch ({ARCH[0]}-{ARCH[1]} mm, assumed).", 9)
fig.savefig(os.path.join(OUT, "talon_silhouette_v3.png"), facecolor=BG); plt.close(fig)

f3 = plt.imread(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png"))
fig = plt.figure(figsize=(18, 6.5), dpi=150, facecolor=BG)
a = fig.add_axes([0.01, 0.06, 0.40, 0.84]); a.imshow(f3); a.axis("off")
b = fig.add_axes([0.43, 0.06, 0.56, 0.84]); side_view(b)
label(fig, 0.01, 0.93, "F3 (3/4 photo)", 13, w="bold")
label(fig, 0.43, 0.93, "TALON v3 (flat side elevation): toe left in both; orientation matched, not camera angle", 13, w="bold")
fig.savefig(os.path.join(OUT, "talon_vs_F3_v3.png"), facecolor=BG); plt.close(fig)

with open(os.path.join(OUT, "talon_silhouette_v3_scales.txt"), "w") as f:
    f.write("TALON v3 authored scales, side view, lateral (from params.json shoe.talon).\n")
    f.write("name | head x, z (mm) | length x width (mm) | tilt (deg, + = tail down) | job\n")
    for s in T["side_big"] + T["side_fill"]:
        f.write(f"{s[0]:16s} | {s[1]}, {s[2]} | {s[3]} x {s[4]} | {s[5]} | {s[6]}\n")
    f.write("\nTop view, lateral (width x length mm): " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in T["plan_lat"]))
    f.write("\nTop view, medial (width x length mm):  " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in T["plan_med"]) + "\n")
    f.write(f"\nPod outer (side): {T['pod_side'][1]} x {T['pod_side'][2]} mm, from pod_inside {P['pod_inside']} + walls.\n")
    f.write(f"Arch clearance {CLEAR} mm; footbed above it ~{z_foot(TOF_X):.1f} mm, so the roof over the arch is ~{z_foot(TOF_X) - CLEAR:.1f} mm (before the 4 mm insert).\n")
print("wrote v3; roof over arch at ToF x:", round(z_foot(TOF_X) - CLEAR, 1), "mm")
