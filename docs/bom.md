# Electronics: parts, wiring, and what each one demands of the shoe

Per shoe. Wiring is copied word for word from the notes in engineering's Tinkercad circuit "Swanky Tumelo" (read 2026-12-03, screenshot in `references/tinkercad/`). Tinkercad has no XIAO, so a 74HC00 chip stands in for it in the drawing. The project has no firmware yet.

**Measure every board with calipers before its cavity is final.** Clone boards differ by ±1 mm. The numbers below are datasheet or listing values.

## 1. Mini breadboard, 170 points (decided: a breadboard goes in the pod)
- **Size:** `47 × 35 × 8.5 mm` (Cassius, 2026-12-03; stored as length × width × height). 17 columns × 10 rows, split by a centre channel, with a sticky back. No side power rails.
- **Engineering's layout:**
  - XIAO in columns 1–7.
  - MPU-6050 in columns 10–17, row j.
  - +3.3 V on columns 8 and 15.
  - GND on columns 9, 12 and 13.
  - 10 kΩ pull-downs: heel at 12e–16e, ball at 13d–17d.
  - 5 V not connected.
- **For the design:** this is the **largest part** and sets the pod. The approved pod interior is **50 × 39 × 25 mm usable height** (see the updated stack below).

## 2. Seeed XIAO ESP32-C6 (the brain)
- **Size:** 21 × 17.8 mm. About 7 mm above the breadboard on header pins, including the shield can.
- **3.3 V logic. The ADC works only on D0, D1 and D2** (GPIO0–2). That's why the FSRs are on D0 and D1.
- **Pins:**

  | Pin | Use |
  |---|---|
  | D0 | Ball FSR |
  | D1 | Heel FSR |
  | D2 | Capacitive send |
  | D3 | VL53L1X XSHUT |
  | D4 | SDA (I²C) |
  | D5 | SCL (I²C) |
  | D6 | Capacitive receive, front |
  | D7 | Capacitive receive, outer side |
  | D8 | Capacitive receive, back/heel |
  | D9, D10 | Free |

- **The ESP32-C6 has no built-in touch sensor**, unlike the ESP32-S3. So the capacitive sensing uses the send/receive method with 1 MΩ resistors. That is slow-ish and sensitive to long, moving wires.
- **USB-C must stay reachable.** It's the programming port and, unless we add a LiPo, the power input. The pod needs a USB-C opening at the XIAO end, about 13 × 7 mm to clear a cable plug's overmold.
- **The antenna is on the board** (Wi-Fi 6 / BLE). Keep the conductive fabric and wires away from the XIAO end of the pod, and don't wrap the pod in anything metallic.

## 3. MPU-6050 (GY-521), I²C address 0x68
- **Size:** about 21 × 16 mm, with 8 pins at 2.54 mm pitch (VCC, GND, SCL, SDA, XDA, XCL, AD0, INT). Only the first 4 are wired.
- **It uses a right-angle header and lies flat** (Cassius, 2026-12-03), saving about 12 mm versus the straight-pin upright layout.
- **It has to be held rigidly.** The pod must stop the breadboard and the IMU from rattling, or the motion data turns to noise. Rigid tray, foam pad or ribs.
- Its axes will be rotated relative to the foot. That's fine, as long as both shoes are identical apart from mirroring.

## 4. VL53L1X time-of-flight sensor, I²C address 0x29 (off-board)
- **Board:** a generic 6-pin purple breakout, pins VIN, SCL, SDA, GND, GPIO1 (not connected), XSHUT. The pocket uses an assumed `26 × 19 mm` envelope; physical board dimensions and hole spacing remain unmeasured.
- **Range:** about 40 mm to 4 m. **Under 40 mm it still detects, but the distances are inaccurate.** The field of view is 27°, adjustable down to 15°.
- **What this means for the arch cavity:**
  - Standing, the sensor will be about 25–40 mm from the floor, at the edge of its accurate range. It's reliable for foot-up/foot-down and lift height, but not for exact distance near the ground. Check this is what the interaction needs. **(open, engineering)**
  - The cavity opening must clear a 27° cone: at a depth d below the lens, the hole radius must be at least the lens offset plus d × tan 13.5° ≈ 0.24 d. Chamfer the opening; no lip in the cone.
  - **No cover window.** Clear plastic or TPU over the lens causes crosstalk and false readings. Leave it open and recess the lens 1–2 mm so it isn't scuffed.
  - It sits in the sole, so it is the **furthest part from the pod**: 5 wires (VIN, SCL, SDA, GND, XSHUT) run about 25–35 cm. I²C over that length works at 100 kHz; twist SDA and SCL each with GND.

