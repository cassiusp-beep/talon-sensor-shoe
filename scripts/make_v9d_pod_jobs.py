"""Jobs 11-13 for the v9d housing fixes (cage v9d R/L with the lock hole + saddle groove; PLA plate with housings v9d R+L,
four 0.7 mm FSR discs and two lock pins, sliced with "0.20mm TALON PLA housing" = no brim, elephant-foot 0.15).
The v9c 3MFs move to export/_stale_slices. Run: python3 scripts/make_v9d_pod_jobs.py
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_final_jobs_v9e import sl, FAST, M, P, S, B, ROOT
PLA_H = (os.path.join(P, "process", "0.20mm TALON PLA housing @BBL X2D.json"), os.path.join(B, "filament", "Bambu PLA Basic @BBL X2D 0.4 nozzle.json"))
stale = os.path.join(ROOT, "export", "_stale_slices")
for d in ("11_cage_R", "12_cage_L", "13_PLA_housings_discs"):
    for x in [x for x in os.listdir(os.path.join(S, d)) if x.endswith(".3mf")]:
        shutil.move(os.path.join(S, d, x), os.path.join(stale, x))
print("11_cage_R", sl(os.path.join(S, "11_cage_R"), [os.path.join(M, "talon_cage_pod_v9d.stl")], "11_talon_v9d_cage_R.3mf", FAST))
print("12_cage_L", sl(os.path.join(S, "12_cage_L"), [os.path.join(M, "talon_cage_pod_v9d_L.stl")], "12_talon_v9d_cage_L.3mf", FAST))
print("13", sl(os.path.join(S, "13_PLA_housings_discs"), [os.path.join(M, f) for f in ("talon_pod_housing_v9d.stl", "talon_pod_housing_v9d_L.stl")]
              + [os.path.join(M, "talon_fsr_disc_v9e_0p7.stl")] * 4 + [os.path.join(M, "talon_pod_lockpin_v9d.stl")] * 2,
              "13_talon_v9d_housings_R_L_discs_pins_PLA.3mf", PLA_H))
