# Handoff: TALON v9a (2026-12-04, early morning)

Written by Claude Code because usage may run out. Read `AGENTS.md` and `docs/MISTAKES.md` first; all ground rules still apply (never overwrite, log to `docs/LOG.md`, no claim without a check, reviewers as separate agents before Cassius sees anything, Rhino `Untitled 2` only, no saves, TUIFab read-only).

**Due Tue Dec 8, 8 AM. Per `docs/schedule.md` the sole halves should start printing Fri Dec 4 (today).** Cassius decided (2026-12-04): fix the sole's functional issues, gate, slice and print the sole now; keep refining the upper, cage and cradle while it prints.

## 1. Where things stand

| Item | State |
|---|---|
| v9 (reviewed, all 5 FAIL) | Kept untouched: `scripts/*_v9.py`, `models/*_v9*.stl`, `renders/talon/talon_3d_v9_*` |
| **v9a (current)** | Built, strict-gated, reviewed. Not frozen, not shown in Rhino |
| v9a verdicts | design-critic FAIL, antislop FAIL, good-quality FAIL 4/10, **ergonomics-fit 7/10 conditional PASS**, electronics-integration FAIL 4/10 (all quoted in `docs/LOG.md`, 2026-12-04 entries) |
| Strict gate | `models/talon_v9a_gate.json`: 10 parts watertight, 1 component, fit X2D bed and max Z |
| Interference | `scripts/check_interference_v9.py v9a`: 1 pair > 0.5 mm³ (sole_heel × cage 6 mm³). v9 had 18 pairs |
| Side-by-sides | `renders/talon/talon_3d_v9a_vs_v8.png`, `talon_3d_v9a_vs_F3.png`; renders `talon_3d_v9a_{side_lateral,side_medial,34_front,34_rear_medial,top}.png` |

## 2. v9a files and build order (order matters)

```
.venv/bin/python scripts/talon_upper_3d_v9a.py 0.35 0      # insert halves, tongue, upper front/rear; writes references/v7j/instep_eff_v9a.json
.venv/bin/python scripts/talon_cage_pod_3d_v9a.py          # cage + open cradle, tray, M1 cover; RE-EXPORTS slotted upper/tongue/insert
.venv/bin/python scripts/talon_sole_3d_v9a.py              # sole halves, carved by insert + upper
.venv/bin/python scripts/check_interference_v9.py v9a
cd models && ../.venv/bin/python ../scripts/check_3d_gate.py talon_*_v9a*.stl --json talon_v9a_gate.json --strict
RENDER_CFG='{"tag":"v9a","samples":64,"res":[1600,900],"parts":[["talon_sole_v9a_heel.stl","95"],["talon_sole_v9a_front.stl","95"],["talon_upper_v9a_rear.stl","90"],["talon_upper_v9a_front.stl","90"],["talon_tongue_v9a.stl","90"],["talon_cage_pod_v9a.stl","90"],["talon_m1_cover_v9a.stl","90"]],"views":["side_lateral","side_medial","34_front","34_rear_medial","top"]}' /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/render_talon_3d_v9.py
.venv/bin/python scripts/compare_talon_v9a.py
```
Always run the upper builder before the cage builder. The cage reads the upper's surfaces, then writes slotted versions back.

The parts are:
- sole_v9a_heel/front (95A)
- insert_v9a_heel/front, upper_v9a_front/rear, tongue_v9a, cage_pod_v9a, m1_cover_v9a (90A)
- pod_tray_v9a (PLA)

There is no lid. `models/_stale/` holds an abandoned crest lid; ignore it.

## 3. What v9a changed (vs v9)
- **Instep (fit fix, MISTAKES 2026-12-03):**
  - `H_EFF` = max(dorsum table, v7j centre roof for x ≥ 145), held level back to x 90.
  - Tongue clearance at x150 is 70.4 mm (v7j 70.5), verified by ergonomics-fit.
  - The pod seat is the tongue + 0.5 mm.
- **Stack:**
  - No upper floor inside the insole outline.
  - The sole is carved by the insert and the upper.
  - The tongue is cut by the upper and ends at x 168, with rounded heel-side corners.
  - The cage pads stop 0.5 mm outside the foot space, and the upper is slotted for them.
  - The pod cavity is cut from the upper and tongue.
- **Pod → exposed electronics** (Cassius 2026-12-04): an open cradle with rim 11.3 mm and 1.2 mm lips, no lid, no USB hood. The panel is bridged up into the cradle.
- **Sole scales:** fillers dropped, prouder (0.6× plan width), crisper blend (0.5), blunt tails (0.28·width) clipped at the sole top + 1.
- **Electronics:**
  - Toe pad is a recess, not a slot.
  - M1 groove is 8 × 5 mm.
- **Build rule change:** the cage `require_single_component` fills enclosed negative-volume shells whose mean thickness (2|V|/A) is < R, and prints each one. Reviewers asked that the total filled volume be quoted each round.

