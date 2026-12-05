"""Render-only hair ties for TALON v11 (strap v9h eyelet at x 74 -> cage heel post at x 88, z 53). Not a print part.
Writes models/talon_hairtie_v11_render_only.stl. Run: .venv/bin/python scripts/make_hairtie_render_v11.py"""
import numpy as np, trimesh
from scipy.interpolate import PchipInterpolator
zc = PchipInterpolator([0, 10, 35, 60, 80, 100], [74, 74, 62, 57, 53, 53])
strap = trimesh.load("models/talon_heel_strap_v9h.stl"); import sys
cage = trimesh.load(sys.argv[1] if len(sys.argv) > 1 else "models/talon_cage_v11.stl")
ties = []
for sy in (1, -1):
    loc, _, _ = strap.ray.intersects_location([[74.0, sy * 90, float(zc(74)) + 5.0]], [[0, -sy, 0]]); ye = abs(loc[:, 1]).max()
    loc, _, _ = cage.ray.intersects_location([[88.0, sy * 90, 53.0]], [[0, -sy, 0]]); yp = abs(loc[:, 1]).max()
    a = np.array([74.0, sy * (ye - 1.2), float(zc(74))]); b = np.array([88.0, sy * (yp - 1.6), 53.0])
    d = b - a; Lh = np.linalg.norm(d); ex = d / Lh; ey = np.cross([0, 1.0, 0], ex); ey /= np.linalg.norm(ey)
    per = 2 * Lh + 2 * np.pi * 1.8; pts = []
    for s in np.linspace(0, per, 140, endpoint=False):
        if s < Lh: p = a + ex * s + ey * 1.8
        elif s < Lh + np.pi * 1.8: th = (s - Lh) / 1.8; p = b + 1.8 * (np.sin(th) * ex + np.cos(th) * ey)
        elif s < 2 * Lh + np.pi * 1.8: p = b - ex * (s - Lh - np.pi * 1.8) - ey * 1.8
        else: th = (s - 2 * Lh - np.pi * 1.8) / 1.8; p = a - 1.8 * (np.sin(th) * ex + np.cos(th) * ey)
        pts.append(p)
    pts = np.array(pts)
    for i in range(len(pts)):
        ties.append(trimesh.creation.cylinder(radius=0.9, segment=[pts[i], pts[(i + 1) % len(pts)]], sections=12))
        ties.append(trimesh.creation.icosphere(1, radius=0.9).apply_translation(pts[i]))
    print("tie", sy, "eyelet", np.round(a, 1), "post", np.round(b, 1), "span", round(Lh, 1), "mm")
trimesh.util.concatenate(ties).export(sys.argv[2] if len(sys.argv) > 2 else "models/talon_hairtie_v11_render_only.stl")
