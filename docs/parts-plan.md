# Parts and print plan (right shoe; left = mirror)

Materials follow the latest approved decisions in `decisions.md`. Splits and orientations remain proposals until slicer and physical checks; one filament per print job.

**Materials update (Cassius, 2026-12-04): pair 1 prints entirely in Overture TPU 95A; no 90A part.** Reason: printer time (Bambu caps 90A at 2.8 mm3/s, 95A at 3.6; pair 1 fits ~94 h only in 95A). Insert and tongue are cored 95A (2+2 shells, 18% gyroid, solid r12 around the FSR pucks); FSR discs 0.7 mm PLA. Step-in risk accepted without a ring test (ergonomics-fit: expect a shoehorn; fallback = 90A upper rear). Source: `docs/decisions.md` 2026-12-04. Rows below that say 90A are the original plan.

| Part | Filament | Split | Proposed print orientation | Why |
|---|---|---|---|---|
| **Sole, heel half** | TPU 95A | Split at the arch | Flat; tread orientation to confirm in Bambu Studio | One integrated sole body with talons, cavities and retention sockets |
| **Sole, forefoot half** | TPU 95A | Same split | Flat; tread orientation to confirm in Bambu Studio | One integrated sole body with talons and cavities |
| **Insert, heel half** | TPU 95A (pair 1, 2026-12-04; planned 90A) | Split at `x = 116 mm` | Flat, puck side up | Soft insert with FSR actuator pucks; split has an overlapping lip |
| **Insert, forefoot half** | TPU 95A (pair 1, 2026-12-04; planned 90A) | Same split | Flat, puck side up | Same |
| **Rear upper (heel + collar)** | TPU 95A (pair 1, 2026-12-04; planned 90A) | — | To decide in the slicer | One graded-perforation mesh shell; 26 mm Achilles cup tapering to 20 mm under the ankle |
| **Tongue** | TPU 95A (pair 1, 2026-12-04; planned 90A) | — | To decide in the slicer | Carries the pod; solid seat with perforations toward the edges |
| **Front upper (toe + vamp + forefoot sides)** | TPU 95A (pair 1, 2026-12-04; planned 90A) | — | To decide in the slicer | One graded-perforation mesh shell; toe touch channel for 5 mm self-adhesive tape |
| **Cage and pod shell** | TPU 95A (pair 1, 2026-12-04; planned 90A) | Integrated | To decide in the slicer | Fixed slip-on straps, retention band, open-top M1 wire groove and lateral USB-C hood |
| **M1 cover strip** | TPU 95A (pair 1, 2026-12-04; planned 90A) | — | Flat | Snap-on cover for the medial strap's open-top wire groove |
| **Pod core (tray + lid)** | **PLA** | 2 parts | Tray open side up; lid flat | Rigid, so breadboard and IMU don't rattle. 25 mm usable internal height is approved |
| **FSR backing discs** | PLA | — | Flat | Rigid support behind each FSR |

## Sole: flat, not vertical
Splitting the 95A sole at the arch makes each half short enough to print **flat**. Flat is better than vertical for a sole:
- **Strength.** Printed vertically, every step bends the sole across its layer joints, the weakest direction in FDM, so it can split along a layer. Printed flat, the bending runs along the extruded lines.
- **Stability.** Tall, narrow TPU parts wobble as they print and lose accuracy.
- **Tread up or down?** Not decided. Both orientations need a Bambu Studio preview; the 95A sole has no separate outsole-to-midsole glue face.

Vertical only makes sense if a part can't fit any other way.

## Joining the halves
**No glue (decision 2026-12-03).** Puzzle-knob joints connect the 95A sole halves across the arch split. Retention pegs locate the 90A cage/pod on the 95A sole.

## Swatches before any big part (Thu night / Fri morning)
20 × 20 mm coupons in both 90A and 95A:
- wall thicknesses
- hex mesh (cell and bar sizes)
- peg joint
- FSR pocket with a PLA disc
- capacitive tape landing pad
- strap slot
