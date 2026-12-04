"""3D Cavity & Print-Gate Check for Shoe V2 meshes (AGENTS.md rule 9).

Checks watertightness, connected components, volume, Bambu X2D bed fit (with 2D
rotation), overhang area %, and optional point probes in wire channels.
The wire probes are sparse checks, not proof of complete route continuity.

Usage:
  .venv/bin/python scripts/check_3d_gate.py models/talon_sole_v3_heel.stl ... --json out.json
"""
import argparse
import json
import os
import numpy as np
import trimesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_params():
    with open(os.path.join(ROOT, "params.json")) as f:
        return json.load(f)


def min_bounding_rect_2d(pts_xy):
    from shapely.geometry import MultiPoint

    if len(pts_xy) < 3:
        return 0.0, 0.0, 0.0
    hull = MultiPoint(pts_xy).convex_hull
    rect = hull.minimum_rotated_rectangle
    coords = list(rect.exterior.coords)
    if len(coords) < 4:
        b = hull.bounds
        return b[2] - b[0], b[3] - b[1], 0.0
    e0 = np.array(coords[1]) - np.array(coords[0])
    e1 = np.array(coords[2]) - np.array(coords[1])
    l0, l1 = float(np.linalg.norm(e0)), float(np.linalg.norm(e1))
    ang = float(np.degrees(np.arctan2(e0[1], e0[0])))
    return max(l0, l1), min(l0, l1), ang


def check_mesh(path, printer):
    m = trimesh.load(path, force="mesh")
    ext = m.extents
    bounds = m.bounds
    bed_x, bed_y = printer["bed_xy"]
    max_z = printer["max_z"]

    pts_xy = m.vertices[:, :2]
    rw, rh, rang = min_bounding_rect_2d(pts_xy)
    fits_aligned = (ext[0] <= bed_x and ext[1] <= bed_y) or (ext[1] <= bed_x and ext[0] <= bed_y)
    fits_rotated = rw <= max(bed_x, bed_y) and rh <= min(bed_x, bed_y)
    fits_z = float(ext[2]) <= max_z

    z_min = float(bounds[0][2])
    tri_z_min = m.triangles[:, :, 2].min(axis=1)
    above_bed = tri_z_min > (z_min + 0.5)
    nz = m.face_normals[:, 2]
    overhang_mask = above_bed & (nz < -np.cos(np.radians(45.0)))
    total_area = float(m.area) if m.area > 0 else 1.0
    overhang_pct = 100.0 * float(m.area_faces[overhang_mask].sum()) / total_area

    comps = m.split(only_watertight=False)

    return {
        "file": os.path.relpath(path, ROOT),
        "watertight": bool(m.is_watertight),
        "winding_consistent": bool(m.is_winding_consistent),
        "components": len(comps),
        "vertices": int(len(m.vertices)),
        "faces": int(len(m.faces)),
        "volume_cm3": round(float(m.volume) / 1000.0, 2) if m.is_watertight else None,
        "extents_mm": [round(float(x), 2) for x in ext],
        "bounds_mm": [[round(float(x), 2) for x in bounds[0]], [round(float(x), 2) for x in bounds[1]]],
        "min_rect_xy_mm": [round(rw, 2), round(rh, 2)],
        "min_rect_angle_deg": round(rang, 1),
        "fits_bed_aligned": bool(fits_aligned),
        "fits_bed_rotated": bool(fits_rotated),
        "fits_max_z": bool(fits_z),
        "overhang_gt45_pct": round(overhang_pct, 2),
    }


