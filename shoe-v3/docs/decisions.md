# Shoe V3 decisions

Shoe V3 is a strap-on sensor attachment for ordinary sneakers. It continues the Shoe V2 cage: the v13e cradle and the v9b tray carry over. Sources are in this folder: `Sketch for TUI Final.pdf`, `New Recording 40.pdf` (Veruzka's dimensions) and the two mock-up screenshots.

- 2026-12-05 ~23:00 (Cassius): **Pivot.** The team moves to a strap-on attachment, described as "an iteration of the cage". Order of work: questions, then sketches, then 3D renders. Think about the foot's ergonomics and the sensors.
- 2026-12-05 (Veruzka, transcript):
  - **The arm** is 2 cm wide and starts 1 cm from the breadboard edge. It runs 6 cm along x, 6 cm down, then 2 cm along x, and ends where the toenail ends.
  - **The sensor** is parallel to the ground, with room to twist and glue the cables.
  - **The decision rule:** if a unit takes about 2 h to print, Veruzka prints a backup set; if it takes 5 h or more, the team cancels the shoes and goes all in on the attachment.
- 2026-12-05 (Cassius, after the gap-questioner, ergonomics-fit and electronics-integration reviews):
  - **Arm: down the outer side, sensor by the ball.** Sensor centre no more than 15 mm ahead of the lateral flex line, lens 45 mm above the floor, at least 15 mm out from the sole edge. 2 left and 2 right units.
    - Why: Veruzka's tip, about 80 mm ahead of the flex line and about 20 mm up, reaches the floor at 14° of heel lift; toe-off reaches about 40°. Tip height = −d·sinθ + h·cosθ (checked by Claude).
  - **Sensors: the distance sensor (VL53L1X) and the motion sensor (MPU-6050) only. The FSRs are removed.**
  - **Mounting: rubber bands on hooks**, as in the sketch. Default band path: around the arch waist, never under the ball (ergonomics-fit).
  - **Material: chosen by a print-time analysis ("we're going for time here, not aesthetic").**
- 2026-12-05 (review round 1 on sketch v3b, all four FAIL): views oriented to their titles; tilt 18 -> 14°; arm root x 150-170 with leg 1 at z 80; sensor out to y 75 (cone clears the sole edge by 12 mm); pocket 26.8 x 19.8 (0.4 mm/side); one printed piece.
- 2026-12-05 (Cassius): **Hooks go on the front and back of the cradle** so each rubber band wraps around the whole shoe. Replaces the side hooks in v3b/v3c. Note: the front band wraps the shoe at x ~181, close to the ball flex line (lateral 177).
- 2026-12-06 (from the v3f review round; Cassius: "fix everything and show me when they all pass"):
  - One flex value from the stand-in (0.61 L = 168, lateral).
  - Cradle centre at F − 45 (vamp clearance at toe-off).
  - Front hook tip ≤ F − 8 (the band wraps behind the 5th-metatarsal head).
  - Arm 20 × 8, hugging the upper.
  - Groove on the outer face with snap lips (3 mm roof).
  - Wires exit through a rim slot above the breadboard.
  - Print in PLA with the medial cradle wall on the bed, 5 mm brim.
  - The sensor's y in params is the cone minimum; the build moves it out when leg 2 needs room (built 78.6).
- 2026-12-06 **SUPERSEDES** the "(lateral 177)" and "x ~181" values in the entries above. Those came from the assumed 290 mm shoe. The current values, derived from the stand-in by scripts/derive_placement.py:
  - lateral flex line F = 168;
  - front hook tip ≤ F − 8 = 160;
  - sensor at F + 3 = 171.

  The older entries are kept as history.
- 2026-12-06 (Cassius, after review round 2 on v3g): **Breadboard turned crosswise.** The cradle is 44 mm along the foot and sits in x 115–160:
  - back wall ≥ 15 mm ahead of the throat (ergonomics-fit);
  - front band behind F − 8.

  The front and back hooks become flush band slots in the rim. This replaces "USB-C toward the heel".
- 2026-12-06 (Cassius): **XIAO at the inner (medial) end, USB-C exits through a notch in the medial wall.** The cable is taped heelward along the cradle. The arm keeps its full-height joint on the lateral wall.
- 2026-12-06 (Cassius): **Curved hooks back on the front and back walls** ("the only thing missing is the hooks / curved edge extension for the rubber bands"). They replace the flush U-slots of the first v3h build.
- 2026-12-06 (Cassius): **Keep the back hook and accept the risk.**
  - The tip is at x ≈ 110, 5 mm behind ergonomics-fit's throat limit (115).
  - Test it on the wearer in a deep ankle bend, and trim the hook if the tongue or shin catches.
- 2026-12-06 (Cassius): **v3i does design-critic's form fixes:**
  - one continuous arm curve;
  - the root grown out of the wall;
  - the arm tapering from the root to the knee and flaring into the pocket.
- 2026-12-06: **The arm is 16 mm wide (14 at the knee),** not Veruzka's 20 mm. This follows Cassius's "clunky" call on v3g; it is recorded here so the departure from her spec is on file.
- 2026-12-06 (Cassius): **Skip the review round on the v3i rebuild (v3j).** Show it once its gates pass, checked only by my own look. A one-time exception to the "look reviewers before showing" rule, chosen to save time.
- 2026-12-06 (Cassius): **No tunnels whatsoever.** The wires run in open channels all the way from the rim to the sensor bay. v3i's round foot tunnel is replaced in v3j by:
  - lips removed over the last 6 mm of the leg;
  - an open foot channel (6 × 4, no lips) along the pocket top into the bay, with a 45° outer wall so it prints medial wall down without supports.
- 2026-12-06 (Cassius): **The breadboard has dovetail nubs on every side. The cradle gets 2 mm per side around the whole board:** inside 43.2 × 54 (was 39.2 × 50).
  - The USB-C notch is widened for the board's full sideways play.
  - Tape the tray to the floor.
