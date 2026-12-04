# Sole base form v2a (outsole + midsole as one body, before split/pockets/cage). Runs INSIDE Rhino 8 (CPython).
# Frame: Rhino X = x heel->toe, Rhino Y = -z (lateral = -Y, right shoe), Rhino Z = y up. Floor at Z = 0.
# Reads params.json + references/v7j/insole_outline_s1.06.json. Re-runnable: clears its own layer first.
import json, math, os
import Rhino, scriptcontext as sc, rhinoscriptsyntax as rs
import Rhino.Geometry as G

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = json.load(open(os.path.join(ROOT, "params.json")))["shoe"]
O = json.load(open(os.path.join(ROOT, "references/v7j/insole_outline_s%g.json" % P["last_scale"])))
LAYER = "V2::sole::v2a"
tol = sc.doc.ModelAbsoluteTolerance

def layer(name, color):
    if not rs.IsLayer(name): rs.AddLayer(name, color)
    for o in rs.ObjectsByLayer(name) or []: rs.DeleteObject(o)
    return name

layer(LAYER, (230, 230, 225))
L = O["length"]; m = P["sole_margin_assumed"]; ball = P["ball_x"]
heel_t, fore_t = P["stack_heel"], P["stack_forefoot"]
spring, bevel = P["toe_spring_assumed"], P["heel_bevel_assumed"]
bevel_len, flat_until = P["heel_bevel_len_assumed"], P["heel_flat_until_assumed"]
x0, x1 = -m, L + m

def z_bot(x):
    if x < bevel_len: return bevel * ((bevel_len - x) / (bevel_len - x0)) ** 2
    if x > ball: return spring * ((x - ball) / (x1 - ball)) ** 2
    return 0.0

def z_top(x):
    if x <= flat_until: t = heel_t
    elif x >= ball: t = fore_t
    else:
        u = (x - flat_until) / (ball - flat_until); t = fore_t + (heel_t - fore_t) * 0.5 * (1 + math.cos(math.pi * u))
    return z_bot(x) + t

# plan outline: footbed outline offset outward by the margin
pts = [G.Point3d(x, y, 0) for x, y in O["points"]]
footbed = G.Curve.CreateInterpolatedCurve(pts + [pts[0]], 3, G.CurveKnotStyle.ChordPeriodic)
off = footbed.Offset(G.Plane.WorldXY, m, tol, G.CurveOffsetCornerStyle.Smooth)
plan = max(off, key=lambda c: G.AreaMassProperties.Compute(c).Area) if off else None
fb = footbed.Offset(G.Plane.WorldXY, -m, tol, G.CurveOffsetCornerStyle.Smooth)
if G.AreaMassProperties.Compute(plan).Area < G.AreaMassProperties.Compute(footbed).Area:  # offset went inward: flip
    plan = footbed.Offset(G.Plane.WorldXY, -m, tol, G.CurveOffsetCornerStyle.Smooth)[0]

# side profile (XZ plane), extended past both ends so the plan outline does the trimming
xs = [x0 - 10 + i * (x1 - x0 + 20) / 120.0 for i in range(121)]
top = [G.Point3d(x, 0, z_top(min(max(x, x0), x1))) for x in xs]
bot = [G.Point3d(x, 0, z_bot(min(max(x, x0), x1))) for x in reversed(xs)]
prof = G.Curve.CreateInterpolatedCurve(top, 3)
profb = G.Curve.CreateInterpolatedCurve(bot, 3)
side = G.Curve.JoinCurves([prof, G.LineCurve(top[-1], bot[0]), profb, G.LineCurve(bot[-1], top[0])])[0]

plan_solid = G.Extrusion.Create(plan.DuplicateCurve(), -80, True).ToBrep()     # Z 0..80 (direction check below)
bb = plan_solid.GetBoundingBox(True)
if bb.Max.Z <= 0.1:
    plan_solid.Transform(G.Transform.Translation(0, 0, 80))
side_ex = G.Surface.CreateExtrusion(side, G.Vector3d(0, 200, 0)).ToBrep().CapPlanarHoles(tol)
side_ex.Transform(G.Transform.Translation(0, -100, 0))
plan_solid.Transform(G.Transform.Translation(0, 0, -10))
for br in (plan_solid, side_ex):
    if br.SolidOrientation == G.BrepSolidOrientation.Inward: br.Flip()
res = G.Brep.CreateBooleanIntersection(plan_solid, side_ex, tol)
sole = max(res, key=lambda b: b.GetVolume())

# round the bottom and top perimeter edges (keep the brep if filleting fails, and say so)
note = "no fillet"
try:
    rb, rt = P["sole_edge_fillet_assumed"]
    zc = sole.GetBoundingBox(True).Center.Z
    idx, rad = [], []
    for e in sole.Edges:
        if e.Valence == G.EdgeAdjacency.Interior and len(e.AdjacentFaces()) == 2:
            mid = e.PointAt(e.Domain.Mid)
            idx.append(e.EdgeIndex); rad.append(rb if mid.Z < 12 else rt)
    from System.Collections.Generic import List
    from System import Int32, Double
    I = List[Int32](); R = List[Double]()
    for i, r in zip(idx, rad): I.Add(Int32(i)); R.Add(Double(float(r)))
    f = G.Brep.CreateFilletEdges(sole, I, R, R, G.BlendType.Fillet, G.RailType.RollingBall, tol)
    if f and len(f) == 1 and f[0].IsSolid: sole = f[0]; note = "filleted %d edges" % len(idx)
    else: note = "fillet failed, kept sharp"
except Exception as ex:
    note = "fillet error: %s" % ex

gid = sc.doc.Objects.AddBrep(sole); rs.ObjectLayer(gid, LAYER); rs.ObjectName(gid, "sole_v2a")
fid = sc.doc.Objects.AddCurve(footbed); rs.ObjectLayer(fid, LAYER); rs.ObjectName(fid, "footbed_outline")
sc.doc.Views.Redraw()
b = sole.GetBoundingBox(True)
print("sole_v2a solid=%s  bbox X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f  vol %.0f cm3  %s" % (
    sole.IsSolid, b.Min.X, b.Max.X, b.Min.Y, b.Max.Y, b.Min.Z, b.Max.Z, sole.GetVolume() / 1000, note))
for x in (0, 30, 60, 120, ball, 250, L):
    print("  X=%5.0f  bottom %.1f  top %.1f  thickness %.1f" % (x, z_bot(x), z_top(x), z_top(x) - z_bot(x)))
