"""Round-1 test swatches for Shoe V2.

Reads every dimension from ../params.json (swatches + electronics).
Writes STLs, one 3MF plate per filament job, and preview PNGs to ../swatches/round1/.

Coordinates: print-bed frame, mm, Z up, each coupon lying flat as it prints.
(Not the shoe frame in AGENTS.md: these are coupons, not shoe parts.)

Jobs (one filament per job, decision 2026-12-03):
  A = TPU 95A (Overture)   B = TPU 90A (SUNLU)   C = PLA
Run: python3 scripts/make_swatches.py
"""
import json, math, os
import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
P = json.load(open(os.path.join(ROOT, "params.json")))
S, E = P["swatches"], P["electronics"]
OUT = os.path.join(ROOT, "swatches", "round1")
TH, TD = S["label_text_height"], S["label_depth"]
FONT = FontProperties(family="DejaVu Sans", weight="bold")
ENG = "manifold"


# ---------- primitives ----------
def bx(x0, y0, z0, x1, y1, z1):
    m = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return m

def cyl(cx, cy, z0, h, d, sec=72):
    m = trimesh.creation.cylinder(radius=d / 2, height=h, sections=sec)
    m.apply_translation([cx, cy, z0 + h / 2])
    return m

def ext(poly, z0, h):
    """Extrude a shapely (Multi)Polygon with manifold3d, so the result is always watertight."""
    import manifold3d as mf
    polys = list(poly.geoms) if hasattr(poly, "geoms") else [poly]
    rings = []
    for p in polys:
        rings.append(np.array(p.exterior.coords)[:-1])
        rings += [np.array(i.coords)[:-1] for i in p.interiors]
    cs = mf.CrossSection(rings, mf.FillRule.EvenOdd)
    mesh = mf.Manifold.extrude(cs, h).to_mesh()
    m = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts))
    m.apply_translation([0, 0, z0])
    return m

def uni(ms): return trimesh.boolean.union(ms, engine=ENG)
def sub(a, bs): return trimesh.boolean.difference([a] + list(bs), engine=ENG)

def text_poly(s, h=TH):
    """Text outline as a shapely shape, even-odd filled, bottom-left at (0,0)."""
    tp = TextPath((0, 0), s, size=h * 1.35, prop=FONT)
    shape = Polygon()
    for ring in tp.to_polygons():
        if len(ring) >= 3:
            shape = shape.symmetric_difference(Polygon(ring).buffer(0))
    minx, miny, _, _ = shape.bounds
    return affinity.translate(shape, -minx, -miny)

def deboss(mesh, s, x, y, top, h=TH, center=False):
    t = text_poly(s, h)
    if center:
        minx, miny, maxx, maxy = t.bounds
        t = affinity.translate(t, -(maxx - minx) / 2, -(maxy - miny) / 2)
    t = affinity.translate(t, x, y)
    return sub(mesh, [ext(t, top - TD, TD + 1)])

def hexagon(cx, cy, af):
    """Flat-topped hexagon, across-flats af (vertical)."""
    r = af / math.sqrt(3)
    return Polygon([(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))
                    for a in range(0, 360, 60)])

def hex_holes(inner, cell, bar, scale=lambda x: 1.0):
    p = cell + bar                       # pitch across flats
    R = p / math.sqrt(3)
    minx, miny, maxx, maxy = inner.bounds
    holes, i = [], 0
    x = minx
    while x < maxx + R:
        y = miny + (p / 2 if i % 2 else 0)
        while y < maxy + p:
            s = scale(x)
            if s >= 0.25:
                h = hexagon(x, y, cell * s).intersection(inner)
                if h.area > 0.35 * hexagon(0, 0, cell * s).area:
                    holes.append(h)
            y += p
        x += 1.5 * R; i += 1
    return unary_union(holes)


# ---------- coupons ----------
def wall_ladder(tag):
    c = S["wall_ladder"]; bt = c["base_t"]; n = len(c["walls"])
    W = 12 * n + 4
    m = bx(0, -8, 0, W, c["fin_length"] + 2, bt)
    fins = [bx(6 + 12 * i - t / 2, 1, bt, 6 + 12 * i + t / 2, 1 + c["fin_length"], bt + c["fin_height"])
            for i, t in enumerate(c["walls"])]
    m = uni([m] + fins)
    for i, t in enumerate(c["walls"]):
        m = deboss(m, f"{t:g}", 6 + 12 * i, -4, bt, h=2.6, center=True)
    return m

