# TALON sensor shoe

A 3D-printed sneaker with sensors built into it. Two force-sensitive resistors (FSRs) sit under the heel and the big-toe joint, a time-of-flight distance sensor sits under the arch, and a touch electrode goes on the toe. They are all wired to a Seeed XIAO ESP32-C6 that rides in a cradle on top of the foot.

The sole, inserts, tongues and heel straps print in Overture TPU 95A. The cage and the board trays print in PLA. Everything prints on a Bambu Lab X2D.

**Pair 1 is due Tue Dec 8, 2026, 8:00 AM.** Pair 2 is on an extension request, because two pairs need about twice the printer time left on one printer.

- Print tracker (what's printing now, and when the last print comes off the plate): https://talon-sensor-shoe.vercel.app/prints/
- Wiring and assembly guide: https://talon-sensor-shoe.vercel.app/

## Pair 1, as it's printing
| Part | Material | Version |
|---|---|---|
| Sole, heel and front halves (R + L) | TPU 95A | v9e |
| Frame plates that set each FSR's exact position (x4) | TPU 95A | v9e |
| Inserts (insoles), cored, solid over the sensors | TPU 95A | v9e |
| Tongues | TPU 95A | v9b |
| Heel straps (slingback) | TPU 95A | v9h |
| Cage with a built-in board cradle, printed upside down | PLA | v13e |
| Board trays + 0.7 mm FSR discs | PLA | v9b / v9e |

The uppers (v9a) were cut from pair 1 to win back printer time. The heel strap holds the foot in instead, and the cage pins into the sole.

## Starting from Veruzka's shoe
The plan at first was to build on Veruzka's v7j shoe from the TUIFab repo. It's a finished, printed shoe that fits, and it set the quality bar. That route took far too much time for this deadline, so TALON became its own design. It still keeps two things from her work:
- **Fit:** the inside of the v7j, scaled about 1.06x to a men's 9, is the foot shape (last) every part is built around.
- **Method:** once a form is approved, freeze it and make only small local edits on top of it, the way she froze v7j, instead of regenerating the whole shape each round.

The story of the week, including what that cost, is in the [friction log](docs/FRICTION_LOG.md).

## What's here
- `scripts/`: the Python builders that generate every part, the checks (watertight and bed-fit gate, interference, measurements), the render scripts, the slicing scripts (`make_cage_jobs_v13e.py`, `make_job13_trays_v13e.py`) and the print tracker (`print_tracker.py`).
- `models/`: the meshes for the sole, inserts, frame plates, tongue and tray. The v13e cage and v9h strap meshes are too large to commit; they are inside their print jobs in `export/slice_v9e/`, and their builder scripts regenerate them.
- `export/slice_v9e/`: the numbered print jobs (Bambu Studio `.3mf`), in print order. Jobs 9 and 10 (uppers) are cut from pair 1.
- `export/profiles/`: Bambu Studio presets (TPU 95A and PLA filament and process) for the X2D. Import with File > Import > Import Configs.
- `prints/queue.json`: the print queue the tracker reads.
- `renders/`: renders, the exploded assembly view and the wiring drawings (`renders/talon/wiring/`).
- `docs/`: decisions, the build log, the mistakes log, the parts list (`bom.md`) and [the friction log](docs/FRICTION_LOG.md).
- `site/`: the wiring guide and the print tracker, published with Vercel from `main`.

Not included: third-party reference images, Veruzka's original shoe files, and older model versions. The scripts regenerate the older versions, though some builders read reference data that is not published.
