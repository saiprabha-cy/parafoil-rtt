# FreeCAD 1.0: builds all 5 parts and saves FCStd + STEP + STL for each into cad/output.
# In the FreeCAD Python console (View > Panels > Python console), ONE line:
#   ROOT=r"C:\path\to\parafoil_rtt"; exec(open(ROOT+r"\cad\01_make_all_cad.py").read())
import os, math
import FreeCAD as App
import Part, MeshPart

V = App.Vector
if "ROOT" not in globals():
    raise RuntimeError("Set ROOT to your parafoil_rtt folder first (see the top of this file).")
OUT = os.path.join(ROOT, "cad", "output")
os.makedirs(OUT, exist_ok=True)


def lug():
    """Riser lug, mm. Same as fem/lug_fem.py. Hole split in two halves so FEM can load the upper one."""
    plate = Part.makeBox(40, 60, 4, V(-20, -40, 0))
    upper = Part.makeCylinder(5, 4, V(0, 0, 0), V(0, 0, 1), 180)
    lower = Part.makeCylinder(5, 4, V(0, 0, 0), V(0, 0, 1), 180)
    lower.rotate(V(0, 0, 0), V(0, 0, 1), 180)
    return plate.cut(upper).cut(lower)


def enclosure_base():
    L, W, H, t = 124.0, 84.0, 40.0, 2.0
    box = Part.makeBox(L, W, H).cut(Part.makeBox(L - 2 * t, W - 2 * t, H - t, V(t, t, t)))
    for x in (16.0, L - 16.0):                      # 92 x 52 mm board hole pattern
        for y in (16.0, W - 16.0):
            box = box.fuse(Part.makeCylinder(4, 6, V(x, y, t)))
            box = box.cut(Part.makeCylinder(1.25, 6, V(x, y, t)))
    box = box.cut(Part.makeCylinder(6, t + 2, V(-1, W / 2, H / 2), V(1, 0, 0)))   # cable gland
    return box.removeSplitter()


def enclosure_lid():
    L, W, H, t = 124.0, 84.0, 40.0, 2.0
    top = Part.makeBox(L, W, t, V(0, 0, H))
    outer = Part.makeBox(L - 2 * t - 0.4, W - 2 * t - 0.4, 3, V(t + 0.2, t + 0.2, H - 3))
    inner = Part.makeBox(L - 4 * t - 0.4, W - 4 * t - 0.4, 3, V(2 * t + 0.2, 2 * t + 0.2, H - 3))
    return top.fuse(outer.cut(inner)).removeSplitter()


def entry_module():
    """Blunt entry module: 800 mm diameter, 600 mm nose radius, 500 mm long."""
    Rn, r_max, r_top, length = 600.0, 400.0, 200.0, 500.0
    half = math.asin(r_max / Rn)
    z_shoulder = Rn * (1 - math.cos(half))
    nose = V(0, 0, 0)
    mid = V(Rn * math.sin(half / 2), 0, Rn * (1 - math.cos(half / 2)))
    shoulder = V(r_max, 0, z_shoulder)
    edges = [Part.Arc(nose, mid, shoulder).toShape(),
             Part.makeLine(shoulder, V(r_top, 0, length)),
             Part.makeLine(V(r_top, 0, length), V(0, 0, length)),
             Part.makeLine(V(0, 0, length), nose)]
    face = Part.Face(Part.Wire(edges))
    return face.revolve(V(0, 0, 0), V(0, 0, 1), 360)


def canopy_wing():
    """Rigid stand-in for the parafoil: NACA 4415, chord 2220 mm, span 4500 mm."""
    c, m, p, t, n = 2220.0, 0.04, 0.4, 0.15, 60
    up, lo = [], []
    for i in range(n + 1):
        x = 0.5 * (1 - math.cos(math.pi * i / n))
        yt = 5 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
        if x < p:
            yc, th = m / p**2 * (2 * p * x - x * x), math.atan(2 * m / p**2 * (p - x))
        else:
            yc, th = m / (1 - p)**2 * (1 - 2 * p + 2 * p * x - x * x), math.atan(2 * m / (1 - p)**2 * (p - x))
        up.append(V(c * (x - yt * math.sin(th)), -2250, c * (yc + yt * math.cos(th))))
        lo.append(V(c * (x + yt * math.sin(th)), -2250, c * (yc - yt * math.cos(th))))
    pts = up + lo[::-1][1:-1]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(V(0, 4500, 0))


PARTS = [("riser_lug", "RiserLug", lug, 0.05),
         ("enclosure_base", "EnclosureBase", enclosure_base, 0.1),
         ("enclosure_lid", "EnclosureLid", enclosure_lid, 0.1),
         ("entry_module", "EntryModule", entry_module, 1.0),
         ("canopy_wing", "CanopyWing", canopy_wing, 1.0)]

for file_name, obj_name, builder, deflection in PARTS:
    shape = builder()
    doc = App.newDocument(obj_name)
    obj = doc.addObject("Part::Feature", obj_name)
    obj.Shape = shape
    doc.recompute()
    base = os.path.join(OUT, file_name)
    doc.saveAs(base + ".FCStd")
    shape.exportStep(base + ".step")
    MeshPart.meshFromShape(Shape=shape, LinearDeflection=deflection, AngularDeflection=0.3).write(base + ".stl")
    print("%-16s valid=%s  volume=%.0f mm^3" % (file_name, shape.isValid(), abs(shape.Volume)))
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.activeDocument().activeView().viewAxonometric()
        Gui.SendMsgToActiveView("ViewFit")
print("Saved FCStd, STEP and STL files in", OUT)
