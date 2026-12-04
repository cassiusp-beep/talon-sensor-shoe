"""Import TALON 3D v4 assembly (with closed pod lid) into Rhino 8, capture 4 views, and compose sheet + F3-matched side-by-side."""
import json
import os
import socket
import time
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "renders", "talon")
os.makedirs(OUT, exist_ok=True)


def rhino_cmd(cmd_type, params=None):
    with socket.create_connection(("127.0.0.1", 1999), timeout=30) as s:
        s.sendall((json.dumps({"type": cmd_type, "params": params or {}}) + "\n").encode())
        buf = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode())
            except json.JSONDecodeError:
                continue
        return {"raw": buf.decode(errors="replace")}


def main():
    rhino_cmd("run_command", {"command": "_SelAll _Delete", "echo": False})

    parts = [
        ("TALON_v4::sole_heel", "talon_sole_v4_heel.stl"),
        ("TALON_v4::sole_front", "talon_sole_v4_front.stl"),
        ("TALON_v4::insert_heel", "talon_insert_v4_heel.stl"),
        ("TALON_v4::insert_front", "talon_insert_v4_front.stl"),
        ("TALON_v4::tongue", "talon_tongue_v4.stl"),
        ("TALON_v4::upper_front", "talon_upper_v4_front.stl"),
        ("TALON_v4::upper_rear", "talon_upper_v4_rear.stl"),
        ("TALON_v4::cage_pod", "talon_cage_pod_v4.stl"),
        ("TALON_v4::pod_lid_closed", "talon_pod_lid_v4_placed.stl"),
    ]
    for layer, fname in parts:
        rhino_cmd("get_or_set_current_layer", {"name": layer})
        path = os.path.join(MODELS, fname)
        res = rhino_cmd("run_command", {"command": f'-_Import "{path}" _Enter', "echo": False})
        print(f"Imported {fname} -> {layer}: {res.get('status')}")

    rhino_cmd("run_command", {"command": "_SelNone", "echo": False})
    rhino_cmd("run_command", {"command": "-_SetDisplayMode _Viewport=_Active _Mode=_Rendered", "echo": False})

    views = [
        ("side_lateral", "_-SetView _World _Front _Zoom _All _Extents"),
        ("side_medial", "_-SetView _World _Back _Zoom _All _Extents"),
        ("34_front", "_-SetView _World _Perspective _Zoom _All _Extents"),
        ("top", "_-SetView _World _Top _Zoom _All _Extents"),
    ]
    paths = []
    for vname, cmd in views:
        rhino_cmd("run_command", {"command": cmd, "echo": False})
        time.sleep(0.5)
        out_path = os.path.join(OUT, f"talon_3d_v4_{vname}.png")
        res = rhino_cmd("run_command", {
            "command": f'-_ViewCaptureToFile "{out_path}" _Width=1600 _Height=1100 _Scale=1 _DrawGrid=No _DrawWorldAxes=No _DrawCPlaneAxes=No _TransparentBackground=No _Enter',
            "echo": False,
        })
        print(f"Captured {vname}: {res.get('status')}")
        paths.append(out_path)

    rhino_cmd("run_command", {"command": "_-SetView _World _Perspective _Zoom _All _Extents", "echo": False})

    if all(os.path.exists(p) for p in paths):
        imgs = [Image.open(p) for p in paths]
        w, h = imgs[0].size
        sheet = Image.new("RGB", (w * 2, h * 2), (60, 62, 64))
        sheet.paste(imgs[0], (0, 0))
        sheet.paste(imgs[1], (w, 0))
        sheet.paste(imgs[2], (0, h))
        sheet.paste(imgs[3], (w, h))
        sheet.save(os.path.join(OUT, "talon_3d_v4_sheet.png"))

        # Side-by-side matched to F3's left-facing lateral direction & pixel scale
        f3_path = os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png")
        if os.path.exists(f3_path):
            f3 = Image.open(f3_path).convert("RGB")
            lat_left = ImageOps.mirror(imgs[0])  # Mirror so toe faces left, matching F3!
            f3_r = f3.resize((int(f3.width * lat_left.height / f3.height), lat_left.height))
            comp = Image.new("RGB", (lat_left.width + f3_r.width, lat_left.height), (60, 62, 64))
            comp.paste(lat_left, (0, 0))
            comp.paste(f3_r, (lat_left.width, 0))
            comp.save(os.path.join(OUT, "talon_3d_vs_F3_v4.png"))
        print("Saved talon_3d_v4_sheet.png and talon_3d_vs_F3_v4.png")


if __name__ == "__main__":
    main()
