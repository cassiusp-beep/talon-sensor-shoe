# Decisions

One line per decision: date, decision, why, who approved.

- 2026-12-03: **TALON v7 pod center (Cassius):** use `x = 136 mm`. This resolves the conflict between `params.json` (`140 mm`), the earlier v3 shift (`134 mm`), and the v6 cage geometry (`136 mm`); `params.json` is updated to the selected value.
- 2026-12-03: **TALON 3D v6 pre-round answers locked (Cassius: 1A, 2A, 3A, 4C, 5C, 6A):**
  - **Throat & closure (1A):** fixed 90A slip-on straps with accordion stretch relief + generous `135 × 65 mm` min throat (`tongue_w = 52 mm`).
  - **Heel collar (2A):** raise rear Achilles cup to `26 mm`, tapering smoothly down to `20 mm` under ankle bones.
  - **Hardware slack (3A):** keep `26 × 19 mm` ToF pocket & `25 mm` FSR splice locations, widen splice pockets (`6 × 10 mm`) for optional `56 mm` tail loop.
  - **Swatches & fit gate (4C, 5C):** rely on Bambu Studio slice previews + supports for Dec 8; print a full-size 90A test upper for try-on before printing full sole/upper.
  - **Pod lid retention (6A):** stepped perimeter lip + 4 undercut snap beads + top 90A cage cross-band routed slightly over lid edges.
  - **Non-blocking defaults:** `1 mm` overlapping lip at `x = 116` insert split; `1 kΩ` vs `3.3 kΩ` engineering's call; ToF `< 40 mm` foot-up/down OK; USB-C exits freely up leg; left shoe exact Z-mirror.

- 2026-12-03: **TALON 3D v5→v6 hardware & Rhino pro subagents (Cassius):**
  - **`M1` medial strap wire route:** open-top groove with a snap-on cover (fits Dupont plugs cleanly, avoids `0.45 mm` tunnel walls).
  - **Pod height:** raise pod `+2.2 mm` so a full `25.0 mm` usable height remains under the `2.2 mm` lid plug (`27.2 mm` cavity).
  - **USB-C lid U-notch:** keep centered `14 × 6.3 mm` U-notch behind XIAO for the 90° upward plug + lateral-angled external hood.
  - **New subagents from pro Rhino workflow:** `last-upper-sculptor` (Rhino `SubD`/`Pull`/throat check/`Nautilus`) and `sole-tooling-rhino` (Rhino `SubD`/`ShrinkWrap`/`QuadRemesh`/Cycles white TPU).

- 2026-12-03: **TALON 3D v3 fixes & Rhino-native pipeline approved (Cassius):**
  - **Pod & USB-C:** shift pod center back `6 mm` (`x = 134`, front tip `≤ 178 mm` to clear `ball_x = 190`) and angle rear USB-C exit slightly lateral with soft strain-relief hood to clear ankle crease.
  - **ToF support (`X = 140`):** add `1.5 mm` stiffening rib over the ToF pocket under the `4 mm` 90A insert.
  - **Puzzle knob:** move lateral knob outward to `inset = 16 mm` (`y ≈ -24 mm`) to clear `ch_b`.
  - **Cage wire route & lid:** open-top groove along medial strap to pod + `build123d` snap-fit lid with snap beads and rear USB-C U-notch.
  - **Pipeline:** build last/tongue/upper first, use Rhino 8 (`Nautilus`, `DendroGH`, `SubD`, `ShrinkWrap`, `Rhino Render`) + `build123d` + `manifold3d` (no Blender rendering).

- 2026-12-03: **Breadboard jumpers & sole ellipses (Cassius):**
  - **Jumpers:** using flexible breadboard jumpers (no tall `14 mm` rigid Dupont plugs on the breadboard), so `25 mm` `pod_inside` height is confirmed.
  - **Sole ellipses:** add 10+ additional clearly visible ellipses (`~32` per side).

