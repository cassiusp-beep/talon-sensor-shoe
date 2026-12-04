# Lessons from v1 ("Twinkle Toes", in `../archive/shoe/`)

v1 was modelled in Rhino via MCP for a Formlabs Form 4 in Flexible 80A resin. It reached print files (`archive/shoe/export/`) but the look never landed. Final render: `archive/shoe/screens/v3_detail_front34.jpg`.

## What went wrong
1. **Designed from words, not pictures.** Many weak public iterations (fins, blob, lattice) before references existed. Quality jumped only once a reference PDF arrived.
2. **Assembled from primitives.** Slab + hood + tubes, joined by dozens of Brep booleans. It never read as one form.
3. **Glued-on detail.** Pipes as ribs, framed mesh "windows" and a pull loop look added, not designed. The final shoe reads like a moulded slipper with stickers.
4. **Judged in white clay.** Flat renders hid problems and undersold good forms.
5. **Only one critique pass.** The single senior critique was the most useful step; it should run every round.
6. **Wrong process for the printer.** v1 assumed resin (fine lattice, 0.75 mm bars). On FDM TPU those details fail: thin bars string, bridges sag, tiny holes close up.

## What worked (keep)
- `params.json` as the single table of dimensions.
- Scripted, repeatable builds (`archive/shoe/scripts/`), with a screenshot after each step.
- SubD envelopes + ShrinkWrap to fuse (Rhino 8 has `SubD.CreateFromLoft`, `Mesh.ShrinkWrap`, `MultiPipe`).
- FSR pockets with backing discs and a puck under the insole; the tray/lid idea.
- A print sheet listing every part, material, orientation and assembly.

## Consequences for V2
- References and a written spec are approved before modelling.
- Fewer, bigger, continuous forms. Detail is carved into surfaces.
- Design for FDM TPU from the start: minimum wall ~1.2–1.6 mm (3–4 perimeters at 0.4 mm), holes ≥ 3 mm, overhangs ≤ 45° or self-supporting, no fine lattice struts.
- Render with a material and an HDRI every round; critic every round.