def check_sole_wire_continuity(whole_sole_path):
    """Check sparse route points and the x=140 lane separation; not full route continuity."""
    if not os.path.isfile(whole_sole_path):
        raise FileNotFoundError(f"Whole-sole mesh does not exist: {whole_sole_path}")
    m = trimesh.load(whole_sole_path, force="mesh")
    params = load_params()
    shoe = params["shoe"]
    lanes = shoe["wire_lanes_x140_assumed"]
    x_lane = float(shoe["talon"]["tof_x_assumed"])
    heel = float(shoe["stack_heel"])
    forefoot = float(shoe["stack_forefoot"])
    spring = float(shoe["toe_spring_assumed"])
    spring_x = float(shoe["ball_x"]) + 5.0
    t = np.clip((x_lane - 55.0) / (175.0 - 55.0), 0.0, 1.0)
    z_foot = heel - (heel - forefoot) * (t * t * (3.0 - 2.0 * t))
    t_spring = np.clip((x_lane - spring_x) / (float(shoe["insole_len_wid"][0]) - spring_x), 0.0, 1.0)
    z_foot += spring * (t_spring * t_spring * (3.0 - 2.0 * t_spring)) ** 1.4
    # Probes at (x, y, z) inside open-top channels (just below z_foot)
    probes = {
        "heel_fsr_to_ch_h(x=50,y=-1,z=28.5)": [50.0, -1.0, 28.5],
        "heel_splice(x=70,y=-2,z=28.0)": [70.0, -2.0, 28.0],
        "junction(x=105,y=-10,z=23.0)": [105.0, -10.0, 23.0],
        "ball_fsr_to_ch_b(x=180,y=8,z=20.0)": [180.0, 8.0, 20.0],
        "tof_cone_exit(x=140,y=6,z=6.0)": [140.0, 6.0, 6.0],
        "ch_b_lane_x140": [x_lane, float(lanes["ch_b_y"]), z_foot - 1.0],
        "tof_lane_x140": [x_lane, float(lanes["tof_y"]), z_foot - 1.0],
        "main_ch_lane_x140": [x_lane, float(lanes["main_ch_y"]), z_foot - 1.0],
    }
    pts = np.array(list(probes.values()))
    inside = m.contains(pts)
    results = {k: (not bool(ins)) for k, ins in zip(probes.keys(), inside)}
    wall_probes = {
        "solid_wall_ch_b_to_tof_x140": [x_lane, (lanes["ch_b_y"] + lanes["tof_y"]) * 0.5, z_foot - 3.0],
        "solid_wall_tof_to_main_x140": [x_lane, (lanes["tof_y"] + lanes["main_ch_y"]) * 0.5, z_foot - 3.0],
    }
    wall_inside = m.contains(np.array(list(wall_probes.values())))
    results.update({k: bool(is_inside) for k, is_inside in zip(wall_probes.keys(), wall_inside)})
    return results


def strict_failures(results, wire_probes=None):
    failures = []
    for result in results:
        issues = []
        if not result["watertight"]:
            issues.append("not watertight")
        if not result["winding_consistent"]:
            issues.append("inconsistent winding")
        if result["components"] != 1:
            issues.append(f"{result['components']} connected components")
        if not result["fits_bed_rotated"]:
            issues.append("does not fit X2D bed")
        if not result["fits_max_z"]:
            issues.append("exceeds X2D max Z")
        if issues:
            failures.append(f"{result['file']}: {', '.join(issues)}")

    if wire_probes is not None:
        failed = [name for name, passed in wire_probes.items() if not passed]
        if failed:
            failures.append(f"wire/lane checks failed: {', '.join(failed)}")
    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("meshes", nargs="+")
    ap.add_argument("--sole-whole", default=None)
    ap.add_argument("--json", default=None)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    params = load_params()
    printer = params["printer"]
    results = [check_mesh(p, printer) for p in args.meshes]
    out = {"printer_bed_xy": printer["bed_xy"], "printer_max_z": printer["max_z"], "meshes": results}
    if args.sole_whole:
        out["wire_continuity_open"] = check_sole_wire_continuity(args.sole_whole)
        out["wire_probe_scope"] = "Sparse route points plus x=140 lane/wall checks; complete wire-route continuity is not established."
    txt = json.dumps(out, indent=2)
    print(txt)
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w") as f:
            f.write(txt + "\n")
    if args.strict:
        wire_probes = out.get("wire_continuity_open")
        failures = strict_failures(results, wire_probes)
        if failures:
            raise SystemExit("STRICT GATE FAILED:\n- " + "\n- ".join(failures))


if __name__ == "__main__":
    main()
