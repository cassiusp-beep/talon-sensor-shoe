"""Pairwise interference check for the assembled TALON v9 parts (manifold3d intersection volume, mm^3).

Parts that touch by design (snap pegs in sockets, lid in its seat) are listed with their allowed volume; everything
else must be ~0. Run: .venv/bin/python scripts/check_interference_v9.py
"""
import itertools, json, os
import numpy as np
import trimesh
import manifold3d as mf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
V = sys.argv[1] if len(sys.argv) > 1 else "v9"
PARTS = ["talon_sole_v9_heel", "talon_sole_v9_front", "talon_insert_v9_heel", "talon_insert_v9_front",
         "talon_upper_v9_rear", "talon_upper_v9_front", "talon_tongue_v9", "talon_cage_pod_v9",
         "talon_pod_lid_v9_placed", "talon_m1_cover_v9"]


def man(name):
    m = trimesh.load(os.path.join(ROOT, "models", name + ".stl"))
    mm = mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))
    mm.merge()
    return mf.Manifold(mm)


PARTS = [p.replace("v9", V) for p in PARTS]
SUBS = dict(a.split("=", 1) for a in sys.argv[2:])   # e.g. talon_cage_pod_v9a=talon_cage_pod_v9b (mixed-version set)
PARTS = [SUBS.get(p, p) for p in PARTS]
TAG = V + "".join(f"_with_{n.replace('talon_', '')}" for n in SUBS.values())
PARTS = [p for p in PARTS if os.path.exists(os.path.join(ROOT, "models", p + ".stl"))]   # v9a has no lid
M = {p: man(p) for p in PARTS}
out = {}
for a, b in itertools.combinations(PARTS, 2):
    v = (M[a] ^ M[b]).volume()
    if v > 0.5:
        out[f"{a} x {b}"] = round(v, 1)
for k, v in sorted(out.items(), key=lambda kv: -kv[1]):
    print(f"{v:9.1f} mm3  {k}")
json.dump(out, open(os.path.join(ROOT, "models", f"talon_{TAG}_interference.json"), "w"), indent=1)
print("pairs checked:", len(PARTS) * (len(PARTS) - 1) // 2, "overlapping (>0.5 mm3):", len(out))
