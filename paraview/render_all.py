"""Renders the project's .vtk / .stl files to PNG with ParaView (pvbatch). No GUI clicks needed.
Linux:    xvfb-run -a pvbatch render_all.py <project folder> <output folder>
Windows:  "C:\\Program Files\\ParaView 5.xx\\bin\\pvbatch.exe" render_all.py <project folder> <output folder>
Needs stages.py (stages 1,2,4,5,6,8) to have been run, and optionally the CalculiX / FreeCAD outputs."""
import sys
from pathlib import Path
from paraview.simple import *

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
S = ROOT / "stages_output"


def load(path):
    path = Path(path)
    if not path.exists():
        print("SKIP (missing):", path); return None
    return STLReader(FileNames=[str(path)]) if path.suffix == ".stl" else LegacyVTKReader(FileNames=[str(path)])


def shot(name, items, direction=(1, -1.2, 0.8), up=(0, 0, 1), size=(1400, 1000), title=None, zscale=1.0):
    """items: list of dicts: src, color (array name or None), tube (radius), opacity, edges, range"""
    view = CreateView("RenderView"); view.ViewSize = list(size)
    try: view.UseColorPaletteForBackground = 0
    except Exception: pass
    view.Background = [1, 1, 1]
    view.OrientationAxesVisibility = 1; view.OrientationAxesLabelColor = [0, 0, 0]
    shown = 0
    for it in items:
        src = it["src"]
        if src is None:
            continue
        if it.get("zscale"):
            src = Transform(Input=src); src.Transform.Scale = [1, 1, it["zscale"]]
        if it.get("tube"):
            src = Tube(Input=src); src.Radius = it["tube"]
        d = Show(src, view)
        d.Opacity = it.get("opacity", 1.0)
        if it.get("color"):
            ColorBy(d, (it.get("assoc", "POINTS"), it["color"]))
            lut = GetColorTransferFunction(it["color"])
            lut.ApplyPreset(it.get("preset", "Turbo"), True)
            if it.get("range"):
                lut.RescaleTransferFunction(*it["range"])
            else:
                d.RescaleTransferFunctionToDataRange(True, False)
            d.SetScalarBarVisibility(view, True)
            bar = GetScalarBar(lut, view); bar.TitleColor = [0, 0, 0]; bar.LabelColor = [0, 0, 0]
            bar.Title = it.get("label", it["color"]); bar.ComponentTitle = ""
        else:
            d.ColorArrayName = ['POINTS', '']; d.AmbientColor = d.DiffuseColor = it.get("solid", [0.55, 0.65, 0.8])
        if it.get("edges"):
            d.SetRepresentationType("Surface With Edges"); d.EdgeColor = [0.2, 0.2, 0.2]
        shown += 1
    if not shown:
        print("SKIP shot (nothing loaded):", name); return
    if title:
        t = Text(Text=title); td = Show(t, view); td.Color = [0, 0, 0]; td.FontSize = 20; td.WindowLocation = "Upper Center"
    view.ResetCamera(True)
    cam = GetActiveCamera()
    fx, fy, fz = cam.GetFocalPoint(); px, py, pz = cam.GetPosition()
    dist = ((px - fx) ** 2 + (py - fy) ** 2 + (pz - fz) ** 2) ** 0.5
    n = sum(c * c for c in direction) ** 0.5
    cam.SetPosition(fx + dist * direction[0] / n, fy + dist * direction[1] / n, fz + dist * direction[2] / n)
    cam.SetViewUp(*up); view.ResetCamera(True)
    Render(view); SaveScreenshot(str(OUT / (name + ".png")), view, ImageResolution=list(size))
    print("wrote", OUT / (name + ".png"))
    for s in list(GetSources().values()):
        Delete(s)
    Delete(view)


# Stage 1: orbit
shot("stage1_orbit", [dict(src=load(S / "stage1/earth.vtk"), opacity=0.3, solid=[0.35, 0.55, 0.85]),
                      dict(src=load(S / "stage1/circular_orbit.vtk"), tube=22, solid=[0.1, 0.5, 0.1]),
                      dict(src=load(S / "stage1/deorbit_path.vtk"), tube=22, color="altitude_km", label="altitude (km)")],
     direction=(0, 0, 1), up=(0, 1, 0), title="Stage 1: 400 km orbit and deorbit path")
# Stage 2: entry
shot("stage2_entry", [dict(src=load(S / "stage2/entry_path.vtk"), tube=4, zscale=6, color="decel_g", label="deceleration (g)")],
     direction=(0, -1, 0), up=(0, 0, 1), size=(1500, 700), title="Stage 2: ballistic entry (altitude exaggerated 6x)")
