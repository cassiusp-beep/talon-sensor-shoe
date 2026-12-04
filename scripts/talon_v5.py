"""TALON v5: 2D drawing set for approval before 3D, built from Cassius's answers (docs/decisions.md, 2026-12-03).

Panels: 1 lateral exterior, 2 medial exterior (shows the inner-side arch window), 3 X-ray (parts + wiring),
4 top view with parts, and a separate print-bed sheet (two 95A sole halves on one 256 x 256 bed).
TO CONFIRM items are drawn in magenta. Every fit claim is a computed check, written to talon_v5_checks.json.

Frame: X heel->toe (mm), Z up, lateral = -Y. Tilt: + = tail down. Tails point to the heel (Cassius).
Run: python3 scripts/talon_v5.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PJ = json.load(open(os.path.join(ROOT, "params.json")))
P, T, E = PJ["shoe"], PJ["shoe"]["talon"], PJ["electronics"]
OL = json.load(open(os.path.join(ROOT, "references", "v7j", "insole_outline_s1.06.json")))
OUT = os.path.join(ROOT, "renders", "talon"); os.makedirs(OUT, exist_ok=True)
CHECK = {}

L = OL["length"]
H_HEEL, H_FORE, SPRING = P["stack_heel"], P["stack_forefoot"], P["toe_spring_assumed"]
BEVEL, BEVEL_LEN = P["heel_bevel_assumed"], P["heel_bevel_len_assumed"]
BULGE = T["bulge"]; ARCH = T["arch_x_assumed"]; CLEAR = T["arch_clear_assumed"]
SPLIT_X, TOF_X = T["split_x_assumed"], T["tof_x_assumed"]
SPRING_X = P["ball_x"] + 5
INSERT_T = P["insole_t_assumed"]
FSR_D = E["fsr402_pad_dia"]
BED = PJ["printer"]["bed_xy"]; MAXZ = PJ["printer"]["max_z"]

# ---------------- profiles ----------------
def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def arch_lift(x, clear):
    return clear * smooth((x - ARCH[0]) / 30) * (1 - smooth((x - (ARCH[1] - 30)) / 30))

def z_bottom(x):
    return BEVEL * (1 - smooth(x / BEVEL_LEN)) ** 1.6 + SPRING * smooth((x - SPRING_X) / (L + 6 - SPRING_X)) ** 1.4

def z_foot(x):     # top of the sole's footbed; the 4 mm insert sits on it
    return H_HEEL - (H_HEEL - H_FORE) * smooth((x - 55) / 120) + SPRING * smooth((x - SPRING_X) / (L - SPRING_X)) ** 1.4

def z_top(x):
    return z_foot(x) + 3 + T["heel_climb_assumed"] * (1 - smooth((x - 4) / 62)) + T["toe_climb_assumed"] * smooth((x - 228) / 36)

DX, DH = np.array(T["dorsum_h_assumed"]).T
def z_upper(x):    # outer top of the upper: low slipper collar at the back, foot-top (dorsum) + 2 mm skin in front
    collar = z_foot(x) + INSERT_T + T["collar_above_insole"]
    dors = z_foot(x) + INSERT_T + np.interp(x, DX, DH, left=DH[0], right=DH[-1]) + 2
    top = collar + (dors - collar) * smooth((x - 40) / 55)
    ends = smooth((x - 2) / 14) * (1 - 0.75 * smooth((x - (L - 22)) / 20))      # roll down into the sole at heel and toe
    return z_top(x) + (top - z_top(x)) * ends

def make_body(lift):
    xs = np.linspace(8, L - 8, 500)
    b = Polygon([(x, z_top(x) - 8) for x in xs] + [(x, z_bottom(x) + lift(x) + 8) for x in xs[::-1]]).buffer(8, 64)
    return unary_union([b, affinity.scale(Point(16, 24).buffer(1, 64), 17, 21)]).buffer(3).buffer(-3)

body_lat = make_body(lambda x: arch_lift(x, T["lateral_arch_lift_assumed"]))
body_med = make_body(lambda x: arch_lift(x, CLEAR))
WM = T["window_medial"]
_wx = np.linspace(WM["x"][0], WM["x"][1], 90)
window = Polygon([(x, z_bottom(x) + arch_lift(x, CLEAR)) for x in _wx] +
                 [(x, z_bottom(x) + arch_lift(x, CLEAR) + (WM["top_z_assumed"] - CLEAR) * np.sin(np.pi * (x - _wx[0]) / (_wx[-1] - _wx[0])) ** 0.6) for x in _wx[::-1]]).buffer(-2).buffer(2)
CHECK["roof_over_arch_mm"] = round(z_foot(TOF_X) - CLEAR, 1)

def teardrop(x, z, length, width, ang):
    head = Point(0, 0).buffer(width / 2, 64)
    tail = Point(-(length - width / 2 - width * 0.12), 0).buffer(width * 0.12, 24)
    return affinity.translate(affinity.rotate(unary_union([head, tail]).convex_hull, ang, origin=(0, 0)), x, z)

def clip_scale(s, x, z, w, host):
    s = s.intersection(unary_union([host.buffer(1.0), Point(x, z).buffer(w * 0.62)]))
    return max(getattr(s, "geoms", [s]), key=lambda g: g.area)

# ---------------- pod (one big scale) and its parts ----------------
WALL = T["pod_wall_assumed"]; PIN_L, PIN_W, PIN_H = P["pod_inside"]
BB_L, BB_W, BB_H = E["breadboard_mini"]; XL, XW, XH = E["xiao_esp32c6"]; ML, MW = E["mpu6050_gy521"]
TRAY = 1.6; USB_W, USB_H = E["usb_c_opening"]
PCX = T["pod_center_x_assumed"]; X0, X1 = PCX - PIN_L / 2, PCX + PIN_L / 2

def pod_geometry():
    tilt = np.degrees(np.arctan2(z_upper(X1) - z_upper(X0), X1 - X0))
    base = max(z_upper(x) for x in np.linspace(X0, X1, 40)) + T["pod_seat_t"] - 2      # soft 90A seat between tongue and pod
    org = (PCX, base)
    inside = box(X0, base + WALL, X1, base + WALL + PIN_H)
    oh = PIN_H / 2 + WALL; mid = base + WALL + PIN_H / 2
    shell = unary_union([inside.buffer(WALL, 48), Point(X1 - oh * 0.3, mid).buffer(oh + 1.0, 64)]).buffer(3, 48).buffer(-3, 48)
    seat = unary_union([box(X0 - 4, base - T["pod_seat_t"] - 3, X1 + 6, base + 1)]).buffer(2)
    fl = base + WALL                                      # inside floor
    tray = box(X0 + 0.5, fl, X1 - 0.5, fl + TRAY)
    bbx = X0 + 1.5
    bb = box(bbx, fl + TRAY, bbx + BB_L, fl + TRAY + BB_H)
    xiao = box(bbx, fl + TRAY + BB_H, bbx + XL, fl + TRAY + BB_H + XH)           # on the breadboard, back (heel) end
    port_tip_x = bbx - 1.0                                                       # USB-C port ends ~1 mm past the board edge (bom/electronics agent)
    port_cz = fl + TRAY + BB_H + 2.5 + 1.0 + 1.6                                 # header + PCB + half port
    mpu = box(bbx + BB_L - 1 - ML, fl + TRAY + BB_H + 4, bbx + BB_L - 1, fl + TRAY + BB_H + 4 + 1.6)   # flat, inward, 4 mm over the resistors
    res = box(bbx + BB_L - 1 - ML + 3, fl + TRAY + BB_H, bbx + BB_L - 4, fl + TRAY + BB_H + 2.5)
    usb_hole = box(X0 - WALL - 3, port_cz - USB_H / 2, X0 + 0.2, port_cz + USB_H / 2)
    rot = lambda g: affinity.rotate(g, tilt, origin=org)
    G = {k: rot(v) for k, v in dict(shell=shell, inside=inside, seat=seat, tray=tray, bb=bb, xiao=xiao, mpu=mpu, res=res, usb=usb_hole).items()}
    G["shell"] = G["shell"].difference(G["usb"])
    CHECK["pod_shell_holds_inside_22(usb opening counted as shell)"] = bool(G["shell"].union(G["usb"]).buffer(0.05).contains(G["inside"]))
    for k in ("tray", "bb", "xiao", "mpu", "res"):
        CHECK[f"side_inside_holds_{k}"] = bool(G["inside"].buffer(0.05).contains(G[k]))
    CHECK["stack_height_mm"] = round(TRAY + BB_H + max(XH, 4 + 1.6), 1)
    CHECK["usb_plug_reach_needed_mm"] = round((X0 - WALL) - port_tip_x * 0 - port_tip_x + 0.0, 1) if False else round(port_tip_x - (X0 - WALL), 1)
    CHECK["usb_plug_reach_ok(<=6.5)"] = CHECK["usb_plug_reach_needed_mm"] <= 6.5
    CHECK["usb_opening_centre_above_inside_floor_mm"] = round(port_cz - fl, 1)
    CHECK["pod_outer_side_mm"] = [round(G["shell"].bounds[2] - G["shell"].bounds[0], 1), round(G["shell"].bounds[3] - G["shell"].bounds[1], 1)]
    CHECK["pod_top_above_floor_mm"] = round(G["shell"].bounds[3], 1)
    CHECK["pod_span_x"] = [round(G["shell"].bounds[0], 1), round(G["shell"].bounds[2], 1)]
    CHECK["pod_clear_of_flex_line(x<185)"] = G["shell"].bounds[2] < 185
    return G, tilt

POD, POD_TILT = pod_geometry()

# ---------------- drawing helpers ----------------
BG = "#8d8f91"; BODY = "#e9e7e1"; M90 = "#eef1f4"; WHITE = "#f8f7f3"; LINE = "#2a2b2d"; OCC = "#55575a"; SHADE = "#cfccc3"
TOCONF = "#d6249f"; TUBE = "#e67e22"; WIRE = "#c0392b"; FSRC = "#3a7bd5"; INS = "#8e44ad"

def fill(ax, geom, fc, ec="none", lw=0, z=1, alpha=1, ls="-"):
    for g in getattr(geom, "geoms", [geom]):
        if g.is_empty or g.geom_type != "Polygon": continue
        ax.add_patch(MPoly(np.array(g.exterior.coords), closed=True, fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha, ls=ls))
        for h in g.interiors:
            ax.add_patch(MPoly(np.array(h.coords), closed=True, fc=BG, ec=ec, lw=lw, zorder=z + 0.01))

def stroke(ax, line, c, lw, z, alpha=1, ls="-"):
    for g in getattr(line, "geoms", [line]):
        if g.is_empty or g.geom_type not in ("LineString", "LinearRing"): continue
        a = np.array(g.coords); ax.plot(a[:, 0], a[:, 1], color=c, lw=lw, zorder=z, alpha=alpha, solid_capstyle="round", ls=ls)

def relief_scale(ax, s, x, z, w, ln, zo):
    head_zone = Point(x, z).buffer(w * 0.5 + ln * 0.3)
    lx, lz = -0.45, 0.9
    fill(ax, affinity.translate(s, -lx * 0.10 * w, -lz * 0.10 * w).difference(s).intersection(head_zone), OCC, z=zo, alpha=0.55)
    fill(ax, s, WHITE, z=zo + 0.1)
    fill(ax, s.difference(affinity.translate(s, -lx * 0.16 * w, -lz * 0.16 * w)).intersection(head_zone), SHADE, z=zo + 0.15)
    inner = s.buffer(-0.14 * w)
    if not inner.is_empty:
        crest = inner.exterior.intersection(affinity.translate(s, lx * 0.2 * w, lz * 0.2 * w).difference(s.buffer(-0.3 * w)))
        stroke(ax, crest.intersection(head_zone), "#ffffff", 0.6 + 0.09 * w, zo + 0.2)
    stroke(ax, s.exterior.intersection(head_zone).difference(Point(x, z).buffer(0.3 * w)), "#a9a69d", 0.5, zo + 0.18, 0.8)

def tube(ax, pts, d, c=TUBE, z=9.6, ls="-"):
    ln = LineString(pts)
    fill(ax, ln.buffer(d / 2, cap_style=1), c, z=z, alpha=0.22)
    stroke(ax, ln, c, 0.9, z + 0.01, ls=ls)
    return ln

def scales_for(side):
    rows = T["side_big"] if side == "lat" else [r for r in T["side_big"] if r[0][:2] in ("T1", "T2", "B1", "R1", "H1", "H2", "H3")]
    if side == "med":   # medial: quieter (smaller), nothing at the window
        rows = [[r[0], r[1], r[2], r[3] * 0.9, r[4] * 0.9, r[5], r[6]] for r in rows]
    fil = T["side_fill"] if side == "lat" else []
    return rows, fil

# ---------------- side views ----------------
def upper_poly():
    ux = np.linspace(4, L - 2, 300)
    up = Polygon([(x, z_foot(x)) for x in ux[::-1]] + [(x, z_upper(x)) for x in ux]).buffer(6, 48).buffer(-6, 48)
    return up

def side_view(ax, side="lat", xray=False):
    ax.set_facecolor(BG)
    body = body_lat if side == "lat" else body_med
    up = upper_poly().difference(body.buffer(-1))
    fill(ax, up, "#c9cdd1", "#9a9b98", 0.8, z=0.5)
    for gx in np.arange(10, L, 4.5):                                   # fine even perforation (quiet upper)
        for gz in np.arange(z_foot(gx) + 5, 140, 4.5):
            pt = Point(gx + (2.25 if int(gz / 4.5) % 2 else 0), gz)
            if up.buffer(-3).contains(pt) and not POD["seat"].buffer(3).contains(pt):
                ax.add_patch(Circle((pt.x, pt.y), 0.65, fc="#a7a8a5", ec="none", zorder=0.55))
    bw = T["strap_band_w_assumed"]
    for (rx, rz, ex) in T["straps"]:
        ez = POD["shell"].bounds[1] + 4
        band = LineString([(rx, rz), ((rx + ex) / 2, (rz + ez) / 2 + 6), (ex, ez)]).buffer(bw / 2, cap_style=1).difference(body.buffer(-2))
        fill(ax, band, M90, "none", 0, z=0.7); stroke(ax, band.exterior, "#a4a5a2", 0.5, 0.71)
    fill(ax, POD["seat"], "#dfe4e8", "#9a9b98", 0.6, z=0.75)
    fill(ax, POD["shell"], M90, "#6d6e6c", 0.9, z=0.8)
    fill(ax, POD["usb"], "#1b1c1d", z=0.82)
    rows, fil = scales_for(side)
    sh = [clip_scale(teardrop(*r[1:6]), r[1], r[2], r[4], body) for r in rows]
    sf = [clip_scale(teardrop(*r[1:6]), r[1], r[2], r[4], body) for r in fil]
    whole = unary_union([body] + sh + sf)
    fill(ax, affinity.translate(whole, 0.5, -1.0), OCC, z=0.9, alpha=0.3)
    fill(ax, whole, BODY, z=0.95)
    stroke(ax, LineString([(x, z_top(x) - 1.3) for x in np.linspace(14, L - 14, 220)]).intersection(body.buffer(-0.8)), "#fbfaf7", 2.2, 1.05)
    if side == "lat":
        _sx = np.linspace(102, 170, 80)          # side scoop on the solid outer wall
        _lo = [(x, 6 + 2 * np.sin(np.pi * (x - 102) / 68)) for x in _sx]
        _hi = [(x, min(z_top(x) - 5, 10 + 9 * np.sin(np.pi * (x - 102) / 68))) for x in _sx]
        scoop = Polygon(_lo + _hi[::-1]).buffer(-1.5).buffer(1.5)
        for k, (b, c) in enumerate(((0, "#cdcac2"), (-2.2, "#bdbab1"), (-4.5, "#aeaba2"))):
            fill(ax, scoop.buffer(b), c, z=1.06 + k * 0.001)
        stroke(ax, scoop.exterior, "#fbfaf7", 1.6, 1.063)
        avoid = scoop.buffer(1.5)
    else:
        mscoop = window.buffer(7, 64).intersection(body.buffer(-3)).union(window)
        for k, (b, c) in enumerate(((0, "#cdcac2"), (-2.5, "#bdbab1"))):
            fill(ax, mscoop.buffer(b), c, z=1.055 + k * 0.001)
        stroke(ax, mscoop.exterior, "#fbfaf7", 1.6, 1.0575)
        fill(ax, window, "#3c3e41", z=1.06)                               # the one big carved window (inner side)
        fill(ax, window.buffer(2.6).difference(window).intersection(body), SHADE, z=1.065)
        stroke(ax, window.exterior.intersection(body.buffer(0.5)), "#fbfaf7", 1.4, 1.066)
        avoid = mscoop.buffer(1.5)
    cells_u = unary_union(sh + sf).buffer(1.0)
    shown = 0
    for (cx, cz, a, b, t) in T["side_cells"]:
        e = affinity.rotate(affinity.scale(Point(cx, cz).buffer(1, 32), a / 2, b / 2), t)
        if body.buffer(-1.5).contains(e) and not e.intersects(cells_u) and not e.intersects(avoid):
            shown += 1
            fill(ax, e, "#b3b0a8", z=1.07)
            stroke(ax, LineString(np.array(e.exterior.coords)[: len(e.exterior.coords) // 2]), "#fbfaf7", 0.5, 1.071)
    CHECK[f"cells_visible_{side}{'_xray' if xray else ''}"] = shown
    order = list(zip(rows, sh))
    for k, (r, s) in enumerate(zip(fil, sf)):
        relief_scale(ax, s, r[1], r[2], r[4], r[3], 1.5 + k * 0.05)
    for k, (r, s) in enumerate(order):
        relief_scale(ax, s, r[1], r[2], r[4], r[3], 2 + k * 0.5)
    stroke(ax, whole.exterior, LINE, 1.3, 9)
    if xray:
        internals_side(ax)
    ax.plot([-20, L + 20], [0, 0], color="#555", lw=0.8, zorder=0.2)
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-8, 140)
    if side == "lat": ax.invert_xaxis()       # lateral: toe left, as in the F3 photo; medial: toe right
    ax.axis("off")
    return whole

def internals_side(ax):
    xs_ = np.linspace(6, L - 6, 240)
    ins = Polygon([(x, z_foot(x)) for x in xs_] + [(x, z_foot(x) + INSERT_T) for x in xs_[::-1]])
    fill(ax, ins, INS, z=9.4, alpha=0.12); stroke(ax, ins.exterior, INS, 0.8, 9.41, 0.8)
    for fx in (P["fsr_heel_xy_assumed"][0], P["fsr_ball_xy_assumed"][0]):
        ax.plot([fx - FSR_D / 2, fx + FSR_D / 2], [z_foot(fx) - 0.6] * 2, color=FSRC, lw=3.2, zorder=9.7, solid_capstyle="butt")
    # open-top grooves in the footbed, under the insert (Cassius: open-top, covered)
    gz = lambda x: z_foot(x) - 1.5
    jl, jh = T["junction_cavity_assumed"]; jx = SPLIT_X - 2
    jz = z_foot(jx) - jh / 2 - 0.2
    junction = affinity.scale(Point(jx, jz).buffer(1, 48), jl / 2, jh / 2)
    fill(ax, junction, TOCONF, z=9.55, alpha=0.35); stroke(ax, junction.exterior, TOCONF, 1.0, 9.56, ls=(0, (3, 2)))
    hx = P["fsr_heel_xy_assumed"][0] + FSR_D / 2; bx = P["fsr_ball_xy_assumed"][0] - FSR_D / 2
    tube(ax, [(x, gz(x)) for x in np.linspace(hx, jx - jl / 2, 12)], 3)
    tube(ax, [(x, gz(x)) for x in np.linspace(bx, jx + jl / 2, 12)], 3)
    tof = (TOF_X, z_bottom(TOF_X) + arch_lift(TOF_X, CLEAR) + 1.5)
    ax.add_patch(Circle(tof, 2.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=9.8))
    tube(ax, [tof, (TOF_X, jz - 1), (jx + 6, jz)], T["tof_tube_assumed"])
    # main channel: junction -> inner side -> along the tongue edge -> pod front end (hidden side: dashed)
    pf = POD["inside"].bounds
    front = (pf[2] - 2, pf[1] + 4)
    route = [(jx + 4, jz + 1), (jx + 10, z_foot(jx + 10) + 6)] + [(x, z_upper(x) - 6) for x in np.linspace(jx + 16, front[0] + 8, 8)] + [front]
    tube(ax, route, T["main_channel_assumed"][0], ls=(0, (2, 2)))
    # toe-touch wire: straight up the vamp to the pod's front end, zig-zag slack at the flex line (x~185-200)
    t2 = [r for r in T["side_big"] if r[0].startswith("T2")][0]
    port = (t2[1] - 2, t2[2] + t2[4] * 0.45)
    ax.add_patch(Circle(port, 1.6, fc=BG, ec=WIRE, lw=1.0, zorder=9.85))
    vx = np.linspace(port[0], front[0] + 4, 40)
    vz = [z_upper(x) - 1.2 + (1.6 * np.sin((x - 185) / 2.2) if 185 < x < 202 else 0) for x in vx]
    vz[0] = port[1]
    tube(ax, list(zip(vx, vz)) + [front], 2.5, c=WIRE)
    fill(ax, POD["inside"], "none", "#2c3e50", 0.9, z=9.6); stroke(ax, POD["inside"].exterior, "#2c3e50", 0.9, 9.6)
    for k, c, a in (("tray", "#bfa76f", 0.6), ("bb", "#27ae60", 0.55), ("xiao", "#2980b9", 0.65), ("res", "#7f8c8d", 0.7), ("mpu", "#16a085", 0.7)):
        fill(ax, POD[k], c, z=9.65, alpha=a)
    fill(ax, POD["usb"], "#1b1c1d", z=9.7)

# ---------------- top view ----------------
def edge_point(poly, x, side):
    b = poly.exterior
    cut = LineString([(x, 0), (x, side * 120)]).intersection(b)
    p = max(list(getattr(cut, "geoms", [cut])), key=lambda q: abs(q.y))
    d = b.project(p); a, c = b.interpolate(d - 2), b.interpolate(d + 2)
    tan = np.array([c.x - a.x, c.y - a.y]); tan /= np.linalg.norm(tan)
    if tan[0] > 0: tan = -tan
    return np.array([p.x, p.y]), tan, np.array([0, -side])

def plan_sole():
    foot = Polygon(OL["points"]); sole = foot.buffer(BULGE, 64)
    wmid = (ARCH[0] + ARCH[1]) / 2; whalf = (ARCH[1] - ARCH[0]) / 2
    def pinch(x, y):
        k = np.exp(-((x - wmid) / (whalf * 0.75)) ** 2)
        return x, y - np.sign(y) * (T["waist_pinch_med_assumed"] if y > 0 else T["waist_pinch_lat_assumed"]) * k
    sole = Polygon([pinch(x, y) for x, y in np.array(sole.exterior.coords)])
    sole = sole.union(foot.buffer(1.0)).buffer(2).buffer(-2)
    CHECK["plan_sole_covers_foot+1mm"] = bool(sole.buffer(0.01).contains(foot.buffer(1.0)))
    placed = []
    for side, rows in ((-1, T["plan_lat"]), (1, T["plan_med"])):
        for (_, at, w, ln) in rows:
            if at == "heel":
                head, ang = np.array([sole.bounds[0] + w * 0.75, 0.0]), 0.0
            elif at == "toe":
                head, ang = np.array([sole.bounds[2] - w * 0.45, 0.0]), 0.0
            else:
                p, tan, nrm = edge_point(sole, at, side)
                head = p + nrm * w * 0.30
                td = tan * 0.8 + nrm * 0.2; td /= np.linalg.norm(td)
                ang = np.degrees(np.arctan2(-td[1], -td[0]))
            s = teardrop(head[0], head[1], ln, w, ang).intersection(unary_union([sole.buffer(1.0), Point(*head).buffer(w * 0.62)]))
            placed.append((head, ln, w, s))
    return foot, sole, placed

def knob_shape(x, y, sgn_into_front=1):
    j = PJ["swatches"]["jigsaw"]
    neck = box(x - 0.01, y - j["neck_w"] / 2, x + j["neck_len"], y + j["neck_w"] / 2)
    head = Point(x + j["neck_len"] + j["head_d"] / 2 - 1, y).buffer(j["head_d"] / 2, 48)
    return unary_union([neck, head])

def knobs(sole):
    ks = []
    for (inset, side) in T["knobs_assumed"]:
        ys = [q.y for q in [sole.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, 1600)] if abs(q.x - SPLIT_X) < 2 and np.sign(q.y) == side]
        ks.append(knob_shape(SPLIT_X, max(ys, key=abs) - side * inset))
    return ks

def top_view(ax):
    ax.set_facecolor(BG)
    foot, sole, placed = plan_sole()
    whole = unary_union([sole] + [p[3] for p in placed])
    fill(ax, affinity.translate(whole, 0.5, -1.0), OCC, z=0.9, alpha=0.3)
    fill(ax, whole, BODY, z=0.95)
    # medial-only void under the arch (seen through the footbed): dashed
    void = sole.intersection(box(WM["x"][0] + 4, 2, WM["x"][1] - 4, 80)).buffer(-BULGE - 2).buffer(2)
    fill(ax, void, "none", "#26282a", 1.0, z=1.3, ls="--")
    for k, i in enumerate(sorted(range(len(placed)), key=lambda i: -placed[i][0][0])):
        h, ln, w, s = placed[i]
        relief_scale(ax, s, h[0], h[1], w, ln, 2 + k * 0.2)
    stroke(ax, whole.exterior, LINE, 1.2, 9)
    fill(ax, foot, "none", "#e05a3a", 0.9, z=9.2)
    for kb in knobs(sole):
        fill(ax, kb, TOCONF, TOCONF, 0.8, z=9.25, alpha=0.35)
    ax.plot([SPLIT_X, SPLIT_X], [-58, 58], color="#e05a3a", lw=1.2, ls=(0, (3, 2)), zorder=9.3)
    for (fx, fy) in (P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]):
        ax.add_patch(Circle((fx, fy), FSR_D / 2, fc="none", ec=FSRC, lw=1.1, zorder=9.3))
    ax.add_patch(Circle((TOF_X, 6), 3.5, fc="#ffcc33", ec=LINE, lw=0.8, zorder=9.8))
    # grooves in plan
    jl, jh = T["junction_cavity_assumed"]; jx = SPLIT_X - 2
    junction = affinity.scale(Point(jx, 6).buffer(1, 48), jl / 2, 6)
    fill(ax, junction, TOCONF, TOCONF, 1.0, z=9.55, alpha=0.3)
    hf, bf = P["fsr_heel_xy_assumed"], P["fsr_ball_xy_assumed"]
    tube(ax, [(hf[0] + FSR_D / 2, hf[1]), (jx - jl / 2 + 1, 5)], 3)
    tube(ax, [(bf[0] - FSR_D / 2, bf[1] - 2), (jx + jl / 2 - 1, 6)], 3)
    tube(ax, [(TOF_X, 6), (jx + 8, 6)], T["tof_tube_assumed"])
    med = max([q.y for q in [sole.exterior.interpolate(t, normalized=True) for t in np.linspace(0, 1, 1600)] if abs(q.x - (jx + 10)) < 2 and q.y > 0])
    tube(ax, [(jx + 4, 10), (jx + 10, med - 5), (X1 + 8, PIN_W / 2 + 6), (X1 - 2, PIN_W / 2 - 6)], T["main_channel_assumed"][0])
    tube(ax, [(L - 20, -6), (205, -4), (X1 + 2, -4)], 2.5, c=WIRE)
    # pod in plan, with parts (XIAO back end, MPU inward from row j at the front)
    pin = box(X0, -PIN_W / 2, X1, PIN_W / 2)
    podp = unary_union([pin.buffer(WALL, 48), Point(X1 - 3, 0).buffer(PIN_W / 2 + WALL + 0.5, 64)]).buffer(2).buffer(-2)
    fill(ax, podp, M90, "#6d6e6c", 0.9, z=9.45, alpha=0.6)
    stroke(ax, pin.exterior, "#2c3e50", 0.9, 9.6)
    bbx = X0 + 1.5
    bbp = box(bbx, -BB_W / 2, bbx + BB_L, BB_W / 2)
    xr = box(bbx, -XW / 2, bbx + XL, XW / 2)
    row_j = -BB_W / 2 + 3
    mr = box(bbx + BB_L - 1 - ML, row_j, bbx + BB_L - 1, row_j + MW)       # lies inward over the board from row j
    fill(ax, bbp, "#27ae60", z=9.62, alpha=0.5); fill(ax, xr, "#2980b9", z=9.64, alpha=0.65); fill(ax, mr, "#16a085", z=9.64, alpha=0.65)
    fill(ax, box(X0 - WALL - 0.5, -USB_W / 2, X0 + 0.2, USB_W / 2), "#1b1c1d", z=9.66)
    for k, g in (("breadboard", bbp), ("xiao", xr), ("mpu", mr)):
        CHECK[f"plan_inside_holds_{k}"] = bool(pin.buffer(0.05).contains(g))
    CHECK["plan_mpu_over_breadboard"] = bool(bbp.buffer(0.05).contains(mr))
    CHECK["plan_xiao_mpu_no_overlap"] = not xr.intersects(mr.buffer(-0.01))
    ax.set_aspect("equal"); ax.set_xlim(-22, L + 22); ax.set_ylim(-75, 75); ax.invert_xaxis(); ax.axis("off")
    return sole, placed

# ---------------- main sheet ----------------
def label(fig, x, y, t, s=10, c="#f0f0f0", w="normal"):
    fig.text(x, y, t, fontsize=s, color=c, weight=w, family="DejaVu Sans")

W_IN = 15.0; MM = W_IN / (L + 44)
SIDE_H, TOP_H = 148 * MM, 150 * MM
FIG_W, GAP, HEAD = 16.0, 0.5, 2.5
FIG_H = HEAD + 3 * SIDE_H + TOP_H + 4 * GAP + 0.3
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=140, facecolor=BG)
y = 0.3
ax4 = fig.add_axes([0.5 / FIG_W, y / FIG_H, W_IN / FIG_W, TOP_H / FIG_H]); sole, placed = top_view(ax4); y += TOP_H + GAP
ax3 = fig.add_axes([0.5 / FIG_W, y / FIG_H, W_IN / FIG_W, SIDE_H / FIG_H]); side_view(ax3, "lat", xray=True); y3 = y; y += SIDE_H + GAP
ax2 = fig.add_axes([0.5 / FIG_W, y / FIG_H, W_IN / FIG_W, SIDE_H / FIG_H]); side_view(ax2, "med"); y2 = y; y += SIDE_H + GAP
ax1 = fig.add_axes([0.5 / FIG_W, y / FIG_H, W_IN / FIG_W, SIDE_H / FIG_H]); lat_whole = side_view(ax1, "lat"); y1 = y
CHECK["mm_per_inch_all_panels"] = sorted({round((L + 44) / (a.get_window_extent().width / fig.dpi), 2) for a in (ax1, ax2, ax3, ax4)})
yt = 1 - 0.35 / FIG_H
label(fig, 0.03, yt, "TALON v5: drawing set for approval before 3D", 16, w="bold")
label(fig, 0.03, yt - 0.28 / FIG_H, f"Built from Cassius's answers (decisions.md, 2026-12-03). All panels at {CHECK['mm_per_inch_all_panels'][0]} mm per inch (checked). Magenta = TO CONFIRM.", 10)
items = [(BODY, "95A: whole sole incl. talons (2 halves)"), (M90, "90A: upper, tongue, fixed straps, pod shell + seat"), (INS, "90A insert, 4 mm (hides FSRs)"),
         (FSRC, "FSR pads (heel x 40, ball x 190)"), ("#ffcc33", "ToF in the arch ceiling (up/down sensing)"), (TUBE, "open-top channels, covered (Dupont-sized)"),
         (WIRE, "toe-touch wire: port + straight up the vamp"), ("#27ae60", f"breadboard {BB_L:g}x{BB_W:g}x{BB_H:g} on PLA tray"),
         ("#2980b9", "XIAO on the breadboard, back end; USB-C (black) up the leg"), ("#16a085", "MPU-6050 flat, inward; resistors under it"),
         (TOCONF, "TO CONFIRM: junction cavity, puzzle knobs, waist pinch")]
for i, (c, t) in enumerate(items):
    xx = 0.03 + (i % 3) * 0.32; yy = yt - (0.75 + 0.25 * (i // 3)) / FIG_H
    fig.patches.append(Rectangle((xx, yy - 0.0015), 0.010, 0.005, transform=fig.transFigure, fc=c, ec="#333", lw=0.5))
    label(fig, xx + 0.014, yy - 0.001, t, 8.5)
label(fig, 0.03, (y1 + SIDE_H + 0.05) / FIG_H, "1  Outer (lateral) side, toe left as in the F3 photo. Outer wall solid to the floor, with a side scoop.", 9)
label(fig, 0.03, (y2 + SIDE_H + 0.05) / FIG_H, "2  Inner (medial) side, toe right. The one big window opens here; the ToF sees the floor through it.", 9)
label(fig, 0.03, (y3 + SIDE_H + 0.05) / FIG_H, "3  X-ray, outer side: parts and wiring (main channel is on the inner side, dashed).", 9)
label(fig, 0.03, (0.3 + TOP_H + 0.05) / FIG_H, f"4  Top: outer side at the bottom. Red = scaled foot (v7c insole x{P['last_scale']}). Red dash = arch split with puzzle knobs.", 9)
fig.savefig(os.path.join(OUT, "talon_v5_sheet.png"), facecolor=BG); plt.close(fig)

# ---------------- F3 side-by-side ----------------
f3 = plt.imread(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png"))
fig = plt.figure(figsize=(18, 6.5), dpi=150, facecolor=BG)
a = fig.add_axes([0.01, 0.06, 0.40, 0.84]); a.imshow(f3); a.axis("off")
b = fig.add_axes([0.43, 0.06, 0.56, 0.84]); side_view(b, "lat")
label(fig, 0.01, 0.93, "F3 (3/4 photo)", 13, w="bold")
label(fig, 0.43, 0.93, "TALON v5, outer side (flat elevation): toe left in both; orientation matched, not camera angle", 13, w="bold")
fig.savefig(os.path.join(OUT, "talon_vs_F3_v5.png"), facecolor=BG); plt.close(fig)

# ---------------- print bed: two 95A halves on one bed ----------------
whole_plan = unary_union([sole] + [p[3] for p in placed])
ks = knobs(sole)
cut = box(-50, -150, SPLIT_X, 150)
heel = unary_union([whole_plan.intersection(cut)] + ks)
front = whole_plan.difference(cut).difference(unary_union(ks).buffer(PJ["swatches"]["jigsaw"]["clearances"][0]))
heel = max(getattr(heel, "geoms", [heel]), key=lambda g: g.area)
front = max(getattr(front, "geoms", [front]), key=lambda g: g.area)
# heights from the lateral side silhouette (the taller of the two sides)
CHECK["heel_half_height_mm"] = round(lat_whole.intersection(box(-50, -10, SPLIT_X, 200)).bounds[3], 1)
CHECK["front_half_height_mm"] = round(lat_whole.intersection(box(SPLIT_X, -10, 400, 200)).bounds[3], 1)
CHECK["heights_fit_max_z"] = max(CHECK["heel_half_height_mm"], CHECK["front_half_height_mm"]) <= MAXZ
bed = box(0, 0, BED[0], BED[1]); MARGIN = 5
best = None
for aa in range(0, 360, 5):
    A = affinity.rotate(heel, aa, origin="centroid")
    A = affinity.translate(A, MARGIN - A.bounds[0], MARGIN - A.bounds[1])
    for bb_ in range(0, 360, 5):
        B = affinity.rotate(front, bb_, origin="centroid")
        B = affinity.translate(B, BED[0] - MARGIN - B.bounds[2], BED[1] - MARGIN - B.bounds[3])
        if bed.buffer(-MARGIN + 0.01).contains(A) and bed.buffer(-MARGIN + 0.01).contains(B):
            gap = A.distance(B)
            if gap > 0 and (best is None or gap > best[0]):
                best = (gap, aa, bb_, A, B)
if best:
    gap, aa, bb_, A, B = best
    CHECK["bed_fit"] = True; CHECK["bed_gap_between_halves_mm"] = round(gap, 1); CHECK["bed_rotations_deg"] = [aa, bb_]
else:
    CHECK["bed_fit"] = False
CHECK["heel_half_plan_mm"] = [round(heel.bounds[2] - heel.bounds[0], 1), round(heel.bounds[3] - heel.bounds[1], 1)]
CHECK["front_half_plan_mm"] = [round(front.bounds[2] - front.bounds[0], 1), round(front.bounds[3] - front.bounds[1], 1)]
fig = plt.figure(figsize=(10, 11), dpi=150, facecolor=BG)
ax = fig.add_axes([0.06, 0.06, 0.88, 0.80]); ax.set_facecolor("#2f3133")
fill(ax, bed, "#3d4043", "#bbb", 1.2, z=0.5)
fill(ax, bed.buffer(-MARGIN), "none", "#777", 0.6, z=0.6, ls="--")
if best:
    fill(ax, A, BODY, LINE, 1.0, z=1); fill(ax, B, BODY, LINE, 1.0, z=1)
    ax.text(A.centroid.x, A.centroid.y, f"heel half\n{CHECK['heel_half_height_mm']} mm tall", ha="center", va="center", fontsize=10, zorder=3)
    ax.text(B.centroid.x, B.centroid.y, f"front half\n{CHECK['front_half_height_mm']} mm tall", ha="center", va="center", fontsize=10, zorder=3)
ax.set_aspect("equal"); ax.set_xlim(-10, BED[0] + 10); ax.set_ylim(-10, BED[1] + 10); ax.axis("off")
label(fig, 0.06, 0.95, "TALON v5: both 95A sole halves on one X2D bed (one job, one filament)", 14, w="bold")
msg = (f"Bed {BED[0]} x {BED[1]} mm, {MARGIN} mm margin (dashed). Fit: {CHECK['bed_fit']}, gap between halves {CHECK.get('bed_gap_between_halves_mm')} mm, "
       f"max height {max(CHECK['heel_half_height_mm'], CHECK['front_half_height_mm'])} of {MAXZ} mm.")
label(fig, 0.06, 0.92, msg, 9)
label(fig, 0.06, 0.895, "Puzzle-knob clearance from swatch A9 (0.15 mm used here, to confirm). Print orientation (tread up/down) still to pick from swatch A8. Fit checked in code (plan footprint).", 9)
fig.savefig(os.path.join(OUT, "talon_v5_bed.png"), facecolor="#2f3133"); plt.close(fig)

json.dump(CHECK, open(os.path.join(OUT, "talon_v5_checks.json"), "w"), indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
print(json.dumps(CHECK, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o)))
