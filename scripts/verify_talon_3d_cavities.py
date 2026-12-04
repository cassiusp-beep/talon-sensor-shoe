"""Verify 3D cavities in talon_sole_v1_whole.stl and talon_cage_pod_v1.stl via planar cross-sections, and compose renders/talon/talon_3d_v1_sheet.png + talon_3d_vs_F3_v1.png."""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "talon")

sole = trimesh.load(os.path.join(ROOT, "models", "talon_sole_v1_whole.stl"))
cage = trimesh.load(os.path.join(ROOT, "models", "talon_cage_pod_v1.stl"))

# 1. Cross-section plots
fig, axes = plt.subplots(2, 2, figsize=(14, 9), dpi=140)
sections = [
    (axes[0, 0], sole, [1, 0, 0], [105, 0, 0], "Sole X=105 (junction cavity lateral y=-10, medial arch)"),
    (axes[0, 1], sole, [1, 0, 0], [124, 0, 0], "Sole X=124 (arch split + main channel)"),
    (axes[1, 0], sole, [1, 0, 0], [140, 0, 0], "Sole X=140 (ToF pocket + 27-deg cone into medial window)"),
    (axes[1, 1], cage, [0, 1, 0], [0, 0, 0], "Cage+Pod Y=0 (50x39x25 pod cavity + USB-C throat + lid opening)"),
]

for ax, mesh, normal, origin, title in sections:
    sec = mesh.section(plane_origin=origin, plane_normal=normal)
    if sec is not None:
        # Project to 2D
        if normal[0] == 1:
            for ent in sec.entities:
                pts = sec.vertices[ent.points]
                ax.plot(pts[:, 1], pts[:, 2], "k-", lw=1.2)
            ax.set_xlabel("Y (mm, -lat / +med)")
            ax.set_ylabel("Z (mm)")
        else:
            for ent in sec.entities:
                pts = sec.vertices[ent.points]
                ax.plot(pts[:, 0], pts[:, 2], "k-", lw=1.2)
            ax.set_xlabel("X (mm, heel -> toe)")
            ax.set_ylabel("Z (mm)")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.set_title(title, fontsize=10)

plt.tight_layout()
sec_path = os.path.join(OUT, "talon_3d_v1_sections.png")
plt.savefig(sec_path)
plt.close()
print("Saved", sec_path)

# 2. Compose 4-view sheet and F3 side-by-side if renders exist
view_files = [
    os.path.join(OUT, "talon_3d_v1_side_lateral.png"),
    os.path.join(OUT, "talon_3d_v1_side_medial.png"),
    os.path.join(OUT, "talon_3d_v1_34_front.png"),
    os.path.join(OUT, "talon_3d_v1_top.png"),
]
if all(os.path.exists(f) for f in view_files):
    imgs = [Image.open(f) for f in view_files]
    w, h = imgs[0].size
    sheet = Image.new("RGB", (w * 2, h * 2), (60, 62, 64))
    sheet.paste(imgs[0], (0, 0))
    sheet.paste(imgs[1], (w, 0))
    sheet.paste(imgs[2], (0, h))
    sheet.paste(imgs[3], (w, h))
    sheet_path = os.path.join(OUT, "talon_3d_v1_sheet.png")
    sheet.save(sheet_path)
    print("Saved", sheet_path)

    f3_path = os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png")
    if os.path.exists(f3_path):
        f3 = Image.open(f3_path).convert("RGB")
        lat = imgs[0]
        # Match height
        f3_r = f3.resize((int(f3.width * lat.height / f3.height), lat.height))
        comp = Image.new("RGB", (lat.width + f3_r.width, lat.height), (60, 62, 64))
        comp.paste(lat, (0, 0))
        comp.paste(f3_r, (lat.width, 0))
        vs_path = os.path.join(OUT, "talon_3d_vs_F3_v1.png")
        comp.save(vs_path)
        print("Saved", vs_path)