- 2026-12-03: **TALON v8 approved for 3D (Cassius):**
  - **Move to 3D:** approved folding the smooth curved teardrop pod crest, rounded USB-C throat, and `≤ 183 mm` flex-line margin directly into the 3D model.
  - **Pod access:** **snap-in top/medial lid** over the 90A pod shell so the PLA tray and wired breadboard drop straight in.

- 2026-12-03: **TALON v7 review answers (Cassius):**
  - **FSR splice pockets & junction:** shift ball splice pocket to `x ≈ 162, y ≈ +8` (`~20 mm` from pad edge) and heel splice pocket to `x ≈ 70, y = -2` (`~21 mm` from pad edge), and lock junction cavity at `x = 105, y = -10` (lateral column, heel half).
  - **Physical part calipers:** engineering cannot measure VL53L1X / FSR tails right now; keep `26 × 19 mm` ToF pocket and `25 mm` FSR tail (`assumed`).
  - **2D polish (v8):** do a quick v8 2D pass to fix pod rear/seam, curve cage ribs + drop heel stub, open USB-C upward shroud exit, and shift splice pockets before 3D.

- 2026-12-03: **TALON v6 review answers (Cassius):**
  - **ToF soldering:** team **will solder** the VL53L1X (direct-solder or 90° header), so it fits cleanly inside the `13.1 mm` arch roof + insert.
  - **Pod recess:** keep inner tongue ceiling at foot-top height (`dorsum_h + 2 mm`) and build the 5 mm recess rim **outward** (pod top ~125 mm) so it never presses into the instep.
  - **FSR 25 mm tail splices:** add `4 × 4 mm` splice pockets + `4 mm` deep channels from `x ≈ 74` (heel) and `x ≈ 156` (ball) to `x = 105`.
  - **USB-C plug:** **90° upward-angled** plug at the rear hood.
  - **Tongue / strap cage (`02-abstract-modular-sole.png`):** replace isolated wave straps with an **integrated organic branching cage** over the tongue/instep (inspired by `references/figjam/02-abstract-modular-sole.png`), flaring from the sole scales up into the pod.
  - **Side cells:** show **~20 clearly visible ellipses** per side (instead of ~10 faint ones).

- 2026-12-03: **TALON v5 review answers (Cassius):**
  - **Pod recess:** recess pod seat 4–6 mm into a pocketed tongue (keeping ≥2–3.5 mm soft seat underneath) to lower the 132 mm overall height.
  - **Collar:** keep 20 mm low slipper collar (despite heel-lift risk).
  - **Straps:** add wave/accordion stretch relief on **both** lateral and medial fixed 90A straps (printed separately in 90A) for slip-on entry.
  - **USB-C strain relief:** add a rear strain-relief hood on the pod.
  - **Pod inside height:** raise `pod_inside` height from 22 mm to **25 mm** for Dupont wire-bend clearance.
  - **Junction cavity & split:** move junction cavity to **x = 105, lateral column (`y < 0`)** so the `x = 124` split doesn't cut it and the medial puzzle knob clears the ToF board.
  - **ToF wiring:** **no soldering** (team is not capable of soldering) — use Dupont jumper plugs on the VL53L1X board.
  - **FSR tail length:** assumed **25 mm** (Cassius: "I believe 25mm"; verify on physical part).

