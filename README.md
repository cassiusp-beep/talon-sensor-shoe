# TALON sensor shoe

A 3D-printed TPU sneaker with sensors built into it: two force-sensitive resistors (heel and big-toe joint), a time-of-flight distance sensor under the arch, a capacitive touch electrode on the toe and an IMU, all wired to a Seeed XIAO ESP32-C6 on a breadboard in a cradle on the tongue. Printed on a Bambu Lab X2D in Overture TPU 95A.

## What's here
- `scripts/`: the Python builders that generate every part (signed-distance fields + manifold booleans), the checks (watertight/bed gate, interference, measurements) and the render scripts.
- `models/`: the current print set: sole halves, FSR frame plates and inserts (v9e), cage, tongue and tray (v9b), uppers (v9a), right and left foot.
- `export/slice_v9e/`: the numbered print jobs (Bambu Studio `.3mf`), in print order.
- `export/profiles/`: Bambu Studio presets (filament + process) for TPU 95A on the X2D. Import with File > Import > Import Configs.
- `renders/`: renders, the exploded assembly view and the wiring drawings (`renders/talon/wiring/`).
- `docs/`: decisions, build log, mistakes log, parts list (`bom.md`) and [the friction log](docs/FRICTION_LOG.md): how this week actually went.
- `site/`: the wiring assembly guide, published with Vercel (`vercel.json` serves this folder).

Not included: third-party reference images, the teammate's original shoe files, and older model versions (the scripts regenerate them, though some builders read reference data that is not published).
