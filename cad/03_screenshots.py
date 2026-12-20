# FreeCAD 1.0 GUI macro: saves a picture of every part and of the FEM result. Run INSIDE the FreeCAD window:
#   ROOT=r"C:\path\to\parafoil_rtt"; exec(open(ROOT+r"\cad\03_screenshots.py").read())
# Needs cad/output/*.FCStd from 01_make_all_cad.py and lug_fem.FCStd from 02_fem_lug.py.
import os
import FreeCAD as App
import FreeCADGui as Gui

if "ROOT" not in globals():
    ROOT = os.environ["PARAFOIL_ROOT"]
CAD = os.path.join(ROOT, "cad", "output")
OUT = os.path.join(ROOT, "run_outputs", "freecad")
os.makedirs(OUT, exist_ok=True)


def snap(doc, name, size=(1100, 800)):
    Gui.ActiveDocument = Gui.getDocument(doc.Name)
    view = Gui.getDocument(doc.Name).activeView()
    view.viewAxonometric()
    Gui.SendMsgToActiveView("ViewFit")
    path = os.path.join(OUT, name + ".png")
    view.saveImage(path, size[0], size[1], "White")
    print("wrote", path, flush=True)


for part in ("riser_lug", "enclosure_base", "enclosure_lid", "entry_module", "canopy_wing"):
    doc = App.openDocument(os.path.join(CAD, part + ".FCStd"))
    for o in doc.Objects:  # files made headless carry no GUI visibility
        if o.ViewObject is not None and hasattr(o, "Shape") and not o.Shape.isNull():
            o.ViewObject.Visibility = True
            o.ViewObject.DisplayMode = "Flat Lines"
            o.ViewObject.ShapeColor = (0.55, 0.65, 0.85)
    snap(doc, "freecad_" + part)
    App.closeDocument(doc.Name)

fem = os.path.join(CAD, "lug_fem.FCStd")
if os.path.exists(fem):
    doc = App.openDocument(fem)
    res = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")][-1]
    for o in doc.Objects:
        if o.ViewObject is not None:
            o.ViewObject.Visibility = False
    pipe = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemPostPipeline")][0]
    try:
        pipe.load(res)
        doc.recompute()
    except Exception as e:
        open(os.path.join(ROOT, "run_outputs", "freecad", "_err.txt"), "w").write(repr(e))
    pipe.ViewObject.Visibility = True
    fields = pipe.ViewObject.getEnumerationsOfProperty("Field")
    open(os.path.join(ROOT,"run_outputs","freecad","_modes.txt"),"w").write(repr(fields)+repr(pipe.ViewObject.PropertiesList))
    for tag, wanted in (("von_mises", "von mises"), ("displacement", "displacement")):
        key = next((f for f in fields if wanted in f.lower() and "vector" not in f.lower()), None) \
            or next((f for f in fields if wanted in f.lower()), None)
        if key:
            pipe.ViewObject.Field = key
            if tag == "displacement":
                try: pipe.ViewObject.VectorMode = "Magnitude"
                except Exception: pass
            doc.recompute()
            snap(doc, "freecad_fem_" + tag, (1200, 900))
    vo = res.ViewObject
    pipe.ViewObject.Visibility = False
    # the mesh itself
    mesh = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemMeshObject")][0]
    vo.Visibility = False
    mesh.ViewObject.Visibility = True
    mesh.ViewObject.DisplayMode = "Faces, Wireframe & Nodes" if "Faces, Wireframe & Nodes" in mesh.ViewObject.getEnumerationsOfProperty("DisplayMode") else mesh.ViewObject.DisplayMode
    snap(doc, "freecad_fem_mesh", (1200, 900))
    try:
        from feminout import importVTKResults as ivr
        ivr.export([res], os.path.join(ROOT, "run_outputs", "freecad_fem", "lug_fem_result.vtu"))
        print("exported vtu")
    except Exception as e:
        print("vtu export failed:", e)
if App.GuiUp and "PARAFOIL_ROOT" in os.environ:
    os._exit(0)