- 2026-12-03: Work only in `Shoe V2/`; `archive/` is read-only history. (Cassius)
- 2026-12-03: Match Veruzka's coordinate system (x heel→toe, y up, z width, right shoe). (setup)
- 2026-12-03: **Printer: Bambu X2D only.** (Cassius)
- 2026-12-03: **One filament per print job.** No 90A + 95A in the same job. TPU is new to Cassius, and the X2D feeds TPU only to the main nozzle by direct feed; the AMS can't feed it. (Cassius; X2D review: https://www.notebookcheck.net/Bambu-Lab-X2D-Combo-review-Dual-nozzle-3D-printer-tested.1311491.0.html)
- 2026-12-03: **Size 9 only** for now. (Cassius; men's or women's still open)
- 2026-12-03: **Electronics on a 170-point mini breadboard** in the pod, wired as in engineering's Tinkercad (see `bom.md`). (Cassius)
- 2026-12-03: **Pod = rigid core inside a soft shell.** The core is PLA or 95A, holding the breadboard. The shell is TPU 90A/95A, softly meshed and filleted into the tongue so it looks intended, not bolted on. (Cassius; core material still to choose)
- 2026-12-03: **No Rhino modelling until the software in `software-setup.md` is installed.** (Cassius)
- 2026-12-03: **Last v4 placements confirmed (Cassius):**
  - **XIAO and USB-C:** at the pod's back end, with the USB-C facing up the leg (matches the spec). The wire tube enters at the front end, away from the antenna.
  - **ToF:** stays in the arch ceiling, about 12–14 mm up. That's OK for foot-up/foot-down sensing.
  - **Insert:** 4 mm, flat feel. The FSR pucks rise 1 mm or less.
  - **Closure: slip-on, nothing unclips.** This replaces the unclipping outer strap. The straps are fixed, 90A stretch and the low collar let the foot in, and the wires never cross a moving hinge.
- 2026-12-03: **Electronics layout (Cassius, from the electronics-integration questions):**
  - **MPU-6050:** lies flat facing inward over the breadboard. The 10 kΩ pull-downs are bent flat underneath it, with about 4 mm clearance.
  - **USB-C:** the port is on the XIAO itself, so the pod's 13 × 7 mm opening lines up with it at the port's height.
  - **Wires:** Dupont jumper wires. Channels must pass the plug housings (about 2.5 × 2.5 × 14 mm).
  - **Channels:** open-top grooves, closed by the insert in the sole and by a snap-on cover strip along the tongue edge.
  - **Toe-touch wire:** runs straight up the top of the foot (the vamp) to the pod's front end, about 8 cm. The 1 MΩ resistor sits on the breadboard, so one wire runs down to the toe.
  - **Pod:** 22 mm tall inside (PLA tray + breadboard + XIAO, plus room for wires).
- 2026-12-03: **Fit and placement (Cassius, from the ergonomics-fit questions):**
  - **Wearer:** anyone. Build for men's 9, and fit other wearers with pads, so the FSR spots are approximate.
  - **Pod:** mid-instep, centred about x 140, clear of the ball flex line (~x 190), on a soft 90A seat 3–4 mm thick.
  - **Heel:** a low, slipper-height collar about 20 mm above the insole. ergonomics-fit flagged that the heel may lift without anything holding it; Cassius chose low anyway.
  - **Arch window:** opens on the inner (medial) side only. The outer (lateral) side stays solid and carries the load.
- 2026-12-03: **Materials and wiring for v4 (Cassius):**
  - **Materials:** the whole sole, including the talons, is 95A. The upper, tongue, straps, pod shell and insert are 90A.
  - **Pod:** holds the breadboard, the XIAO ESP32-C6, the MPU-6050 on a right-angle header and the USB-C opening (Tinkercad, `bom.md`). The XIAO and USB-C go at the heel end; the wire tube enters at the toe end, away from the antenna.
  - **Wire route:** a printed tube runs along the tongue edge from the sole to the pod. All tubing is printed channels, with nothing bought.
- 2026-12-03: **TALON v3 reviews:** design-critic 3/5 (approve for 3D), good-quality FAIL, antislop FAIL. **Cassius, for another 2D (v4):**
  - **Show the parts inside.** The small breadboard on top is 35 x 47 x 8.5 mm and must be in the design, inside the pod.
  - **Touch fabric is applied by Cassius on the outside.** Don't build it into the design; keep the wire cavities and tubing open and ready for it.
  - **Materials:** the bottom of the shoe is 95A and the top is 90A, plus the 90A insert that hides the FSRs.
  - **FSR wiring** runs in tubing. The wires meet in an organic cavity at the bridge (arch) so it doesn't look messy.
  - **Arch:** a side scoop plus a pinched waist.
  - **Cells:** more grey cells, about 20 instead of 10.
