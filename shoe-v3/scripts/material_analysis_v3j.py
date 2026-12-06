"""Print-time / material analysis for attachment v3j (Cassius: "do a material analysis - we're going for time here not aesthetic").
For each material x orientation: slice ONE right unit with the Bambu CLI (tree supports, 0.20 mm), then convert to the
time the Bambu Studio app shows on this X2D (prints on nozzle 2):
  PLA  -> scripts/app_time_check.py (Shoe V2) with job 11's app settings (Standard, nozzle 2): matched the app to 2 s.
  PETG -> app_time_check with the job's own settings on nozzle 2 (same mechanism, not yet validated against the app for PETG).
  TPU  -> CLI x 1.58, the measured rate of TPU jobs 3 and 4 on this printer (app_time_check reads short for TPU).
Then a plate of 4 (2 R + 2 L) for the best orientation. Outputs export/analysis_v3j/ + docs/material_analysis_v3j.json.
"""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import memguard; memguard.guard(8)                                                         # MISTAKES 2026-12-06: never freeze the machine
import json, math, os, subprocess, sys
import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix as rot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.path.join(os.path.dirname(ROOT), "Shoe V2")
sys.path.insert(0, os.path.join(V2, "scripts"))
from app_time_check import time_job                                      # noqa: E402

B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
OUT = os.path.join(ROOT, "export", "analysis_v3j"); os.makedirs(OUT, exist_ok=True)
APP11 = "/private/tmp/claude-501/s/748541526613/scratchpad/t11/app_full.3mf"     # job 11's app project (settings only)
MACH = f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json"
TPU_K = 1.58

# process: 0.20 Standard + tree supports (what the app used for job 11); TPU: the TALON lean preset already in use
std = json.load(open(f"{B}/process/0.20mm Standard @BBL X2D.json"))
std.update(enable_support="1", support_type="tree(auto)", brim_type="outer_only", brim_width="5", name="0.20mm Standard @BBL X2D", inherits=std.get("inherits", ""))
STD = os.path.join(OUT, "std_tree.json"); json.dump(std, open(STD, "w"), indent=1)
MATS = {
    "PLA": (STD, f"{B}/filament/Bambu PLA Basic @BBL X2D 0.4 nozzle.json"),
    "PETG": (STD, f"{B}/filament/Bambu PETG Basic @BBL X2D 0.4 nozzle.json"),
    "TPU 95A": (os.path.join(V2, "export/profiles/process/0.20mm TALON TPU lean @BBL X2D.json"),
                os.path.join(V2, "export/profiles/filament/Overture TPU 95A @BBL X2D 0.4 nozzle - TALON fast.json")),
}
R = trimesh.load(os.path.join(ROOT, "models", "talon_v3_attach_v3j_R.stl"), force="mesh")
L = trimesh.load(os.path.join(ROOT, "models", "talon_v3_attach_v3j_L.stl"), force="mesh")
# R file (right foot, CAD frame): lateral = -y, medial = +y. print-engineer v3f: medial cradle wall on the bed + 5 mm brim.
ORIENT = {
    "medial cradle wall on the bed (print-engineer)": rot(-math.pi / 2, [1, 0, 0]),
    "on its side (pocket's outer wall on the bed)": rot(math.pi / 2, [1, 0, 0]),
}
ORIENT_L = {"medial cradle wall on the bed (print-engineer)": rot(math.pi / 2, [1, 0, 0]), "on its side (pocket's outer wall on the bed)": rot(-math.pi / 2, [1, 0, 0])}


def place(m, T):
    m = m.copy(); m.apply_transform(T); m.apply_translation(-m.bounds[0]); return m


def contact(m):
    low = (m.triangles[:, :, 2].max(axis=1) < 0.05) & (m.face_normals[:, 2] < -0.99)
    return round(float(m.area_faces[low].sum()), 1)


def slice_(stls, proc, fil, tag):
    d = os.path.join(OUT, tag); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        if f == "result.json": os.remove(os.path.join(d, f))
    subprocess.run([BS, "--load-settings", f"{MACH};{proc}", "--load-filaments", fil, "--arrange", "1", "--orient", "0",
                    "--slice", "0", "--export-3mf", "job.3mf", "--outputdir", d] + stls, cwd=d,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(d, "result.json")))
    if r["return_code"] != 0:
        return None, r["error_string"], d
    cli = sum(p_["total_predication"] for p_ in r["sliced_plates"]) / 3600
    return cli, r["error_string"], d


