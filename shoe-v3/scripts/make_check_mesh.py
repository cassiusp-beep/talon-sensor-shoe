"""Write a coarse CHECK mesh (for reviewer probes) from a version's gated print mesh (manifold3d simplify). The fine STL stays the print file.
MISTAKES 2026-12-06: six parallel probe jobs on 709k-face meshes ran the 36 GB Mac out of memory. This job caps itself at
6 GB (memguard) and writes ~100-150k-face meshes, so probes stay small.
Run: "../Shoe V2/.venv/bin/python" scripts/make_check_mesh.py v3i
"""
import os, resource, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memguard; memguard.guard(6)                                                          # hard cap: fail, don't freeze the machine
import numpy as np
import build123d as bd
import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v3i"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = os.path.join(ROOT, "models")
import manifold3d as m3
fine = trimesh.load(os.path.join(MOD, f"talon_v3_attach_{VER}_L.stl"))
man = m3.Manifold(m3.Mesh(np.asarray(fine.vertices, np.float32), np.asarray(fine.faces, np.uint32)))
out_L = os.path.join(MOD, f"talon_v3_attach_{VER}_L_check.stl")
for tol in (0.02, 0.03, 0.04, 0.05):                                                         # simplify the gated print mesh (stays manifold)
    g = man.simplify(tol).to_mesh()
    m = trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)
    if len(m.faces) <= 160000: break
assert m.is_watertight and m.volume > 0, "check mesh not watertight"
m.export(out_L); ang = "-"
r = m.copy(); r.apply_transform(np.diag([1, -1, 1, 1]))                                      # right foot = mirror in y (trimesh fixes the winding)
assert r.volume > 0
r.export(os.path.join(MOD, f"talon_v3_attach_{VER}_R_check.stl"))
print(f"check mesh {VER}: {len(m.faces)} faces (fine {len(fine.faces)}), tol {tol}/{ang}, watertight {m.is_watertight}, "
      f"volume {m.volume / 1000:.2f} cm3 (fine {fine.volume / 1000:.2f}), max bounds diff {np.abs(m.bounds - fine.bounds).max():.3f} mm, "
      f"peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 3:.2f} GB")