- 2026-12-03: **TALON v2 failed review** (design-critic 2/5, antislop FAIL, good-quality FAIL). **Cassius:** scales keep tails pointing to the heel (round heads forward); one more 2D round (v3), then 3D. Arch clearance lowered to ~12 mm so the roof over it is ~10 mm (design-critic: ~6 mm too thin).
- 2026-12-03: **TALON silhouette v1 failed review** (design-critic 2/5, antislop FAIL, good-quality FAIL). **Cassius for v2:** about 10 big scales plus small filler scales near the window (F3-like density without losing the talon shapes); the window becomes an **open arch bridge** (no rail under it; the ToF sees the floor directly). Numbers in `params.json` → `shoe.talon`.
- 2026-12-03: **TALON rounds 3–5 (Cassius):** about 10 graded scales per side, and the scales are the tread; one big through-window under the arch; body bulge about 5 mm; stack stays 30/20; smooth surface (layer lines only); upper = fine even perforation; edges = soft body with crisp rounded scale crests; drama comes from deep relief and shadow (deep overlaps, deep window). If the sole isn't print-ready by Fri Dec 4 evening, simplify detail (fewer cells or scales) and keep the form. Next deliverable: a 2D side + top silhouette, approved before any 3D.
- 2026-12-03: **DESIGN DIRECTION LOCKED: TALON** (`docs/direction.md`): "the sole grips the foot". Scaled heel and toe talons, one carved window under the arch, one scale species, pod = one big scale, quiet upper. Every part follows it; anything that doesn't serve it is cut. Cassius's round-2 picks fold into it: inflated body + scale claws, mass with a big carved window, sole body rises (no cage wall), stretched organic cells. (Cassius)
- 2026-12-03: **Sole v2e rejected as slop** (Cassius; design-critic 1/5, antislop FAIL). Redesign: **F3 leads the sole**; the worst problems were all four (thin finger claws, holes punched in a flat wall, flat tray, one scale of detail); **match v7j's quality, not its form** ("don't get too comfortable with Veruzka's model, I just wanted to show you what good quality looks like"). New agent `good-quality` holds that bar. (Cassius)
- 2026-12-03: **Sole = 95A, one part per half** (claws, cage, pockets together), like F3's one-material sole. **The insert (insole) is 90A**: soft, on top, hides the FSRs, wire groove and ToF pocket, and carries the FSR pucks. Replaces the brief's 90A outsole / 95A midsole layers; no outsole-to-midsole joint needed. 90A also for the straps. (Cassius)
- 2026-12-03: **v2e form (Cassius):** F3 claws, tilted; two rows full height at toe and heel; small-cell mesh on the sidewall; bold ~10 mm flare.
- 2026-12-03: **No glue, no extra materials.** Every joint clicks together like puzzle pieces and should look intended (Cassius). Plan: puzzle-knob joints across the arch split (sole halves, same filament), pop-through snap pegs from the 90A outsole into the 95A midsole, and snap or puzzle seams where the upper shells meet the cage top edge. Swatches A9/B6 (puzzle, +0.15/+0.3 mm) and A10 + B7 (snap pegs, heads Ø7/Ø8) test them. Supersedes the "pegs + adhesive" line in parts-plan.
- 2026-12-03: **Room for wiring and components is required in every part** (Cassius): FSR pockets + tail channels, ToF pocket, an inner-side wire channel for 11 wires up to the pod, toe tape wire path, pod cavity. Listed in `spec-pair1.md` → "Cavities and wiring".
- 2026-12-03: **Sole modelled as an implicit (distance-field) model** in Python (`scripts/sole_v2*_sdf.py`), the method nTop uses, then viewed and rendered in Rhino. Reason: Rhino's edge fillets failed on the scripted sole, and the blended sole + cage + lugs + graded hex needs smooth blends. (Claude)
- 2026-12-03: **Team priority, from Veruzka's guide: comfort over looks.** Her v7h lowered the heel floor 6 mm for comfort; her insole keeps a 1 mm gap to the inner wall. (Veruzka's AGENTS.md)
- 2026-12-03: **Spec approved: `docs/spec-pair1.md`** (Cassius approved the defaults and the spec pending review; the review fixes are listed at the bottom of the spec). Numbers in `params.json` → `shoe`. Upper is now two mesh shells (front, rear) plus the tongue; toe and heel are mesh.
- 2026-12-03: **Design answers (Cassius, via the gap-questioner's questions):**
  - **Upper:** low-cut like F3, with a raised tongue over the instep carrying the pod.
  - **Sole:** medium, about 30 mm at the heel and 20 mm at the forefoot.
  - **Sides:** the midsole wall climbs 30–40 mm up the sides as a hex cage (pins 02, 09). No separate side panels.
  - **Closure:** the pod straps are the closure. One side unclips from slots in the sole, the tongue swings open, step in, clip back.
  - **Colour:** one colour all over (F1): **white**. Both spools (90A and 95A) are white (Cassius). Renders must show white TPU as a material (slightly translucent, satin, with visible layer texture under an HDRI), never as white clay.
  - **Mesh:** graded hex that grows toward the midfoot and fades to solid at the sole join, collar edge, pod seat and toe tape (swatch A3).
  - **Pod:** a visible, soft device, mesh shell filleted into the tongue.
  - **Presentation:** live demo, product renders (Rhino) and an exploded layer view. No print photos needed.
- 2026-12-03: **Design direction in `references.md` approved.** (Cassius)
- 2026-12-03: **v7j fit check:** Cassius (men's US 12) can wear the v7j, with the heel hanging off the back ("like 4 inches"). Measured insole 254 mm vs a men's 12 foot of about 295 mm (size chart, assumed) suggests roughly 40 mm of overhang. Either way the v7j interior is smaller than men's 12 and about men's 7–8. **Plan: scale the v7j interior to a men's 9, insole target about 270 mm long (foot about 262 mm + 8 mm toe room), about 1.06× uniform. Assumed; check with a printed insole and a size-9 foot before the full shoe.** (Cassius's fit report; scale by Claude)
- 2026-12-03: **Swatches round 1 started** in Python (trimesh + manifold3d), not Rhino: `scripts/make_swatches.py`, outputs in `swatches/round1/`. Dimensions in `params.json`. (Claude)
- 2026-12-03: **Conductive tape is 5 mm wide** (Amazon B0F4MQ9LQK title, read 2026-12-03). Landing pads 6.0–6.5 mm wide, 0.4 mm deep. (Claude)
- 2026-12-03: **MPU-6050 on L-shaped (right-angle) pins**, lying flat. Pod inside height about 20 mm instead of 32. (Cassius)
- 2026-12-03: **Touch zone: front (toe) only.** One conductive tape strip on the toe. Only D2 (send) and D6 (receive) used; D7 and D8 free. 11 wires leave the pod, not 13. No tape pads on the outer side or heel. (Cassius)
- 2026-12-03: **Rendering in Rhino's own Render (Cycles) with an HDRI, not KeyShot.** (Cassius)
- 2026-12-03: **Rhino for Windows in Parallels works** (Cassius has done it), though McNeel lists it as unsupported. Windows-only plug-ins are a fallback, not the plan. (Cassius)
- 2026-12-03: **Shoe last: option C, the inside of Veruzka's v7j** as the foot shape. Caveat, measured: her insole (cut to her shoe's floor) is 254 × 93 mm, and a men's US 9 foot is about 260–265 mm (size charts vary; assumed). So her interior is probably smaller than men's 9 and will likely need scaling up about 5–7% lengthwise. To confirm before modelling: a try-on of the printed v7j, or Veruzka saying what size it fits. (Cassius chose; caveat by Claude)
- 2026-12-03: **Double-sided tape:** 3M Scotch ATG 924 adhesive transfer tape, 1/2 in (12.7 mm) wide, 2.0 mil (0.05 mm) thick, https://www.amazon.com/dp/B00FFDUG9M (title read from the page). Transfer tape has no backing film and is made for an ATG dispenser gun; by hand it works but is fiddly. Grip on TPU is not tested: add it to the swatches. Design: landing pads at least 13 mm wide. (Cassius gave the link)
- 2026-12-03: **Size: men's US 9** (foot about 260–265 mm, insole about 270 mm; size charts, assumed). Cassius said "whatever is most accessible". A bigger shoe can be padded down with inserts; a small one can't be stretched, so men's 9 fits more participants. (Claude, on Cassius's brief)
- 2026-12-03: **Sole splits in two at the arch.** Halves print **flat**, not vertical (see `parts-plan.md`). (Cassius approved the split; orientation is Claude's proposal)
- 2026-12-03: **PLA only for the pod core (tray + lid) and the two small FSR backing discs.** Everything else is TPU. (Cassius)
- 2026-12-03: **Power: USB-C cable to a phone.** The pod needs a USB-C opening with strain relief, and the cable runs up the leg to a pocket. (Cassius)
- 2026-12-03: **FSR pull-down resistor is engineering's call.** It doesn't change the geometry. Cassius suggested 1 kΩ: less sensitive to light touches, more range under body weight. (noted)
- 2026-12-03: **Installed:** Weaverbird 0.9.0, Pufferfish 3.0.0, KeyShot Studio Rhino plugin 1.9.13 (Rhino package manager); trimesh, manifold3d, numpy, pillow, rtree (Python). Already present: Bambu Studio, Blender, KeyShot Studio. (Claude)

## 2026-12-03: TALON v9 direction (after the v7 visual diagnosis, `docs/talon_v7_visual_diagnosis.md`)
- **Collar:** keep decision 2A (26 mm at the Achilles tapering to 20 mm under the ankle bones) and apply it to the whole upper, not just the throat strip (Cassius).
- **M1 wire cover:** blend it flush into the M1 strap curve so it reads as part of the cage (Cassius).
- **Method:** once Cassius approves v9's look, freeze those meshes the way Veruzka froze v7j. After that, only local edits (v9a, v9b…); never regenerate the form (Cassius).
- 2026-12-03: **Last for v9 = the inside of Veruzka's v7j shoe** (printed, known to fit). Only its interior surface is used for fit; none of her outer form. (Cassius)
- 2026-12-03 (v9 round, after gap-questioner): **Heel last:** v7j interior from x≈45 forward (v7j is open-backed behind that), blended into a smooth synthetic heel cup sized from the scaled insole outline with the 2A collar. **Upper pattern:** fine, even perforation (direction.md), more open than v7's ~13%, hole size from swatch A3, fading solid at the collar, toe stripe and pod seat; not hex. **Cage:** no accordion relief; follow v8's fused 6-rib panel. **Freeze:** right after Cassius approves the v9 look, accepting that a later fit failure would need a regenerated form. (Cassius)

## 2026-12-03 late: answers after the v9 review round (Cassius, via Claude Code)
- Pod: domed teardrop crest like v8 (one arc out of the cage, no flat lid, no lip); inside stays 50x39x25.
- Rear side walls behind the cage: follow v8 (keep the rise toward the cage), perforate evenly, keep a few mm below the ankle bone.
- Sole scales: fewer, crisp teardrops with a ridge leaning back (the 10 v8 big scales), drop most fillers.
- Toe-touch wire: outside the upper in a covered groove to M1.

## 2026-12-04: pod -> exposed electronics (Cassius, via Claude Code)
- Asked how to resolve the pod rising to z 147 after the instep fit fix. Answer: "the pod looks ugly let's just have it exposed instead of covered".
- Applied as (Claude's default, to confirm in review): no lid, no closed shell. A low open cradle on the instep holds the PLA tray + breadboard: rim ~11 mm above the cradle floor, 1.2 mm flexible snap lips on the long sides; XIAO USB-C open above the rim. Electronics visible.

## 2026-12-04: answers after the v9a review (Cassius, via Claude Code)
- Print timing: fix the sole's functional issues (FSR puck dome 0.8 mm, medial split knob, wire exit), gate, slice and start the sole print; keep refining upper/cage/cradle while it prints.
- Cradle: low, rounded, follows v8's teardrop plan, filleted into the tongue; lips that actually grip the board.
- Protection: right-angle USB-C cable routed down the lateral side; notch the rim for it.
- 2026-12-04 (Claude Code, to note): params.json wire_lanes_x140_assumed.main_ch_y 27 -> 32 so the medial split knob keeps its wall; medial knob inset 10 -> 22.

## 2026-12-04: sole printing (Cassius, via Claude Code)
- Print both feet' soles back-to-back (R heel, R front, L heel, L front; ~31.6 h on the X2D). Filament: Overture TPU 95A, sealed new spool, no extra drying.

## 2026-12-04: cradle height, XIAO mount, touch wires (Cassius, AskUserQuestion)
- Cradle height: **low rim + elastic strap** (recommended option). Rim drops to about half the breadboard height (tray 1.6 + 4.25); an elastic strap over the board replaces the snap lips. One strap hook per long side.
- XIAO: **on male headers with the black 2.5 mm spacer**, USB end flush with the heel end of the breadboard (port centre ~lz 17.7, electronics-integration estimate).
- Capacitive-touch wires through the medial side: **front zone only, 11 wires**.

## 2026-12-04: cradle round 5 (Cassius, AskUserQuestion)
- Look: one more look pass (cap the toe-end flank, integrate the strap posts), then reviewers.
- Strap lane: across the board middle (hooks at lx 0); keep ~4 breadboard columns there jumper-free or use flat cut-to-length wires.
- USB-C: **plugged in while walking** -> add a cable tie-down on the lateral side.
- M1 wire groove: **no cover**. Cassius: "it just doesnt make sense to me to have the cover on there" (the v9a cover is a loose drop-in strip with no clip). Groove gets flexible TPU press-in lips; wires removable by hand. talon_m1_cover_v9a/v9b are dropped from the assembly.

## 2026-12-04: cradle form after round 4 (Cassius, AskUserQuestion)
- **Make it the cage's crest** (recommended option): keep the height; run the lateral and medial cage struts up into the cradle flanks so it reads as the top of the cage (v8 panel 1); posts become bosses on those struts. No tongue recess.

## 2026-12-04: wiring details after round 4 (Cassius, AskUserQuestion)
- Touch wires: **Dupont male** jumpers (~1.5 mm wire; the male housing is ~2.5 x 2.5 x 14 mm). So the channel must take 11 x 1.5 mm wire: electronics fix 2A (8.5 x 6 mm channel, lips closing to <= 1.2 mm).
- Strap: **round elastic cord / hair tie** (current post length is enough).
- Second strap over the XIAO: **no**.
- Right-angle USB-C plug: cable exits **sideways (lateral)** -> tie-down post moves to the heel-lateral corner (lx ~ -27).
- Cassius then went to sleep: "plz process these next decisions w/o me". Claude Code proceeds with the recommended/reviewer options, measures every claim on the mesh, runs reviewers, and logs; anything that needs his taste is left as a question.

## 2026-12-04 ~09:20 (Cassius)
- **FSR spots:** keep the heel FSR under the heel bone; move the ball FSR from the 2nd metatarsal head (190, +12) to the **1st metatarsal head (big-toe joint)**; make the sole pockets oversized **bays**, so the exact spot is set by a small 95A frame plate + the insert puck (moving an FSR later = reprint plate + insert, not the sole). Sole print waits for this.
- **Cradle form: (b) a separate hard-edged housing**, not blended into the cage (recommended by Claude after 7 look rounds failed).
- **Jumper wire:** most likely 1.4 mm (caliper before assembly; 1.4 is the limit for 11 wires in the groove).
- **Assembly notes** (strap over columns 7-10 kept flat; bare wire into the channel one at a time; tie at the posts): OK.
- Cassius flagged two Rhino views as "this will hurt the printer": the medial cage/pod side (hook heads, lipped channel mouth) and the lateral USB tie-down post under the pod. To be handled with the housing redesign + a cage slicer check.
- 2026-12-04 ~09:50 (Cassius): **FSR = 56 mm overall, 14.68 mm active diameter** (long-tail FSR 402; tail ~37.7 mm from the pad edge). **Insole handedness OK:** wore v7j "R" on the right foot, toe only "a smidge" tight -> no R/L swap. **Bay size OK as is** ("should fit all, not a lot of big feet in the classroom").
- 2026-12-04 ~10:30 (Cassius): **Two pairs do not fit by Dec 8 on one X2D (~170-212 h needed, ~94 h left). Decision: ask for an extension for pair 2; pair 1 on Dec 8.**
- 2026-12-04 (Cassius): **Pair 1 all TPU 95A** (Overture), no 90A. **No topline ring test** (accepting step-in risk; ergonomics-fit: expect a shoehorn, wide/high-instep feet may not enter; fallback = 90A upper rear). **Insert + tongue cored 95A** (2 top + 2 bottom shells, 15-20% gyroid, solid around the FSR pucks). PLA disc 0.7 mm (both reviewers). Pair 2: ask for an extension.
- 2026-12-04 (Cassius): **Cradle -> separate hard-edged housing (option b): PLA, open top + elastic cord (hooks moulded on the housing; no posts on the cage), slides onto a dovetail rail on a flat cage saddle from the toe end and clicks against a stop. The housing replaces the PLA tray.**
- 2026-12-04 ~12:00 (Cassius): job 2 restarted WITH supports (the app showed supports off); app time 8.0 h vs my CLI 6.4 h. To make the deadline: **lean settings (2 walls, 6% infill) on all remaining TPU jobs except the cored inserts**; **merge small parts onto plates where they fit** (only fit: both tongues beside the left heel sole -> job 4; job 8 removed). Supports stay normal (build-plate-only saved 1% and risks internal overhangs).
- 2026-12-04 (Cassius): **Cage in PLA** (risks accepted: rigid across the forefoot bend, no stretch). **Cut both uppers from pair 1** (printer time: honest schedule was ~11 h late). Pair 1 = sole + plates + insert + tongue + PLA cage + PLA housing. Open: where the toe touch electrode goes (it was on the upper's toe pad); heel retention without a heel cup.
- 2026-12-04 (Cassius): toe touch electrode: **team will place it ad hoc**. **Add a heel strap** (no upper).

## 2026-12-04 23:00 — PLA cage rebuild (after the v10 review round, all FAIL, none shown)
- Base: v9 open cradle (v9a look), rebuilt as clean B-rep CAD (build123d), not the voxel SDF builder.
- No upper on pair 1: add a continuous PLA rail along the sole edge + a heel counter at strap height, so the cage reads as one part on the sole.
- Fit: +4-5 mm instep ease under the saddle; free the forefoot bend (PLA ends at x <= 186, front lateral pin dropped); pull forefoot and rear-leg inner edges 3 mm off the foot wall.
- No PLA test print (no time); jobs 11/12 must be re-sliced from the new cage (v9g pins are a slip fit) before they print.

## 2026-12-05 06:00 — cage v13e approved
- Cassius: "approved, re-slice jobs 11 and 12 upside down". PLA cage = models/talon_cage_v13e.stl / _L.stl. Print upside down (flip 180° about x, tilt 13.4° about y: cradle rim flat on the bed), tree(auto) supports, "0.20mm TALON PLA cage" + Bambu PLA Basic, one cage per job (11 R, 12 L).
- 2026-12-05 (Cassius): print order changed: cages 11 (R) and 12 (L) print right after job 4, then 5, 6, 7, 8, 13. Finish unchanged: Mon Dec 7 4:17 PM.
- 2026-12-05 (Cassius): only the right cage (11) moves up after job 4; left cage (12) prints later, after job 8. Order: 4, 11, 5, 6, 7, 8, 12, 13.
- 2026-12-05 (Cassius): right shoe first so the team can iterate on it: order 4, 11 (R cage), 6 (R inserts), 13 (trays + discs), 8 (straps), 5, 7, 12 (L cage).
