# TALON v7 vs approved v8 drawing + F3: mismatch diagnosis

## Context
Cassius expected the 3D shoe to carry through the approved TALON v8 2D drawing (`renders/talon/talon_v8_sheet.png`), led by F3 (`references/figjam/03-form-with-hard-sole.png`). The v7 meshes passed the topology/bed gate but had never been compared visually. This is that comparison. I made no geometry edits, saved nothing and ran no reviewers. Rhino `Untitled 2` was checked after the captures: same Front/Rendered camera, 10 meshes on `TALON_v7`, nothing selected.

**Evidence:** RhinoMCP captures of the live v7 assembly. All capture metadata reported 10/10 objects visible, except one Top capture (3/10, clipped) that was discarded and retaken. Views: lateral and medial (parallel, Arctic/Rendered), plan view from above, underside, lateral and medial 3/4. I also took measurements from the same v7 STLs with trimesh and checked which params each builder reads. These are diagnostic viewport captures, not a white-TPU material render.

**Root cause (verified in code):** v8 is drawn from `params.json` tables that **no v7 builder reads**: `side_big` (10 named scales), `side_fill`, `side_cells` (55 ellipse cells), `plan_lat`/`plan_med`, `collar_above_insole`, `lateral_arch_lift_assumed`, `arch_clear_assumed`. v8's cage geometry (6 spline ribs fused into one panel) is also hard-coded in `talon_v8.py:216-237` and was only partly re-typed into `talon_cage_pod_3d_v7.py`. So v7 is a separate design that shares dimensions with v8 but does not follow its form.

## Why Veruzka's shoe worked and ours keeps missing (from `TUIFab/README.md`, `TUIFab/AGENTS.md`, git log, our folders)

| | Veruzka v7j | Us (TALON) |
|---|---|---|
| Where the form came from | She **started from a finished, good-looking mesh** (downloaded Hi3D bubble shoe). It looked right before she touched it. | We **generate the whole form from equations** (SDF + marching cubes in Python). The look has to be re-invented in code. |
| What each version changed | One small functional edit per letter (v7a toe box, v7b–c wire route + FSR recess, v7h heel floor −6 mm, v7j strap slots). The form was never rebuilt. | Every version is a **new builder that regenerates the form** (sole v1→v7, cage v1→v7, upper v3→v7). Each rewrite re-guesses the look. |
| 2D vs 3D | No separate drawing track. The mesh itself was the design. | Two tracks: the 2D drawing (v2→v8) and the 3D builders (v1→v7). **No code connects them**: v8's scale, cell and cage tables are never read by 3D (root cause above). |
| Scope | 1 piece, 1 material, 1 FSR, 1 box on top, a strap. | 11 parts, 2 TPUs, snap pegs, split sole and upper, 2 FSRs, ToF, touch wire, wire channels, pod + lid + tray. |
| Output in one day | 5 files. | 49 scripts, 78 model files, 74 renders. |

**The core difference:** she kept a good form fixed and edited function into it. We rebuild the form every round, so any fix to function can silently break the look, and the look was never tied to the approved drawing. Our scope also makes each rebuild much harder. These are process problems, not effort problems.

**What this means for the fix:** once a v9 form matches v8, **freeze it like her base mesh**. All later changes (pegs, channels, pod fit) become small local edits on that mesh (manifold3d booleans, as she did) and never regenerate the form again.

## Mismatch table (worst first)

