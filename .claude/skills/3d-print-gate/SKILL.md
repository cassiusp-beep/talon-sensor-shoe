---
name: 3d-print-gate
description: Automated 3D mesh watertightness, cavity clearance, and Bambu X2D bed-fit verification before rendering or review.
---

# 3D Cavity & Print-Gate Check

Run `scripts/check_3d_gate.py` on every new 3D mesh before rendering or submitting to `review-round` (`AGENTS.md` rule 9: no check, no claim).

## What it checks
1. **Mesh integrity (`trimesh`):** `is_watertight`, `is_winding_consistent`, connected component count, volume (cm³), bounding box (mm).
2. **Bambu X2D bed fit (`params.json` → `printer`):** plan dimensions vs `256 × 256 mm` (including optimal rotation) and height vs `max_z`.
3. **Printability / overhangs:** area % of downward-facing faces steeper than 45° above the bed (`z > 0.5 mm`).
4. **3D Cavity & Split Verification:** cross-section probes at key X/Y/Z coordinates from `params.json` (`pod_inside`, ToF `26 × 19 mm` + 27° FOV cone, FSR pockets Ø19.4 mm, 25 mm tail channels, `x = 105` junction, `x = 124` split + puzzle knobs).

## Usage
```bash
python3 scripts/check_3d_gate.py models/<part>.stl [--json renders/talon/<part>_gate.json]
```
Quote the output JSON/summary when reporting any "watertight", "fits", or "clears" claim.
