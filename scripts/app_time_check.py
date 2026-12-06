"""Confirm a print job's time the way the Bambu Studio app slices it on this printer (2026-12-05).

Finding (job 11): the app maps the filament to nozzle 2 of the X2D, which Bambu profiles as "Bowden Standard"
(outer wall 50 mm/s vs 200, acceleration 1000 vs 10000). The CLI has no option to choose the nozzle and always uses
nozzle 1 ("Direct Drive Standard"), so its times were ~1.8x short. This copies the Bowden Standard value into the
Direct Drive Standard slot of every per-variant setting in the job's own 3MF project settings, re-slices it with the
CLI and prints the time. Validation: job 11 with the app's own project settings must give the app's 8h 10m 51s.

Usage: python3 scripts/app_time_check.py JOB.3mf [--settings-from OTHER.3mf] [--nozzle 1|2]
"""
import json, os, shutil, subprocess, sys, tempfile, zipfile

BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
VARIANT_KEYS = ("print_extruder_variant", "printer_extruder_variant", "filament_extruder_variant")


def patch(cfg, nozzle):
    if nozzle == 1:
        return cfg
    n = 0
    for k, v in cfg.items():
        if not isinstance(v, list) or k in VARIANT_KEYS:
            continue
        if len(v) == 6:                      # per extruder variant: DD std, DD HF, DD E3D, Bowden std, HF, E3D
            v[0] = v[3]; n += 1
        elif len(v) == 12:                   # machine limits: 2 values (normal, silent) per variant
            v[0], v[1] = v[6], v[7]; n += 1
    cfg["_bowden_slots_copied"] = str(n)
    return cfg


def time_job(src, settings_from=None, nozzle=2):
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    z = zipfile.ZipFile(src)
    cfg = json.load(zipfile.ZipFile(settings_from or src).open("Metadata/project_settings.config"))
    cfg = patch(cfg, nozzle)
    out = os.path.join(tmp, "in.3mf")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as w:
        for i in z.infolist():
            if i.filename.startswith("Metadata/plate_") and i.filename.endswith((".gcode", ".md5")):
                continue
            data = json.dumps(cfg, indent=4).encode() if i.filename == "Metadata/project_settings.config" else z.read(i)
            w.writestr(i, data)
    subprocess.run([BS, "--slice", "0", "--export-3mf", "out.3mf", "--outputdir", tmp, out], cwd=tmp,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(tmp, "result.json")))
    hrs = [round(p["total_predication"] / 3600, 2) for p in r.get("sliced_plates", [])]
    g = zipfile.ZipFile(os.path.join(tmp, "out.3mf")).read("Metadata/plate_1.gcode").decode(errors="ignore")
    line = next((l for l in g.splitlines()[:400] if "model printing time" in l), "")
    shutil.rmtree(tmp, ignore_errors=True)
    return r["error_string"], hrs, line.strip("; ")


if __name__ == "__main__":
    a = sys.argv[1:]
    sf = a[a.index("--settings-from") + 1] if "--settings-from" in a else None
    nz = int(a[a.index("--nozzle") + 1]) if "--nozzle" in a else 2
    print(time_job(a[0], sf, nz))
