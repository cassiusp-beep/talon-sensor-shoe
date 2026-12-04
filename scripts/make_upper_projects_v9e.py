"""Upper print projects, all TPU 95A (Cassius 2026-12-04), "0.20mm TALON TPU fast" process + "TALON fast" filament.
Left foot = Y mirror of the right (models/talon_upper_v9a_L_{front,rear}.stl, made 2026-12-04).
Writes export/slice_v9e/9_uppers_R, 10_uppers_L (front + rear on one plate if they fit; otherwise one job each).
Run: python3 scripts/make_upper_projects_v9e.py
"""
import json, os, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M, P = os.path.join(ROOT, "models"), os.path.join(ROOT, "export", "profiles")
B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROC = os.path.join(P, "process", "0.20mm TALON TPU fast @BBL X2D.json")
FIL = os.path.join(P, "filament", "Overture TPU 95A @BBL X2D 0.4 nozzle - TALON fast.json")


def sl(outdir, stls, export):
    os.makedirs(outdir, exist_ok=True)
    subprocess.run([BS, "--load-settings", f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json;{PROC}", "--load-filaments", FIL,
                    "--arrange", "1", "--orient", "0", "--slice", "0", "--export-3mf", export, "--outputdir", outdir] + stls,
                   cwd=outdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(outdir, "result.json")))
    return r["error_string"], [(round(q["total_predication"] / 3600, 2), q.get("warning_message") or "no warnings") for q in r.get("sliced_plates", [])]


S = os.path.join(ROOT, "export", "slice_v9e")
for n, tag, side in (("9_uppers_R", "", "R"), ("10_uppers_L", "L_", "L")):
    stls = [os.path.join(M, f"talon_upper_v9a_{tag}front.stl"), os.path.join(M, f"talon_upper_v9a_{tag}rear.stl")]
    print(n, sl(os.path.join(S, n), stls, f"{n.split('_')[0]}_talon_v9a_uppers_{side}.3mf"))