## 5. FSR 402, two per shoe: heel (D1) and ball (D0)
- **Size:** pad Ø18.3 mm overall. The active area is Ø12.7 or Ø14.7 depending on the datasheet version (measure ours). 0.46–0.55 mm thick. Geometry assumes a `25 mm` tail (Cassius, 2026-12-03); the physical tail remains unmeasured.
- **Range:** about 0.1–10 N (Interlink) or 0.2–20 N (Pololu). Body weight on the heel is hundreds of newtons, so **the FSR will saturate when standing.** That's fine for step and press detection, but a smaller pull-down (about 3.3 kΩ instead of 10 kΩ) gives more usable range. **(engineering)**
- **How to mount it:**
  - Back it with a **rigid, flat** surface. Soft TPU behind the FSR lets it bend and gives junk readings, so put a thin PLA disc in each pocket (v1 did this).
  - Press it through a small domed **actuator puck** no wider than 80% of the active area: about Ø10 mm, domed, on the underside of the insole.
  - Never fold the tail at the neck where it joins the pad. The tail leaves the pocket flat, in a channel. The crimped/solder tabs are fragile, so give them strain relief.
  - Mount with the thin double-sided transfer tape (link still to come from engineering).
- Each FSR has 2 wires (3.3 V + signal) to the pod.

## 6. Capacitive electrodes: conductive fabric tape + wire
**Decision 2026-12-03: front (toe) zone only.** Use 5 mm conductive tape and only D2 send + D6 receive. D7 and D8 are unused.
- Shared send on D2 (yellow). Receive on D6 front, D7 outer side, D8 back/heel (pink). Each through a 1 MΩ resistor.
- **Tape:** https://a.co/d/04PdECCO. The product title specifies 5 mm width; grip on TPU is untested.
- **What this means for the shoe:**
  - Shallow **landing pads** in the outer TPU surface, 0.4 mm deep and tape width + 1 mm wide, so the tape sits flush and the edges don't peel.
  - A 2 mm hole at each pad lets the wire into an inside channel.
  - The 1 MΩ method picks up noise from long, moving wires, so keep electrode wires short and fixed in channels, not loose.
- Cassius's open idea: front only. That would drop 2 receive wires. **(open)**

## 7. Power (still open)
- The circuit has 5 V not connected, so power is 3.3 V from the XIAO, fed through its USB-C. Earlier versions (v1, Veruzka's v7j) used a USB-C cable to a phone or power bank.
- The other option is a small LiPo on the XIAO's BAT pads, which needs a pocket in the pod and a switch.

## Wires leaving the pod (all go down from the tongue to the sole)
| To | Wires |
|---|---|
| Heel FSR | 2 |
| Ball FSR | 2 |
| VL53L1X | 5 |
| Capacitive (3 zones) | 4 (1 send + 3 receive) |
| **Total** | **13** (or 11 with front-only capacitive) |

11 wires of 24–26 AWG use one **inner-side (medial) channel** up the fixed straps; the toe wire runs inside the front upper to it. The straps from the pod to the sole are the route, so the cable runs inside or beside a strap down to the sole.

## Pod stack (the internal envelope)
**Decision 2026-12-03: MPU on a right-angle header (lies flat).** Pod cavity dimensions are approved at `50 × 39 × 25 mm`; the table below shows the component stack, not a larger cavity requirement.
| Layer | Height (mm) |
|---|---|
| Tray floor (PLA) | 1.6 |
| Breadboard | 8.5 |
| XIAO ESP32-C6 above the breadboard | ~7 |
| Flat MPU-6050 and wire bend room | Fits within the approved cavity; confirm on assembly |
| **Usable inside height** | **25 mm approved** (27.2 mm cavity under a 2.2 mm lid plug) |

Footprint about 50 × 39 mm, plus walls. Compare: Veruzka's v7 box is 70 × 60 × 40 mm outside.

## Still needed from engineering
Physical VL53L1X board dimensions/hole spacing and FSR tail length still need measurement before final fit claims. The 26 × 19 mm ToF envelope and 25 mm FSR tail are assumptions.
