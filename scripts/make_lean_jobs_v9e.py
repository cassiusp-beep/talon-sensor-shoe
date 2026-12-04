"""Remaining TPU jobs re-sliced with "0.20mm TALON TPU lean" (Cassius 2026-12-04: deadline; 2 walls, 6% infill) and the one
plate merge that fits (job 4 = left heel sole + both tongues; job 8 removed). Inserts (6, 7) keep the cored preset.
Old 3MFs -> export/_stale_slices. Run: python3 scripts/make_lean_jobs_v9e.py
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_final_jobs_v9e import sl, M, P, S, ROOT, FAST
LEAN = (os.path.join(P, "process", "0.20mm TALON TPU lean @BBL X2D.json"), FAST[1])
stale = os.path.join(ROOT, "export", "_stale_slices")
J = {"3_R_front": (["talon_sole_v9e_front.stl"], "3_talon_v9e_R_front_lean.3mf"),
     "4_L_heel": (["talon_sole_v9e_L_heel.stl", "talon_tongue_v9b.stl", "talon_tongue_v9b_L.stl"], "4_talon_v9e_L_heel_plus_tongues_lean.3mf"),
     "5_L_front": (["talon_sole_v9e_L_front.stl"], "5_talon_v9e_L_front_lean.3mf"),
     "9_uppers_R": (["talon_upper_v9a_front.stl", "talon_upper_v9a_rear.stl"], "9_talon_v9a_uppers_R_lean.3mf"),
     "10_uppers_L": (["talon_upper_v9a_L_front.stl", "talon_upper_v9a_L_rear.stl"], "10_talon_v9a_uppers_L_lean.3mf"),
     "11_cage_R": (["talon_cage_pod_v9d.stl"], "11_talon_v9d_cage_R_lean.3mf"),
     "12_cage_L": (["talon_cage_pod_v9d_L.stl"], "12_talon_v9d_cage_L_lean.3mf")}
for d, (stls, name) in J.items():
    for x in [x for x in os.listdir(os.path.join(S, d)) if x.endswith(".3mf")]:
        shutil.move(os.path.join(S, d, x), os.path.join(stale, x))
    print(d, sl(os.path.join(S, d), [os.path.join(M, f) for f in stls], name, LEAN))
d8 = os.path.join(S, "8_tongue_x2")
for x in [x for x in os.listdir(d8) if x.endswith(".3mf")]:
    shutil.move(os.path.join(d8, x), os.path.join(stale, x.replace(".3mf", "_merged_into_job4.3mf")))