def app_hours(mat, cli, d):
    if mat == "TPU 95A":
        return round(cli * TPU_K, 2), f"CLI {cli:.2f} h x {TPU_K} (measured TPU rate)"
    if mat == "PLA" and not os.path.exists(APP11):                                             # job-11 settings file was in a temp folder (gone)
        return round(cli * 1.87, 2), f"ESTIMATE: CLI nozzle-1 {cli:.2f} h x 1.87 (job 11 measured: app 8.27 h / CLI 4.42 h)"
    j = os.path.join(d, "job.3mf")
    err, hrs, line = time_job(j, APP11 if mat == "PLA" else None, 2)
    return round(sum(hrs), 2), f"app-equivalent ({len(hrs)} plate(s): {hrs})  ({'job-11 app settings' if mat == 'PLA' else 'own settings'}, nozzle 2): {line}"


MATS = {k: v for k, v in MATS.items() if k == "PLA"}                                           # v3j: PLA only
import os as _o
if _o.environ.get("ORIENT_COMPARE"):                                                          # compare orientations for one R unit (no plate)
    ORIENT = {"medial wall down": rot(-math.pi / 2, [1, 0, 0]), "upright (cradle underside down)": np.eye(4),
              "toe down": rot(-math.pi / 2, [0, 1, 0]), "heel down": rot(math.pi / 2, [0, 1, 0])}
    ORIENT_L = {}
else:
    ORIENT = {k: v for k, v in ORIENT.items() if k.startswith("medial")}; ORIENT_L = {k: v for k, v in ORIENT_L.items() if k.startswith("medial")}   # print-engineer: medial wall down
rows = []
for oname, T in ORIENT.items():
    m = place(R, T); stl = os.path.join(OUT, f"R_{len(rows)}.stl"); m.export(stl)
    for mat, (proc, fil) in MATS.items():
        tag = f"{mat.split()[0]}_{list(ORIENT).index(oname)}"
        cli, err, d = slice_([stl], proc, fil, tag)
        if cli is None:
            rows.append(dict(material=mat, orientation=oname, error=err)); print(mat, oname, err); continue
        h, src = app_hours(mat, cli, d)
        rows.append(dict(material=mat, orientation=oname, bed_contact_mm2=contact(m), height_mm=round(m.extents[2], 1), hours_one=h, source=src))
        print(f"{mat:8s} | {oname:45s} | 1 unit {h:5.2f} h | contact {contact(m)} mm2 | {src}")

# plate of 4 (2 R + 2 L) for each material in its fastest orientation
if _o.environ.get("ORIENT_COMPARE"): MATS = {}
plates = []
for mat, (proc, fil) in MATS.items():
    ok = [r_ for r_ in rows if r_["material"] == mat and "hours_one" in r_]
    best = min(ok, key=lambda r_: r_["hours_one"]); T = ORIENT[best["orientation"]]; i = list(ORIENT).index(best["orientation"])
    stls = []
    for k, src in enumerate((R, R, L, L)):
        f = os.path.join(OUT, f"plate_{mat.split()[0]}_{k}.stl"); place(src, T if k < 2 else ORIENT_L[best["orientation"]]).export(f); stls.append(f)
    cli, err, d = slice_(stls, proc, fil, f"plate4_{mat.split()[0]}")
    if cli is None:
        plates.append(dict(material=mat, orientation=best["orientation"], error=err)); print("plate", mat, err); continue
    h, src = app_hours(mat, cli, d)
    plates.append(dict(material=mat, orientation=best["orientation"], hours_four=h, source=src, file=os.path.relpath(os.path.join(d, "job.3mf"), ROOT)))
    print(f"PLATE of 4 | {mat:8s} | {best['orientation']} | {h:.2f} h | {src}")

json.dump(dict(rows=rows, plates=plates), open(os.path.join(ROOT, "docs", "material_analysis_v3j.json"), "w"), indent=1)
print("done")
