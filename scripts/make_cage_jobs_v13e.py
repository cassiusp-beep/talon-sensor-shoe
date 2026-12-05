"""Re-slice print jobs 11 and 12 with the approved PLA cage v13e (Cassius 2026-12-05: "approved, re-slice jobs 11 and 12 upside down").
Orientation (print-engineer review 2026-12-05): upside down, flipped 180 deg about x, then tilted 13.4 deg about y, so the cradle rim
sits flat on the bed (~520 mm2 contact); tree(auto) supports from the "0.20mm TALON PLA cage" process, Bambu PLA Basic.
The old v9g cage 3MFs (loose pins: must not print) move to export/_stale_slices.
Run: .venv/bin/python scripts/make_cage_jobs_v13e.py
"""
import json, os, shutil, subprocess
import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix as rot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M, P, S = (os.path.join(ROOT, d) for d in ("models", "export/profiles", "export/slice_v9e"))
B = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROC = os.path.join(P, "process", "0.20mm TALON PLA cage @BBL X2D.json")
FIL = os.path.join(B, "filament", "Bambu PLA Basic @BBL X2D 0.4 nozzle.json")
T = rot(np.radians(13.4), [0, 1, 0]) @ rot(np.pi, [1, 0, 0])


def orient(src, dst):
    m = trimesh.load(os.path.join(M, src), force="mesh")
    m.apply_transform(T); m.apply_translation(-m.bounds[0])
    # bed contact: faces whose lowest point is within 0.05 mm of the bed and that face down
    low = (m.triangles[:, :, 2].max(axis=1) < 0.05) & (m.face_normals[:, 2] < -0.99)
    assert m.is_watertight
    m.export(dst)
    return round(float(m.area_faces[low].sum()), 1), m.extents.round(1).tolist()


def sl(outdir, stl, export):
    os.makedirs(outdir, exist_ok=True)
    subprocess.run([BS, "--load-settings", f"{B}/machine/Bambu Lab X2D 0.4 nozzle.json;{PROC}", "--load-filaments", FIL,
                    "--arrange", "1", "--orient", "0", "--slice", "0", "--export-3mf", export, "--outputdir", outdir, stl],
                   cwd=outdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    r = json.load(open(os.path.join(outdir, "result.json")))
    return r["error_string"], [(round(q["total_predication"] / 3600, 2), q.get("warning_message") or "no warnings") for q in r.get("sliced_plates", [])]


def main():
    stale = os.path.join(ROOT, "export", "_stale_slices"); os.makedirs(stale, exist_ok=True)
    for n, src, out in (("11_cage_R", "talon_cage_v13e.stl", "11_talon_v13e_cage_R_PLA_inverted.3mf"),
                        ("12_cage_L", "talon_cage_v13e_L.stl", "12_talon_v13e_cage_L_PLA_inverted.3mf")):
        d = os.path.join(S, n)
        for x in os.listdir(d):
            if x.endswith(".3mf") or x.endswith(".gcode") or x == "result.json":
                shutil.move(os.path.join(d, x), os.path.join(stale, x if x.endswith(".3mf") else f"{n}_v9g_{x}"))
        stl = os.path.join(d, src.replace(".stl", "_inverted.stl"))
        area, ext = orient(src, stl)
        print(n, f"bed contact {area} mm2, extents {ext} mm", sl(d, stl, out))


if __name__ == "__main__":
    main()
