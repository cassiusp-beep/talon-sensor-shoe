"""Wiring overlays for the TALON v9e assembly guide. Draws every wire on the base renders from
scripts/render_talon_wiring_v9e.py using the same 3D route points as the models:
  - FSR spots, tail headings and lengths: models/talon_fsr_v9e.json (tail 37.7 mm, measured by Cassius)
  - sole channels: scripts/talon_sole_fsr_bays_v9e.py + talon_sole_3d_v9a.py routes (junction (105,-10), trunk, exit)
  - cage groove centreline: probed on models/talon_cage_pod_v9b.stl (scratchpad groove.json, copied into wiring/)
  - toe wire inside the upper: APPROXIMATE (upper v9a has an inner groove from the x237 hole to M1)
Writes renders/talon/wiring/wiring_plan.png and wiring_medial.png.
Run: .venv/bin/python scripts/overlay_talon_wiring_v9e.py
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "renders", "talon", "wiring")
MP = json.load(open(os.path.join(R, "map.json")))
J = json.load(open(os.path.join(ROOT, "models", "talon_fsr_v9e.json")))
G = json.load(open(os.path.join(R, "groove.json")))
F = "/System/Library/Fonts/Helvetica.ttc"
fT, fH, fB, fS = (ImageFont.truetype(F, s) for s in (60, 44, 34, 28))
INK, GREY = (25, 25, 30), (105, 105, 110)
RED, ORG, BLU, GLD, TRK, TAIL = (205, 35, 35), (240, 135, 20), (30, 95, 210), (190, 150, 30), (40, 40, 45), (20, 20, 22)


def zt(x):
    t = np.clip((x - 55.0) / 120.0, 0, 1); return 30.0 - 10.0 * t * t * (3 - 2 * t)


def dashed(d, pts, col, w, dash=26, gap=16):
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a)
        if L == 0: continue
        u = (b - a) / L; s = 0.0
        while s < L:
            e = min(s + dash, L); d.line([tuple(a + u * s), tuple(a + u * e)], fill=col, width=w); s = e + gap


def callout(d, xy, num, text_xy, lines, col=INK, anchor_r=16):
    x, y = xy; tx, ty = text_xy
    d.line([(x, y), (tx - 40, ty + 26)], fill=(120, 120, 125), width=3)
    d.ellipse([x - anchor_r / 2, y - anchor_r / 2, x + anchor_r / 2, y + anchor_r / 2], fill=INK)
    d.ellipse([tx - 70, ty - 4, tx - 10, ty + 56], fill=col)
    d.text((tx - 40, ty + 26), num, font=fH if len(num) == 1 else fS, fill="white", anchor="mm")
    for i, ln in enumerate(lines):
        d.text((tx + 4, ty - 8 if i == 0 else ty + 46 + (i - 1) * 40), ln, font=fH if i == 0 else fB, fill=INK if i == 0 else GREY)


bd, hd = np.array(J["tail_dir_ball"]), np.array(J["tail_dir_heel"])
BF, HF = np.array(J["ball_fsr_xy"]), np.array(J["heel_fsr_xy"])
JUNC = (105.0, -10.0)
TRUNK = [(105.0, -10.0), (124.0, 31.0), (140.0, 32.0), (145.0, 33.0), (165.0, 45.0), (172.0, 52.0)]

# ======================= PLAN =======================
m = MP["plan"]; base = Image.open(os.path.join(R, "plan_base.png")).convert("RGB"); W, H = base.size
TOP, BOT = 520, 640
cv = Image.new("RGB", (W, H + TOP + BOT), "white"); cv.paste(base, (0, TOP)); d = ImageDraw.Draw(cv)
k = W / m["scale"]


def P(x, y):
    return (W / 2 + (x - m["cx"]) * k, TOP + H / 2 - (y - m["cy"]) * k)


def band(p0, p1, width_mm, col):
    d.line([P(*p0), P(*p1)], fill=col, width=int(width_mm * k))


# FSR tails (the sensor's own flat tail, 7.6 mm wide, cannot bend sideways) + joint zones
for f, dv, c in ((BF, bd, RED), (HF, hd, ORG)):
    a, b = f + dv * 9.15, f + dv * (9.15 + 37.7)
    band(a, b, 7.6, TAIL)
    j0, j1 = f + dv * (9.15 + 37.7), f + dv * (9.15 + 37.7 + 10.0)
    band(j0, j1, 9.0, c)
    d.line([P(*j0), P(*j1)], fill="white", width=4)
# sensor wires to the junction
w = int(2.2 * k)
d.line([P(*(BF + bd * 56.85)), P(140, -17), P(118, -17), P(*JUNC)], fill=RED, width=w, joint="curve")
d.line([P(*(HF + hd * 56.85)), P(100, -10), P(*JUNC)], fill=ORG, width=w, joint="curve")
d.line([P(127, 2), P(108, -10), P(*JUNC)], fill=BLU, width=w, joint="curve")
d.line([P(*p) for p in TRUNK], fill=TRK, width=int(3.4 * k), joint="curve")
ex = np.array(TRUNK[-1]); d.line([P(*ex), P(*(ex + np.array([4, 14])))], fill=TRK, width=int(3.4 * k))
tip = P(*(ex + np.array([5.5, 19]))); d.polygon([P(*(ex + np.array([0, 14]))), P(*(ex + np.array([9, 14]))), tip], fill=TRK)
r = 14; jx, jy = P(*JUNC); d.ellipse([jx - r * 2, jy - r * 2, jx + r * 2, jy + r * 2], outline=INK, width=6)

d.text((60, 40), "1  Wiring in the sole (top view, insert removed)", font=fT, fill=INK)
d.text((60, 120), "Right foot. Toe to the right, big-toe (medial) side up. Every wire lies in a printed channel under the insert.", font=fB, fill=GREY)
d.text(P(15, 47)[0], P(15, 47)[1] - 10, "") if False else None
d.text((W - 60, TOP + 20), "TOE >", font=fH, fill=GREY, anchor="ra")
d.text((60, TOP + 20), "< HEEL", font=fH, fill=GREY)
d.text((W / 2, TOP - 10), "MEDIAL (big-toe side)", font=fH, fill=GREY, anchor="md")
d.text((W / 2, TOP + H + 10), "LATERAL (outer side)", font=fH, fill=GREY, anchor="ma")
callout(d, P(*HF), "1", (300, 220), ["Heel FSR", "Plate keyed corner to heel-outer side.", "Tail points to the toe, slightly outward."], ORG)
callout(d, P(*BF), "2", (2350, TOP + H + 120), ["Ball FSR (big-toe joint)", "Tail points back + outward (-125 deg),", "lies flat and straight in its channel."], RED)
callout(d, P(140, 6), "3", (1150, 220), ["ToF sensor board", "Chip faces DOWN through the window.", "5 wires leave at its heel end."], BLU)
callout(d, P(*JUNC), "J", (300, TOP + H + 120), ["Junction (midfoot, outer side)", "All sensor wires meet here,", "then run together as one bundle."], INK)
callout(d, P(*TRUNK[-1]), "E", (2050, 220), ["Medial exit (to the cage)", "The bundle leaves the sole here and", "climbs the cage: see drawing 2."], INK)
callout(d, P(*(BF + bd * 52)), "P", (1300, TOP + H + 120), ["Plug / joint zone", "FSR tail ends here; its connector sits", "in the 9 mm channel, never in the bay."], INK)
yy = TOP + H + 420
for i, (c, t) in enumerate(((TAIL, "FSR tail (part of the sensor)"), (RED, "ball FSR: 2 wires (3.3 V, D0)"), (ORG, "heel FSR: 2 wires (3.3 V, D1)"),
                            (BLU, "ToF: 5 wires (3.3 V, GND, SDA D4, SCL D5, XSHUT D3)"), (TRK, "bundle: 9 sensor wires"))):
    x0 = 60 + (i % 3) * 1080; y0 = yy + (i // 3) * 60
    d.rectangle([x0, y0 + 8, x0 + 70, y0 + 30], fill=c); d.text((x0 + 90, y0), t, font=fS, fill=INK)
cv.save(os.path.join(R, "wiring_plan.png"))

# ======================= MEDIAL =======================
m = MP["medial"]; base = Image.open(os.path.join(R, "medial_base.png")).convert("RGB"); W, H = base.size
TOP, BOT = 300, 520
cv = Image.new("RGB", (W + 900, H + TOP + BOT), "white"); cv.paste(base, (0, TOP)); d = ImageDraw.Draw(cv)
k = W / m["scale"]


def Q(x, z):
    return (W / 2 - (x - m["cx"]) * k, TOP + H / 2 - (z - m["cz"]) * k)


groove = [(x, z) for x, y, z in G["groove"] if z < 80] + [(156.8, 95.4), (152.0, 110.0)]
# hidden: bundle inside the sole from the junction to the exit (dashed)
dashed(d, [Q(x, zt(x) - 3) for x, y in TRUNK], TRK, 14)
# visible: up the cage groove
d.line([Q(*p) for p in [(172.0, zt(172) - 3)] + groove], fill=TRK, width=18, joint="curve")
# into the cradle -> board
d.line([Q(152.0, 110.0), Q(140.0, 116.0)], fill=TRK, width=18)
# toe wire inside the upper (approximate path), joins the bundle at the groove foot
toe = [(237.0, 57.0), (226.0, 47.0), (205.0, 33.0), (184.0, 25.0), (178.1, 26.8)]
dashed(d, [Q(*p) for p in toe], GLD, 12)
tx, tz = Q(246.0, 57.4); d.rectangle([Q(256, 58)[0], Q(256, 58)[1] - 10, Q(236, 58)[0], Q(236, 58)[1] + 10], fill=GLD)


def bez_x(zq):
    s = np.linspace(0, 1, 400); x = (1 - s) ** 2 * 180 + 2 * (1 - s) * s * 168 + s ** 2 * 152
    z = (1 - s) ** 2 * 22 + 2 * (1 - s) * s * 52 + s ** 2 * G["zport"]; return float(np.interp(zq, z, x))


for zq in (80.0, 98.0):
    x = bez_x(zq); cx_, cy_ = Q(x, zq); d.ellipse([cx_ - 22, cy_ - 22, cx_ + 22, cy_ + 22], outline=(200, 30, 30), width=8)
a, b = Q(bez_x(40), 40), Q(bez_x(66), 66)
d.line([(a[0] - 60, a[1]), (b[0] - 60, b[1])], fill=(30, 130, 60), width=10)

d.text((60, 30), "2  The bundle climbs the cage (medial side, shoe assembled)", font=fT, fill=INK)
d.text((60, 110), "Toe to the left. Solid = visible on the outside. Dashed = inside a part (sole channel or upper groove).", font=fB, fill=GREY)
X0 = W + 60
callout(d, Q(172.0, zt(172) - 3), "E", (X0, TOP + H - 150), ["Medial exit", "Bundle leaves the sole channel here."], INK)
callout(d, ((a[0] + b[0]) / 2 - 60, (a[1] + b[1]) / 2), "L", (X0, TOP + H - 450), ["Lipped groove (green)", "Press bare wire in ONE AT A TIME.", "Plug housings never go in the groove."], (30, 130, 60))
callout(d, Q(bez_x(80), 80), "T", (X0, TOP + 380), ["Tie points (red rings)", "Tie the bundle at both posts", "with waxed thread or a small zip tie."], (200, 30, 30))
callout(d, Q(146.0, 113.0), "C", (X0, TOP + 40), ["Into the cradle", "Enter at the toe end, away from the", "XIAO antenna; plug into the breadboard."], INK)
callout(d, Q(246.0, 57.4), "7", (160, TOP + H + 90), ["Toe touch electrode", "Tape on the toe pad; its wire runs inside the upper", "(dashed, approximate) and joins the bundle at E."], GLD)
d.text((W + 60, TOP + H + 140), "Also tie by hand: the bare stretch", font=fB, fill=INK)
d.text((W + 60, TOP + H + 180), "below the lips (exit to z 36) and", font=fB, fill=INK)
d.text((W + 60, TOP + H + 220), "between the lips and the posts.", font=fB, fill=INK)
cv.save(os.path.join(R, "wiring_medial.png"))
print("wrote wiring_plan.png, wiring_medial.png")
