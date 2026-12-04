"""TALON 2D silhouette v2: side elevation (lateral) + top view, right shoe, men's 9.

v1 failed review (design-critic 2/5, antislop FAIL, good-quality FAIL). v2 changes:
  - pointed teardrops (tail radius 0.12 w) that grow out of the body: no outline or shadow on the tail
  - shingled: each scale's tail tucks under its heel-side neighbour's head (drawn toe -> heel)
  - heel talon wraps round the heel curve (H1->H3), top ~45 mm; toe crown lies back over the toe
  - open arch bridge instead of a slotted window (Cassius); bead thicker at the ceiling
  - ~10 big scales + small filler scales near the arch (Cassius); medial list authored separately
  - pod <= T1 size, lying on the tongue; straps are flat 8 mm bands from R2 and M1
  - shadow depth and crest width follow scale size (no constant borders)
Every scale is authored below: no formula stamping. Numbers: params.json -> shoe.talon.

Sign convention for tilt: + = tail DOWN (head up), - = tail UP.
Writes renders/talon/talon_silhouette_v2.png, talon_vs_F3_v2.png, talon_silhouette_v2_scales.txt
Run: python3 scripts/talon_silhouette_v2.py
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
BULGE = T["bulge"]; ARCH = T["arch_x_assumed"]; CLEAR = T["arch_clear_assumed"]
SPLIT_X, TOF_X = T["split_x_assumed"], T["tof_x_assumed"]

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def arch_lift(x):                      # open arch bridge: underside rises to CLEAR between heel and ball
    return CLEAR * smooth((x - ARCH[0]) / 30) * (1 - smooth((x - (ARCH[1] - 30)) / 30))

def z_bottom(x):
    return 8 * (1 - smooth(x / 35)) ** 1.6 + SPRING * smooth((x - 195) / (L + 6 - 195)) ** 1.4

def z_foot(x):
    return H_HEEL - (H_HEEL - H_FORE) * smooth((x - 55) / 120) + SPRING * smooth((x - 195) / (L - 195)) ** 1.4

def z_top(x):
    return z_foot(x) + 3 + T["heel_climb_assumed"] * (1 - smooth((x - 4) / 62)) + T["toe_climb_assumed"] * smooth((x - 228) / 36)

xs = np.linspace(8, L - 8, 500)
body = Polygon([(x, z_top(x) - 8) for x in xs] + [(x, z_bottom(x) + arch_lift(x) + 8) for x in xs[::-1]]).buffer(8, 64)

# ---------- one species: the pointed teardrop ----------
def teardrop(x, z, length, width, ang):
    head = Point(0, 0).buffer(width / 2, 64)
    tail = Point(-(length - width / 2 - width * 0.12), 0).buffer(width * 0.12, 24)
    td = unary_union([head, tail]).convex_hull
    return affinity.translate(affinity.rotate(td, ang, origin=(0, 0)), x, z)

# ---- side view, lateral. name, x, z, length, width, tilt, job ----
BIG = [
    ("T2 toe crown",  250, 42, 30, 20, -14, "lies back over the toe cap; touch stripe on its crest"),
    ("T1 toe tip",    262, 28, 46, 31, -16, "toe talon tip, biggest at the front"),
    ("B2 forefoot",   238, 17, 36, 23, -9,  "forefoot tread, rising with toe spring"),
    ("B1 ball",       212, 12, 38, 25, -3,  "ball tread; FSR ball pad above"),
    ("M1 strap root", 186, 10, 26, 16, 0,   "last scale before the arch; front strap root"),
    ("R2 strap root",  86, 10, 30, 19, 0,   "first scale behind the arch; rear strap root"),
    ("R1 rear",        58, 12, 42, 27, 2,   "rear tread"),
    ("H1 heel tip",    26, 15, 46, 32, -8,   "heel strike spur; FSR heel pad above"),
    ("H2 heel wrap",   14, 30, 36, 24, -20, "wraps up the heel curve"),
    ("H3 heel crown",  12, 40, 26, 17, -30, "top of the talon, closes on the collar"),
]
FILL = [   # small fillers: only near the arch, flat and quiet, shrinking toward it
    ("f1",  74, 25, 18, 11, -2, "skin between R1 and R2"),
    ("f2", 102, 25, 14, 9, 0, "arch rim, rear"),
    ("f3", 116, 26, 11, 7, 0, "arch rim, fades out"),
    ("f4", 166, 24, 12, 8, 0, "arch rim, front"),
    ("f5", 196, 24, 15, 10, -2, "skin between M1 and B1"),
    ("f6", 224, 28, 16, 10, -6, "skin between B1 and B2"),
]
CELLS = [  # stretched recessed cells: x, z, long, short, tilt. Along the scale direction, shrinking to solid.
    (128, 24, 7, 2.2, 0), (138, 24, 8, 2.4, 0), (149, 24, 7, 2.2, 0), (158, 23.5, 5, 1.8, 0),
    (122, 21, 4, 1.4, 0), (144, 20.5, 5, 1.6, 0), (154, 20.5, 4, 1.4, 0),
    (92, 27, 5, 1.6, 0), (180, 26, 5, 1.6, -2), (208, 27, 5, 1.6, -3),
]

BG = "#8d8f91"; WHITE = "#f4f3ef"; LINE = "#2a2b2d"; DEEP = "#3b3d40"; CREST = "#ffffff"; SHADE = "#d6d4cc"

def fill(ax, geom, fc, ec="none", lw=0, z=1, alpha=1):
    for g in getattr(geom, "geoms", [geom]):
        if g.is_empty or g.geom_type != "Polygon": continue
        ax.add_patch(MPoly(np.array(g.exterior.coords), closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha))
        for h in g.interiors:
            ax.add_patch(MPoly(np.array(h.coords), closed=True, fc=BG, ec=ec, lw=lw, zorder=z + 0.01))

def stroke(ax, line, c, lw, z, alpha=1):
    for g in getattr(line, "geoms", [line]):
        if g.is_empty or g.geom_type != "LineString": continue
        a = np.array(g.coords); ax.plot(a[:, 0], a[:, 1], color=c, lw=lw, zorder=z, alpha=alpha, solid_capstyle="round")

def draw_scale(ax, x, z, ln, w, ang, zo, host=None):
    s = teardrop(x, z, ln, w, ang)
    hx, hz = x, z
    head_zone = Point(hx, hz).buffer(w * 0.5 + ln * 0.28)
    # shadow under the head only, depth follows size (deep relief at the big ones)
    d = 0.08 * w
    fill(ax, affinity.translate(s, d * 0.5, -d).intersection(head_zone).difference(s), DEEP, z=zo, alpha=0.55)
    fill(ax, s, WHITE, z=zo + 0.1)
    # outline the head, and any part of the tail that leaves the body; where the tail lies on the body it merges (no neck)
    edge = s.exterior.intersection(head_zone)
    if host is not None:
        edge = unary_union([edge, s.exterior.difference(host.buffer(-0.8))])
    stroke(ax, edge, LINE, 0.4 + w * 0.035, zo + 0.2)
    # crisp rounded crest: highlight band along the head's upper edge, width follows size
    inner = s.buffer(-0.09 * w)
    crest = affinity.translate(inner, -0.03 * w, 0.05 * w).intersection(head_zone)
    fill(ax, inner.difference(crest).intersection(head_zone), SHADE, z=zo + 0.15)
    fill(ax, crest.intersection(inner), CREST, z=zo + 0.18)
    return s

def side_view(ax, mirror=True):
    ax.set_facecolor(BG)
    ux = np.linspace(0, L, 240)
    up_top = [(x, z_foot(x) + 40 * np.exp(-((x - 168) / 50) ** 2) + 24 * (1 - smooth((x - 6) / 48)) + 6 * smooth((x - 60) / 30) * (1 - smooth((x - 238) / 26))) for x in ux]
    upper = Polygon([(x, z_foot(x)) for x in ux[::-1]] + up_top).buffer(5).buffer(-5)
    fill(ax, upper, "#c3c4c1", "#9a9b98", 0.8, z=0.5)
    # fine even perforation on the upper (quiet, one language)
    pw, pl = T["pod_scale_assumed"]
    pod_args = (188, z_foot(188) + 40 * np.exp(-((188 - 168) / 50) ** 2) + 9, pw, pl, -14)
    pod = teardrop(*pod_args)
    for gx in np.arange(4, L, 5.0):
        for gz in np.arange(z_foot(gx) + 6, 120, 5.0):
            pt = Point(gx + (2.5 if int(gz / 5) % 2 else 0), gz)
            if upper.buffer(-3).contains(pt) and not pod.buffer(3).contains(pt):
                ax.add_patch(Circle((pt.x, pt.y), 0.7, fc="#a9aaa7", ec="none", zorder=0.55))
    # body + its shadow on the floor
    fill(ax, affinity.translate(body, 0.8, -1.2), DEEP, z=0.9, alpha=0.3)
    fill(ax, body, WHITE, LINE, 1.3, z=1.0)
    # rolled bead on the top edge
    stroke(ax, LineString([(x, z_top(x) + 0.0) for x in np.linspace(14, L - 14, 200)]).intersection(body.buffer(-1.6)), SHADE, 2.0, 1.05)
    # arch bead: thicker at the ceiling (3 mm), thinner at the ends (1 mm)
    ax_ = np.linspace(ARCH[0] + 4, ARCH[1] - 4, 160)
    lo = [(x, z_bottom(x) + arch_lift(x)) for x in ax_]
    hi = [(x, z_bottom(x) + arch_lift(x) + 1.0 + 2.2 * arch_lift(x) / CLEAR) for x in ax_[::-1]]
    fill(ax, Polygon(lo + hi).intersection(body), SHADE, z=1.08)
    # cells (recessed, stretched along the scales' direction)
    for (cx, cz, a, b, t) in CELLS:
        e = affinity.rotate(affinity.scale(Point(cx, cz).buffer(1, 24), a / 2, b / 2), t)
        if body.buffer(-2).contains(e):
            fill(ax, e, "#a8a69f", z=1.07)
    # straps: flat 8 mm bands growing from R2 and M1 to the pod
    bw = T["strap_band_w_assumed"]
    for (x0, z0), (x1, z1) in (((86, 22), (174, z_foot(174) + 36)), ((186, 20), (200, z_foot(200) + 33))):
        band = LineString([(x0, z0), ((x0 + x1) / 2, (z0 + z1) / 2 + 3), (x1, z1)]).buffer(bw / 2, cap_style=1)
        fill(ax, band, "#ebeae5", "#8f908d", 0.7, z=0.7)
    # pod: one scale, lying on the tongue
    fill(ax, affinity.translate(pod, 0.8, -1.6), DEEP, z=0.75, alpha=0.4)
    fill(ax, pod, WHITE, LINE, 1.0, z=0.8)
    # ToF in the arch ceiling, split through the arch
    ax.add_patch(Circle((TOF_X, z_bottom(TOF_X) + arch_lift(TOF_X) + 1.5), 2.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=1.4))
    ax.plot([SPLIT_X, SPLIT_X], [z_bottom(SPLIT_X) + arch_lift(SPLIT_X), z_foot(SPLIT_X)], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=1.35)
    # scales: fillers first (behind), then big ones toe -> heel so each tail tucks under the next head
    for k, (_, x, z, ln, w, a, _) in enumerate(FILL):
        draw_scale(ax, x, z, ln, w, a, 1.5 + k * 0.05, body)
    for k, (_, x, z, ln, w, a, _) in enumerate(BIG):
        draw_scale(ax, x, z, ln, w, a, 2 + k * 0.5, body)
    ax.plot(ux, [z_foot(x) for x in ux], color="#e05a3a", lw=0.9, ls="--", zorder=9, alpha=0.75)
    ax.plot([-20, L + 20], [0, 0], color="#555", lw=0.8, zorder=0.2)
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-8, 118)
    if mirror: ax.invert_xaxis()
    ax.axis("off")

# ---- top view: each side authored on its own (x along the edge, width, length) ----
PLAN_LAT = [("toe tip", "toe", 31, 44), ("T1/B2", 248, 26, 38), ("B1", 214, 24, 36), ("M1", 186, 15, 24),
            ("f4", 170, 9, 13), ("f2", 104, 9, 13), ("R2", 86, 18, 28), ("R1", 58, 26, 40), ("H1", 26, 30, 46), ("heel tip", "heel", 30, 42)]
PLAN_MED = [("T1 med", 252, 24, 34), ("B1 med", 222, 22, 32), ("f med", 198, 10, 14),       # medial: quieter, nothing under the arch
            ("R1 med", 62, 20, 30), ("H2 med", 30, 26, 38)]

def edge_point(poly, x, side):
    b = poly.exterior
    cut = LineString([(x, 0), (x, side * 120)]).intersection(b)
    pts = list(getattr(cut, "geoms", [cut]))
    p = max(pts, key=lambda q: abs(q.y))
    d = b.project(p)
    a, c = b.interpolate(d - 2), b.interpolate(d + 2)
    tan = np.array([c.x - a.x, c.y - a.y]); tan /= np.linalg.norm(tan)
    if tan[0] > 0: tan = -tan                     # point toward the heel
    nrm = np.array([0, -side])                    # inward
    return np.array([p.x, p.y]), tan, nrm

def plan_scale(ax, sole, at, side, w, ln, zo):
    if at == "heel":
        head, tail_dir = np.array([sole.bounds[0] + w * 0.32, 0.0]), np.array([1.0, 0])
    elif at == "toe":
        head, tail_dir = np.array([sole.bounds[2] - w * 0.32, 0.0]), np.array([-1.0, 0])
    else:
        p, tan, nrm = edge_point(sole, at, side)
        head = p + nrm * w * 0.18
        tail_dir = tan * 0.75 + nrm * 0.25; tail_dir /= np.linalg.norm(tail_dir)
    ang = np.degrees(np.arctan2(-tail_dir[1], -tail_dir[0]))
    return draw_scale(ax, head[0], head[1], ln, w, ang, zo, sole)

def top_view(ax):
    ax.set_facecolor(BG)
    foot = Polygon(OL["points"]); sole = foot.buffer(BULGE, 64)
    fill(ax, affinity.translate(sole, 0.8, -1.2), DEEP, z=0.9, alpha=0.3)
    fill(ax, sole, WHITE, LINE, 1.2, z=1.0)
    arch = sole.intersection(Polygon([(ARCH[0], -90), (ARCH[1], -90), (ARCH[1], 90), (ARCH[0], 90)])).buffer(-BULGE - 4).buffer(4)
    ax.add_patch(MPoly(np.array(arch.exterior.coords), fill=False, ec="#26282a", lw=1, ls="--", zorder=1.3))
    for k, (_, at, w, ln) in enumerate(PLAN_LAT):
        plan_scale(ax, sole, at, -1, w, ln, 2 + k * 0.3)
    for k, (_, at, w, ln) in enumerate(PLAN_MED):
        plan_scale(ax, sole, at, 1, w, ln, 2 + k * 0.3)
    fill(ax, foot, "none", "#e05a3a", 0.9, z=6)
    for (fx, fy) in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        ax.add_patch(Circle((fx, fy), FSR_D / 2, fc="none", ec="#3a7bd5", lw=1.1, zorder=7))
    ax.add_patch(Circle((TOF_X, 0), 3.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=7))
    ax.plot([SPLIT_X, SPLIT_X], [-58, 58], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=7)
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-75, 75); ax.invert_xaxis(); ax.axis("off")

def label(fig, x, y, t, s=10, c="#f0f0f0", w="normal"):
    fig.text(x, y, t, fontsize=s, color=c, weight=w, family="DejaVu Sans")

fig = plt.figure(figsize=(16, 12), dpi=170, facecolor=BG)
ax1 = fig.add_axes([0.03, 0.46, 0.94, 0.45]); side_view(ax1)
ax2 = fig.add_axes([0.03, 0.03, 0.94, 0.38]); top_view(ax2)
label(fig, 0.03, 0.955, "TALON silhouette v2 (2D draft, for approval before 3D)", 16, w="bold")
label(fig, 0.03, 0.93, "Side: lateral, right shoe, toe left as in the F3 photo. Both views at the same scale.", 10)
label(fig, 0.03, 0.91, "Red dash curve = footbed (30 heel / 20 forefoot, toe spring 15, assumed). Red dash vertical = arch split. Yellow = ToF in the arch ceiling (~17 mm above floor, assumed).", 9)
label(fig, 0.03, 0.42, "Top: lateral at the bottom. Red = scaled foot (v7c x1.06). White = body (+5 mm bulge). Blue = FSR pads. Black dash = open arch (92-176 mm, assumed).", 9)
fig.savefig(os.path.join(OUT, "talon_silhouette_v2.png"), facecolor=BG); plt.close(fig)

f3 = plt.imread(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png"))
fig = plt.figure(figsize=(18, 6.5), dpi=150, facecolor=BG)
a = fig.add_axes([0.01, 0.06, 0.40, 0.84]); a.imshow(f3); a.axis("off")
b = fig.add_axes([0.43, 0.06, 0.56, 0.84]); side_view(b)
label(fig, 0.01, 0.93, "F3 (3/4 photo)", 13, w="bold")
label(fig, 0.43, 0.93, "TALON v2 (flat side elevation): toe left in both; orientation matched, not camera angle", 13, w="bold")
fig.savefig(os.path.join(OUT, "talon_vs_F3_v2.png"), facecolor=BG); plt.close(fig)

with open(os.path.join(OUT, "talon_silhouette_v2_scales.txt"), "w") as f:
    f.write("TALON v2 authored scales (side view, lateral). name | head x,z | length x width | tilt (+ = tail down) | job\n")
    for s in BIG + FILL: f.write(f"{s[0]:16s} | {s[1]},{s[2]} | {s[3]}x{s[4]} | {s[5]} | {s[6]}\n")
    f.write("\nTop view, lateral: " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in PLAN_LAT))
    f.write("\nTop view, medial:  " + ", ".join(f"{n} {w}x{l}" for n, _, w, l in PLAN_MED) + "\n")
print("wrote v2 to", OUT)
