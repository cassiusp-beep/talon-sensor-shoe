"""PLA pod tray v9b = v9a tray (talon_cage_pod_3d_v9a.py) + a 0.6 mm x 45 deg chamfer on the bottom outer edge.

Why (electronics-integration, 2026-12-04): the v9b cradle has a 0.5 mm round where the floor meets the wall; the square
v9a tray rode on it (15.2 mm3 overlap), sat ~0.3 mm high and closed the 0.2 mm gap under the snap lips.
Writes models/talon_pod_tray_v9b.stl. Run: .venv/bin/python scripts/talon_pod_tray_v9b.py
"""
import json, os
import build123d as bd
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIN_L, PIN_W, PIN_H = json.load(open(os.path.join(ROOT, "params.json")))["shoe"]["pod_inside"]
with bd.BuildPart() as tray:
    bd.Box(PIN_L - 1.0, 38.4, 1.6, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    bd.fillet(tray.edges().filter_by(bd.Axis.Z), radius=5.0)
    bd.chamfer(tray.edges().group_by(bd.Axis.Z)[0], length=0.6)     # bottom outer edge
    for sy in (-18.6, 18.6):
        with bd.Locations((0, sy, 1.6)):
            bd.Box(PIN_L - 13.0, 1.2, 2.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
out = os.path.join(ROOT, "models", "talon_pod_tray_v9b.stl")
bd.export_stl(tray.part, out)
m = trimesh.load(out, force="mesh")
print(f"tray v9b: watertight={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume / 1000:.2f} cm3 bounds={m.extents.round(2).tolist()}")
