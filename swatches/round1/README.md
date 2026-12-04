# Swatches, round 1

Made by `scripts/make_swatches.py` from `params.json`. Every part is checked watertight and on the bed by the script. **Print time is not known until you slice:** Bambu Studio shows it. Weights below are the solid volume, so they're the most it could weigh.

| Job | File | Filament | Parts | Max weight |
|---|---|---|---|---|
| A | `A_TPU95A.3mf` | Overture TPU 95A | 20 | 114 g |
| B | `B_TPU90A.3mf` | SUNLU TPU 90A | 19 | 99 g |
| C | `C_PLA.3mf` | PLA | 4 | 2 g |

Height-map previews: `*_preview.png` (top view, colour = height). Single parts: `stl/`.

## Slicer starting point (to test, not proven)
- Start from Bambu Studio's TPU profile for your filament (or Generic TPU) on the X2D. Check the temperatures on the spool label.
- 0.2 mm layers, 3 walls, 15% gyroid (Veruzka used 10% on the v7j).
- No supports. Tread-down coupons B3b and B3c bridge on purpose; that's the test.
- Add a brim to the 4 dowels (tall and thin, they can tip over).
- Dry the TPU first. Veruzka used 70 °C for 8 h; check the spool label's maximum.

## What each one tests, and what to record
| ID | What | Record |
|---|---|---|
| A1 / B1 | Walls 0.8–2.4 mm, 12 mm tall | Thinnest wall that prints clean and stands up; which feel too floppy |
| A2a–d / B2a–b | Hex mesh, label = cell / bar (mm) | Which looks best, which bars break when you bend it, any stringing in the holes |
| A3 | Mesh fading into solid | Does the fade read as intended (the look for collar and tongue) |
| A4 / B4 + dowels | Ø4 and Ø6 dowels in holes at +0.2 / +0.4 / +0.6 mm | Which hole gives a snug push fit (for joining the sole halves) |
| A5 + C1 | FSR pockets 19.0 / 1.8 and 19.4 / 2.2 (dia / depth), with PLA discs (the flat-edged discs go in the larger pocket) and a tail channel | Disc fit; is the FSR flush with the top; does the tail lie flat |
| A6 | Insole pucks, dia / height 10/1.5, 8/1.5, 10/2.5 | Which one you feel least through the insole while the FSR still triggers |
| B8 | The same pucks in 90A (the insert is now 90A) | Do the softer pucks still trigger the FSR? Compare with A6 |
| A7 | Conductive tape channels 6.0 and 6.5 mm, 0.4 deep, 2 mm wire hole | Does the 5 mm tape sit flush; does it stay stuck to TPU |
| A8 + B5 | 15 × 2.5 mm 90A straps through slots at +0.3 / +0.5 / +0.8 | Which slot holds the strap without it sliding out on its own |
| A9a–b / B6a–b | Puzzle-knob joints, socket clearance +0.15 / +0.3 mm, pressed in from above | Which clicks in by hand and doesn't pull apart when you bend it (for the sole halves) |
| A10 + B7 | 90A snap pegs (heads Ø7 and Ø8) pushed through the 95A lip plate | Which pops through by hand and holds when you pull (outsole to midsole) |
| B3a–c | Oval-lug tread, printed tread-up vs tread-down | Which orientation prints cleaner; does the plate sag between lugs when tread-down |

Also stick a strip of the 3M ATG transfer tape on any TPU coupon and try to peel it after an hour.

Write results in `swatches/RESULTS.md` (one line per ID, with a photo in `swatches/round1/photos/`).
