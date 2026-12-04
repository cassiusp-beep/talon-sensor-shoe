# Handoff: TALON v7 visual review

**Date:** 2026-12-03  
**Project root:** `Shoe V2/` (this repository)  
**Goal:** Continue the TALON shoe project by diagnosing why the 3D result does not meet the visual standard of the approved 2D design. Do not start by changing geometry.

## What the user needs

The user expected the 3D shoe to faithfully carry through a 2D design they liked. They are frustrated and do not want to spend the night diagnosing Rhino or repeating instructions. Be direct, do not ask them to diagnose the model, and bring them evidence and a short list of specific mismatches before proposing edits.

## Verified design/version gap

- The lead reference is [`references/figjam/03-form-with-hard-sole.png`](../references/figjam/03-form-with-hard-sole.png) (F3).
- The approved direction and whole-shoe spec are [`direction.md`](direction.md) and [`spec-pair1.md`](spec-pair1.md).
- The strong 2D drawing is [`renders/talon/talon_v8_sheet.png`](../renders/talon/talon_v8_sheet.png); its 2D comparison is [`renders/talon/talon_vs_F3_v8.png`](../renders/talon/talon_vs_F3_v8.png). This comparison is 2D, not a 3D validation.
- `scripts/talon_v8.py` describes its output as the final 2D drawing set “before 3D.”
- The latest saved 3D render and F3 comparison found are [`renders/talon/talon_3d_v6_sheet.png`](../renders/talon/talon_3d_v6_sheet.png) and [`renders/talon/talon_3d_vs_F3_v6.png`](../renders/talon/talon_3d_vs_F3_v6.png). No v7 3D render or v7 side-by-side was found in `renders/talon/`.
- The v7 mesh builders passed a geometry gate, but that gate validates mesh topology and printer envelope—not visual fidelity. The v7 candidate has not been compared against the v8 drawing or F3.
- The v6 3D image visibly differs from the v8 drawing in the sole scale treatment and the upper/pod presentation. Do not infer whether v7 fixed this: it has not been rendered and checked.

## Lessons and prevention gate

1. **Lock the revision.** Give the approved 2D drawing, spec/parameters, 3D builder, exported meshes, render, and comparison one revision ID. The current mismatch was v8 2D versus a v7 mesh candidate and a v6 saved render.
2. **Translate design, not just dimensions.** Before building, enumerate the visual invariants: outer silhouette; scale size, overlap, and lean; arch-window size and placement; upper mesh coverage; cage/strap paths; pod profile. Tie each to a parameter or an explicit construction rule so the 3D script cannot silently invent a different form.
3. **Separate gates.** Run the mesh/topology/bed gate for manufacturing validity, and a separate visual gate for likeness. A pass in one is never evidence for the other.
4. **Review the exact 3D candidate.** Render the current mesh revision with the required material, use a useful complete view, compare against the named reference and approved 2D design, then record mismatches. Do not use a previous revision's render as a proxy.
5. **Only then change geometry.** Make targeted changes to the builder, regenerate, rerun both gates, and get the separate reviewers before showing the result. Do not ask Cassius to discover mismatches that the internal comparison should catch.

## Rhino state and safety

- Cassius confirmed the active document is the separate blank `Untitled 2`. The original unsaved `Untitled` must remain untouched.
- Ten assembly-positioned v7 STLs were imported through RhinoMCP to layer `TALON_v7`: sole heel/front, insert heel/front, tongue, upper front/rear, cage/pod, placed lid, and M1 cover. `get_document_summary` confirmed 10 MESH objects in millimeters.
- `talon_pod_tray_v7.stl` was not imported into the assembly because it is print-oriented at the origin and has no placed variant.
- The initial verified Rhino viewport capture was 800×600, Perspective, Shaded, grid and axes on, severe crop, and 9 of 10 objects visible. After verified Zoom Extents and `_-SetView _World _Front _Zoom _All _Extents`, the current viewport is parallel Front/Rendered and `capture_viewport` confirms 10 of 10 objects visible. The previously missing object was outside the cropped camera view, not hidden.
- Grid and axes remain on, and the Front view is diagnostic only—not a white-TPU material render. An older camera/capture command attempt returned `Unknown command` inside Rhino output despite outer MCP success; a later grid-toggle attempt timed out, and a subsequent state query confirmed grid and axes remained on. Inspect `result.output` and verify all Rhino command postconditions.
- No geometry was changed or document saved during this audit. Preserve this state; do not save over `Untitled`.

## RhinoMCP facts

RhinoMCP is reachable locally at `127.0.0.1:1999`. It uses newline-delimited JSON such as `{"type":"get_context","params":{}}`. Verified commands include `get_context`, `get_document_summary`, `create_layer`, `get_or_set_current_layer`, `run_command`, and `capture_viewport`. The server returned `Unknown command type: get_modeling_guidance`. For captures, inspect metadata (`viewport_name`, `display_mode`, `object_count`, `visible_object_count`, bounding box) before trusting the image. `capture_viewport` returns PNG data in `result.image_data`.

## Next steps (no geometry edits until step 4)

1. Reconnect and verify `Untitled 2` with `get_context` and `get_document_summary`; do not interact with the original unsaved document.
2. The current view is Front/Rendered with all 10 objects visible. Clean the grid/axes only with tested commands, add sufficient framing margin, and capture useful side/top/3/4 views. Treat captures as diagnostic until a valid TPU material is assigned.
3. Use the same v7 geometry in the render. Compare the 3D side view against F3 and the approved v8 direction; document concrete deviations (silhouette, scale size/overlap, arch opening, upper mesh, cage/straps, pod). Do not use the v6 render as evidence for v7.
4. Deliver a short, evidence-based mismatch list. Only then change the source builders, surgically if possible; keep the existing version intact.
5. Rebuild and rerun the strict gate. Render and inspect that exact new version, make a matched-angle comparison, and run design-critic, antislop, and good-quality as separate reviews before asking Cassius to review.
6. Only after visual review proceed to Bambu Studio X2D slicing/support checks and physical fit tests. Do not call the geometry print-ready before those checks.

## Updated project notes

The handoff state and mistakes are recorded in [`PROGRESS.md`](PROGRESS.md), [`LOG.md`](LOG.md), and [`MISTAKES.md`](MISTAKES.md). Read [`AGENTS.md`](../AGENTS.md) before further project work.
