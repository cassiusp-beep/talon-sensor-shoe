"""Fix Rhino 8 camera framing & deselect yellow wireframe for TALON 3D v3 renders."""
import json
import os
import socket
import time
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "renders", "talon")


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
    rhino_cmd("run_command", {"command": "_SelNone", "echo": False})
    rhino_cmd("run_command", {"command": "-_SetDisplayMode _Viewport=_Active _Mode=_Rendered", "echo": False})

    # Use Rhino's _SetView World presets + _Zoom _All _Extents for guaranteed framing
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
        out_path = os.path.join(OUT, f"talon_3d_v3_{vname}.png")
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
        sheet.save(os.path.join(OUT, "talon_3d_v3_sheet.png"))

        f3_path = os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png")
        if os.path.exists(f3_path):
            f3 = Image.open(f3_path).convert("RGB")
            lat = imgs[0]
            f3_r = f3.resize((int(f3.width * lat.height / f3.height), lat.height))
            comp = Image.new("RGB", (lat.width + f3_r.width, lat.height), (60, 62, 64))
            comp.paste(lat, (0, 0))
            comp.paste(f3_r, (lat.width, 0))
            comp.save(os.path.join(OUT, "talon_3d_vs_F3_v3.png"))
        print("Saved fixed sheet and vs_F3")


if __name__ == "__main__":
    main()