def hex_plate(tag, cell, bar):
    c = S["hex_mesh"]; w, h = c["plate"]; t, b = c["thickness"], c["border"]
    outer = sbox(0, 0, w, h)
    holes = hex_holes(sbox(b, b, w - b, h - b), cell, bar)
    m = ext(outer.difference(holes), 0, t)
    m = uni([m, bx(0, -9, 0, w, 0.5, t)])            # label tab
    return deboss(m, f"{tag} {cell:g}/{bar:g}", w / 2, -4.5, t, h=3.2, center=True)

def hex_fade(tag):
    c = S["hex_fade"]; w, h = c["plate"]; t = c["thickness"]
    holes = hex_holes(sbox(2, 2, w - 2, h - 2), c["cell"], c["bar_min"], scale=lambda x: 1 - x / w)
    m = ext(sbox(0, 0, w, h).difference(holes), 0, t)
    m = uni([m, bx(0, -9, 0, w, 0.5, t)])
    return deboss(m, f"{tag} FADE", w / 2, -4.5, t, h=3.2, center=True)

def peg_block(tag):
    c = S["peg_joint"]; T = c["block_t"]
    m = bx(0, -9, 0, 44, 32, T)
    holes = []
    for r, d in enumerate(c["peg_dias"]):
        for k, cl in enumerate(c["clearances"]):
            holes.append(cyl(8 + 14 * k, 9 + 14 * r, T - c["hole_depth"], c["hole_depth"] + 1, d + cl))
    m = sub(m, holes)
    for k, cl in enumerate(c["clearances"]):
        m = deboss(m, f"+{cl:g}", 8 + 14 * k, 30, T, h=2.4, center=True)
    return deboss(m, f"{tag} PEG", 22, -4.5, T, h=3.2, center=True)

def dowels():
    c = S["peg_joint"]; L = c["hole_depth"] + c["peg_len"]
    return [cyl(0, 0, 0, L, d) for d in c["peg_dias"] for _ in range(2)]

def fsr_block(tag):
    c = S["fsr_pocket"]; T = c["block_t"]; cw, cd = c["tail_channel"]
    m = bx(0, -9, 0, 62, 34, T)
    cuts = []
    for k, (d, dep) in enumerate(c["pockets"]):
        cx = 16 + 30 * k
        cuts.append(cyl(cx, 20, T - dep, dep + 1, d))
        cuts.append(bx(cx - cw / 2, 0.5, T - cd, cx + cw / 2, 20, T + 1))
    m = sub(m, cuts)
    for k, (d, dep) in enumerate(c["pockets"]):
        m = deboss(m, f"{d:g}/{dep:g}", 16 + 30 * k, -4.5, T, h=2.6, center=True)
    return m

def pla_discs():
    c = S["fsr_pocket"]; t = c["pla_disc_t"]; out = []
    for k, (d, _) in enumerate(c["pockets"]):
        dd = d - c["disc_clearance"]
        for _ in range(2):
            disc = cyl(0, 0, 0, t, dd)
            if k == 1:                                     # flat edge marks the larger disc
                disc = sub(disc, [bx(dd / 2 - 1.0, -dd, -1, dd, dd, t + 1)])
            out.append(disc)
    return out

def puck_plate(tag):
    c = S["puck"]; T = c["plate_t"]; n = len(c["domes"])
    W = 17 * n + 4
    m = bx(0, -9, 0, W, 20, T)
    domes = []
    for k, (d, h) in enumerate(c["domes"]):
        r = (d * d / 4 + h * h) / (2 * h)
        sph = trimesh.creation.icosphere(subdivisions=5, radius=r)
        sph.apply_translation([10 + 17 * k, 10, T + h - r])
        domes.append(trimesh.boolean.intersection([sph, bx(-50, -50, T - 0.01, 200, 200, T + h + 1)], engine=ENG))
    m = uni([m] + domes)
    for k, (d, h) in enumerate(c["domes"]):
        m = deboss(m, f"{d:g}/{h:g}", 10 + 17 * k, -4.5, T, h=2.6, center=True)
    return m

