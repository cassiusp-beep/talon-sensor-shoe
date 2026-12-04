"""v9 last: the INSIDE of Veruzka's v7j shoe, scaled like the insole (params.json shoe.last_scale).

Decision 2026-12-03 (Cassius): the v9 upper is shaped on the v7j interior (printed, known to fit), not on
the synthetic superellipse last of v7. Only the interior surface is used; none of v7j's outer form.

Reads (read-only): TUIFab/Hi3D_bubble_shoe_v7j_original_strap_slots_PRINT.3mf, TUIFab/Custom_insole_R_4mm_v7c_lower_heel.3mf
Writes: references/v7j/last_interior_s<scale>.npz, references/v7j/last_interior_s<scale>_sections.png

Frame: same as prep_last.py. Veruzka x heel->toe, y up, z lateral(+) -> Rhino X = x, Y = -z, Z = y, scaled by
last_scale, then moved so the scaled insole's heel back is X = 0, its width is centred on Y = 0, its lowest point Z = 0.
So these tables line up with references/v7j/insole_outline_s<scale>.json used by the builders.

Method: the v7j mesh (2.2 M faces, ~400 x 2 mm holes, not watertight) is sampled into a VOX mm occupancy grid,
dilated once to close the perforations, then scanned outward from inside the cavity:
  ins_top[x]           insole top on the centreline (footbed height in the v7j frame)
  y_lat/y_med[x, h]    inner side walls at height h above the footbed (h = 0..H_MAX)
  roof[x, y]           inner roof height above the footbed (NaN where v7j is open: throat/collar)
  x_back/x_front[y, h] inner heel back / toe front
Wall positions are corrected by the dilation (+VOX) and median-filtered; misses are NaN.
Run: python3 scripts/prep_last_v7j_interior.py
"""
import json, os, time
import numpy as np
import trimesh
from scipy import ndimage

T0 = time.time()
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = json.load(open(os.path.join(ROOT, "params.json")))["shoe"]["last_scale"]
OUT = os.path.join(ROOT, "references", "v7j")
VOX, H_MAX, MISS = 0.75, 90.0, 75.0          # voxel mm, tallest height scanned, max wall distance accepted


def to_rhino(m):
    v = m.vertices * s
    return np.c_[v[:, 0], -v[:, 2], v[:, 1]]


ins = trimesh.load(os.path.join(ROOT, "TUIFab", "Custom_insole_R_4mm_v7c_lower_heel.3mf")).to_geometry()
shoe = trimesh.load(os.path.join(ROOT, "TUIFab", "Hi3D_bubble_shoe_v7j_original_strap_slots_PRINT.3mf")).to_geometry()
vi = to_rhino(ins)
off = np.array([vi[:, 0].min(), (vi[:, 1].max() + vi[:, 1].min()) / 2, vi[:, 2].min()])  # same as prep_last.py
INS = trimesh.Trimesh(vi - off, ins.faces, process=False)
SHOE = trimesh.Trimesh(to_rhino(shoe) - off, shoe.faces, process=False)
print(f"loaded: shoe {len(SHOE.faces)} faces, bounds {np.round(SHOE.bounds, 1).tolist()} ({time.time() - T0:.1f}s)")

lo = SHOE.bounds[0] - 3 * VOX
shape = np.ceil((SHOE.bounds[1] + 3 * VOX - lo) / VOX).astype(int)


def occupancy(mesh, n):
    pts, _ = trimesh.sample.sample_surface(mesh, n, seed=7)
    pts = np.vstack([pts, mesh.vertices])
    idx = np.floor((pts - lo) / VOX).astype(int)
    keep = np.all((idx >= 0) & (idx < shape), axis=1)
    g = np.zeros(shape, bool)
    g[tuple(idx[keep].T)] = True
    return g


occ = ndimage.binary_dilation(occupancy(SHOE, 8_000_000), iterations=1)
ins_occ = occupancy(INS, 1_500_000)
print(f"voxelised {shape.tolist()} at {VOX} mm ({time.time() - T0:.1f}s)")


def ix(v, a):
    return int(np.clip(round((v - lo[a]) / VOX), 0, shape[a] - 1))


L = INS.bounds[1, 0]
XS = np.arange(0.0, np.ceil(L) + 1, 1.0)
YS = np.arange(-60.0, 61.0, 1.0)
HS = np.arange(0.0, H_MAX + 1, 1.0)
yc_of = {}

# footbed: insole top along the insole's centre line
ins_top = np.full(len(XS), np.nan)
for i, x in enumerate(XS):
    col = ins_occ[ix(x, 0)]
    ys_any = np.where(col.any(axis=1))[0]
    if len(ys_any) == 0:
        continue
    yc = lo[1] + VOX * 0.5 * (ys_any.min() + ys_any.max())
    yc_of[i] = yc
    j0, j1 = ix(yc - 8, 1), ix(yc + 8, 1)
    tops = [np.where(col[j])[0].max() for j in range(j0, j1 + 1) if col[j].any()]
    if tops:
        ins_top[i] = lo[2] + VOX * np.median(tops)
good = ~np.isnan(ins_top)
ins_top = np.interp(XS, XS[good], ins_top[good])
yc_arr = np.interp(XS, [XS[k] for k in yc_of], [yc_of[k] for k in yc_of])


