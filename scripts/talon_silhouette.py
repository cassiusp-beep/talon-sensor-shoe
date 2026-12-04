"""TALON 2D silhouette: side elevation (lateral) + top view, right shoe, men's 9.

Draft for approval BEFORE any 3D (Cassius, round 3). Every scale is authored in SCALES
below (position, size, angle) - no formula stamping (antislop rule).

Reads: params.json, references/v7j/insole_outline_s1.06.json
Writes: renders/talon/talon_silhouette_v1.png, renders/talon/talon_vs_F3_v1.png
Frame: X heel->toe (mm), Z up, Y lateral = -Y.  Run: python3 scripts/talon_silhouette.py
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
PJ = json.load(open(os.path.join(ROOT, "params.json"))); P = PJ["shoe"]; FSR_D = PJ["electronics"]["fsr402_pad_dia"]
OL = json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))
OUT = os.path.join(ROOT, "renders", "talon"); os.makedirs(OUT, exist_ok=True)

L = OL["length"]                       # 269.5
H_HEEL, H_FORE = P["stack_heel"], P["stack_forefoot"]   # 30 / 20
SPRING = P["toe_spring_assumed"]       # 15
BULGE = 5.0                            # Cassius round 4
WIN = (92, 172)                        # window X range (assumed)
SPLIT_X = 124                          # arch split runs through the window

# ---------- side profile of the body ----------
def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def z_bottom(x):
    heel = 8 * (1 - smooth(x / 35)) ** 1.6                      # heel bevel
    toe = SPRING * smooth((x - 195) / (L + 6 - 195)) ** 1.4      # toe spring
    return heel + toe

def z_foot(x):                                                    # footbed line
    return z_bottom(x) * 0 + (H_HEEL - (H_HEEL - H_FORE) * smooth((x - 55) / 120)) + SPRING * smooth((x - 195) / (L - 195)) ** 1.4

def z_top(x):                                                     # top of the sole body seen from the side
    heel_claw = 40 * (1 - smooth((x - 8) / 70))                   # heel talon climbs ~40 mm
    toe_claw = 9 * smooth((x - 228) / 36)                        # toe talon wraps over the toe
    waist = -4 * np.exp(-((x - 133) / 32) ** 2)                   # low waist
    return z_foot(x) + 3 + heel_claw + toe_claw + waist

xs = np.linspace(8, L - 8, 400)
top = [(x, z_top(x) - 8) for x in xs]
bot = [(x, z_bottom(x) + 8) for x in xs[::-1]]
body = Polygon(top + bot).buffer(8, 64)                           # soft, inflated body: every corner rounded r8

# the window: one large rounded opening, the only large void
wx = np.linspace(WIN[0], WIN[1], 80)
w_top = [(x, 16.5 + 1.0 * np.sin(np.pi * (x - WIN[0]) / (WIN[1] - WIN[0]))) for x in wx]   # level ceiling: holds the ToF
w_bot = [(x, 4.0) for x in wx[::-1]]
window = Polygon(w_top + w_bot).buffer(-6).buffer(6)

# ---------- the scales: authored, one species (teardrop) ----------
def teardrop(x, z, length, width, ang):
    """Round head at (x, z); tail points back toward the heel, tilted by ang (deg, + = tail up)."""
    head = Point(0, 0).buffer(width / 2, 48)
    tail = Point(-length + width / 2 + width * 0.36, 0).buffer(width * 0.36, 32)
    td = unary_union([head, tail]).convex_hull
    return affinity.translate(affinity.rotate(td, ang, origin=(0, 0)), x, z)

# name, head x, head z, length, width, tilt, job
SCALES = [
    ("H3 heel crown", 16, 60, 30, 20, 20, "top of the heel talon, holds the collar"),
    ("H2 heel mid",   12, 39, 38, 26, 10, "heel grip, middle tier"),
    ("H1 heel tip",   18, 15, 46, 30, -4, "heel strike; FSR heel pad sits above"),
    ("R1 rear",       56, 12, 40, 24, -3, "rear tread"),
    ("R2 into window", 86, 9, 28, 17, -2, "last scale before the window, smaller"),
    ("M1 strap root", 182, 9, 22, 14, 0, "first scale after the window; front strap root"),
    ("B1 ball",       210, 12, 36, 24, 3, "ball pad tread; FSR ball pad above"),
    ("B2 forefoot",   238, 18, 38, 26, 10, "forefoot tread, rising with toe spring"),
    ("T1 toe tip",    263, 29, 38, 28, 24, "toe talon tip, biggest at the front"),
    ("T2 toe crown",  252, 45, 28, 19, 34, "wraps over the toe; touch stripe on its crest"),
]
scales = [teardrop(*s[1:6]) for s in SCALES]
strap_scale = teardrop(186, 19, 18, 11, 2)                          # quiet flat midfoot scale above the window (strap root, rear)

# ---------- drawing helpers ----------
BG = "#8d8f91"; WHITE = "#f4f3ef"; SHADE = "#d9d7d0"; DEEP = "#3b3d40"; LINE = "#2a2b2d"

def fill(ax, geom, fc, ec="none", lw=0, z=1, alpha=1):
    gs = getattr(geom, "geoms", [geom])
    for g in gs:
        if g.is_empty: continue
        ax.add_patch(MPoly(np.array(g.exterior.coords), closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha))
        for h in g.interiors:
            ax.add_patch(MPoly(np.array(h.coords), closed=True, fc=BG, ec=ec, lw=lw, zorder=z + 0.01))

def draw_scale(ax, s, z):
    fill(ax, affinity.translate(s, 1.6, -2.2), DEEP, z=z, alpha=0.55)          # contact shadow: deep relief
    fill(ax, s, WHITE, LINE, 1.1, z=z + 0.1)
    # crisp rounded crest: highlight line along the upper edge of the scale
    c = s.centroid; crest = s.buffer(-2.2)
    if not crest.is_empty:
        fill(ax, affinity.translate(crest, -0.4, 0.7), "#ffffff", z=z + 0.2, alpha=0.9)
        fill(ax, affinity.translate(crest, 0.5, -0.9).difference(crest), SHADE, z=z + 0.25)

def side_view(ax, mirror=True):
    ax.set_facecolor(BG)
    # quiet upper (ghost): low cut, raised tongue
    ux = np.linspace(0, L, 200)
    upper_top = [(x, z_foot(x) + 48 * np.exp(-((x - 165) / 55) ** 2) + 30 * (1 - smooth((x - 10) / 50)) + 8 * smooth((x - 60) / 30) * (1 - smooth((x - 235) / 30))) for x in ux]
    upper = Polygon([(x, z_foot(x)) for x in ux[::-1]] + upper_top).buffer(5).buffer(-5)
    fill(ax, upper, "#bfc0bd", "#9a9b98", 0.8, z=0.5)
    pod = teardrop(176, 66, 56, 36, -16)                            # pod = one big scale, same species
    fill(ax, affinity.translate(pod, 1.5, -2), DEEP, z=0.6, alpha=0.4)
    fill(ax, pod, WHITE, LINE, 1.0, z=0.7)
    # straps from midfoot scales to the pod
    for x0 in (100, 186):
        ax.plot([x0, 165 + (x0 - 150) * 0.4], [z_foot(x0) - 2, 60], color="#e8e7e2", lw=7, solid_capstyle="round", zorder=0.65)
        ax.plot([x0, 165 + (x0 - 150) * 0.4], [z_foot(x0) - 2, 60], color=LINE, lw=0.6, zorder=0.66, alpha=0.5)
    # body
    fill(ax, affinity.translate(body, 0, -1.5), DEEP, z=1, alpha=0.35)
    fill(ax, body.difference(window), WHITE, LINE, 1.3, z=1.1)
    # window: deep shadow, the rim gets a rolled bead
    fill(ax, window, "#26282a", z=1.2)
    rim = window.buffer(2.4).difference(window)
    fill(ax, rim, SHADE, LINE, 0.8, z=1.3)
    # organic cells fade around the window rim (authored ring, stretched along X, shrinking outward)
    for i, (dx, dz, a, b) in enumerate([(-10, 3, 6, 2.6), (-4, 15, 7, 2.4), (14, 18, 8, 2.2), (34, 18.5, 8, 2.0), (52, 16, 6, 1.8),
                                        (72, 13, 5, 1.6), (78, 2, 4, 1.4), (-14, -4, 4, 1.4)]):
        e = affinity.scale(Point(WIN[0] + dx, 8 + dz).buffer(1, 24), a / 2, b / 2)
        if body.contains(e) and not e.intersects(window.buffer(2.6)):
            fill(ax, e, "#b9b7b0", z=1.25)
    # sensor + joint annotations
    ax.add_patch(Circle((140, 16.2), 3, fc="#ffcc33", ec=LINE, lw=0.8, zorder=1.4))
    ax.plot([SPLIT_X, SPLIT_X], [4, 17.5], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=1.35)
    # scales: draw heel->toe so each scale's tail lies over the head behind it (shingles)
    for k, s in enumerate(scales):
        draw_scale(ax, s, 2 + k * 0.5)
    draw_scale(ax, strap_scale, 1.6)
    # foot line
    ax.plot(ux, [z_foot(x) for x in ux], color="#e05a3a", lw=0.9, ls="--", zorder=8, alpha=0.8)
    ax.plot([-20, L + 20], [0, 0], color="#555", lw=0.8, zorder=0.2)
    ax.set_aspect("equal"); ax.set_xlim(-25, L + 25); ax.set_ylim(-8, 130)
    if mirror: ax.invert_xaxis()
    ax.axis("off")

def top_view(ax):
    ax.set_facecolor(BG)
    foot = Polygon(OL["points"])
    sole = foot.buffer(BULGE, 48)
    fill(ax, affinity.translate(sole, 1.2, -1.6), DEEP, z=1, alpha=0.35)
    fill(ax, sole, WHITE, LINE, 1.2, z=1.1)
    # window seen from above: dashed, under the footbed
    win = sole.intersection(Polygon([(WIN[0], -80), (WIN[1], -80), (WIN[1], 80), (WIN[0], 80)])).buffer(-BULGE - 3).buffer(3)
    ax.add_patch(MPoly(np.array(win.exterior.coords), fill=False, ec="#26282a", lw=1, ls="--", zorder=1.3))
    # scales on both edges, from the same authored list (heads on the edge, tails pointing back)
    bnd = sole.exterior
    for side, sgn in (("lateral", -1), ("medial", 1)):
        for name, x, z, ln, w, ang, job in SCALES:
            if "crown" in name: continue                      # crown tiers sit above, not in the plan edge
            xx = np.clip(x, 2, L - 2)
            cut = LineString([(xx, 0), (xx, sgn * 90)]).intersection(bnd)
            pts = list(getattr(cut, "geoms", [cut]))
            if not pts: continue
            py = max((p.y for p in pts), key=abs)
            out = 3 + w * 0.12
            s = teardrop(xx, py + sgn * 1.5, ln * 0.8, w * 0.6, sgn * 8)
            draw_scale(ax, s, 2 + x / 100)
    fill(ax, foot, "none", "#e05a3a", 0.9, z=6)
    for (fx, fy) in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        ax.add_patch(Circle((fx, fy), FSR_D / 2, fc="none", ec="#3a7bd5", lw=1, zorder=7))
    ax.add_patch(Circle((140, 0), 4, fc="#ffcc33", ec=LINE, lw=0.8, zorder=7))
    ax.plot([SPLIT_X, SPLIT_X], [-55, 55], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=7)
    ax.set_aspect("equal"); ax.set_xlim(-25, L + 25); ax.set_ylim(-75, 75); ax.invert_xaxis(); ax.axis("off")

def label(fig, x, y, t, s=10, c="#f0f0f0", w="normal"):
    fig.text(x, y, t, fontsize=s, color=c, weight=w, family="DejaVu Sans")

# ---------- sheet 1: silhouette ----------
fig = plt.figure(figsize=(16, 12), dpi=160, facecolor=BG)
ax1 = fig.add_axes([0.03, 0.47, 0.94, 0.46]); side_view(ax1)
ax2 = fig.add_axes([0.03, 0.04, 0.94, 0.38]); top_view(ax2)
label(fig, 0.03, 0.955, "TALON — silhouette v1 (2D draft, for approval before 3D)", 16, w="bold")
label(fig, 0.03, 0.93, "Side: lateral, right shoe, mirrored so the toe points left like F3.  Top: lateral at the bottom.  1 mm = same scale both views.", 10)
label(fig, 0.03, 0.44, "Top view: red = scaled foot (v7c x1.06), white = body (+5 mm bulge), blue = FSR pads, yellow = ToF, red dash = arch split, black dash = window", 10)
label(fig, 0.03, 0.905, "Side: red dash curve = footbed (30 heel / 20 forefoot, 15 toe spring); red dash vertical = arch split; yellow = ToF in the window ceiling", 9)
fig.savefig(os.path.join(OUT, "talon_silhouette_v1.png"), facecolor=BG); plt.close(fig)

# ---------- sheet 2: matched side-by-side with F3 ----------
f3 = plt.imread(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png"))
fig = plt.figure(figsize=(18, 6.5), dpi=150, facecolor=BG)
a = fig.add_axes([0.01, 0.06, 0.40, 0.84]); a.imshow(f3); a.axis("off")
b = fig.add_axes([0.43, 0.06, 0.56, 0.84]); side_view(b)
label(fig, 0.01, 0.93, "F3 (lead reference)", 13, w="bold"); label(fig, 0.43, 0.93, "TALON silhouette v1 (same orientation: toe left)", 13, w="bold")
fig.savefig(os.path.join(OUT, "talon_vs_F3_v1.png"), facecolor=BG); plt.close(fig)

with open(os.path.join(OUT, "talon_silhouette_v1_scales.txt"), "w") as f:
    f.write("Authored scale list (one side). name | head x,z | length x width | tilt | job\n")
    for s in SCALES: f.write(f"{s[0]:16s} | {s[1]},{s[2]} | {s[3]}x{s[4]} | {s[5]} deg | {s[6]}\n")
print("wrote", OUT)