shot("stage2_entry_heating", [dict(src=load(S / "stage2/entry_path.vtk"), tube=4, zscale=6, color="heat_Wcm2", label="heat flux (W/cm2)")],
     direction=(0, -1, 0), up=(0, 0, 1), size=(1500, 700), title="Stage 2: stagnation heat flux along the entry")
# Stage 4: airfoil flow
shot("stage4_airfoil_cp", [dict(src=load(S / "stage4/airfoil_flow_4deg.vtk"), color="Cp", label="Cp", preset="Cool to Warm", range=(-2, 1))],
     direction=(0, 0, 1), up=(0, 1, 0), title="Stage 4: NACA 4415, 4 deg, inviscid panel-method flow")
# Stage 5: lug stress, own solver and CalculiX
shot("stage5_lug_own_solver", [dict(src=load(S / "stage5/lug_stress.vtk"), color="von_mises_MPa", assoc="CELLS", label="von Mises (MPa)", edges=True)],
     direction=(0, 0, 1), up=(0, 1, 0), size=(900, 1100), title="Stage 5: riser lug, own FE solver")
shot("stage5_lug_calculix", [dict(src=load(ROOT / "run_outputs/calculix/lug_ccx.vtk"), color="von_mises_MPa", label="von Mises (MPa)", edges=True)],
     direction=(0, 0, 1), up=(0, 1, 0), size=(900, 1100), title="Stage 5: riser lug, CalculiX")
# Stage 6: capsule
shot("stage6_capsule_pressure", [dict(src=load(S / "stage6/capsule_pressure.vtk"), color="Cp_newtonian", assoc="CELLS", label="Cp (Newtonian)")],
     direction=(1, -1, -0.6), up=(0, 0, 1), title="Stage 6: modified Newtonian pressure on the entry module (flow from -z)")
# Stage 8: flight
shot("stage8_flight_path", [dict(src=load(S / "stage8/flight_path.vtk"), tube=2.5, color="phase", label="phase 0 homing 1 loiter 2 final", preset="Viridis (matplotlib)"),
                            dict(src=load(S / "stage8/target_100m.vtk"), tube=2.5, solid=[0.85, 0.1, 0.1])],
     direction=(0.3, -1, 0.7), up=(0, 0, 1), title="Stage 8: one guided flight (red ring = 100 m requirement)")
# Stage 9: FreeCAD parts (STL exported by FreeCAD)
cad = ROOT / "cad/output"
for part, tit in [("riser_lug", "riser lug"), ("enclosure_base", "avionics box base"), ("enclosure_lid", "avionics box lid"),
                  ("entry_module", "entry module"), ("canopy_wing", "canopy wing (rigid stand-in)")]:
    shot("cad_" + part, [dict(src=load(cad / (part + ".stl")), edges=False, solid=[0.62, 0.7, 0.82])],
         direction=(1, -1.3, 0.9), up=(0, 0, 1), size=(1100, 800), title="FreeCAD part (STL): " + tit)
# FreeCAD FEM result exported from FreeCAD (CalculiX run inside FreeCAD)
fem = ROOT / "run_outputs/freecad_fem/lug_fem_result.vtk"   # made by fem/vtu_to_vtk.py from FreeCAD's .vtu
if fem.exists():
    r = LegacyVTKReader(FileNames=[str(fem)])
    c = Calculator(Input=r); c.ResultArrayName = "von_Mises_MPa"; c.Function = "von_Mises_Stress/1e6"
    shot("freecad_fem_von_mises", [dict(src=c, color="von_Mises_MPa", label="von Mises (MPa)", edges=False)],
         direction=(0, 0, 1), up=(0, 1, 0), size=(1000, 1100), title="FreeCAD FEM (CalculiX inside FreeCAD): von Mises")
    c2 = Calculator(Input=LegacyVTKReader(FileNames=[str(fem)])); c2.ResultArrayName = "disp_mm"; c2.Function = "Displacement_Magnitude*1000"
    shot("freecad_fem_displacement", [dict(src=c2, color="disp_mm", label="displacement (mm)", edges=False)],
         direction=(0, 0, 1), up=(0, 1, 0), size=(1000, 1100), title="FreeCAD FEM (CalculiX inside FreeCAD): displacement")
# OpenVSP geometry written by OpenVSP
shot("openvsp_canopy", [dict(src=load(ROOT / "run_outputs/openvsp/canopy_openvsp.stl"), edges=True, solid=[0.62, 0.7, 0.82])],
     direction=(1, -1.3, 0.9), up=(0, 0, 1), size=(1200, 800), title="OpenVSP canopy wing (STL exported by OpenVSP)")
