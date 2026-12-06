"""Derive the attachment's placement in params.json from the sneaker stand-in (single source of truth: the stand-in
mesh, not hand-edited numbers). Writes: shoe_assumed (length, flex lines, lateral edge at the sensor, instep slope),
cradle centre/tilt/z0, arm sensor centre and root, horn tip limit.
Rules (ergonomics-fit, decisions.md): flex lines at 0.61 / 0.69 x length (proportion, assumed); cradle placed so the front band seat is at F - 8
(v3h, crosswise; v3g used F - 45); sensor 3 mm ahead of it; sensor cone edge >= 10.5 mm outside the sole edge; runner underside
on ~2.5 mm foam above the dorsum; front horn tip <= F - 8 (band wraps behind the 5th-metatarsal head; ergonomics-fit v3f).
Run: "../Shoe V2/.venv/bin/python" scripts/derive_placement.py
"""
import json, math, os
import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "params.json")
p = json.load(open(P))
m = trimesh.load(os.path.join(ROOT, "models", "shoe_v3e_paramsframe.stl"), force="mesh")
assert m.is_watertight and m.volume > 0


def top(x, y):
    loc, _, _ = m.ray.intersects_location([[x, y, 300]], [[0, 0, -1]], multiple_hits=False)
    return float(loc[0][2])


L = float(m.bounds[1][0] - m.bounds[0][0]); F, FM = round(0.61 * L), round(0.69 * L)
dors = lambda x: (top(x, 18) + top(x, -18)) / 2
# v3h (Cassius 2026-12-06: breadboard crosswise): the front band seat (front hook crook, local z = top - 6) sits at x <= F - 8.
# v3i (ergonomics-fit v3h): cradle flattened to 6 deg, nose up about the back; wedge runners make up the rest of the instep slope.
C = p["cradle"]; OL = C["inside"][0] + 2 * C["wall"]; OH = C["rim_height"] + C["floor"]; RUN_L = C["inside"][0] - 4
TILT = 6.0
cx = F - 31.0
for _ in range(5):
    slope = math.degrees(math.atan2(dors(cx - 20) - dors(cx + 20), 40))
    wedge = max(0.0, slope - TILT)
    off = C["runners"]["height"] - 0.6 + RUN_L / 2 * math.tan(math.radians(wedge))
    seat_lz = OH - 6.0 + off; a = math.radians(TILT)
    cx = round(F - 8 - 0.5 - (OL / 2 * math.cos(a) + seat_lz * math.sin(a)), 1)      # 0.5 margin: the band sits 0.2 out from the wall in the hook crook
tilt = TILT
z0 = round(dors(cx) + 1.4, 1)                                         # runner underside: measured gap ~2.5 mm (foam)
sx = F + 3
lat = float(m.vertices[np.abs(m.vertices[:, 0] - sx) < 2][:, 1].max())
r = p["arm"]["lens_z"] * math.tan(math.radians(p["sensor"]["fov_deg"] / 2))
p["shoe_assumed"].update(length=round(L, 1), flex_line_x_lateral=F, flex_line_x_medial=FM, lateral_edge_y_at_sensor=round(lat, 1),
                         instep_slope_deg_at_cradle=round(slope, 1), sole_thickness=25)
p["cradle"].update(centre_x=cx, tilt_deg=tilt, runner_wedge_deg=round(wedge, 1), z0_runner_underside=z0)
p["cradle"].pop("band_slot", None)
p["arm"]["sensor_centre"] = {"x": sx, "y": round(lat + r + 10.5, 1)}
p["arm"]["x_root"] = [round(cx - 6, 1), round(cx + 10, 1)]           # 16 mm root + R5.5 flanks on the straight wall at every height (v3i, cradle corners R4; asserted in attach_v3i)
p["hooks"]["band_seat_x_max"] = F - 8
# one value per quantity: drop keys the code no longer reads (antislop v3f)
for k in ("x", "band_zone_x", "horn", "horn_tip_x_max"):
    p["hooks"].pop(k, None)
for k in ("interpretation", "joint", "placement", "outer_corner_r"):
    p["arm"].pop(k, None)
p["hooks"]["band"] = "flush band slots in the front and back rims (v3h, crosswise cradle). Each band sits in its slot and wraps the whole shoe; the front band must cross the lateral side behind the 5th-metatarsal head (front seat x <= F - 8). Band path modelled and checked in attach_v3h.py"
p["arm"]["notes"] = "Z arm kept from Veruzka's sketch, turned to the lateral side: leg 1 hugs the upper (<= 3 mm gap), leg 2 drops outboard, the pocket reaches forward to the lens; geometry is computed in attach_v3h.py from this file and the stand-in"
json.dump(p, open(P, "w"), indent=1)
print(f"L {L:.1f}  flex {F}/{FM}  cradle centre {cx} tilt {tilt} wedge {wedge:.1f} (instep {slope:.1f}) z0 {z0}  sensor {p['arm']['sensor_centre']}  lateral edge {lat:.1f}")
