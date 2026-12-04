"""M1 cover v9b = v9a M1 cover strip cut at z 80 (stopgap, 2026-12-04).

Why: in the v9b cradle the leaned, flared cradle wall passes over the top of the M1 groove; above z ~80 the v9a strip
stands 3-9 mm off the v9b cage (median 3-6 mm; below z 80 it lies in its recess, median 1.9 mm, same as v9a).
Above z 80 the wires run in the open groove to the medial notch. OPEN: regenerate the cover from the v9b groove.
Writes models/talon_m1_cover_v9b.stl. Run: .venv/bin/python scripts/talon_m1_cover_trim_v9b.py
"""
import os
import numpy as np
import trimesh
import manifold3d as mf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z_CUT = 80.0
src = trimesh.load(os.path.join(ROOT, "models", "talon_m1_cover_v9a.stl"), force="mesh")
m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(src.vertices, np.float32), tri_verts=np.asarray(src.faces, np.uint32)))
out = (m ^ mf.Manifold.cube([200.0, 200.0, Z_CUT + 50.0]).translate([50.0, -50.0, -50.0])).to_mesh()
tm = trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts, process=False)
dst = os.path.join(ROOT, "models", "talon_m1_cover_v9b.stl")
tm.export(dst)
re = trimesh.load(dst, force="mesh")
print(f"M1 cover v9b: vol {re.volume:.0f} mm3 (v9a {src.volume:.0f}), watertight={re.is_watertight}, bodies={len(re.split(only_watertight=False))}, z {re.bounds[0][2]:.1f}..{re.bounds[1][2]:.1f}")
