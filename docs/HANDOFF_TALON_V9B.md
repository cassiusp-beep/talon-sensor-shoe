# Handoff: TALON v9b cradle (2026-12-04, morning)

Read `AGENTS.md`, `docs/MISTAKES.md` (5 new entries from this night) and `docs/HANDOFF_TALON_V9A.md` first. Ground rules unchanged. New rule from Cassius: measure every dimension / "it works" claim on the exported mesh before telling him; builder values are "designed", never "is".

## Sole
Unchanged v9a. Print queue unchanged (export/slice_v9a/*, ~31.6 h). Cassius starts ~8 AM after drying the filament. The v9b cage's pins are trimmed to the v9a sole sockets.

## What v9b is (files)
| Part | File | Builder |
|---|---|---|
| Cage + cradle | models/talon_cage_pod_v9b.stl | scripts/talon_cage_pod_3d_v9b.py (frozen v9a cage + 2 edit zones: cradle plan+14, groove corridor z >= 36) |
| Tongue | models/talon_tongue_v9b.stl | scripts/talon_tongue_trim_v9b.py (v9a minus the toe flap) |
| Tray (PLA) | models/talon_pod_tray_v9b.stl | scripts/talon_pod_tray_v9b.py (0.6 mm chamfer) |
| M1 cover | dropped (Cassius) | talon_m1_cover_v9b.stl is an obsolete stopgap; not in the assembly |
| Upper front/rear, inserts, sole | v9a, unchanged | |

Build order: `talon_tongue_trim_v9b.py` -> `talon_cage_pod_3d_v9b.py` -> `check_interference_v9.py v9a talon_cage_pod_v9a=talon_cage_pod_v9b talon_tongue_v9a=talon_tongue_v9b talon_m1_cover_v9a=talon_m1_cover_DROPPED` -> strict gate on cage/tongue/tray v9b. Measurements: scripts/measure_groove_v9b.py, measure_posts_v9b.py, measure_cradle_fit_v9b.py (groove script reads the groove path from a scratchpad pickle written by electronics-integration; regenerate if missing).

## Decisions taken tonight (docs/decisions.md)
Low rim + elastic cord strap; XIAO on headers + spacer; 11 front-zone wires; strap lane across the board middle (posts at lx -2); USB plugged in while walking, cable exits lateral, tie-down at the heel-lateral corner; no M1 cover, press-in lips; Dupont male wires; no second strap over the XIAO; "make it the cage's crest".

## State (measured, round 7)
- Print: strict gate exit 0; interference 0 pairs > 0.5 mm3; tray seats (0.04 mm3 at +0.2 mm); board 0 mm3.
- Electronics 8.0/10: wear OK only with <= 1.4 mm wire and the exposed stretches (below z 36, z 66-98) tied at the two tie-posts.
- Look: FAIL x3 (design-critic, antislop, good-quality 7.4/10). design-critic: cradle-only iteration cannot pass.

## Waiting on Cassius
1. Form: (a) rebuild cage top + pod as one lofted surface like v8 (big job), or (b) make the pod a clean, hard-edged separate housing and stop blending it (smaller, honest), or (c) accept the current look for the demo and spend the time on wear/fit.
2. Caliper the jumper wire (<= 1.4 mm fits 11; at 1.5 mm max 10 / 9 at the channel end).
3. Who wears it, which size (still open from v9a).

## Next functional fixes (electronics r6, numbers)
Full pocket to the channel end (width >= 9.9, area >= 31 mm2 at z 62-66, lip >= 0.6 mm); +0.6-0.8 mm depth z 47-66 for 1.5 mm wire; lipped channel or r 2.2 tie-post at z ~28 below the M1 pad zone (check pad overlap); z 98 tie-post >= 4 mm bare.
