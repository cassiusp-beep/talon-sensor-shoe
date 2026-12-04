"""Render the active Rhino 8 document in 4 standard views using Rhino 8's built-in renderer/Raytraced mode via RhinoMCP (127.0.0.1:1999).

Replaces Blender rendering (decisions.md: render in Rhino's own Render, not KeyShot/Blender).
Usage:
  .venv/bin/python scripts/rhino_render.py <prefix>   # e.g. talon_3d_v3
"""
import json
import os
import socket
import sys
import time
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def set_camera(eye, target):
    ex, ey, ez = eye
    tx, ty, tz = target
    cmd = f"-_ViewportProperties _Camera _Target {tx},{ty},{tz} _Location {ex},{ey},{ez} _Lens 50 _Enter"
    return rhino_cmd("run_command", {"command": cmd, "echo": False})


def render_views(prefix):
    # Switch to Rendered display mode for clean white-TPU + shadow capture
    rhino_cmd("run_command", {"command": "-_SetDisplayMode _Viewport=_Active _Mode=_Rendered", "echo": False})

    views = [
        ("side_lateral", (135, -420, 62), (135, 0, 56)),
        ("side_medial", (135, 420, 62), (135, 0, 56)),
        ("34_front", (350, -310, 175), (135, 0, 48)),
        ("top", (135, 0, 460), (135, 0, 20)),
    ]
    paths = []
    for vname, eye, tgt in views:
        set_camera(eye, tgt)
        time.sleep(0.4)
        out_path = os.path.join(OUT, f"{prefix}_{vname}.png")
        res = rhino_cmd("run_command", {
            "command": f'-_ViewCaptureToFile "{out_path}" _Width=1600 _Height=1100 _Scale=1 _DrawGrid=No _DrawWorldAxes=No _DrawCPlaneAxes=No _TransparentBackground=No _Enter',
            "echo": False,
        })
        print(f"Captured {vname}: {res.get('status')}")
        paths.append(out_path)

    if all(os.path.exists(p) for p in paths):
        imgs = [Image.open(p) for p in paths]
        w, h = imgs[0].size
        sheet = Image.new("RGB", (w * 2, h * 2), (60, 62, 64))
        sheet.paste(imgs[0], (0, 0))
        sheet.paste(imgs[1], (w, 0))
        sheet.paste(imgs[2], (0, h))
        sheet.paste(imgs[3], (w, h))
        sheet_path = os.path.join(OUT, f"{prefix}_sheet.png")
        sheet.save(sheet_path)
        print("Saved", sheet_path)

        f3_path = os.path.join(ROOT, "references", "figjam", "03-form-with-hard-sole.png")
        if os.path.exists(f3_path):
            f3 = Image.open(f3_path).convert("RGB")
            lat = imgs[0]
            f3_r = f3.resize((int(f3.width * lat.height / f3.height), lat.height))
            comp = Image.new("RGB", (lat.width + f3_r.width, lat.height), (60, 62, 64))
            comp.paste(lat, (0, 0))
            comp.paste(f3_r, (lat.width, 0))
            vs_path = os.path.join(OUT, f"{prefix}_vs_F3.png")
            comp.save(vs_path)
            print("Saved", vs_path)


if __name__ == "__main__":
    pref = sys.argv[1] if len(sys.argv) > 1 else "talon_3d_rhino_test"
    render_views(pref)
