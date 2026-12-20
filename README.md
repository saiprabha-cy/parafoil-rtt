# Return-to-Target: GNC and avionics for guided parafoil recovery of an orbital payload module
Independent software-in-the-loop study. Not affiliated with or using data from any company.

Start with docs/RUN_9_STAGES.md. Every picture below is a screenshot or render written by the tool named under it, from files in this zip. None was drawn by hand.

## Quick start (Windows, Linux or macOS)
    pip install -r requirements.txt
    python stages.py all             # runs all nine stages, writes stages_output/
    python run_all.py --quick        # 1 minute Monte Carlo check
    cd flight_sw && make test        # C state-machine tests (gcc; -lm is linked)

## What was really run (build workspace, 20 Dec 2026) and what was not
| Part | Tool and version | Status | Files |
|---|---|---|---|
| Nine-stage runner, simulator, EKF, Monte Carlo | Python | RUN | stages_output/, results/ |
| C state machine and tests | gcc, also tested with -m32 | RUN, passes | flight_sw/ |
| CAD: lug, box base, lid, entry module, canopy wing | FreeCAD 1.0.0 (freecadcmd) | RUN, all 5 solids valid | cad/output/*.FCStd, *.step, *.stl |
| FreeCAD GUI screenshots | FreeCAD 1.0.0 GUI | RUN | run_outputs/freecad/ |
| FEM inside FreeCAD (Gmsh + CalculiX) | FreeCAD 1.0.0 | RUN, 129.4 MPa, 0.0277 mm | cad/output/lug_fem.FCStd, run_outputs/freecad_fem/ |
| CalculiX on the generated hexahedral deck | CalculiX 2.21 | RUN, 152.2 MPa, 0.0297 mm | run_outputs/calculix/ |
| Own FE solver (same deck) | Python | RUN, 153.4 MPa, 0.0297 mm | stages_output/stage5/ |
| ParaView renders | ParaView 5.11.2 pvbatch | RUN, 16 images | run_outputs/paraview/ |
| Wing geometry, STL, VSPAERO sweep | OpenVSP, built from source (VSPAERO 7.2.2) | RUN | run_outputs/openvsp/, openvsp/ |
| Avionics schematic and netlist | KiCad 7.0.11 | RUN: exports and netlist OK. ERC NOT run (kicad-cli 7 has no ERC; run it in the app) | avionics/kicad/, run_outputs/kicad/ |
| OpenFOAM mesh | blockMesh-style files | Generated only. Solver NOT RUN: no CFD results exist | cfd/ |
| GMAT, RocketCEA / CEARUN, OpenRocket | | NOT RUN here (scripts and steps only) | gmat/, propulsion/, openrocket/ |
| The FreeCAD macros on your Windows PC | | Not tested on Windows; they ran on Linux FreeCAD 1.0.0 | cad/ |

Do not claim a tool on your resume until you have run it yourself on your own machine.

## Results

### FreeCAD parts (FreeCAD GUI screenshots)
| | | |
|---|---|---|
| ![](run_outputs/freecad/freecad_riser_lug.png) | ![](run_outputs/freecad/freecad_enclosure_base.png) | ![](run_outputs/freecad/freecad_enclosure_lid.png) |
| ![](run_outputs/freecad/freecad_entry_module.png) | ![](run_outputs/freecad/freecad_canopy_wing.png) | ![](run_outputs/freecad/freecad_fem_mesh.png) |

Riser lug, avionics box base, lid, entry module, canopy wing, and the Gmsh tetrahedral mesh of the lug (FEM workbench).
Files: cad/output/ holds .FCStd, .step and .stl for each part, plus lug_fem.FCStd.

### Lug stress: three independent solvers
| Solver | Peak von Mises | Max displacement |
|---|---|---|
| FreeCAD FEM (Gmsh tetrahedra, CalculiX) | 129.4 MPa | 0.0277 mm |
| CalculiX 2.21 on the hexahedral deck | 152.2 MPa | 0.0297 mm |
| Own Python solver, same deck | 153.4 MPa | 0.0297 mm |

The two hexahedral runs agree to 1%. The FreeCAD value is lower because it uses a different mesh and load spread; no mesh-convergence study has been run on the FreeCAD model yet, so treat 129 MPa as one data point. Safety factor from the own solver is 3.28 (Al 7075-T6).

| FreeCAD FEM result (ParaView render of FreeCAD's exported result) | CalculiX | Own solver |
|---|---|---|
| ![](run_outputs/paraview/freecad_fem_von_mises.png) | ![](run_outputs/paraview/stage5_lug_calculix.png) | ![](run_outputs/paraview/stage5_lug_own_solver.png) |

![](run_outputs/paraview/freecad_fem_displacement.png)

The FreeCAD result images are rendered by ParaView from FreeCAD's exported result (fem/vtu_to_vtk.py converts it). The FreeCAD window showing the coloured result was not captured: the post-processing pipeline would not populate when scripted headless. Open lug_fem.FCStd in FreeCAD and double-click the CalculiX solver to see it in the GUI.

### OpenVSP and VSPAERO
![](run_outputs/paraview/openvsp_canopy.png)
![](run_outputs/openvsp/vspaero_polar.png)

VSPAERO (vortex lattice with wake) on the OpenVSP canopy gives a lift slope of 2.68 per rad, against 2.63 from the project's finite-wing formula. VSPAERO CD covers only induced and skin-friction drag, so its L/D (about 8 at CL 0.6) is far higher than the simulator's 3.0, which includes lines, payload and the real canopy; do not quote the VSPAERO L/D as the system glide ratio.

### Mission stages (ParaView)
| | |
|---|---|
| ![](run_outputs/paraview/stage1_orbit.png) | ![](run_outputs/paraview/stage2_entry.png) |
| ![](run_outputs/paraview/stage2_entry_heating.png) | ![](run_outputs/paraview/stage4_airfoil_cp.png) |
| ![](run_outputs/paraview/stage6_capsule_pressure.png) | ![](run_outputs/paraview/stage8_flight_path.png) |

Stage 4 is an inviscid panel method, not OpenFOAM. Stage 6 is modified Newtonian pressure, giving Cd 1.43 against 1.20 assumed (a 19% gap to report).

### KiCad avionics schematic
![](run_outputs/kicad/kicad_schematic.png)

KiCad 7.0.11 exported this from avionics/kicad/parafoil_avionics.kicad_sch. All 17 nets were checked in the exported netlist (run_outputs/kicad/parafoil_avionics.net). Cosmetic: the R1 value text overlaps a net label. Run Inspect > Electrical Rules Checker in KiCad to complete verification.

### Numbers from stages.py all
Deorbit dv 102.3 m/s. Entry peak 7.39 g, 74 W/cm2. Propellant 9.26 kg at Isp 220 s. Guided parafoil Monte Carlo, 500 flights:

| Case | Median miss | 90th percentile | Within 100 m |
|---|---|---|---|
| guided | 67.5 m | 173.5 m | 68% |
| GPS lost below 500 m | 127.0 m | 234.2 m | 33% |
| GPS lost below 200 m | 80.6 m | 169.2 m | 62% |
| unguided | 2312.6 m | 3440.8 m | 0% |

## Folder map
cad/ FreeCAD macros (01 parts, 02 FEM, 03 screenshots) and output/ | fem/ own solver, CalculiX post-processing, vtu converter | paraview/render_all.py | openvsp/ VSPAERO script | avionics/ KiCad generator and files | run_outputs/ every image and tool output above | sim/, mission/, cfd/, flight_sw/, gmat/, propulsion/, openrocket/, docs/
