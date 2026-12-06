"""Engrave "L" / "R" into the outside of each unit's medial cradle wall (Cassius 2026-12-06), 0.6 deep, 7 tall, behind the USB-C notch.
Done per file AFTER the mirror, so both letters read correctly from outside. That wall prints on the bed (medial down).
Run: "../Shoe V2/.venv/bin/python" scripts/label_lr.py v3j
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memguard; memguard.guard(8)
import numpy as np
import build123d as bd
import manifold3d as m3
import trimesh

VER = sys.argv[1] if len(sys.argv) > 1 else "v3j"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MOD = os.path.join(ROOT, "models")
C = json.load(open(os.path.join(ROOT, "params.json")))["cradle"]
IL, IW = C["inside"]; WALL, OH = C["wall"], C["rim_height"] + C["floor"]; OW = IW + 2 * WALL
t = math.radians(C["tilt_deg"]); W = math.radians(C["runner_wedge_deg"]); RUN_L = IL - 4
OFF = C["runners"]["height"] - 0.6 + RUN_L / 2 * math.tan(W)
place = bd.Location((C["centre_x"], 0, C["z0_runner_underside"])) * bd.Location((0, 0, 0), (0, C["tilt_deg"], 0)) * bd.Location((0, 0, OFF))
LX, LZ, DEPTH, OUT, H = -14.0, 6.5, 0.6, 0.5, 10.0                                  # font size 10 = ~7 mm capitals
xd = (place * bd.Location((1, 0, 0))).position - (place * bd.Location((0, 0, 0))).position          # cradle local x in world


def letter(ch, side):
    """side -1: medial at -y (LEFT file, params frame); +1: medial at +y (RIGHT file)."""
    o = (place * bd.Location((LX, side * (OW / 2 - DEPTH), LZ))).position
    x_dir = xd if side < 0 else -xd                                                           # reads left-to-right from outside
    pl = bd.Plane(origin=o, x_dir=x_dir, z_dir=(0, side, 0))
    with bd.BuildPart() as bp:
        with bd.BuildSketch(pl):
            bd.Text(ch, font_size=H, font_style=bd.FontStyle.BOLD)
        bd.extrude(amount=DEPTH + OUT)
    tmp = os.path.join("/private/tmp/claude-501/s/207018258442/scratchpad", f"letter_{ch}.stl")
    bd.export_stl(bp.part, tmp, tolerance=0.01, angular_tolerance=0.05)
    return trimesh.load(tmp, force="mesh")


for fname, ch, side in ((f"talon_v3_attach_{VER}_L.stl", "L", -1), (f"talon_v3_attach_{VER}_R.stl", "R", 1)):
    p = os.path.join(MOD, fname); m = trimesh.load(p)
    L_ = letter(ch, side)
    to = lambda tm: m3.Manifold(m3.Mesh(np.asarray(tm.vertices, np.float32), np.asarray(tm.faces, np.uint32)))
    res = (to(m) - to(L_)).to_mesh()
    out = trimesh.Trimesh(np.asarray(res.vert_properties)[:, :3], np.asarray(res.tri_verts), process=False)
    assert out.is_watertight and len(out.split(only_watertight=False)) == 1 and out.volume > 0
    removed = (m.volume - out.volume)
    assert 3.0 < removed < 80.0, f"letter removed {removed:.1f} mm3: not on the wall?"
    out.export(p)
    print(f"{fname}: engraved '{ch}' ({removed:.1f} mm3 removed), watertight {out.is_watertight}, 1 body, volume {out.volume / 1000:.2f} cm3")
