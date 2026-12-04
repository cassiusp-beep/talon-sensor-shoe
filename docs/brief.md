# Brief (from Cassius's raw notes, 2026-12-03)

Source: `references/notes/raw-notes-v2.pdf`. Items marked **(open)** are in `open-questions.md`.

## Printer and filament
- Bambu **X2D**.
- **SUNLU TPU 90A** 1.75 mm (softer) and **Overture TPU 95A** 1.75 mm (firmer).
- Be conservative with material and print time.

## Parts and materials
The shoe prints in pieces, not one body.

| Part | Filament | Notes |
|---|---|---|
| Outsole / heel | TPU 90A | Grip and cushioning |
| Midsole | TPU 95A | Holds FSR pockets, VL53L1X cavity, wire channels |
| Insole | TPU 95A | Sits over the FSRs |
| Entry opening (collar), tongue, toe cap, heel cap | TPU 95A | Soft open mesh look, "kind of like a Croc" |
| "Shoe brain" pod on top of the tongue | TPU 95A (firm) **(open: or PLA/PETG?)** | Holds XIAO ESP32-C6 + MPU-6050. Must open for maintenance |
| Straps tying the pod to the sole | TPU 90A | Tension straps, pod → sole |

## Sensors and where they go
- **XIAO ESP32-C6 + MPU-6050**: in the pod on the tongue.
- **FSR 402, heel**: in a pocket under the heel.
- **FSR 402, ball of foot**: in a pocket under the ball.
- **VL53L1X** time-of-flight: in a cavity on the underside of the shoe, facing the floor (the arch gap in the concept image). Needs a clear window.
- **Capacitive electrodes**: conductive fabric tape + wire. Three zones in engineering's circuit (heel/back, outer side, front). Cassius: "maybe just the front" **(open)**.

## Must-haves
- Hidden cavities and channels for every wire, reachable for maintenance.
- Left and right are mirrors with identical sensors.
- One universal size if possible: modular inserts change the inside volume without moving the FSRs relative to the foot **(open)**.
- Looks cool. Pinterest board is the style source.
- Hexagonal lattice is an idea, not a decision.

## Process asks
- Rhino + subagents: anti-slop, Pinterest references, "looks cool", Bambu X2D, filament mastery, fabrication in CAD.
- Tool check: RhinoShoe / Shoemaster / Romans CAD on Rhino 8 Mac; nTop or Crystallon / Intralattice for lattices; KeyShot or Rhino Render with HDRI.
- Knowledge: *How Shoes Are Made* (Motawi), *Footwear Design* (Choklat), Formlabs footwear guides, McNeel SubD footwear tutorials, Parametric House.
- Every round: reference side-by-side, a critic pass, small test prints before big ones.
- A questioner agent that keeps asking so there are no gaps.

## Scope and date
- Two pairs eventually; pair 1 first.
- Due Dec 8, 8 AM. About 4 days of printing.
