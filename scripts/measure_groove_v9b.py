import os
# Measure the M1 groove on the exported cage mesh: perpendicular sections along the groove path.
import pickle, numpy as np, trimesh, manifold3d as mf
from shapely import contains_xy
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
m=trimesh.load(R+"models/talon_cage_pod_v9b.stl")
W=mf.Manifold(mf.Mesh(vert_properties=np.asarray(m.vertices,np.float32),tri_verts=np.asarray(m.faces,np.uint32)))
G=LineString(np.array(pickle.load(open(R+"models/frames/talon_cage_v9b_frame_b.pkl","rb"))["groove"]))
def poly(cs):
    ps=[Polygon(c) for c in cs.to_polygons() if len(c)>2]
    out=None
    for p in ps:
        p=p.buffer(0)
        out=p if out is None else out.symmetric_difference(p)
    return out
U=np.arange(-8,8.001,0.05); Y=np.arange(5,70,0.05)
uu,yy=np.meshgrid(U,Y,indexing="ij")
print("   s      x      z | outer y | mouth mm | lip t mm | chan area mm2 | chan w max | depth")
for s in np.arange(0,G.length+0.01,G.length/24):
    p=G.interpolate(s); q=G.interpolate(min(s+0.5,G.length)); p0=G.interpolate(max(s-0.5,0))
    t=np.array([q.x-p0.x,q.y-p0.y]); t/=np.linalg.norm(t); n=np.array([-t[1],t[0]])
    A=np.array([[n[0],0,n[1],-(n[0]*p.x+n[1]*p.y)],[0,1,0,0],[t[0],0,t[1],-(t[0]*p.x+t[1]*p.y)]])
    g=poly(W.transform(A.tolist()).slice(0.0))
    if g is None or g.is_empty: print(f"{s:5.1f} {p.x:6.1f} {p.y:6.1f} | empty"); continue
    occ=contains_xy(g,uu,yy)                     # [u, y]
    band=np.abs(U)<6
    cols=occ[band]
    if not cols.any(): print(f"{s:5.1f} {p.x:6.1f} {p.y:6.1f} | no solid"); continue
    ytop=Y[np.where(cols.any(axis=0))[0].max()]
    # free width around u=0 per y row
    i0=np.argmin(np.abs(U))
    w=np.zeros(len(Y))
    for j in range(len(Y)):
        if occ[i0,j]: continue
        row=occ[:,j]; l=i0
        while l>0 and not row[l-1]: l-=1
        r=i0
        while r<len(U)-1 and not row[r+1]: r+=1
        w[j]=(r-l+1)*0.05 if (l>0 and r<len(U)-1) else 99   # 99 = open to the side
    # channel: rows below ytop where u=0 is free and bounded on both sides
    js=[j for j in range(len(Y)) if Y[j]<=ytop and w[j]>0]
    if not js: print(f"{s:5.1f} {p.x:6.1f} {p.y:6.1f} | {ytop:5.1f} | solid at centre (no channel)"); continue
    jtop=max(js)
    top_rows=[j for j in js if Y[j]>ytop-2.5]
    mouth=min(w[j] for j in top_rows) if top_rows else float('nan')
    # rows of the pocket (below the narrowest mouth row), contiguous downward
    jm=min(top_rows,key=lambda j:w[j]) if top_rows else jtop
    area=0;wmax=0;jj=jm-1
    while jj>=0 and w[jj]>0 and w[jj]<99:
        area+=w[jj]*0.05; wmax=max(wmax,w[jj]); jj-=1
    depth=ytop-Y[jj+1] if jj+1<len(Y) else 0
    lip=sum(1 for j in top_rows if w[j]<=mouth+0.3)*0.05
    print(f"{s:5.1f} {p.x:6.1f} {p.y:6.1f} | {ytop:6.1f} | {mouth:6.2f} | {lip:5.2f} | {area:6.1f} | {wmax:5.2f} | {depth:5.2f}")
