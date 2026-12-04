"""Remaining pair-1 print jobs with the presets the team will actually use (Cassius 2026-12-04: all 95A, fast settings):
  2-5  sole halves re-sliced with "0.20mm TALON TPU fast" + "TALON fast" filament (old CLI-sliced 3MFs -> export/_stale_slices)
  11, 12  cage v9c right / left (fast)
  13  PLA plate: housing v9c R + L and four 0.7 mm FSR discs (Bambu PLA Basic, 0.20mm Standard @BBL X2D)
Run: python3 scripts/make_final_jobs_v9e.py
"""
import json, os, shutil, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M, P, S = (os.path.join(ROOT, d) for d in ("models", "export/profiles", "export/slice_v9e"))
B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
FAST = (os.path.join(P, "process", "0.20mm TALON TPU fast @BBL X2D.json"), os.path.join(P, "filament", "Overture TPU 95A @BBL X2D 0.4 nozzle - TALON fast.json"))
PLA = (os.path.join(B, "process", "0.20mm Standard @BBL X2D.json"), os.path.join(B, "filament", "Bambu PLA Basic @BBL X2D 0.4 nozzle.json"))


def sl(outdir, stls, export, preset):
    os.makedirs(outdir, exist_ok=True)
    subprocess.run([BS, "--load-settings", f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json;{preset[0]}", "--load-filaments", preset[1],
                    "--arrange", "1", "--orient", "0", "--slice", "0", "--export-3mf", export, "--outputdir", outdir] + stls,
                   cwd=outdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(outdir, "result.json")))
    return r["error_string"], [(round(q["total_predication"] / 3600, 2), q.get("warning_message") or "no warnings") for q in r.get("sliced_plates", [])]


def main():
    stale = os.path.join(ROOT, "export", "_stale_slices"); os.makedirs(stale, exist_ok=True)
    for n, f in (("2_R_heel", "talon_sole_v9e_heel"), ("3_R_front", "talon_sole_v9e_front"), ("4_L_heel", "talon_sole_v9e_L_heel"), ("5_L_front", "talon_sole_v9e_L_front")):
        d = os.path.join(S, n); old = [x for x in os.listdir(d) if x.endswith(".3mf")]
        for x in old:
            shutil.move(os.path.join(d, x), os.path.join(stale, x.replace(".3mf", "_generic_cli.3mf")))
        print(n, sl(d, [os.path.join(M, f + ".stl")], f"{n.split('_')[0]}_talon_v9e_{n.split('_', 1)[1]}_fast.3mf", FAST))
    print("11_cage_R", sl(os.path.join(S, "11_cage_R"), [os.path.join(M, "talon_cage_pod_v9c.stl")], "11_talon_v9c_cage_R.3mf", FAST))
    print("12_cage_L", sl(os.path.join(S, "12_cage_L"), [os.path.join(M, "talon_cage_pod_v9c_L.stl")], "12_talon_v9c_cage_L.3mf", FAST))
    print("13_PLA_housings_discs", sl(os.path.join(S, "13_PLA_housings_discs"), [os.path.join(M, "talon_pod_housing_v9c.stl"), os.path.join(M, "talon_pod_housing_v9c_L.stl")] + [os.path.join(M, "talon_fsr_disc_v9e_0p7.stl")] * 4, "13_talon_v9c_housings_R_L_and_discs_PLA.3mf", PLA))


if __name__ == "__main__":
    main()
