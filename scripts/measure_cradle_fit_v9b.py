import os
import json, numpy as np, trimesh, manifold3d as mf
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
F=json.load(open(R+"models/talon_cage_pod_v9b_frame.json")); o=np.array(F["pod_org"]); t=F["tilt_rad"]; W=F["wall"]; H=F["cradle_h"]
ct,st=np.cos(t),np.sin(t)
M=np.array([[ct,0,-st,o[0]],[0,1,0,o[1]],[st,0,ct,o[2]]])
def man(tm): return mf.Manifold(mf.Mesh(vert_properties=np.asarray(tm.vertices,np.float32),tri_verts=np.asarray(tm.faces,np.uint32)))
cage=man(trimesh.load(R+"models/talon_cage_pod_v9b.stl"))
for name in ("talon_pod_tray_v9a.stl","talon_pod_tray_v9b.stl"):
    tr=man(trimesh.load(R+"models/"+name))
    for dz in (0.0,0.05,0.1,0.2):
        v=(cage ^ tr.translate([0,0,W+dz]).transform(M.tolist())).volume()
        print(f"{name} at floor+{dz}: overlap {v:.2f} mm3")
# board 47 x 35 x 8.5 on tray (1.6) -> lips
board=mf.Manifold.cube([47.0,35.0,8.5]).translate([-23.5,-17.5,W+1.6])
print("board vs cage overlap", round((cage ^ board.transform(M.tolist())).volume(),2), "mm3; board raised 0.2:", round((cage ^ board.translate([0,0,0.2]).transform(M.tolist())).volume(),2))
# lip reach: free half-gap at lz board top + 0.4, sampled along lx
c=trimesh.load(R+"models/talon_cage_pod_v9b.stl")
lzq=W+1.6+8.5+0.4
for lx in (-14,-10,-5,0,5,8,10,13):
    for side in (-1,1):
        p0=np.array([lx*ct - lzq*st + o[0], 0.0, lx*st + lzq*ct + o[2]])
        loc,_,_=c.ray.intersects_location([p0],[[0,side,0]])
        if len(loc): print(f"lx {lx:4} side {side:+d}: wall/lip face at |y| {np.abs(loc[:,1]).min():.2f}")
