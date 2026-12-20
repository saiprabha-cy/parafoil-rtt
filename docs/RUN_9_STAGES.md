# Run the project in nine stages (Windows)

## Before you start (PowerShell)
    cd C:\Users\saipr\Downloads\parafoil_rtt_v2\parafoil_rtt      (use YOUR folder)
    pip install -r requirements.txt
    pip install python-docx python-pptx
    python stages.py 1                      (then 2, 3 ... 9, or: python stages.py all)
Each stage writes to stages_output\stageN. `explorer stages_output` opens it. Stage 8 takes about 4 minutes.
Install: ParaView (paraview.org), FreeCAD 1.0 (freecad.org), OpenVSP (openvsp.org),
OpenRocket (openrocket.info), KiCad (kicad.org).

## Created automatically, or by you?
| File | Made by | Open with |
|---|---|---|
| .vtk, plots, csv, report, slides, .vspscript | stages.py | ParaView, image viewer, Excel, Word, PowerPoint |
| .FCStd, .step, .stl | FreeCAD script (run inside FreeCAD) | FreeCAD; STL also in ParaView |
| .vsp3 | OpenVSP, by running the generated script | OpenVSP |
| .ork | you | OpenRocket |
| KiCad schematic | you | KiCad |

## ParaView basics (used in several stages)
File > Open > choose the .vtk > click **Apply** (nothing shows until you do). Pick the colour field in the
toolbar drop-down. Press the "reset camera" button if the view is empty. File > Save Screenshot for the report.

---
## Stage 1: Orbital vehicle design and simulation
1. `python stages.py 1`
2. ParaView: open earth.vtk, circular_orbit.vtk, deorbit_path.vtk (Apply each). For the two paths use
   Filters > search "Tube" > radius 40 > Apply. Set Earth opacity 0.6. Press the +Z view button.
3. Check: deorbit burn 102 m/s in orbit.json.
4. GMAT cross-check (manual, optional): open gmat\deorbit.script in GMAT > Run > read deorbit_report.txt.
   The first number should be about -0.102 (km/s).

## Stage 2: Flight vehicle design and computational analysis
1. `python stages.py 2`
2. ParaView: open entry_path.vtk > Apply > Tube (radius 8) > colour by decel_g, then heat_Wcm2.
   x = downrange km, z = altitude km. Press the -Y view button.
3. Check: peak 7.4 g. Be ready to explain ballistic coefficient.

## Stage 3: Rocket design and propulsion
1. `python stages.py 3` gives propellant mass (9.3 kg at an assumed Isp 220 s).
2. CEARUN (manual): cearun.grc.nasa.gov > problem "rocket" > pressure 150 psia > fuel MMH, oxidiser N2O4 >
   O/F 1.6 to 2.2 > supersonic area ratio 50 > submit. Note vacuum Isp. Screenshot it.
3. OpenRocket (manual, a side exercise on a small test rocket):
   a. File > New. In the Rocket tree select the stage.
   b. Add Nose cone: shape Ogive, length 15 cm, base diameter 5 cm.
   c. Add Body tube: length 60 cm, outer diameter 5 cm.
   d. With the body tube selected, add Trapezoidal fin set: 3 fins, root 8 cm, tip 4 cm, height 5 cm,
      sweep 3 cm, position = bottom of tube.
   e. Body tube selected, add Parachute: diameter 45 cm. Add Shock cord: 100 cm.
   f. Body tube selected, add Inner tube: inner diameter 2.4 cm, outer 2.5 cm, length 7.5 cm, at the bottom.
      In its Motor tab tick "This component is a motor mount".
   g. Motors & Configuration tab > New configuration > Select motor > Estes E12, delay 6.
   h. Look at the side view: stability should be 1 to 2 calibres. If below 1, make fins 6 cm high.
      If above 2.5, make them 4 cm.
   i. Flight simulations tab > New > wind average 4 m/s > Run. Then Plot: altitude and velocity against time.
   j. Export the plot as an image. File > Save as test_rocket.ork in the openrocket folder.

