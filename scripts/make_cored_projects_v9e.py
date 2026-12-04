"""Cored 95A insert + tongue print projects (Cassius 2026-12-04: all 95A; insert + tongue cored, per ergonomics-fit:
2 top + 2 bottom shells, 15-20% gyroid, SOLID within r 12 mm of each FSR puck so the puck still loads the FSR).

  - process preset export/profiles/process/0.20mm TALON TPU cored @BBL X2D.json
      = "0.20mm TALON TPU fast" (reviewed v9a sole process) + 2 walls, 2 top / 2 bottom shells, 18% gyroid
  - solid-zone modifiers: cylinders r 12 at the FSR spots (models/talon_fsr_v9e.json), 100% infill, written as
    modifier parts through Bambu Studio's --load-assemble-list (one object per insert half, modifier inside it)
  - projects: export/slice_v9e/6_inserts_R, 7_inserts_L, 8_tongue_x2 (sliced with "TALON fast" filament)
Verification: each insert is also sliced without the modifier; the solid zones must add time and filament.
Run: python3 scripts/make_cored_projects_v9e.py
"""
import copy, json, os, subprocess
import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(ROOT, "models")
P = os.path.join(ROOT, "export", "profiles")
B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
J = json.load(open(os.path.join(M, "talon_fsr_v9e.json")))

fast = json.load(open(os.path.join(P, "process", "0.20mm TALON TPU fast @BBL X2D.json")))
cored = copy.deepcopy(fast)
NAME = "0.20mm TALON TPU cored @BBL X2D"
cored.update({"name": NAME, "print_settings_id": NAME, "wall_loops": "2", "top_shell_layers": "2", "bottom_shell_layers": "2",
              "top_shell_thickness": "0", "bottom_shell_thickness": "0", "sparse_infill_density": "18%",
              "sparse_infill_pattern": "gyroid", "enable_support": "1", "support_type": "tree(auto)"})   # insert undersides are not flat: floating regions without supports (sliced)
PROC = os.path.join(P, "process", NAME + ".json")
json.dump(cored, open(PROC, "w"), indent=4)

# solid-zone modifier cylinders in model coordinates (z spans the insert there, with margin)
MODS = {}  # (side, ball|heel) -> modifier STL
for side, sy in (("R", 1.0), ("L", -1.0)):
    for k, (z0, z1) in (("ball", (18.0, 27.0)), ("heel", (28.0, 36.0))):
        x, y = J[f"{k}_fsr_xy"]
        c = trimesh.creation.cylinder(radius=12.0, height=z1 - z0, sections=64)
        c.apply_translation([x, y * sy, (z0 + z1) / 2])
        p = os.path.join(M, f"talon_insert_v9e_puck_solid_{side}_{k}.stl"); c.export(p); MODS[(side, k)] = p


import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_3mf_modifiers import add_modifiers   # --load-assemble-list rejects modifier parts (Bambu 02.08), see that file
FIL = os.path.join(P, "filament", "Overture TPU 95A @BBL X2D 0.4 nozzle - TALON fast.json")


def sl(outdir, inputs, export=None):
    os.makedirs(outdir, exist_ok=True)
    cmd = [BS, "--load-settings", f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json;{PROC}", "--load-filaments", FIL, "--slice", "0", "--outputdir", outdir]
    if inputs[0].endswith(".stl"):
        cmd[1:1] = ["--arrange", "1", "--orient", "0"]
    if export:
        cmd += ["--export-3mf", export]
    subprocess.run(cmd + inputs, cwd=outdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(outdir, "result.json")))
    return r["error_string"], [(round(q["total_predication"] / 3600, 2), q.get("warning_message") or "no warnings") for q in r.get("sliced_plates", [])]


S = os.path.join(ROOT, "export", "slice_v9e")
TMP = os.path.join(ROOT, "export", "_tmp", "cored_proj")   # intermediate base projects (git-ignored)
SOLID = {"sparse_infill_density": "100%"}
for n, side in (("6_inserts_R", "R"), ("7_inserts_L", "L")):
    tag = "" if side == "R" else "L_"
    fr, hl = f"talon_insert_v9e_{tag}front.stl", f"talon_insert_v9e_{tag}heel.stl"
    base = os.path.join(TMP, n); print(n, "plain:", sl(base, [os.path.join(M, fr), os.path.join(M, hl)], "base.3mf"))
    mod = os.path.join(TMP, n + "_mod.3mf")
    print(n, "modifiers added:", add_modifiers(os.path.join(base, "base.3mf"), mod, {fr: [(MODS[(side, "ball")], SOLID)], hl: [(MODS[(side, "heel")], SOLID)]}))
    label = f"{n.split('_')[0]}_talon_v9e_inserts_{side}_cored.3mf"
    print(n, "with solid zones:", sl(os.path.join(S, n), [mod], label))
print("8_tongue_x2:", sl(os.path.join(S, "8_tongue_x2"), [os.path.join(M, "talon_tongue_v9b.stl"), os.path.join(M, "talon_tongue_v9b_L.stl")], "8_talon_v9b_tongues_R_L_cored.3mf"))
