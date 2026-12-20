# FreeCAD 1.0: FEM of the lug with the bundled Gmsh + CalculiX. Run 01_make_all_cad.py first.
# Console, ONE line:
#   ROOT=r"C:\path\to\parafoil_rtt"; exec(open(ROOT+r"\cad\02_fem_lug.py").read())
# If any line fails, use the GUI steps in docs/RUN_9_STAGES.md (stage 5).
import os
import FreeCAD as App
import ObjectsFem
from femmesh.gmshtools import GmshTools
from femtools import ccxtools

doc = App.openDocument(os.path.join(ROOT, "cad", "output", "riser_lug.FCStd"))
App.setActiveDocument(doc.Name)
if doc.getObject("Analysis"):
    raise RuntimeError("This file already has an analysis. Close it and run 01_make_all_cad.py again.")
lug = doc.getObject("RiserLug")
faces = lug.Shape.Faces

def face_where(test):
    return ["Face%d" % (i + 1) for i, f in enumerate(faces) if test(f)]

fixed_faces = face_where(lambda f: abs(f.CenterOfMass.y + 40) < 1e-6)
end_face = face_where(lambda f: abs(f.CenterOfMass.y - 20) < 1e-6)
load_faces = face_where(lambda f: f.Surface.__class__.__name__ == "Cylinder" and f.CenterOfMass.y > 0)
assert len(fixed_faces) == 1 and len(end_face) == 1 and load_faces, "faces not found"

analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiX")
analysis.addObject(solver)

mat = ObjectsFem.makeMaterialSolid(doc, "Al7075T6")
m = mat.Material
m.update({"Name": "Al7075-T6", "YoungsModulus": "71700 MPa", "PoissonRatio": "0.33", "Density": "2810 kg/m^3"})
mat.Material = m
analysis.addObject(mat)

fix = ObjectsFem.makeConstraintFixed(doc, "Fixed")
fix.References = [(lug, f) for f in fixed_faces]
analysis.addObject(fix)

force = ObjectsFem.makeConstraintForce(doc, "PinLoad")
force.References = [(lug, f) for f in load_faces]
force.Force = "3924 N"
force.Direction = (lug, end_face)
doc.recompute()
if force.DirectionVector.y < 0:
    force.Reversed = not force.Reversed
    doc.recompute()
print("load direction (want 0,1,0):", force.DirectionVector)
analysis.addObject(force)

mesh = ObjectsFem.makeMeshGmsh(doc, "Mesh")
if hasattr(mesh, "Shape"):
    mesh.Shape = lug
else:
    mesh.Part = lug
mesh.CharacteristicLengthMax = "1.5 mm"     # repeat with 2.5 and 1.0 for a mesh study
analysis.addObject(mesh)
doc.recompute()
err = GmshTools(mesh).create_mesh()
print("gmsh:", err if err else "ok")

fea = ccxtools.FemToolsCcx(analysis, solver)
fea.update_objects()
fea.setup_working_dir()
fea.setup_ccx()
message = fea.check_prerequisites()
if message:
    print("Cannot solve:", message)
else:
    fea.purge_results()
    fea.write_inp_file()
    fea.ccx_run()
    fea.load_results()
    res = [o for o in doc.Objects if o.isDerivedFrom("Fem::FemResultObject")][-1]
    print("max von Mises MPa:", round(max(res.vonMises), 1))
    print("max displacement mm:", round(max(res.DisplacementLengths), 4))
    doc.saveAs(os.path.join(ROOT, "cad", "output", "lug_fem.FCStd"))
    print("saved lug_fem.FCStd")
