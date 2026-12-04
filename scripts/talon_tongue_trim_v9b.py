"""TALON tongue v9b = tongue v9a with its toe-end flap trimmed to sit inside the v9b cradle tail.

Why (design-critic, good-quality, 2026-12-04 v9b round): at x 156-168 the v9a tongue reaches |y| 24-27 mm while the
v9b cradle tail narrows to |y| 21 at x 166, so 3-6 mm of tongue flap shows as a lump under the cradle's toe end.
The trim is a vertical cut along a smooth plan curve (full width up to x 146, then 4 mm inside the cradle's half-width).
Reads models/talon_tongue_v9a.stl (unchanged); writes models/talon_tongue_v9b.stl.
Run: .venv/bin/python scripts/talon_tongue_trim_v9b.py
"""
import os
import numpy as np
import trimesh
import manifold3d as mf
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = trimesh.load(os.path.join(ROOT, "models", "talon_tongue_v9a.stl"), force="mesh")
# kept half-width = v9b cradle half-width (measured at z > 88: x150 28.5, 154 26.6, 158 25.4, 162 23.3, 166 21.3) - 4 mm
xs = np.array([146.0, 150.0, 154.0, 158.0, 162.0, 166.0, 169.0, 171.0])
w = np.array([40.0, 24.5, 22.6, 21.4, 19.3, 17.3, 12.0, 0.0])
upper = list(zip(xs, w))
keep = Polygon([(40.0, -40.0)] + [(x, -y) for x, y in upper] + [(x, y) for x, y in upper[::-1]] + [(40.0, 40.0)])
keep = keep.buffer(-3.0, 32).buffer(3.0, 32)
cs = mf.CrossSection([np.array(orient(keep, 1.0).exterior.coords)[:-1].tolist()])
tool = mf.Manifold.extrude(cs, 200.0).translate([0.0, 0.0, -10.0])
m = mf.Manifold(mf.Mesh(vert_properties=np.asarray(src.vertices, np.float32), tri_verts=np.asarray(src.faces, np.uint32)))
out = (m ^ tool).to_mesh()
tm = trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts, process=False)
bodies = tm.split(only_watertight=False)
main = max(bodies, key=lambda c: c.area)
for c in bodies:
    if c is not main:
        print(f"dropped body {len(c.faces)} faces vol {abs(float(c.volume)):.3f} mm3")
        assert abs(float(c.volume)) < 1.0
dst = os.path.join(ROOT, "models", "talon_tongue_v9b.stl")
main.export(dst)
re = trimesh.load(dst, force="mesh")
print(f"tongue v9b: removed {(src.volume - re.volume):.0f} mm3, watertight={re.is_watertight}, bodies={len(re.split(only_watertight=False))}, "
      f"x {re.bounds[0][0]:.1f}..{re.bounds[1][0]:.1f}")
