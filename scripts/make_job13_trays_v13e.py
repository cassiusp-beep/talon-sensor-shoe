"""Re-slice print job 13 for cage v13e (Cassius 2026-12-05: "Yes, 2 trays + 4 discs"): the board sits on PLA tray v9b in the
cage's built-in cradle (tray x cage v13e: 0.00 mm3), so the v9d slide-on housings and lock pins are dropped.
Job 13 = tray v9b x 2 (left/right symmetric: mirror difference 0.00 mm3) + four 0.7 mm FSR discs, PLA.
Old 3MF -> export/_stale_slices. Run: .venv/bin/python scripts/make_job13_trays_v13e.py
"""
import json, os, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M, P, S = (os.path.join(ROOT, d) for d in ("models", "export/profiles", "export/slice_v9e"))
B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROC = os.path.join(P, "process", "0.20mm TALON PLA housing @BBL X2D.json")
FIL = os.path.join(B, "filament", "Bambu PLA Basic @BBL X2D 0.4 nozzle.json")
OUT = "13_talon_v13e_trays_x2_discs_PLA.3mf"


def main():
    d = os.path.join(S, "13_PLA_housings_discs")
    stale = os.path.join(ROOT, "export", "_stale_slices"); os.makedirs(stale, exist_ok=True)
    for x in os.listdir(d):
        if x.endswith(".3mf") or x.endswith(".gcode") or x == "result.json":
            shutil.move(os.path.join(d, x), os.path.join(stale, x if x.endswith(".3mf") else f"13_v9d_{x}"))
    stls = [os.path.join(M, "talon_pod_tray_v9b.stl")] * 2 + [os.path.join(M, "talon_fsr_disc_v9e_0p7.stl")] * 4
    subprocess.run([BS, "--load-settings", f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json;{PROC}", "--load-filaments", FIL,
                    "--arrange", "1", "--orient", "0", "--slice", "0", "--export-3mf", OUT, "--outputdir", d] + stls,
                   cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(d, "result.json")))
    print(r["error_string"], [(round(q["total_predication"] / 3600, 2), q.get("warning_message") or "no warnings") for q in r.get("sliced_plates", [])])


if __name__ == "__main__":
    main()
