"""Foot shape for pair 1: Veruzka's v7c insole scaled to men's US 9.

Reads params.json (shoe.last_scale) and TUIFab/Custom_insole_R_4mm_v7c_lower_heel.3mf (read-only).
Writes references/v7j/:
  insole_s<scale>_rhino.stl          scaled insole mesh in RHINO coordinates
  insole_outline_s<scale>.json       plan outline (Rhino X, Y), heel back at X = 0

Frame (AGENTS.md): Veruzka x heel->toe, y up, z lateral(+).  Rhino X = x, Rhino Y = -z, Rhino Z = y.
The insole's heel back is moved to X = 0 and its lowest point to Z = 0; the sole script places it.
Run: python3 scripts/prep_last.py
"""
import json, os
import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(ROOT, "params.json")))
s = P["shoe"]["last_scale"]
src = os.path.join(ROOT, "TUIFab", "Custom_insole_R_4mm_v7c_lower_heel.3mf")
out = os.path.join(ROOT, "references", "v7j"); os.makedirs(out, exist_ok=True)

m = trimesh.load(src).to_geometry()
v = m.vertices.copy() * s
rh = np.c_[v[:, 0], -v[:, 2], v[:, 1]]                 # to Rhino frame
rh -= [rh[:, 0].min(), 0, rh[:, 2].min()]
rh[:, 1] -= (rh[:, 1].max() + rh[:, 1].min()) / 2      # centre the width on Y = 0
mr = trimesh.Trimesh(rh, m.faces, process=True)
mr.export(os.path.join(out, f"insole_s{s:g}_rhino.stl"))

# plan outline: union of the projected triangles, then simplified
tris = mr.triangles[:, :, :2]
up = mr.face_normals[:, 2] > 0.2                        # top-facing faces are enough for the footprint
poly = unary_union([Polygon(t).buffer(0.01) for t in tris[up] if Polygon(t).area > 1e-6]).buffer(0.3).buffer(-0.3)
if poly.geom_type == "MultiPolygon":
    poly = max(poly.geoms, key=lambda p: p.area)
poly = poly.simplify(0.25)
pts = np.array(poly.exterior.coords)[:-1]
L, W = mr.extents[0], mr.extents[1]
json.dump({"_about": f"v7c insole x{s:g}, plan outline in Rhino X/Y (mm), heel back X=0, centred on Y=0. Lateral = -Y (right shoe).",
           "length": round(float(L), 1), "width": round(float(W), 1),
           "points": [[round(float(x), 2), round(float(y), 2)] for x, y in pts]},
          open(os.path.join(out, f"insole_outline_s{s:g}.json"), "w"), indent=1)
print(f"scaled insole {L:.1f} x {W:.1f} x {mr.extents[2]:.1f} mm, outline {len(pts)} pts, area {poly.area:.0f} mm2")
# where is the widest point (ball) and the narrowest (arch)?
xs = np.linspace(5, L - 5, 60); widths = []
for x in xs:
    sec = poly.intersection(Polygon([(x - 0.5, -100), (x + 0.5, -100), (x + 0.5, 100), (x - 0.5, 100)]))
    widths.append(sec.bounds[3] - sec.bounds[1] if not sec.is_empty else 0)
widths = np.array(widths)
i_ball = int(np.argmax(widths[len(xs)//2:]) + len(xs)//2); i_arch = int(np.argmin(widths[len(xs)//4: len(xs)*3//4]) + len(xs)//4)
print(f"ball (widest, front half) at X={xs[i_ball]:.0f} width {widths[i_ball]:.1f}; arch (narrowest, middle) at X={xs[i_arch]:.0f} width {widths[i_arch]:.1f}; heel width at X=40: {widths[np.argmin(abs(xs-40))]:.1f}")
