"""Bambu Studio user presets for printing TALON TPU parts on the X2D (0.4 nozzle). Import them once in Bambu Studio
(File > Import > Import Configs...), then pick them from the dropdowns every time.

  export/profiles/filament/Overture TPU 95A @BBL X2D 0.4 nozzle - TALON.json
      inherits "Generic TPU @BBL X2D 0.4 nozzle" (Bambu system profile: 240 C, 3.2 mm3/s, bed 35 C).
      Overture TPU 95A data sheet: nozzle 210-230 C (test prints at 225), bed 25-60 C, 20-40 mm/s.
      -> nozzle 225 (first layer 230), textured PEI 40 (first layer 45), max volumetric speed 2.8 mm3/s.
  export/profiles/process/0.20mm TALON TPU sole @BBL X2D.json
      = the reviewed sole process (export/slice_v9a/process_talon_sole_95A_v9a.json: 3 walls, 10% gyroid, tree(auto)
      supports at 45 deg, 5 mm outer brim) with Direct Drive speeds capped to the 20-40 mm/s TPU range, lower
      accelerations, 0.25 mm support top gap, 0.15 mm elephant-foot compensation, slower travel.
  export/profiles/process/0.20mm TALON TPU flat parts @BBL X2D.json
      = the same with no brim and no supports (FSR frame plates and other flat parts).
Variant order in every array: [DD Standard, DD High Flow, DD E3D HF, Bowden Standard, Bowden HF, Bowden E3D HF];
TPU prints only on extruder 1 (Direct Drive), so the first three entries are the ones that matter.
Run: python3 scripts/make_bambu_profiles_talon.py
"""
import copy, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "export", "profiles")
VERSION = "2.8.0.6"


def six(dd, bowden=None):
    b = dd if bowden is None else bowden
    return [str(dd)] * 3 + [str(b)] * 3


FIL_NAME = "Overture TPU 95A @BBL X2D 0.4 nozzle - TALON"
fil = {
    "type": "filament", "name": FIL_NAME, "inherits": "Generic TPU @BBL X2D 0.4 nozzle", "from": "User",
    "filament_settings_id": [FIL_NAME], "filament_vendor": ["Overture"], "version": VERSION,
    "nozzle_temperature": six(225), "nozzle_temperature_initial_layer": six(230),
    "textured_plate_temp": ["40"], "textured_plate_temp_initial_layer": ["45"],
    "hot_plate_temp": ["40"], "hot_plate_temp_initial_layer": ["45"],
    "filament_max_volumetric_speed": six(2.8),
}

base = json.load(open(os.path.join(ROOT, "export", "archive", "slice_v9a", "process_talon_sole_95A_v9a.json")))  # archived 2026-12-04 10:37
proc = copy.deepcopy(base)
for k in ("description",):
    proc.pop(k, None)
caps = {  # mm/s for the Direct Drive variants; Bowden variants unused for TPU but kept low too
    "outer_wall_speed": 35, "inner_wall_speed": 45, "sparse_infill_speed": 60, "internal_solid_infill_speed": 45,
    "top_surface_speed": 35, "gap_infill_speed": 35, "bridge_speed": 25, "support_speed": 45,
    "support_interface_speed": 30, "initial_layer_speed": 20, "initial_layer_infill_speed": 25, "travel_speed": 250,
    "default_acceleration": 2000, "outer_wall_acceleration": 1000, "top_surface_acceleration": 1000,
    "initial_layer_acceleration": 300, "travel_acceleration": 3000,
}
for k, v in caps.items():
    proc[k] = six(v)
proc.update({
    "name": "0.20mm TALON TPU sole @BBL X2D", "print_settings_id": "0.20mm TALON TPU sole @BBL X2D", "version": VERSION,
    "wall_loops": "3", "sparse_infill_density": "10%", "sparse_infill_pattern": "gyroid",
    "enable_support": "1", "support_type": "tree(auto)", "support_threshold_angle": "45",
    "support_top_z_distance": "0.25", "support_bottom_z_distance": "0.25",
    "brim_type": "outer_only", "brim_width": "5", "elefant_foot_compensation": "0.15",
})
flat = copy.deepcopy(proc)
flat.update({"name": "0.20mm TALON TPU flat parts @BBL X2D", "print_settings_id": "0.20mm TALON TPU flat parts @BBL X2D",
             "brim_type": "no_brim", "enable_support": "0"})

# fast variant (Cassius 2026-12-04: all parts 95A to fit pair 1 by Dec 8): Bambu's own 95A cap, 3.6 mm3/s
fast = dict(fil); FAST = "Overture TPU 95A @BBL X2D 0.4 nozzle - TALON fast"
fast.update({"name": FAST, "filament_settings_id": [FAST], "filament_max_volumetric_speed": six(3.6)})
# fast process = the reviewed v9a sole process (Bambu X2D speeds/accels; flow-capped by the filament) + the same
# support gap / elephant-foot settings. With "TALON fast" filament: ~0.73x the TALON-quality times (sliced 2026-12-04).
fproc = copy.deepcopy(base); fproc.pop("description", None)
fproc.update({"name": "0.20mm TALON TPU fast @BBL X2D", "print_settings_id": "0.20mm TALON TPU fast @BBL X2D", "version": VERSION,
              "support_top_z_distance": "0.25", "support_bottom_z_distance": "0.25", "elefant_foot_compensation": "0.15"})
# PLA housing (print-engineer, v9c review): no brim (the dovetail slot makes the first layer a U) + elephant-foot 0.15
# Full copy of Bambu's system "0.20mm Standard @BBL X2D" (a thin user preset that only inherits it slices ~3x slower in
# the CLI: its speeds are not resolved, measured 2026-12-04), with only brim + elephant-foot changed.
SYSP = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL/process/0.20mm Standard @BBL X2D.json")
pla = copy.deepcopy(json.load(open(SYSP)))
pla.update({"name": "0.20mm TALON PLA housing @BBL X2D", "print_settings_id": "0.20mm TALON PLA housing @BBL X2D", "from": "User",
            "brim_type": "no_brim", "elefant_foot_compensation": "0.15"})
pla.pop("setting_id", None); pla.pop("instantiation", None)
# lean (Cassius 2026-12-04, deadline): fast + 2 walls + 6% infill; measured -14% on the R front sole (8.07 -> ~6.9 h, CLI)
lean = copy.deepcopy(fproc)
lean.update({"name": "0.20mm TALON TPU lean @BBL X2D", "print_settings_id": "0.20mm TALON TPU lean @BBL X2D", "wall_loops": "2", "sparse_infill_density": "6%"})
# PLA cage (Cassius 2026-12-04): full copy of Bambu's 0.20mm Standard @BBL X2D + tree supports + 5 mm outer brim + EF 0.15
plac = copy.deepcopy(json.load(open(SYSP)))
plac.update({"name": "0.20mm TALON PLA cage @BBL X2D", "print_settings_id": "0.20mm TALON PLA cage @BBL X2D", "from": "User",
             "enable_support": "1", "support_type": "tree(auto)", "support_threshold_angle": "45", "brim_type": "outer_only",
             "brim_width": "5", "elefant_foot_compensation": "0.15"})
plac.pop("setting_id", None); plac.pop("instantiation", None)
for sub, d in (("filament", fil), ("filament", fast), ("process", proc), ("process", flat), ("process", fproc), ("process", pla), ("process", lean), ("process", plac)):
    os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    p = os.path.join(OUT, sub, d["name"] + ".json")
    json.dump(d, open(p, "w"), indent=4)
    print("wrote", p)
