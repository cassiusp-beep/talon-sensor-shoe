# Spec: pair 1, right shoe (left = exact mirror)

**Status: APPROVED by Cassius, 2026-12-03** ("defaults are fine, approve the spec once the review is in"). Revised after the antislop + truth-keeper review the same day; changes from the draft are listed at the bottom.

Built from `decisions.md`, `references.md` (approved) and `bom.md`. Labels: **measured**, **decided** (Cassius), **assumed** (starting value; swatch, try-on or slicer will confirm). Numbers live in `params.json` → `shoe`. Coordinates as in `AGENTS.md`.

## The idea
A low, all-white TPU shoe that takes F3's construction: a mesh upper on a lugged sole. The sole's wall climbs the sides as a graded hex cage; the upper is a hex mesh that fades to solid only where something needs to sit or be held. A raised tongue carries a soft, visible pod whose straps are also the closure.

## Foot and stance
- **Foot shape:** Veruzka's v7j interior scaled 1.06× uniform: insole about 269 × 99 mm. Hers: 254 × 93 (measured). Scale assumed; check with the printed insole on a size-9 foot before the midsole prints.
- **Stack:** heel 30 mm, forefoot 20 mm (decided, "about").
- **Toe spring:** 15 mm at the toe tip (assumed; v7j's sole rises 12–20 mm over its last 40 mm, measured). **Heel bevel:** 8 mm (assumed).
- **Cage wall:** rises 30–40 mm above the top of the midsole footbed (decided "30–40 mm"; reference point assumed).

## Parts and seams (all white; both TPU spools are white, decided)
The seams run through mesh zones, never through a solid zone, so they read as part of the pattern.

**Materials update (Cassius, 2026-12-04): pair 1 prints entirely in Overture TPU 95A; no 90A part.** Reason: printer time (Bambu caps 90A at 2.8 mm3/s, 95A at 3.6; pair 1 fits ~94 h only in 95A). Insert and tongue are cored 95A (2+2 shells, 18% gyroid, solid r12 around the FSR pucks); FSR discs 0.7 mm PLA. Step-in risk accepted without a ring test (ergonomics-fit: expect a shoehorn; fallback = 90A upper rear). Source: `docs/decisions.md` 2026-12-04. Rows below that say 90A are the original plan.

| Part | Filament | Form | Reference |
|---|---|---|---|
| **Sole, 2 halves (one part each; update 2026-12-03)** | 95A | Sole form being redesigned after v2e was rejected (2026-12-03); F3 leads.  The 30/20 stack plus the cage wall up the sides, graded hex. Split offset about 20 mm from the outsole split (assumed) so seams don't line up | 02, 09, F3 |
| Arch bridge with ToF pocket | 95A, integrated into sole halves | Visible carved void under the arch, open to the side; lens recessed 1–2 mm, no window, opening clears a 27° cone | 01 |
| **Insert (insole)** | **95A** (pair 1, 2026-12-04; planned 90A) | Soft top layer that hides the FSRs, wire groove and ToF pocket. 4 mm (assumed, from Veruzka's v7c). Domed pucks under the FSRs (size from swatch A6). Prints on the bed diagonal: fits at 44°, 210 × 211 mm footprint (measured on the scaled v7c) | v7c |
| **Front upper** (toe + vamp + forefoot sides above the cage) | **95A** (pair 1, 2026-12-04; planned 90A) | One mesh shell. Hex fades to solid around the toe touch stripe and along the seam with the sole | F3 |
| **Rear upper** (heel + collar) | **95A** (pair 1, 2026-12-04; planned 90A) | One mesh shell. Solid counter band low at the back where the sole wraps up; solid rolled collar edge about 8 mm (assumed). Pull tab shaped out of the collar's back edge, not added on | F3 (collar binding, mesh heel) |
| Tongue | **95A** (pair 1, 2026-12-04; planned 90A) | Rises over the instep; solid pod seat, hex toward its edges | — |
| Pod shell and cage | **95A** (pair 1, 2026-12-04; planned 90A) | Integrated soft shell, centered at `x = 136 mm` (Cassius, 2026-12-03); USB-C opening about 13 × 7 mm with lateral-angled strain-relief hood | 07 |
| Pod core, tray + lid | PLA | Inside `50 × 39 × 25 mm` usable height under the lid plug; MPU lies flat | bom.md |
| Straps | **95A** (pair 1, 2026-12-04; planned 90A) | Fixed slip-on swept bands with accordion stretch relief; no unclips. Section 15 × 2.5 mm is assumed | 02 (structural band) |

## Joints: click together, no glue (Cassius, 2026-12-03)
- **Sole halves:** a row of puzzle knobs across the arch split, pressed in from above. The split line follows the hex rhythm so it reads as part of the pattern. Clearance from swatch A9/B6.
- **Insert to sole:** the insert (95A for pair 1) sits in the footbed dish; small snap pegs (A10 + B7) can locate it if it slides.
- **Upper shells to the cage top edge:** a tongue-and-groove lip with small snap bumps along the seam; the seam runs through mesh.
- **Straps:** the fixed inner straps grow out of the cage; the outer straps end in a hook that clips into a slot (swatch A8).

## Cavities and wiring (required in every part, Cassius 2026-12-03)
| Item | Where | Size |
|---|---|---|
| FSR pockets ×2 + PLA discs | Midsole top, heel (about X 45) and ball (about X 190) | Ø19.0–19.4, 1.8–2.2 deep (swatch A5) |
| FSR tail channels | From each pocket to the inner-side channel | 9 × 1.0 mm (tail width to measure) |
| ToF pocket | Arch bridge, looking down | board size to measure; opening clears a 27° cone |
| Main wire channel | Inner side of the midsole, then up the fixed inner straps to the pod | for 11 wires of 24–26 AWG: about 6 × 4 mm, closed by the insole |
| Toe tape wire | Inside the front upper to the main channel | about 2 mm, plus the 2 mm hole at the tape |
| Pod | Tongue | inside 50 × 39 × 25 mm, USB-C opening 13 × 7 mm |

- **Hex:** cells about 6 mm near solid zones growing to about 10 mm at mid-side; bars 1.2–2.0 mm. Final sizes from swatches A2/A3.
- **Solid zones (mesh fades into them, never framed):** sole join, collar edge, heel counter band, pod seat, toe stripe, strap roots and slots.
- **Walls:** mesh shells 2.0 mm; solid zones 1.6 mm minimum (95A) and 2.0 mm (90A), thickening to about 2.4 mm at the heel counter, strap slots and pod seat (assumed; swatch A1/B1).

## Sensors
- **FSRs:** heel and ball pockets in the midsole with PLA discs (swatch A5), under the insole pucks.
- **ToF:** in the arch bridge. **Correction from the sole model (v2d):** the arch underside is about 12 mm off the floor, so the lens sits about 12–15 mm up, not the 30–35 mm assumed earlier. That's well below its 40 mm accurate range: fine for foot up/down and lift, not exact distance near the ground. Engineering must confirm that's OK.
- **Touch:** front only, the toe stripe. The conductive tape is 5 mm and self-adhesive (the product title says "conductive adhesive tape"), so it sits in a 6.0–6.5 mm channel, 0.4 mm deep (swatch A7). The 13 mm minimum applies only where the 12.7 mm transfer tape is used (FSR mounting).
- **Wires:** with front-only touch, all 11 wires use one channel on the inner side, up the fixed straps to the pod. The toe wire runs inside the front upper to that channel. (Changes bom.md's two-channel plan; bom.md updated.)

## Presentation
Live demo; Rhino renders of white TPU as a material (satin, slightly translucent, layer texture, HDRI; never white clay); an exploded view: outsole, midsole, insole, front + rear upper, tongue + pod.

## Proposed defaults (approved by Cassius)
1. All straps are fixed for slip-on entry; use accordion stretch relief. No straps unclip.
2. The toe touch stripe is visible, not hidden.
3. The arch void is visible from the side.
4. A pull tab shaped from the collar's back edge.
5. No logos or text.
6. Left shoe is an exact mirror.

## Before the cad-builder starts
- Rhino ready: updated; Grasshopper shows the Weaverbird and Pufferfish tabs; `mcpstart` run (not checked yet).
- Forms can start on these starting values. Swatch results then update `params.json` and the scripts re-run.

## Changes after review (draft → approved)
- **Toe and heel are now mesh**, not solid. The draft cited F3 for solid caps, but F3 is mesh at both ends; the brief and parts-plan say mesh too. Logged in `MISTAKES.md`.
- **Upper is two shells (front, rear) plus the tongue**, not four separate caps and collar. The draft left the forefoot sides above the cage uncovered and split the upper into many pieces, which is the v1 failure.
- **Added toe spring, heel bevel, wall thicknesses, pod form and strap form.** All labelled.
- **Dropped the reference-11 rib citation**; nothing was taken from it.
- **Labelled the guesses** (split offset, insole 4 mm, collar edge, strap count, pod shell filament) and fixed the touch-tape width conflict.
