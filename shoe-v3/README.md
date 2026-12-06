# Shoe V3: strap-on sensor attachment (TALON)

## Current version: v3j
- **Print files (PLA):** models/talon_v3_attach_v3j_L.stl, models/talon_v3_attach_v3j_R.stl. B-rep: models/talon_v3_attach_v3j_LEFT.step.
- **Print job:** export/analysis_v3j/plate4_PLA/job.3mf. One plate, 2 L + 2 R, medial wall down. About 12.3 h, an estimate: check the time in Bambu Studio.
- **Gates:** models/talon_v3_attach_v3j_frame.json (17 of 17 PASS; cradle widened 2 mm per side for the breadboard nubs).
- **Build:** `"../Shoe V2/.venv/bin/python" scripts/derive_placement.py && "../Shoe V2/.venv/bin/python" scripts/attach_v3j.py`. params.json is the single source of truth.

## Fallback: v3i
models/*v3i*, scripts/attach_v3i.py. It passes every gate but has the wire tunnel that Cassius ruled out.

## Folders
- **scripts/:**
  - attach_v3j.py / attach_v3i.py: the builds;
  - derive_placement.py: writes params.json;
  - make_shoe_standin_v3e.py: the stand-in shoe;
  - make_check_mesh.py: coarse meshes for checks;
  - memguard.py: memory cap for every heavy job;
  - material_analysis_v3j.py: print time.
- **models/:** v3j (current), v3i (fallback), and the stand-in shoe shoe_v3e_*.
- **rhino/:** versioned .3dm files. **renders/:** review images. **export/:** slicer jobs.
- **docs/:**
  - decisions.md: Cassius's decisions;
  - MISTAKES.md: logged mistakes and rules;
  - LOG.md: the history;
  - review briefs and print-time analyses.
- **sources/:** Veruzka's sketch, the recording and transcript, the mock-up screenshots, and the v13e reference renders.
- **archive/:** v3a–v3h scripts, models, renders, docs and sketches (history, read-only).

## In this repo
This folder is a snapshot of the working folder `Shoe V3/` (scripts expect it next to `Shoe V2/`). The print job is `export/talon_v3j_plate4_PLA.3mf`. The archive (v3a-v3h), slicer exports and source recordings are not included.