## 4. Decisions from this session (all in `docs/decisions.md`)
- v9 last = v7j interior; heel = synthetic cup behind x≈45. Fine, even perforation (not hex). No accordion. Freeze meshes right after Cassius approves the look.
- Rear walls behind the cage follow v8. Scales: fewer, crisp teardrops. Toe wire: outside the upper in a covered groove to M1.
- Pod: exposed electronics. The cradle should be **low, rounded, following v8's teardrop plan, filleted into the tongue, with lips that actually grip the board**.
- USB: right-angle USB-C cable routed down the lateral side; notch the rim for it.
- Print timing: sole first (see top).

## 5. NEXT STEP, in progress when usage ran short: sole functional fixes, then print

No code edits for this step were made yet. The plan, with the numbers already checked:

1. **Medial split knob (electronics: 693 mm³ vs lateral 2719).** In `talon_sole_3d_v9a.py` the knob is placed at `inset=10` → y≈27.6 at x124 (medial insole edge 37.6). The main channel crosses it at (124, 25), 8 wide.
   - Set the medial knob to `inset=22`, so y≈15.6. The head spans y 9.6–21.6 (head_d 12, centre x≈133).
   - Move the main channel outward: `main_route = [(105,-10), (124,31), (140,32), (145,33), (182, med_180)]`, and set `params.json` `wire_lanes_x140_assumed.main_ch_y` 27 → 32. `check_3d_gate.py` reads that value, so update it there too and note the change in decisions.md.
   - The walls then come out at ≥ 4 mm to the ToF lane (y≈2.6 ± 3 at x133) and ≈ 5 mm to the main channel.
   - Verify with a manifold volume of the knob after the build.
2. **FSR puck preload:** in `talon_upper_3d_v9a.py` line ~196, `dome_z = zf - 1.5 * ...` → `0.8` (decision: ≤ 1 mm). The insert changes, so rebuild everything in the order above.
3. **Wire exit:** the sole main channel leaves the medial wall through an open notch at x 168–176, z 14–22, and the run up to the cover start is bare. Electronics wants strain relief. The minimum is to start the cage groove/cover at z_top − 3 and check that it doesn't hit the sole (interference).
4. Rebuild, then run interference + the strict gate. Then run **print-engineer** and **electronics-integration** on the sole halves only. Then slice `talon_sole_v9a_heel/front` in Bambu Studio (X2D, TPU 95A), record time and filament in `docs/LOG.md`, and get Cassius's go before printing. The sole's look is still a FAIL for the reviewers (soft scales). Cassius chose to print it anyway, so say so when asking.

## 6. Open after the sole (upper, cage, cradle; can wait while the sole prints)

Reviewer-measured; the numbers have not been re-verified by me unless marked.

**Cradle (new decision):**
- Make it a low rounded teardrop plan from v8, filleted into the tongue.
- Bring the lips in to |y| 16.5 (they miss the board by ~1 mm).
- Use R5 tray corners (the tray hits the cavity radii by 20 mm³).
- Cradle floor is 0.6 mm at x136, because the tongue subtraction cut it. Fix: keep the floor and lower the seat instead.
- Notch the rim for the right-angle USB-C on the lateral side.
- Remove the nub at the cradle front and the drips where it meets the tongue.

**Wiring:**
- The M1 groove doesn't reach the cradle. Add an 8 × 4 notch in the medial rim at lx 17–25 and drop the wire port.
- The cover spans 12 mm with no floor at x157–164, z80–95.

**Cage finish:**
- Plate edges have no radius; faceted surface; square notches at the leg feet.
- Blend into the upper with a 3–4 mm fillet.
- Lateral arch-window recess (design-critic).

**Other:**
- Scales are still soft lumps, not v8's crisp teardrops (all three look reviewers).
- Striations on the rear upper and heel cup (raw marching cubes; the upper is built with no smoothing).
- Patchy forefoot perforation and the hammered texture.
- Split seam void at the medial split (side_medial ~x600 y640).
- Needle artifact at lateral ~x1160 y645.
- Toe wire outside groove: decided, not built.
- Medial M1 pad 1 mm proud at the 1st metatarsal head; check at try-on.

**Presentation:** renders should be ≥ 2000 px, with a brighter, higher-contrast setup.

**Questions still open for Cassius:**
- Who wears it for the demo, and in what size (men's 9 vs 12)?
- Does an elastic strap or a guard go over the jumpers?

## 7. Disputed reviewer claims (I checked these)
- "Tongue block behind the pod" = the cradle itself (cradle top z 122.1; tongue top z 109.9 at x 98).
- "Rod in foot space" in the top view = the sole top seen with the insert hidden (the sole never rises above the insert's underside along the heel centreline).

## 8. Gotchas learned this session
- Marching cubes makes flat void sheets when a field plateau sits on grid nodes. Use iso 1e-3 and offset the grids by a voxel fraction.
- The cage side-surface maps must stay at |y| ≥ 22, or the panel throws slivers over the roof.
- Every bridge or skirt zone needs an upper bound. An unbounded bridge made a 65 mm column.
- `python3 -I` loses numpy; 3MF loading needs system `python3` (the venv lacks lxml).
- When the Blender render looks unchanged, check file mtimes before concluding a fix failed.
- The safety check sometimes returns no answer. Retry once.
