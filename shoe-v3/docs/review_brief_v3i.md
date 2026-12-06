# Review brief: Shoe V3 attachment v3i (round 4)

**Folder:** /Users/cassiuspalacio/Documents/TUI/Shoe V3 (read-only; scratch files go in /private/tmp/claude-501/s/207018258442/scratchpad).
**Python:** "/Users/cassiuspalacio/Documents/TUI/Shoe V2/.venv/bin/python".
**Frozen:** the model won't change during this round (rule after round 3). Every number below comes from one build run, the one that wrote the files.

**What it is:** a rigid PLA strap-on unit for a sneaker. A cradle on the instep holds the tray, breadboard and XIAO. One arm runs down the lateral side to a pocket holding a VL53L1X, lens down. Two rubber bands sit in curved hooks on the cradle's front and back walls and wrap the whole shoe. Units: 2 left + 2 right.

## Files
- **Build:** scripts/attach_v3i.py; scripts/derive_placement.py writes params.json.
- **Written meshes:**
  - models/talon_v3_attach_v3i_L.stl (params frame, y + = lateral, the LEFT foot);
  - models/talon_v3_attach_v3i_R.stl (mirror);
  - models/talon_v3_attach_v3i_LEFT.step.
- **All checks and PASS/FAIL gates:** models/talon_v3_attach_v3i_frame.json → "checks" / "gates".
- **Stand-in shoe:** models/shoe_v3e_paramsframe.stl.
- **Images:** renders/review_v3i/v3i_RIGHT_{A..E}*.png and renders/review_v3i/v3i_sections_arm.png.
  - The views are offscreen, flat-shaded, part only.
  - The section image shows the shoe at the arm.
  - These are not the final Rhino renders, so judge form and joins, not material. Rhino renders come after this round passes.
- **Reference:** v3h renders/v3h_RIGHT_*.png and the round-3 reports' points, summarised in docs/MISTAKES.md and decisions.md.

## Cassius's decisions in force (decisions.md)
- Breadboard crosswise, XIAO at the medial end.
- Curved hooks on the front and back walls. **The back hook tip at x 109.1 is behind the 115 throat rule; Cassius accepted it.** Don't re-raise it as a must-fix.
- The sensor pocket sits directly in front of the slide down, on the same line. It is not under the leg.
- Form fixes requested: one continuous arm curve, root grown out of the wall.

## v3i changes (claims to verify)
1. **Arm path:**
   - vertical inside a 10 mm root grown out of the lateral wall (R5.5 concave flanks);
   - an R16 arc out over the shoulder, one tangent diagonal, an R16 arc into the vertical leg (y 75.7);
   - inner face to the upper: min 2.4 mm (written file), target 2–4.
   - Cradle plan corners went from R6 to R4, to give the flanks straight wall.
   - The base fillet runs after the root joins, so the flanks roll into the underside.
2. **Arm section:** constant 16 × 7. The width taper was dropped: a multisection sweep morphed the thickness to 2.6–11.9 mm.
3. **Wires:**
   - walled channel 6 × 3.2 under 0.8 lips, 3.5 mouth, roof 3.0 at 3 stations;
   - the channel ends 6 mm above the pocket in a round Ø4.4 tunnel that bends R4 inside the foot and enters the bay's heel wall;
   - rim exit edge rounded r1.5; rim slot cut after the root joins;
   - wire path probe: 0 points blocked.
4. **Fits:**
   - bay corners r1.3 inside R3.3 pocket corners; a 26 × 19 board probe is 0 blocked;
   - USB-C notch 16.5 wide; a 13 × 7 overmold probe with ±1.7 play is 0 blocked;
   - tray overlap 0.
5. **Cradle:**
   - tilt 6° (was 11°) on 5.1° wedge runners;
   - runners stop 6 mm short at the front.
6. **Ergonomics gates** (oblique hinge 168/191 at z 30):

   | Fold | Cradle | Arm/pocket |
   |---|---|---|
   | 40° | 18.6 mm (≥ 10) | 12.1 mm (≥ 8) |
   | 50° | 15.9 mm | 10.7 mm |

   - Crease gap under the cradle: 8.3 mm (≥ 6).
   - Front band seat: x 159.7 (≤ 160).
7. **Pocket:** 9.5 tall (was 8), for the tunnel roof; fit mark on the flat top.
8. **Gate and volume:** L and R watertight, 1 body, manifold, 30.55 cm³. Every gate in frame.json passes.
9. **Sharp convex edges (> 50°):** 234 mm. The worst 10 mm cell is x 190, y 80, z 50 (the pocket's front end; not yet explained). Others are the bay ledge, the lip undersides, and the rim channel exit at x 140, z 110.

## Not done yet (don't report as missing)
- Final Rhino renders.
- Re-slicing for print time: after this round, medial wall down per print-engineer.
- Wiring guide update: Kapton at the concave bends, tape across the bay.

## Your job
Review v3i in your role only. Give PASS/FAIL, a score where your role uses one, must-fixes with numbers, and nice-to-haves.
- Measure on the written files and mark your own calculations "my calc".
- Say plainly if a claim above is false.
- Keep it under 400 words.

## Compute limits (mandatory; MISTAKES 2026-12-06: parallel probes froze Cassius's 36 GB Mac)
- **Probe the CHECK meshes:** models/talon_v3_attach_v3i_L_check.stl / _R_check.stl (28k faces, within 0.02 mm of the print mesh). Load the 684k-face print STLs only if you must, one at a time.
- **First lines of every Python script:**

  ```python
  import sys; sys.path.insert(0, "/Users/cassiuspalacio/Documents/TUI/Shoe V3/scripts"); import memguard; memguard.guard(4)
  ```

  This kills the script above 4 GB, and refuses to start if the machine is short of memory.
- **Probe sizes:** batches of at most 2,000 points, total grids under 200k points. No dense surface sampling over 100k points.
- **Slicer (print-engineer only):** one slicer run at a time, wrapped in `ulimit -v 8000000`.