def touch_pad(tag):
    c = S["touch_pad"]; T = c["plate_t"]; L = c["length"]
    m = bx(0, -9, 0, L + 14, 28, T)
    cuts = []
    for k, w in enumerate(c["widths"]):
        y = 7 + 13 * k
        cuts.append(bx(4, y - w / 2, T - c["depth"], 4 + L, y + w / 2, T + 1))
        cuts.append(cyl(4 + L - 3, y, -1, T + 2, c["wire_hole"]))
    m = sub(m, cuts)
    return deboss(m, f"{tag} TAPE", (L + 14) / 2, -4.5, T, h=3.2, center=True)

def strap_slots(tag):
    c = S["strap"]; T = c["slot_plate_t"]; w, t = c["width_assumed"], c["thickness_assumed"]
    m = bx(0, -9, 0, 66, 20, T)
    cuts = [bx(11 + 22 * k - (w + cl) / 2, 10 - (t + cl) / 2, -1, 11 + 22 * k + (w + cl) / 2, 10 + (t + cl) / 2, T + 1)
            for k, cl in enumerate(c["slot_clearances"])]
    m = sub(m, cuts)
    for k, cl in enumerate(c["slot_clearances"]):
        m = deboss(m, f"+{cl:g}", 11 + 22 * k, -4.5, T, h=2.6, center=True)
    return m

def straps():
    c = S["strap"]
    return [bx(0, 0, 0, c["length"], c["width_assumed"], c["thickness_assumed"]) for _ in c["slot_clearances"]]

