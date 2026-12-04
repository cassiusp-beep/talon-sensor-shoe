"""Labels for the TALON v9e exploded axon (reads the raw render + anchors from render_talon_exploded_v9e.py).
Writes renders/talon/talon_v9e_exploded.png. Times are Bambu Studio CLI estimates (export/slice_v9e); parts marked
'not sliced' have no estimate yet. Run: .venv/bin/python scripts/label_talon_exploded_v9e.py
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "renders", "talon")
im = Image.open(os.path.join(R, "talon_v9e_exploded_raw.png")).convert("RGB")
A = json.load(open(os.path.join(R, "talon_v9e_exploded_anchors.json")))
W, H = im.size
canvas = Image.new("RGB", (W + 900, H), "white"); canvas.paste(im, (0, 0))
d = ImageDraw.Draw(canvas)
F = "/System/Library/Fonts/Helvetica.ttc"
f_t, f_h, f_b, f_s = (ImageFont.truetype(F, s) for s in (64, 44, 34, 28))
ORANGE, BLUE, INK, GREY, RED, GREEN = (220, 120, 30), (60, 110, 180), (25, 25, 30), (110, 110, 115), (190, 40, 40), (30, 130, 60)

d.text((60, 50), "TALON v9e: exploded stack (right foot)", font=f_t, fill=INK)
d.text((60, 130), "Bottom to top = assembly order. Each part is shown where it sits in the shoe, lifted straight up.", font=f_b, fill=GREY)

#        anchor keys, number, title, lines, status colour, status text
ITEMS = [
    (["xiao", "board"], "11", "Board stack in the cradle", ["Breadboard 47 x 35 x 8.5 + XIAO ESP32-C6 (blue,", "on headers) + IMU flat (purple). Layout schematic."], GREY, "assembly"),
    (["tray"], "10", "Pod tray", ["PLA, v9b. Holds the board in the cradle."], GREY, "later"),
    (["cage"], "9", "Cage + electronics cradle", ["TPU 90A, v9b. Cradle becomes a separate", "hard-edged housing (your choice b)."], RED, "do not print yet"),
    (["w_groove"], "W2", "Wire trunk up the cage", ["All sensor wires leave the sole at the medial", "exit and climb the cage's lipped M1 groove", "to the cradle. Grey lines = same wire, layers apart."], GREY, "assembly"),
    (["tongue"], "8", "Tongue", ["TPU 90A, v9b."], GREY, "later"),
    (["toe_tape", "w_toe"], "7", "Toe touch electrode + wire", ["5 mm conductive tape on the toe pad; wire runs", "inside the upper to M1 (path approximate)."], GREY, "assembly"),
    (["upper_front", "upper_rear"], "6", "Upper, front + rear", ["TPU 90A, v9a."], GREY, "later"),
    (["insert_front", "insert_heel"], "5", "Insert (insole), front + heel", ["TPU 90A, v9e. 0.8 mm FSR pucks underneath.", "Not sliced yet."], GREY, "after the sole"),
    (["w_ball", "w_heel", "w_tof", "w_trunk"], "W1", "Sensor wires in the sole channels", ["Red = ball FSR, orange = heel FSR, blue = ToF:", "each to the junction at midfoot, then one", "trunk (dark) to the medial exit."], GREY, "assembly"),
    (["tof"], "4", "ToF sensor (VL53L1X board)", ["In the sole pocket at midfoot, chip facing DOWN", "through the 8 mm window. Size assumed 26 x 19."], GREY, "assembly"),
    (["fsr_ball", "fsr_heel"], "3", "FSR 402 on a PLA disc (x2)", ["Disc 18.9 mm (0.7 or 1.2 thick: to test).", "37.7 mm tail straight in its channel."], GREY, "assembly"),
    (["plates_b", "plates"], "2", "FSR frame plates (x2 per foot)", ["TPU 95A, v9e, 1.8 mm. Keyed. 4 plates: 0.42 h.", "Brim off."], GREEN, "print with the sole"),
    (["sole_front", "sole_heel"], "1", "Sole, heel + front halves", ["TPU 95A, v9e. R: 7.0 h + 8.8 h,", "L: 7.0 h + 8.8 h (31.6 h total)."], GREEN, "print first"),
]
ITEMS.sort(key=lambda it: sum(A[k][1] for k in it[0]) / len(it[0]))
x0 = W + 20
n = len(ITEMS)
# stack labels by real height: start near the part, never overlap the previous label, then pull up if past the bottom
hts = [52 + len(it[3]) * 38 + 48 + 34 for it in ITEMS]
ys, prev = [], 220
for it, h in zip(ITEMS, hts):
    tgt = sum(A[k][1] for k in it[0]) / len(it[0]) - 30
    y = max(tgt, prev); ys.append(y); prev = y + h
over = prev - (H - 150)
if over > 0:
    for j in range(len(ys) - 1, -1, -1):
        lim = (ys[j + 1] - hts[j]) if j + 1 < len(ys) else (H - 150 - hts[j])
        ys[j] = min(ys[j], lim)
for i, (keys, num, title, lines, col, status) in enumerate(ITEMS):
    y = ys[i]
    # leader to each anchor
    for k in keys:
        ax, ay = A[k]
        d.line([(ax, ay), (x0 - 30, y + 30)], fill=(150, 150, 155), width=3)
        d.ellipse([ax - 9, ay - 9, ax + 9, ay + 9], fill=INK)
    d.ellipse([x0 - 30 - 30, y, x0 - 30 + 30, y + 60], fill=INK)
    d.text((x0 - 30, y + 30), str(num), font=f_h if len(str(num)) < 2 or str(num).isdigit() else f_s, fill="white", anchor="mm")
    d.text((x0 + 20, y - 4), title, font=f_h, fill=INK)
    for j, ln in enumerate(lines):
        d.text((x0 + 20, y + 52 + j * 38), ln, font=f_b, fill=INK)
    sy = y + 52 + len(lines) * 38 + 6
    tw = d.textlength(status.upper(), font=f_s)
    d.rounded_rectangle([x0 + 20, sy, x0 + 44 + tw, sy + 42], radius=10, fill=col)
    d.text((x0 + 32, sy + 7), status.upper(), font=f_s, fill="white")

d.text((60, H - 110), "Colours: dark grey = TPU 95A, light grey = TPU 90A, blue = 95A FSR plates, orange = PLA, black = FSR, green = ToF board, gold = touch tape + toe wire.", font=f_s, fill=GREY)
d.text((60, H - 70), "Print-time estimates from Bambu Studio CLI; re-slice in the app with your TPU profile + Textured PEI before printing.", font=f_s, fill=GREY)
out = os.path.join(R, "talon_v9e_exploded.png")
canvas.save(out)
print("wrote", out, canvas.size)