## Stage 4: CFD and flow simulation
1. `python stages.py 4`
2. ParaView: open airfoil_flow_4deg.vtk > Apply > colour by Cp. Press +Z view. Zoom to the airfoil.
3. Streamlines: Filters > Stream Tracer > vectors velocity_over_Vinf > seed type Line from
   (-1.5, -1, 0) to (-1.5, 1.5, 0), resolution 40 > tick "Surface Streamlines" if shown > Apply.
   This is inviscid panel-method flow. Call it that. It is not OpenFOAM.
4. OpenFOAM (optional, viscous CFD). PowerShell as administrator: `wsl --install`, restart, install Ubuntu,
   then install OpenFOAM inside Ubuntu following openfoam.com > Download. Then:
       cp -r /mnt/c/Users/saipr/Downloads/parafoil_rtt_v2/parafoil_rtt/cfd/case ~/case && cd ~/case
       source /usr/lib/openfoam/openfoam2406/etc/bashrc     (match your version)
       sed -i 's/\r$//' Allrun && sh Allrun
   log.checkMesh should say "Mesh OK". postProcessing/forceCoeffs/0/coefficient.dat: last lines of Cl and Cd
   must be flat. Cl should be below the panel value 1.02 (roughly 0.7 to 0.95). In ParaView open case.foam.
   This case has never been solved: if it fails, send me the last 30 lines of log.simpleFoam.

## Stage 5: FEA, stress and structural performance
1. `python stages.py 5`
2. ParaView: open lug_stress.vtk > Apply > colour by von_mises_MPa. Then Filters > Warp By Vector >
   displacement_mm, scale factor 200 > Apply. Set representation "Surface With Edges".
3. FreeCAD FEM (after stage 9 step 1), one line in the Python console:
       ROOT=r"C:\Users\saipr\Downloads\parafoil_rtt_v2\parafoil_rtt"; exec(open(ROOT+r"\cad\02_fem_lug.py").read())
   If it errors, by hand: open riser_lug.FCStd > FEM workbench > Analysis > Material (E 71700 MPa, nu 0.33)
   > Fixed on the y=-40 end face > Force 3924 N on the upper half of the hole, direction = y=+20 end face,
   arrows pointing +y > Gmsh mesh max size 1.5 mm > double-click solver > Write input > Run.
4. Expect a similar peak stress. The real FreeCAD run here gave 129.4 MPa (tetrahedra, load spread over the upper half-hole); CalculiX on the hexahedral deck gave 152 MPa; the own solver 153 MPa.
   Screenshots of the FreeCAD windows: `cad/03_screenshots.py` (run it in the FreeCAD GUI the same way). Convert the CalculiX result for ParaView: `python fem/ccx_post.py stages_output/stage5` (or the folder holding lug.frd).
5. CalculiX directly (optional): ccx.exe is in FreeCAD's bin folder. In stage5: `ccx lug`.

## Stage 6: Space vehicle aerodynamics and heating
1. `python stages.py 6`
2. ParaView: open capsule_pressure.vtk > Apply > colour by Cp_newtonian. The nose faces -z.
3. Read drag_check.txt: Newtonian drag coefficient 1.43 against 1.20 assumed. Report this difference.
   This is a surface-pressure method, not a CFD solution. Heating comes from the Sutton-Graves formula.

## Stage 7: Aircraft design and aerodynamics
1. `python stages.py 7`
2. OpenVSP: File > Run Script > stages_output\stage7\make_canopy.vspscript. It builds the wing and saves
   canopy.vsp3. File > Open that file to check span 4.5 m and chord 2.22 m.
   For the VSPAERO sweep and STL export that produced run_outputs/openvsp: edit the paths at the top of openvsp/vspaero_sweep.vspscript (it reads canopy.vsp3 from the current folder) and run it from the same File > Run Script menu.
   If the script errors, by hand: Add > Wing; in the Sect tab set span 2.25, root and tip chord 2.22,
   sweep 0, dihedral 0; in the Airfoil tab choose FOUR_SERIES, camber 0.04, position 0.4, thickness 0.15.