def lugs(x0, x1, z0, h):
    c = S["tread"]; a, b = c["lug_ellipse"]; out = []
    for x in np.arange(x0 + 6, x1 - 4, 11):
        for j, y in enumerate(np.arange(5, c["plate"][1] - 3, 7.5)):
            e = affinity.scale(Polygon([(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]), a / 2, b / 2)
            out.append(ext(affinity.translate(e, x + (5.5 if j % 2 else 0), y), z0, h))
    return out

def tread_up(tag):
    c = S["tread"]; w, hgt = c["plate"]; T = c["plate_t"]; h1, h2 = c["lug_heights"]
    m = uni([bx(0, -9, 0, w, hgt, T)] + lugs(0, w / 2, T, h1) + lugs(w / 2, w, T, h2))
    return deboss(m, f"{tag} UP {h1:g}|{h2:g}", w / 2, -4.5, T, h=2.8, center=True)

def tread_down(tag, h):
    c = S["tread"]; w, hgt = c["plate"]; T = c["plate_t"]
    m = uni([bx(0, 0, h, w, hgt, h + T), bx(0, -9, 0, w, 0.5, h + T)] + lugs(0, w, 0, h))
    return deboss(m, f"{tag} DOWN {h:g}", w / 2, -4.5, h + T, h=2.8, center=True)


def jigsaw_pair(tag, cl):
    """Two 30x30 plates joined by one puzzle knob; the socket is the knob offset by the clearance."""
    c = S["jigsaw"]; w, hgt = c["plate"]; t = c["t"]
    from shapely.geometry import Point
    knob = sbox(w - 0.01, hgt / 2 - c["neck_w"] / 2, w + c["neck_len"] + 1, hgt / 2 + c["neck_w"] / 2).union(
        Point(w + c["neck_len"] + c["head_d"] / 2 - 1, hgt / 2).buffer(c["head_d"] / 2, 64))
    male = sbox(0, 0, w, hgt).union(knob)
    female = affinity.translate(sbox(0, 0, w, hgt), w + 0.0, 0).difference(knob.buffer(cl, 64))
    a = uni([ext(male, 0, t), bx(0, -9, 0, w, 0.5, t)])
    b = uni([ext(female, 0, t), bx(w, -9, 0, 2 * w, 0.5, t)])
    a = deboss(a, f"{tag} +{cl:g}", w / 2, -4.5, t, h=2.8, center=True)
    b = deboss(b, f"{tag} +{cl:g}", 1.5 * w, -4.5, t, h=2.8, center=True)
    b.apply_translation([8, 0, 0])                         # print apart
    return a, b

def snap_pegs(tag):
    """90A pegs on a base: shaft + flat-shouldered head that pops through the 95A lip plate."""
    c = S["snap_peg"]; base_t = 2.0; out = [bx(0, -9, 0, 12 * len(c["head_ds"]) + 6, 10, base_t)]
    for k, hd in enumerate(c["head_ds"]):
        cxp = 9 + 12 * k
        out.append(cyl(cxp, 3, base_t, c["shaft_len"] + c["lip_t"] - 3 + 0.01, c["shaft_d"]))
        z0 = base_t + c["shaft_len"]
        cone = trimesh.creation.cone(radius=hd / 2, height=c["head_h"] * 1.6, sections=64)
        cone.apply_translation([cxp, 3, z0])
        out.append(trimesh.boolean.intersection([cone, bx(cxp - 10, -7, z0, cxp + 10, 13, z0 + c["head_h"])], engine=ENG))
    m = uni(out)
    return deboss(m, f"{tag} " + "/".join(f"{d:g}" for d in c["head_ds"]), (12 * len(c["head_ds"]) + 6) / 2, -5, base_t, h=2.4, center=True)

def snap_lip(tag):
    c = S["snap_peg"]; n = len(c["head_ds"]); W = 12 * n + 6
    m = sub(bx(0, -9, 0, W, 10, c["lip_t"]), [cyl(9 + 12 * k, 3, -1, c["lip_t"] + 2, c["hole_d"]) for k in range(n)])
    return deboss(m, f"{tag} LIP", W / 2, -5, c["lip_t"], h=2.4, center=True)

# ---------- jobs ----------
def build():
    hv = S["hex_mesh"]["variants"]
    A = [("A1_wall_ladder", wall_ladder("A1"))]
    A += [(f"A2{'abcd'[i]}_hex_{c:g}_{b:g}", hex_plate(f"A2{'abcd'[i]}", c, b)) for i, (c, b) in enumerate(hv)]
    A += [("A3_hex_fade", hex_fade("A3")), ("A4_peg_block", peg_block("A4"))]
    A += [(f"A4_dowel_{i}", d) for i, d in enumerate(dowels())]
    A += [("A5_fsr_pocket", fsr_block("A5")), ("A6_puck", puck_plate("A6")),
          ("A7_touch_tape", touch_pad("A7")), ("A8_strap_slots", strap_slots("A8"))]
    for i, cl in enumerate(S["jigsaw"]["clearances"]):
        a, b = jigsaw_pair(f"A9{'ab'[i]}", cl); A += [(f"A9{'ab'[i]}_jigsaw_male", a), (f"A9{'ab'[i]}_jigsaw_female", b)]
    A += [("A10_snap_lip", snap_lip("A10"))]
    B = [("B1_wall_ladder", wall_ladder("B1")),
         ("B2a_hex_8_1.6", hex_plate("B2a", 8, 1.6)), ("B2b_hex_10_2", hex_plate("B2b", 10, 2.0)),
         ("B3a_tread_up", tread_up("B3a"))]
    B += [(f"B3{'bc'[i]}_tread_down_{h:g}", tread_down(f"B3{'bc'[i]}", h)) for i, h in enumerate(S["tread"]["lug_heights"])]
    B += [("B4_peg_block", peg_block("B4"))] + [(f"B4_dowel_{i}", d) for i, d in enumerate(dowels())]
    B += [(f"B5_strap_{i}", s) for i, s in enumerate(straps())]
    for i, cl in enumerate(S["jigsaw"]["clearances"]):
        a, b = jigsaw_pair(f"B6{'ab'[i]}", cl); B += [(f"B6{'ab'[i]}_jigsaw_male", a), (f"B6{'ab'[i]}_jigsaw_female", b)]
    B += [("B7_snap_pegs", snap_pegs("B7")), ("B8_puck_90A", puck_plate("B8"))]
    C = [(f"C1_pla_disc_{i}", d) for i, d in enumerate(pla_discs())]
    return {"A_TPU95A": A, "B_TPU90A": B, "C_PLA": C}

def layout(parts, bed=P["printer"]["bed_xy"], gap=6):
    """Shelf packing, largest first, then centred on the bed."""
    parts = sorted(parts, key=lambda p: -p[1].extents[1])
    x = y = row_h = 0; placed = []
    for name, m in parts:
        m = m.copy(); m.apply_translation(-m.bounds[0])
        ex, ey = m.extents[:2]
        if x + ex > bed[0] - 10:
            x, y, row_h = 0, y + row_h + gap, 0
        m.apply_translation([x, y, 0]); placed.append((name, m))
        x += ex + gap; row_h = max(row_h, ey)
    allb = trimesh.util.concatenate([m for _, m in placed]).bounds
    off = [(bed[0] - (allb[1][0] - allb[0][0])) / 2 - allb[0][0], (bed[1] - (allb[1][1] - allb[0][1])) / 2 - allb[0][1], 0]
    for _, m in placed: m.apply_translation(off)
    return placed

def heightmap(m, res=0.2):
    """Top-down height map by ray casting: lighter = taller. Honest view of pockets, slots and labels."""
    (x0, y0, _), (x1, y1, z1) = m.bounds
    xs = np.arange(x0 + res / 2, x1, res); ys = np.arange(y0 + res / 2, y1, res)
    gx, gy = np.meshgrid(xs, ys)
    o = np.c_[gx.ravel(), gy.ravel(), np.full(gx.size, z1 + 1)]
    d = np.tile([0, 0, -1.0], (len(o), 1))
    loc, idx, _ = m.ray.intersects_location(o, d, multiple_hits=False)
    hm = np.full(gx.size, np.nan); hm[idx] = loc[:, 2]
    return hm.reshape(gx.shape), (x0, x1, y0, y1)

def preview(placed, path, title):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(placed); cols = 4; rows = math.ceil(n / cols)
    fig, axs = plt.subplots(rows, cols, figsize=(4 * cols, 3.4 * rows))
    for ax in np.ravel(axs): ax.axis("off")
    for ax, (name, m) in zip(np.ravel(axs), placed):
        hm, ext_ = heightmap(m)
        ax.imshow(hm, origin="lower", extent=ext_, cmap="viridis", interpolation="nearest")
        ax.set_title(f"{name}\n{m.extents[0]:.0f} x {m.extents[1]:.0f} x {m.extents[2]:.1f} mm", fontsize=8)
        ax.set_aspect("equal")
    fig.suptitle(title + " (top view, colour = height)"); fig.tight_layout()
    fig.savefig(path, dpi=110); plt.close(fig)

def main():
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    density = {"A_TPU95A": 1.21, "B_TPU90A": 1.21, "C_PLA": 1.24}   # g/cm3, typical maker values (assumed)
    report = []
    for job, parts in build().items():
        placed = layout(parts)
        scene = trimesh.Scene()
        grams = 0
        for name, m in placed:
            assert m.is_watertight, f"{name} not watertight"
            assert m.volume > 0, f"{name} inverted"
            m.export(os.path.join(OUT, "stl", f"{name}.stl"))
            scene.add_geometry(m, node_name=name, geom_name=name)
            grams += m.volume / 1000 * density[job]
        b = trimesh.util.concatenate([m for _, m in placed]).bounds
        assert b[1][0] <= 256 and b[1][1] <= 256 and b[0].min() >= 0, f"{job} off the bed"
        scene.export(os.path.join(OUT, f"{job}.3mf"))
        preview(placed, os.path.join(OUT, f"{job}_preview.png"), f"{job}: {len(placed)} parts")
        report.append(f"{job}: {len(placed)} parts, footprint {b[1][0]-b[0][0]:.0f} x {b[1][1]-b[0][1]:.0f} mm, "
                      f"max height {b[1][2]:.1f} mm, solid-volume weight {grams:.0f} g (upper bound; slicer infill lowers it)")
    print("\n".join(report))
    open(os.path.join(OUT, "build_report.txt"), "w").write("\n".join(report) + "\n")

if __name__ == "__main__":
    main()