def scan(line, start, step):
    """index distance from start to first occupied cell going in direction step (+1/-1); None on miss"""
    seg = line[start::step] if step > 0 else line[start::-1]
    hit = np.argmax(seg)
    return None if not seg[hit] else hit


y_lat = np.full((len(XS), len(HS)), np.nan)
y_med = np.full((len(XS), len(HS)), np.nan)
for i, x in enumerate(XS):
    a = ix(x, 0)
    for k, h in enumerate(HS):
        c = ix(ins_top[i] + 1.0 + h, 2)
        row = occ[a, :, c]
        j = ix(yc_arr[i], 1)
        if row[j]:
            continue
        dm, dp = scan(row, j, -1), scan(row, j, +1)
        if dm is not None and dm * VOX < MISS:
            y_lat[i, k] = yc_arr[i] - (dm - 1) * VOX
        if dp is not None and dp * VOX < MISS:
            y_med[i, k] = yc_arr[i] + (dp - 1) * VOX

roof = np.full((len(XS), len(YS)), np.nan)
for i, x in enumerate(XS):
    a = ix(x, 0)
    c0 = ix(ins_top[i] + 3.0, 2)
    for j, y in enumerate(YS):
        col = occ[a, ix(y, 1), :]
        d = scan(col, c0, +1)
        if d is not None and d * VOX < 110:
            roof[i, j] = ins_top[i] + 3.0 + (d - 1) * VOX - ins_top[i]

x_back = np.full((len(YS), len(HS)), np.nan)
x_front = np.full((len(YS), len(HS)), np.nan)
for j, y in enumerate(YS):
    b = ix(y, 1)
    for k, h in enumerate(HS):
        for (x0, step, arr) in ((60.0, -1, x_back), (L - 60.0, +1, x_front)):
            i0 = int(np.argmin(abs(XS - x0)))
            c = ix(ins_top[i0] + 1.0 + h, 2)
            line = occ[:, b, c]
            a0 = ix(x0, 0)
            if line[a0]:
                continue
            d = scan(line, a0, step)
            if d is not None and d * VOX < 90:
                arr[j, k] = x0 + step * (d - 1) * VOX


def clean(a, size=5):
    """median filter that ignores NaN (perforation leaks / misses), then drops spikes"""
    pad = np.pad(a, size // 2, mode="edge")
    win = np.lib.stride_tricks.sliding_window_view(pad, (size, size))
    med = np.nanmedian(win.reshape(*a.shape, -1), axis=-1)
    out = np.where(np.isnan(a) | (np.abs(a - med) > 3.0), med, a)
    return out


import warnings
warnings.simplefilter("ignore", RuntimeWarning)
y_lat, y_med, roof, x_back, x_front = (clean(v) for v in (y_lat, y_med, roof, x_back, x_front))

np.savez_compressed(os.path.join(OUT, f"last_interior_s{s:g}.npz"), XS=XS, YS=YS, HS=HS, ins_top=ins_top, yc=yc_arr,
                    y_lat=y_lat, y_med=y_med, roof=roof, x_back=x_back, x_front=x_front, vox=VOX, scale=s)


def pct(a):
    return f"{100 * np.mean(~np.isnan(a)):.0f}%"


print(f"coverage: y_lat {pct(y_lat)} y_med {pct(y_med)} roof {pct(roof)} x_back {pct(x_back)} x_front {pct(x_front)}")
for x in (20, 60, 100, 140, 180, 220, 250):
    i = int(np.argmin(abs(XS - x)))
    w = [f"h{h}:{(y_med[i, h] - y_lat[i, h]):.0f}" if not np.isnan(y_med[i, h] - y_lat[i, h]) else f"h{h}:-" for h in (5, 20, 35, 50)]
    jc = int(np.argmin(abs(YS - yc_arr[i])))
    print(f"x {x:>3}: footbed z {ins_top[i]:5.1f}  inner width {' '.join(w)}  roof above footbed {roof[i, jc]:.0f}")
print(f"heel back at centre h=10: x={x_back[60, 10]:.1f}; toe front at centre h=10: x={x_front[60, 10]:.1f} ({time.time() - T0:.1f}s)")

# diagnostic sections (side view of roof on the centreline + plan widths at h=10 and h=30)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(2, 1, figsize=(12, 8))
jc = [int(np.argmin(abs(YS - y))) for y in yc_arr]
ax[0].plot(XS, ins_top, "k-", label="footbed (insole top)")
ax[0].plot(XS, ins_top + roof[np.arange(len(XS)), jc], "r-", label="inner roof (centre line)")
ax[0].plot(x_back[60], ins_top[0] + HS, "b-", label="heel back")
ax[0].set_aspect("equal"); ax[0].legend(); ax[0].set_title(f"v7j interior x{s:g}, side (centre line)")
for h, c in ((10, "g"), (30, "m")):
    ax[1].plot(XS, y_lat[:, h], c + "-", label=f"walls at h={h}")
    ax[1].plot(XS, y_med[:, h], c + "-")
ax[1].set_aspect("equal"); ax[1].legend(); ax[1].set_title("plan: inner walls (lateral = -Y)")
fig.tight_layout(); fig.savefig(os.path.join(OUT, f"last_interior_s{s:g}_sections.png"), dpi=110)
print("wrote", os.path.join(OUT, f"last_interior_s{s:g}.npz"))
