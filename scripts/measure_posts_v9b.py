import os
# Measure posts on the mesh: for each expected post, ray along its axis from outside inward; report head face, bare post length.
import json, numpy as np, trimesh
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
c=trimesh.load(R+"models/talon_cage_pod_v9b.stl")
F=json.load(open(R+"models/talon_cage_pod_v9b_frame.json")); o=np.array(F["pod_org"]); t=F["tilt_rad"]; ct,st=np.cos(t),np.sin(t)
def w(lx,ly,lz): return np.array([o[0]+lx*ct-lz*st, ly, o[2]+lx*st+lz*ct])
def probe(p_out, d, label):
    # ray from p_out along d into the part: hits give surfaces; report first two hits (head outer face, head inner face...)
    loc,_,_=c.ray.intersects_location([p_out],[d]); 
    if not len(loc): print(label,"no hit"); return
    dist=np.sort(np.linalg.norm(loc-p_out,axis=1)); print(label, "surface hits along axis (mm from start):", np.round(dist[:6],2).tolist())
for lx,side,name in ((-2,-1,"strap lat"),(-2,1,"strap med"),(-27,-1,"USB tie")):
    p=w(lx,side*45,4.5); probe(p,[0,-side,0],name+" axis (centre, lz 4.5)")
    p=w(lx,side*45,4.5+2.4); probe(p,[0,-side,0],name+" just above post (lz 6.9)")
# tie posts: along groove, outward +y at z 80 and 98
import pickle
from shapely.geometry import LineString
G=np.array(pickle.load(open(R+"models/frames/talon_cage_v9b_frame_b.pkl","rb"))["groove"]); o_=np.argsort(G[:,1])
for tz in (80.0,98.0):
    gx=float(np.interp(tz,G[o_,1],G[o_,0]))
    probe(np.array([gx,70.0,tz]),[0,-1,0],f"tie post z{tz} x{gx:.1f} axis")
    probe(np.array([gx,70.0,tz+2.4]),[0,-1,0],f"tie post z{tz} beside (z+2.4)")