3. Analysis > Aero > VSPAERO: set alpha from -2 to 14, 9 points, Mach 0.04, set reference area from the model,
   Launch Solver. Compare lift slope per radian with aero.json (2.6). Expect the same order, not equal.
   Menu names differ slightly between OpenVSP versions.

## Stage 8: Autonomous aerial systems (the core)
1. `python stages.py 8`
2. Open flight.gif, single_run.png, scatter_guided.png, miss_cdf.png.
3. ParaView: open flight_path.vtk > Tube (radius 2) > colour by phase (0 homing, 1 loiter, 2 final).
   Add target_100m.vtk > Tube (radius 2).
4. C tests need gcc (install MSYS2, then `pacman -S mingw-w64-ucrt-x86_64-gcc` and add its bin to PATH).
5. ESP32 (only if you own one): copy fsm.c and fsm.h into an Arduino sketch and feed it fake inputs.

## Stage 9: CAD, CAE and product development
1. FreeCAD: View > Panels > Python console, then one line:
       ROOT=r"C:\Users\saipr\Downloads\parafoil_rtt_v2\parafoil_rtt"; exec(open(ROOT+r"\cad\01_make_all_cad.py").read())
   Five parts appear and FCStd, STEP and STL files are saved in cad\output. Every line should say valid=True.
2. Drawing: open riser_lug.FCStd > TechDraw > new page > insert view > add dimensions > export PDF.
3. KiCad (manual):
   a. File > New Project "parafoil_avionics". Open the .kicad_sch.
   b. Press A to add symbols. Use generic connectors so every module is one symbol:
      J1 Conn_01x16 (ESP32 board), J2 Conn_01x04 (IMU+mag: 3V3, GND, SDA, SCL), J3 Conn_01x04 (barometer),
      J4 Conn_01x04 (GPS: 5V, GND, TX, RX), J5 and J6 Conn_01x03 (servos: SIG, +6V, GND),
      J7 Conn_01x06 (microSD: 3V3, GND, SCK, MISO, MOSI, CS), J8 Conn_01x06 (LoRa: same order),
      J9 Conn_01x02 (breakwire), J10 Conn_01x02 (battery). Also R: R1 100k, R2 27k, R3 4.7k, R4 4.7k.
   c. Label J1 pins in this order: 3V3, GND, I2C_SDA(21), I2C_SCL(22), GPS_RX(16), GPS_TX(17),
      BRAKE_L(25), BRAKE_R(26), BREAKWIRE(27), VBAT_SENSE(34), SCK(18), MISO(19), MOSI(23), SD_CS(5),
      LORA_CS(4), 5V. Numbers in brackets are GPIO numbers.
   d. Press L to put a net label on each pin; use the same label on the device pin. GPS TX goes to GPS_RX.
   e. R1 from battery + to VBAT_SENSE, R2 from VBAT_SENSE to GND. R3 SDA to 3V3, R4 SCL to 3V3
      (leave them out if your sensor boards already have pull-ups).
   f. Press P for GND, +3V3, +5V. Add a second label +6V_SERVO for servo power from its own regulator.
      Add PWR_FLAG to GND and each supply net. Mark unused pins with Q.
   g. Inspect > Electrical Rules Checker: fix until no errors. File > Plot > PDF.
4. Read avionics\mass_budget.csv, power_budget.csv and docs\fmea.csv.
   `python stages.py 9` also rebuilds report.docx and slides.pptx.

## Finally
Put your name in the report and slides. Add screenshots from tools you actually ran. Do not list a tool
you have not run.
