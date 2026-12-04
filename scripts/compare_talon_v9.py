"""Side-by-side: TALON v9 3D renders vs the approved v8 drawing (panels 1, 2, 4) and F3.
v9 renders are mirrored left-right where needed so the toe points the same way as the reference (labelled).
Orientation matched; scale between drawing and render is NOT matched (both are fitted to the panel).
Writes renders/talon/talon_3d_v9_vs_v8.png and renders/talon/talon_3d_v9_vs_F3.png
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RT = os.path.join(ROOT, "renders", "talon")
sheet = Image.open(os.path.join(RT, "talon_v8_sheet.png")).convert("RGB")
PANELS = {1: (72, 432, 2160, 1370), 2: (72, 1494, 2160, 2430), 4: (72, 3672, 2160, 4536)}
try:
    FONT = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
except OSError:
    FONT = ImageFont.load_default()


def r(view, mirror):
    im = Image.open(os.path.join(RT, f"talon_3d_v9_{view}.png")).convert("RGB")
    return ImageOps.mirror(im) if mirror else im


def fit(im, w, h):
    im = im.copy(); im.thumbnail((w, h)); c = Image.new("RGB", (w, h), (140, 141, 143)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c


def board(rows, out, title):
    W, H, PAD, LAB = 1100, 620, 20, 50
    img = Image.new("RGB", (2 * W + 3 * PAD, 70 + len(rows) * (H + LAB + PAD)), (120, 121, 123))
    d = ImageDraw.Draw(img); d.text((PAD, 18), title, fill="white", font=FONT)
    for i, (a, la, b, lb) in enumerate(rows):
        y = 70 + i * (H + LAB + PAD)
        d.text((PAD, y), la, fill="white", font=FONT); d.text((2 * PAD + W, y), lb, fill="white", font=FONT)
        img.paste(fit(a, W, H), (PAD, y + LAB)); img.paste(fit(b, W, H), (2 * PAD + W, y + LAB))
    img.save(os.path.join(RT, out)); print("wrote", out, img.size)


board([(sheet.crop(PANELS[1]), "v8 panel 1: lateral, toe left", r("side_lateral", True), "v9 3D lateral (render MIRRORED, toe left)"),
       (sheet.crop(PANELS[2]), "v8 panel 2: medial, toe right", r("side_medial", True), "v9 3D medial (render MIRRORED, toe right)"),
       (sheet.crop(PANELS[4]), "v8 panel 4: top, lateral at bottom, toe left", r("top", True), "v9 3D top (render MIRRORED, toe left)")],
      "talon_3d_v9_vs_v8.png", "TALON v9 3D vs approved v8 drawing. Orientation matched; scale not matched.")
f3 = Image.open(os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png")).convert("RGB")
board([(f3, "F3 (lead reference), toe left", r("side_lateral", True), "v9 3D lateral (MIRRORED, toe left). Orientation only"),
       (f3, "F3", r("34_front", False), "v9 3D 3/4 front. Camera angle NOT matched")],
      "talon_3d_v9_vs_F3.png", "TALON v9 3D vs F3. Orientation only; F3 is a photo, white TPU render.")
