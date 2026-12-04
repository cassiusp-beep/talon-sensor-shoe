"""Replace TALON_v1 in Rhino 8 with TALON_v2 meshes via RhinoMCP (127.0.0.1:1999)."""
import json
import os
import socket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rhino_cmd(cmd_type, params=None):
    with socket.create_connection(("127.0.0.1", 1999), timeout=15) as s:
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
    # Delete old objects and import v2 cleanly
    rhino_cmd("run_command", {"command": "_SelAll _Delete", "echo": False})
    files = [
        ("TALON_v2::sole_heel", os.path.join(ROOT, "models", "talon_sole_v2_heel.stl")),
        ("TALON_v2::sole_front", os.path.join(ROOT, "models", "talon_sole_v2_front.stl")),
        ("TALON_v2::cage_pod", os.path.join(ROOT, "models", "talon_cage_pod_v2.stl")),
        ("TALON_v2::pod_lid", os.path.join(ROOT, "models", "talon_pod_lid_v2.stl")),
    ]
    for layer, path in files:
        rhino_cmd("get_or_set_current_layer", {"name": layer})
        res = rhino_cmd("run_command", {"command": f'-_Import "{path}" _Enter', "echo": False})
        print(f"Imported {os.path.basename(path)} -> {layer}: {res.get('status')}")
    rhino_cmd("run_command", {"command": "_Zoom _All _Extents", "echo": False})


if __name__ == "__main__":
    main()
