"""Import TALON 3D v1 meshes into the open Rhino 8 session via RhinoMCP (127.0.0.1:1999)."""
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
    ctx = rhino_cmd("get_context")
    print("Rhino context:", json.dumps(ctx, indent=2)[:400])

    files = [
        ("TALON_v1::sole_heel", os.path.join(ROOT, "models", "talon_sole_v1_heel.stl")),
        ("TALON_v1::sole_front", os.path.join(ROOT, "models", "talon_sole_v1_front.stl")),
        ("TALON_v1::cage_pod", os.path.join(ROOT, "models", "talon_cage_pod_v1.stl")),
        ("TALON_v1::pod_lid", os.path.join(ROOT, "models", "talon_pod_lid_v1.stl")),
    ]
    for layer, path in files:
        res_layer = rhino_cmd("get_or_set_current_layer", {"name": layer})
        # Use Rhino's -_Import command (non-interactive)
        cmd = f'-_Import "{path}" _Enter'
        res = rhino_cmd("run_command", {"command": cmd, "echo": False})
        print(f"Imported {os.path.basename(path)} -> {layer}: {res.get('status')}")

    rhino_cmd("run_command", {"command": "_Zoom _All _Extents", "echo": False})


if __name__ == "__main__":
    main()
