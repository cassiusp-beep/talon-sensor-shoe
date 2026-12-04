# Shoe V2: guide for every AI agent on this project

Claude Code, Antigravity, Codex or anyone else: read this whole file first. Work only inside `Shoe V2/`. The `../archive/` folder is read-only history.

## The job

Design and fabricate a pair (later two pairs) of sensor shoes for the **Music Sampling Shoes** project (Tangible UIs, UC Berkeley). The shoes are FDM-printed in TPU on a **Bambu X2D** and carry the electronics listed in `docs/bom.md`.

- **Due: Tuesday Dec 8, 8:00 AM.** Printing needs about 4 days, so geometry must be print-ready very early. Check `docs/schedule.md` before starting anything.
- Pair 1 first. Left and right shoes are mirror images with the same sensors.
- It has to look good (see the references), print reliably in TPU, and be easy to open for maintenance.

## Read these, in this order

0. **`docs/direction.md`: the locked design direction (TALON). Everything follows it.**
1. `docs/brief.md`: what the shoe is, parts and materials (from Cassius's raw notes, `references/notes/raw-notes-v2.pdf`).
2. `docs/lessons-from-v1.md`: why the archived "Twinkle Toes" attempt failed. Don't repeat it.
3. `docs/references.md`, `references/figjam/` and `references/pinterest/`: what we take from each image. Open the images.
4. `docs/teammate-v7j.md`: what Veruzka built in `TUIFab/` (her repo, cloned here).
5. `docs/bom.md`: electronics, wiring, part sizes. `docs/parts-plan.md`: every part, its filament, split and print orientation.
6. `docs/open-questions.md`: unresolved decisions. Don't invent answers to these; ask.
7. `docs/decisions.md` and `docs/LOG.md`: what was decided and what the last agent did.
8. `docs/MISTAKES.md`: mistakes agents have made on this project and the rules added because of them. Don't repeat one.

## Ground rules

1. **References and an approved spec before modelling.** No modelling until Cassius approves the written spec for that part. (Lesson from v1.) Reopen each reference image every time you write about it; don't cite from memory. The approved whole-shoe spec is `docs/spec-pair1.md`.
2. **Every round:** build, render with a material (not white clay), compare side by side against the named reference, run the critic (`.claude/agents/design-critic.md`), then show Cassius. **No model is shown to Cassius or described as "like" a reference until a side-by-side image exists in `renders/`, and design-critic, antislop and good-quality have run as separate agents with their verdicts quoted. The builder never reviews its own work.**

   **For 2D-to-3D translation, version-lock the whole chain:** the approved 2D sheet, spec/parameters, builder, exported meshes, render, and reference comparison must describe the same design revision. Before modelling, list the visual landmarks that define the approved design (for TALON: side silhouette, scale size/overlap/direction, arch window, upper mesh zones, cage/strap curves, and pod profile) and link each to its source parameter or construction rule. A mesh gate proves geometry/bed conditions only; it does not prove visual fidelity. Stop if a landmark is missing or visibly drifts. Never let a 2D revision advance without a rendered and reviewed 3D counterpart.
3. **Test swatches before full prints.** 20 × 20 mm swatches of each texture, mesh window and joint, in the real filament, before committing a multi-hour print.
4. **Form first, detail second.** Shape each part as one continuous form (SubD or a smooth surface). Detail goes into the surface (displacement, cut patterns), not glued-on primitives.
5. **Never overwrite.** Save new versions with a new suffix (`_v2a`, `_v2b`). Never edit or delete files in `TUIFab/` (it's Veruzka's repo; branch and ask before pushing anything there).
6. **One source of truth for dimensions:** `params.json` (to be created from the approved spec). Scripts read it; nobody hard-codes numbers.
7. **Log your work.** Append to `docs/LOG.md` when you finish a step: date, agent/tool, what changed, files, what's next. Another agent may pick up mid-task.
8. Plain English to Cassius, short sentences, before/after pictures.
9. **Never claim what you haven't checked.** Write the file first, then say it's done. Label things verified, assumed or unknown. Open the page before quoting a price. Any "fits", "holds", "same scale" or "sized from" claim needs a check in code whose output is quoted next to it. No check, no claim (MISTAKES.md, pod v3).
10. **Own mistakes at once.** Tell Cassius in the first line of your next message, name the harm to the team, fix it, log it in `docs/MISTAKES.md`, and add a rule so it can't recur (`truth-keeper.md`).

## Team priorities (from Veruzka's TUIFab/AGENTS.md)
Comfort over looks. Export print files as 3MF in millimetres, checked watertight. Note each new version and which files go together.

## Claude Code skills to use (checked 2026-12-03)
| Step | Skill |
|---|---|
| Before saying anything is done, fixed or verified | `superpowers:verification-before-completion` |
| When geometry or a script fails | `superpowers:systematic-debugging` |
| Critiquing renders, alongside the `design-critic` agent | `design:design-critique` |
| Running reviewers (critic, antislop, truth-keeper) at the same time | `superpowers:dispatching-parallel-agents` |
| Planning the remaining days and the print queue | `superpowers:writing-plans` |
| Docs and PROGRESS.md for the team | `elements-of-style:writing-clearly-and-concisely` |
| Turning the sole/upper pipeline into a reusable skill for other agents (optional) | `anthropic-skills:skill-creator` |

## Folder map

| Path | What |
|---|---|
| `docs/` | Brief, lessons, references, BOM, decisions, questions, schedule, log |
| `references/` | Pinterest images, raw notes PDF |
| `TUIFab/` | Veruzka's repo (git clone, read-only for us) |
| `scripts/` | Rhino Python / Grasshopper / trimesh scripts |
| `renders/` | Material renders and side-by-side comparisons, one folder per round |
| `swatches/` | Test-print STL/3MF and photos of results |
| `models/` | Work-in-progress meshes from the scripts (STL), one file per version |
| `export/` | Print-ready 3MF per part, plus `PRINT_SHEET.md` |
| `.claude/agents/` | Role prompts (subagents). Antigravity: read the matching file and follow it as your role. |

## Coordinates (match Veruzka's so parts can be compared)

Millimetres. **x** heel → toe (heel back at x = 0). **y** up (floor at y = 0). **z** width, +z lateral (little-toe side). Model the **right** shoe; the left is a mirror in z. In Rhino (Z-up), map Rhino X = x, Rhino Y = −z, Rhino Z = y, and note it in the script header.

## Tools

- **Rhino 8 + Rhino MCP** (main CAD). Rhino must be open with `mcpstart` run. Call `get_context` first and check `capture_viewport` metadata before trusting a picture. For `run_command`, inspect the returned Rhino output for errors and verify the resulting state; an outer MCP success alone is not proof the Rhino command worked. `get_modeling_guidance` was unsupported by the local server on 2026-12-03, so verify availability rather than assuming it exists.
- **Python trimesh + manifold3d** for mesh work on 3MF/STL (what Veruzka used).
- **Bambu Studio** for slicing, time and filament estimates.
- Figma MCP reads the FigJam board (images saved in `references/figjam/`). Tinkercad needs Cassius to log in through the Playwright browser. Fusion MCP is often offline; not needed.
- Software list and install status: `docs/software-setup.md`. **No Rhino modelling until it's installed.**

## Subagent roles (`.claude/agents/`)

| Agent | Use it when |
|---|---|
| `fab-prompt-tailor` | Before handing a modelling or print task to any agent: turns a rough ask into a precise, tool-ready brief from a footwear fabrication pro's view |
| `gap-questioner` | At the start of every part and every round: finds gaps and returns questions for Cassius |
| `footwear-researcher` | Tool checks (RhinoShoe, lattice plugins, rendering) and design/print knowledge (books, Formlabs/Bambu guides) |
| `cad-builder` | Doing the Rhino MCP modelling from an approved spec |
| `print-engineer` | TPU settings, swatches, part splits, joints, print time and filament budget on the X2D |
| `design-critic` | After every render: reference side-by-side, anti-slop, "does it look cool", printability |
| `antislop` | On every render, model and document before Cassius sees it: PASS/FAIL gate for generic, glued-on, decorative-for-no-reason design and hype or unproven writing |
| `truth-keeper` | Before any status report, "done" claim, price or push; and whenever anyone makes a mistake. Checks claims against evidence and keeps `docs/MISTAKES.md` |
| `good-quality` | Every render round, next to design-critic and antislop: holds the craft bar (Veruzka's v7j shows the level of finish, never the form to copy) |
| `documenter` | End of every session or approved round: updates `docs/PROGRESS.md` and pushes to branch `cassius/shoe-v2` of Veruzka's repo (folder `shoe-v2/`). Never main |


## Agents added 2026-12-03 (after the v4 placement mistake)
- `ergonomics-fit`: comfort and fit on a real foot (instep, flex line, collar, FSR spots, step-in, cable). Runs before placements and every render round.
- `electronics-integration`: every part has a home, proven in code, plus wire paths, flex, strain relief, antenna, assembly and repair access. Runs before cavities and pod layout.
- Skill `review-round` (`.claude/skills/review-round/SKILL.md`): the full review procedure, step by step.
