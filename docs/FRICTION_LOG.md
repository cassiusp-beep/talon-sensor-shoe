# Friction log: printing TALON pair 1 against a Tuesday deadline

A running account of what fought back while getting the TALON sensor shoe from CAD to the printer, written as it happened (Fri Dec 4, 2026; due Tue Dec 8, 8:00 AM). Every number here was measured or read off the slicer at the time; the full detail is in [LOG.md](LOG.md), the owned errors in [MISTAKES.md](MISTAKES.md).

## Act 1: the sole that almost printed wrong
- **08:00, print day.** The sole is sliced, reviewed and queued for ~32 hours of printing. Cassius looks at it and says the pressure sensors aren't where they should be.
- He's right. The ball-of-foot sensor sat under the **second** metatarsal head, 18 mm from the big-toe joint, because a placeholder value had never been checked against a foot.
- Fix: oversized "bays" in the sole, plus small printed frame plates that set the sensor's exact spot. A wrong guess now costs a 30-minute plate, not a 16-hour sole.
- Three reviewers find seven more issues in that fix; two rebuilds later all three pass.

## Act 2: the tail that was three times longer
- The sensor's flat tail can't bend sideways, so its channel has to point exactly where the tail goes. The design assumed a 25 mm tail, then 13 mm.
- Cassius measures the real part: **37.7 mm**. Both tail routes are re-cut as long straight runs; dead channels are filled flush with the insole.

## Act 3: the deadline arithmetic
- "Will two pairs make it?" Slicing every part says one pair needs ~106 printer-hours and two need ~212, against ~94 left on one printer. Pair 2 goes to an extension request.
- Everything switches to the faster, stiffer TPU 95A; insoles and tongues get a soft cored interior instead, with solid zones over the sensors (written into the print files by hand, because the slicer's command line refuses to add them).

## Act 4: the cradle becomes a box
- Seven rounds of trying to blend the electronics cradle into the soft cage never pass the look review.
- It becomes a separate, hard-edged PLA housing that slides onto a dovetail rail. Reviews find the wire path, the lock and the slide direction wrong (the housing slides on from the heel, not the toe); all fixed before printing.

## Act 5: the slicer that lied by 65%
- The print schedule was built on command-line slicer times. Then the app disagreed: **6.4 h became 8.0 h**, then the "lean" settings that saved 14% on the command line saved ~5% in the app, and the right heel came in at **8 h 30 m** against a predicted 5.15 h once supports were switched on (the app had them off).
- The schedule went from "13 hours to spare" to "11 hours late" in an afternoon. The cage moved to PLA to win back 9 hours; it wasn't enough on its own.
- Lesson: the app's time is the number of record; everything else is provisional and labelled as such on the tracker.

## Act 6: the second nozzle
- **Sat 21:21.** The right cage goes on the printer. The app says **8 h 16 m**; the command-line slice said **4 h 25 m**.
- The app's own slice was still on the Mac. Comparing the two G-code files setting by setting found the cause: the app prints on the X2D's **nozzle 2**, which Bambu's profiles run as "Bowden Standard": walls at **50 mm/s instead of 200**, acceleration **1,000 instead of 10,000**. The command line has no switch for the nozzle and always times nozzle 1.
- The app had also swapped the cage's custom preset for "0.20mm Standard".
- `scripts/app_time_check.py` now copies nozzle 2's settings into nozzle 1's slot and re-slices. It reproduced the app's time to **2 seconds** (8 h 10 m 53 s against 8 h 10 m 51 s). TPU still reads short with it, so TPU jobs use the printer's measured rate from jobs 3 and 4 (x1.58).
- The buffer before the deadline went from 15.7 h to **9.7 h**. The same cage slices to **4 h 38 m on nozzle 1**: loading filament for nozzle 1 would roughly halve PLA prints.
- Lesson: one app-vs-command-line comparison on day one would have caught this. An unexplained correction factor is a question, not an answer.

## Side quests
- A Rhino import script stalled, woke up twice later on its own, and renamed nine parts mid-session.
- A tongue job shipped with two right tongues (caught before printing).
- Git ignore rules kept the tracker's PDF off the website twice, and once swept a 56 MB superseded file into the repo.
- Old slice folders were archived mid-session, breaking a script that read from them.

## Where it stands
See the live [print tracker](https://talon-sensor-shoe.vercel.app/prints/) for what's printing now and the honest finish time.
