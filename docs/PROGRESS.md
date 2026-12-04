# Shoe V2: progress

**Current status (2026-12-03):** TALON 3D v7 builders produce 11 printable meshes. The combined strict gate passes for all 11: watertight, consistent winding, one component each, and within the X2D 256 × 256 × 260 mm envelope. The whole sole passes all 10 sparse route/lane probes; this does not prove complete route continuity. The upper is built at the 0.45 mm SDF surface without Taubin smoothing after six iterations produced a detached rear-split component. The cage retention band now overlaps its pod roof. The maximum reported >45° overhang area is 46.61% on the forefoot insert; the strict gate does not assess supports or slicer feasibility.

Ten assembly-positioned v7 meshes are imported through RhinoMCP into the separate `Untitled 2` Rhino document on layer `TALON_v7`; the original unsaved `Untitled` was not touched. The active view is now a parallel Front view in Rendered display mode, with all 10 objects visible after verified Zoom Extents. Grid and axes remain on, and this is not a white-TPU material render. The earlier Perspective view showed only 9 objects because it was cropped; none appears to be hidden. More importantly, TALON v8 is the approved 2D drawing set "before 3D"; the latest saved 3D render/comparison is v6. The v7 meshes passed geometry gates but were never rendered or compared to the references. Therefore there is no evidence that the v7 3D model faithfully represents the v8 design. The print-oriented pod tray remains out of the assembly view because its STL is centered at the origin and no placed variant exists. No material render, v7 reference comparison, slicer review, or physical fit check has occurred. Do not call the parts print-ready or faithful until the v7 view is inspected, geometry is compared with the approved references, issues are addressed, required reviews run, slicing is checked, and physical fit tests are complete.

The v8 design-round notes below are historical. Next: treat v7 as an unreviewed candidate, clean the current Front view using verified commands, create a material render of that exact version, and compare it with the approved direction and F3 at a matched angle. Record concrete mismatches before making geometry changes; then run the required separate reviews. Follow with Bambu Studio slice/support checks.

## 2026-12-03 (Thu), night: TALON v5 → v8 2D design & electronics lock
- **Design & layout:** Iterated TALON 2D from v5 through v8 (`scripts/talon_v8.py`, `renders/talon/talon_v8_sheet.png`, `renders/talon/talon_vs_F3_v8.png`, `renders/talon/talon_v8_bed.png`). Replaced isolated straps with an integrated branching 90A cage inspired by `references/figjam/02-abstract-modular-sole.png`, unified with the pod shell. Kept the `20 mm` low slipper collar and `13.0 mm` medial arch window. Added `22` graded ellipses per side.
- **Electronics & fit verified in code (`talon_v8_checks.json`):**
  - Pod inside `50 × 39 × 25 mm` holds tray, breadboard, XIAO, flat MPU, 10 kΩ and 1 MΩ resistors, with outward `5 mm` cradle rim (`pod_seat_clears_dorsum: true`) and open 90° upward USB-C exit (`usb_shroud_open_upward: true`).
  - Soldered VL53L1X (`26 × 19 mm`) fits the `13.1 mm` arch roof+insert (`tof_fits_soldered: true`).
  - 25 mm FSR tails reach `4 × 4 mm` splice pockets at `x = 70` (`20.9 mm`) and `x = 162` (`19.3 mm`), feeding the `x = 105, y = -10` junction cavity clear of the `x = 124` split and medial puzzle knob.
  - Both 95A sole halves fit one `256 × 256 mm` X2D bed (`80.3 mm` gap, `46.2 mm` max height).
- **Problems & fixes:** Caught and logged two v6 mistakes in `docs/MISTAKES.md` (pod recess dipping into instep; unflagged ToF check failure on legend), and fixed ball FSR splice reach (`> 25 mm` in v7) and closed USB-C shroud wall in v8.

## 2026-12-03 (Thu), evening: spec and swatches
- **Design questions answered** (first time Cassius was asked about the design itself): low-cut F3-like upper with a raised tongue, sole about 30/20 mm, sole wall climbs the sides as a hex cage, pod straps are the closure, all white, graded hex fading to solid, visible soft pod.
- **Spec written, reviewed and approved:** `docs/spec-pair1.md`. The antislop review failed the draft (it called F3's toe and heel solid; they're mesh) and the truth-keeper flagged unlabelled guesses. Both fixed before approval. Upper is now two mesh shells (front, rear) plus the tongue.
- **Fit:** Cassius (men's 12) wears the v7j with the heel hanging off the back, so the v7j is about a men's 7–8 inside. Plan: scale its interior 1.06× to men's 9 (insole about 269 × 99 mm, assumed).
- **Swatches round 1:** `swatches/round1/`, three print jobs (95A, 90A, PLA), 33 coupons, from `scripts/make_swatches.py` and `params.json`.
- **Mistakes logged:** 4 more in `docs/MISTAKES.md`, each with a new rule.

## 2026-12-03 (Thu), later: decisions
- **Foot shape:** the inside of Veruzka's v7j shoe (option C). Measured her insole: 254 × 93 mm. A men's US 9 foot is about 260–265 mm (size charts, not measured), so we will probably scale her interior up 5–7% in length. To confirm with a try-on or with Veruzka.
- **Motion sensor:** MPU-6050 on L-shaped pins, lying flat, so the pod is about 12 mm lower.
- **Touch sensing:** front (toe) only. Pins D7 and D8 are free; 11 wires leave the pod.
- **Rendering:** Rhino's own Render, not KeyShot.
- **Rhino in Parallels:** Cassius has run it, so Windows-only Rhino plug-ins are a fallback (McNeel lists VMs as unsupported).
- **Tape:** 3M ATG 924 transfer tape, 12.7 mm wide. Grip on TPU not tested yet.
- **New agents:** `antislop` (gate against generic design and unproven claims) and `truth-keeper` (checks claims, keeps `docs/MISTAKES.md`). Three mistakes from setup are logged there.

## 2026-12-03 (Thu): setup
- **New start.** v1 ("Twinkle Toes", resin on a Form 4) is archived. Why it failed: `docs/lessons-from-v1.md`.
- **Printer and materials:** Bambu X2D only, one filament per job. Pair 1: everything Overture TPU 95A (decision 2026-12-04, printer time); SUNLU TPU 90A on hand as the fallback for the upper rear. PLA only for the electronics pod core and the FSR backing discs.
- **Size:** men's US 9, with inserts for smaller feet.
- **Sole splits at the arch** because the X2D bed (256 mm) is shorter than the sole. The halves print flat. Full part list: `docs/parts-plan.md`.
- **Electronics** follow engineering's Tinkercad circuit exactly, on a 170-point breadboard in a pod on the tongue. Power is a USB-C cable to a phone. Part-by-part notes: `docs/bom.md`.
- **References** gathered from the Pinterest board and Cassius's FigJam: `docs/references.md` (direction still to approve).
- **Tools:** Weaverbird, Pufferfish and the KeyShot plugin added to Rhino (KeyShot later dropped: we render in Rhino); Python mesh tools installed. Windows-only footwear tools skipped for this deadline: `docs/software-setup.md`.
- **Agents** set up for Claude Code and Antigravity: `.claude/agents/`.

## Waiting on
- Cassius: print the three swatch jobs and record results; update Rhino and open Grasshopper once to check the Weaverbird and Pufferfish tabs; try the scaled insole on a size-9 foot once it's printed.
- Engineering: VL53L1X board size, FSR tail length. Note: only one touch zone (D6), so D7 and D8 are free; the ToF will sit about 30–35 mm off the floor, below its 40 mm accurate range.
