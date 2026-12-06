"""Flatten Bambu Studio presets for the command-line slicer (2026-12-05).

Why: the CLI does not resolve a preset's "inherits" chain when it is loaded from a file path, so jobs sliced with
--load-settings ran on generic defaults (machine G-code "G28", filament density 0, overhang speeds 0) and their times
were wrong (job 11: CLI 4h25m vs app 8h11m). This writes each preset with its whole chain merged (child wins), into
export/profiles_flat/{machine,process,filament}/, for --load-settings / --load-filaments.

Usage: python3 scripts/bambu_flatten.py "<preset name>" ...   (system BBL presets or our export/profiles/*)
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SYS = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
OURS = os.path.join(ROOT, "export", "profiles")
OUT = os.path.join(ROOT, "export", "profiles_flat")
KINDS = ("machine", "process", "filament")


def index():
    idx = {}
    for base in (SYS, OURS):
        for kind in KINDS:
            d = os.path.join(base, kind)
            if not os.path.isdir(d):
                continue
            for f in os.listdir(d):
                if f.endswith(".json"):
                    try:
                        j = json.load(open(os.path.join(d, f)))
                    except Exception:
                        continue
                    idx[(kind, j.get("name", f[:-5]))] = j
    return idx


def resolve(idx, kind, name, seen=()):
    j = idx.get((kind, name))
    if j is None:
        raise KeyError(f"{kind} preset not found: {name}")
    parent = j.get("inherits")
    base = resolve(idx, kind, parent, seen + (name,)) if parent and parent not in seen else {}
    out = dict(base); out.update(j)
    return out


def flatten(name, idx=None):
    idx = idx or index()
    kind = next(k for k in KINDS if (k, name) in idx)
    j = resolve(idx, kind, name)
    j.pop("inherits", None); j["from"] = "User"; j["name"] = name
    os.makedirs(os.path.join(OUT, kind), exist_ok=True)
    p = os.path.join(OUT, kind, name + ".json")
    json.dump(j, open(p, "w"), indent=1)
    return p


if __name__ == "__main__":
    idx = index()
    for n in sys.argv[1:]:
        print(flatten(n, idx))