| # | Landmark | v8 / F3 | v7 (evidence) | Smallest correction |
|---|---|---|---|---|
| 1 | **Collar / upper height** | Low slipper collar. decisions.md 2A: 26 mm Achilles → 20 mm. v8 topline is low at the heel. | Heel insert top z=34. Rear upper z max is **101–105 at x<25** and **83–93 along the sides**: 50–70 mm above the insole, not 20–26. It reads as a high bootie with a vertical heel tab. Cause: the throat cut (`talon_upper_3d_v7.py:262-266`) only trims a 65 mm-wide strip (`|y-yc|<=32.5`), so the side walls and the wall behind x=18 stay at full last height. | **Corrected 2026-12-03:** not a flat z-cut (that would remove the vamp and instep). Trim the side and heel walls to v8's topline (`talon_v8.py` `z_upper`), with 2A (26→20 mm) at the heel, rising to the instep. |
| 2 | **Scales (talons)** | ~10 big, broad, smooth, overlapping lobes that lean back, along the whole side, including midfoot (`R1`, `R2`, `M1`, `B1`) + fillers. F3: dense, plump, overlapping lobes all round. | Narrow, finger-like, ribbed "worms" only at toe and heel. **The midfoot sidewall is bare** on both sides. Seen from below, they splay out like gear teeth. Cause: lobes are generated procedurally, gated by `end_w` (`talon_sole_3d_v7.py:229-253`). `side_big`/`side_fill` are never used. | Replace the procedural lobe loop with one lobe SDF per `side_big` row (head x/z, length, width, tilt; medial ×0.9 as in `talon_v8.py:196-202`), plus `side_fill`. Widen the tips; v8 lobes are blunt teardrops, not cylinders. |
| 3 | **Cage** | One light "A-frame" panel: 6 spline ribs from R2/M1/B1 fused with the pod (`buffer(5).buffer(-5)`), leaving 2 rounded windows. It is the dominant side graphic. | 3 thin, round struts per side (`RIB_CHAINS`, 14→10 × 5 mm). One looks corrugated even though the script header says "zero corrugated pipe". It reads as tubes bolted on (v1 MISTAKES flagged round tubes too). | Port the missing 3 ribs (R2→pod_m, M1→pod_f, the 104→168 cross rib). Fuse them with a large smooth-union radius (~8–10 mm) so the ribs merge into a panel with 2 windows. Flatten the ribs (width ≫ thickness, like bands). |
| 4 | **Pod** | Curved teardrop crest that grows out of the cage. There is no seam and no flat roof. It rises in one arc. | Boxy pod with a flat rectangular lid and square shoulders, sitting on stilts. Measured along the centreline: it **overlaps the upper 1–7 mm at x 120–160 and floats 7–13 mm above it at x 160–180** (the visible daylight in the 3/4 view). Pod top is z=130, the lid is 48×41×22.5 mm. | Blend the pod's toe end down onto the upper/tongue (close the 7–13 mm gap) and dome the lid crown. Keep the 25 mm internal height (Cassius decision) and change only the outside shape. |
| 5 | **Upper mesh** | F3: whole upper is open grid mesh. v8 shows dotted mesh zones front and rear of the cage. direction.md: fine, even perforation (Cassius confirmed 2026-12-03; I first wrongly cited hex as decided). | Mostly a solid sock. It has 2.5 mm round holes on a 6.2 mm pitch (~13% open), mainly in the forefoot. The rear upper reads solid in the 3/4 view, and the toe top has 3 slots. | Swap the round-hole field (`talon_upper_3d_v7.py:273-284`) for a more open, fine, even perforation, and widen the fade window so the rear zone is perforated too. Swatch A3 sets the minimum open size. |
| 6 | **Sole ellipse cells** | 22+ visible recessed ellipses along the top band of the sole (Cassius explicitly asked for more). | None. There are only 3–4 small round holes in the lateral sidewall (probably peg/socket openings, unverified). | Subtract the `side_cells` ellipses (shallow recess, ~1 mm deep), using the same visibility filter as `talon_v8.py:298-307`. |
| 7 | **Medial M1 cover** | Not in the v8 drawing. | A flat, angled plank stands proud of the medial upper (x 154–186, z 22–94), with faceted ends. It reads as a glued-on primitive. | Follow the M1 strap curve and blend it in flush, or keep it but draw it on the v8 sheet so Cassius approves it. |
| 8 | **Surface quality** | Smooth satin surfaces. | Vertical striations on the heel counter and terracing on the lobes. These are SDF/voxel artifacts, and Taubin is off for the upper. | Raise the resolution locally on the upper and lobes, or add a light Taubin pass followed by the existing single-component check. This is not a form change. |
| 9 | **Arch window** (medium confidence) | Big framed medial arch window (13 mm) with a rim. It reads dark. | A recess is present underneath, with a 15.5 mm ceiling per the header. From the medial side it reads as a shallow sweep without v8's rim, partly hidden by #7. | Use `arch_clear_assumed`/`lateral_arch_lift_assumed` instead of the local values and add the rim. Re-check this after #7. |

**Matches:** overall length/plan outline, toe spring, the heel/front split position, and pod x≈136 (as decided).

## Proposed order once Cassius approves (no edits until then)
1. Make each v7 builder read the v8 tables instead of local re-typed values. New builders are `_v9` (never overwrite v7): sole (#2, #6, #9), upper (#1, #5, #8), cage/pod (#3, #4, #7).
2. Rebuild, then run `check_3d_gate.py --strict` (manufacturing gate).
3. Run the separate visual gate: a white-TPU render plus side-by-side images against v8 panels 1, 2 and 4 and against F3, at matched angles. I'll open them myself before any reviewer runs.
4. Run design-critic, antislop and good-quality as separate agents, quote their verdicts, then show Cassius.
5. Once Cassius approves the v9 look, freeze those meshes (Veruzka's method). From then on, only local manifold3d edits on the frozen mesh, each saved as a new letter (v9a, v9b, …), with the visual gate rerun after each.

## Questions for Cassius
- **#1 collar:** v8 and decision 2A are low (20–26 mm), but F3's heel rises higher. Should I follow the decision (low)?
- **#7 M1 cover:** blend it into the strap, or keep it as a visible part?
