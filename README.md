# Return-to-Target
### GNC and avionics for guided parafoil recovery of an orbital payload module

A software-in-the-loop engineering study that follows a small payload module from deorbit to a precision landing under a steerable parafoil. The study covers orbit design, atmospheric entry, propulsion sizing, canopy aerodynamics, structural analysis, mechanical CAD, avionics design and the guidance, navigation and control (GNC) software that steers the canopy to a target point. The work is an independent study based on public methods. It uses no proprietary data.

![Guided flight path](run_outputs/paraview/stage8_flight_path.png)

---

## 1. Headline results

| Metric | Result |
|---|---|
| Deorbit burn from a 400 km circular orbit | 102.3 m/s (GMAT differential corrector: 102.5 m/s) |
| Entry peak deceleration / stagnation heat flux | 7.39 g / 74 W/cm² |
| Guided landing, 500 Monte Carlo flights | median miss **67.5 m**, 90th percentile 173.5 m, 68 % within 100 m |
| Same, GPS lost below 200 m | median miss 80.6 m |
| Same, GPS lost below 500 m | median miss 127.0 m (not a stated requirement; see section 8) |
| Unguided baseline | median miss 2312.6 m, 0 % within 100 m |
| Navigation filter | position error 0.96 m RMS against 3.54 m RMS for raw GPS |
| Riser lug stress (Al 7075-T6, 3924 N) | 153 MPa peak, safety factor 3.28 on yield |

All four design requirements (R1 to R4) pass. See section 6.

---

## 2. Mission concept

1. A 200 kg module in a 400 km circular orbit performs a small retrograde burn to lower its perigee.
2. It coasts about 32 minutes to the entry interface at 120 km altitude (flight path angle -1.2°, speed 7.89 km/s).
3. It descends ballistically, with a peak of 7.4 g, to a height at which a parafoil opens.
4. The 57 kg under-canopy system (50 kg module plus 7 kg of canopy and lines) is released 1 km above the target.
5. An ESP32 flight computer fuses GNSS, IMU, magnetometer and barometer data in an extended Kalman filter, then steers the canopy through brake lines so that it lands at a point target.

The parafoil is the focus of the study. The flight software, the filter, the guidance law and the statistical verification are fully implemented. The orbital and entry parts are engineering estimates that set the context and the loads.

---

## 3. System architecture

```
true canopy + wind  ->  noisy sensors  ->  Extended Kalman Filter  ->  guidance  ->  brake controller
                                           (8 states)                 HOMING / LOITER / FINAL     (rate-limited winch)
```

**Simulation model.** A four-degree-of-freedom parafoil model (north, east, height, heading) with a first-order turn response, wind from a power-law shear profile plus Ornstein-Uhlenbeck gusts, and noisy GNSS, IMU, magnetometer and barometer measurements.

**Navigation.** An eight-state extended Kalman filter estimates north and east position, height, heading, north and east wind, gyro bias and sink rate. It uses the Joseph-form covariance update.

**Guidance.** Three phases: *homing* toward an aim point placed upwind of the target by the predicted drift, *loitering* in a circle to shed height, and a *final approach* line into the wind with S-turns when there is surplus height.

**Control.** Brake commands pass through a winch rate limit of 1.5 (full scale) per second.

**Flight software.** The mode logic is written in portable C (`flight_sw/fsm.c`) with unit tests. It handles GPS-loss behaviour (brake limit 0.4 after loss), sensor-age checks and the release condition.

![Avionics block diagram](results/avionics_block.png)

| Item | Value |
|---|---|
| Under-canopy mass | 57 kg |
| Canopy area / span / chord | 10 m² / 4.5 m / 2.22 m (aspect ratio 2.03) |
| Trim CL / CD / glide ratio | 0.60 / 0.20 / 3.0 |
| Airspeed / sink rate | 11.4 m/s / 3.8 m/s |
| Release | 1000 m above target, random within 800 m horizontally |
| Wind | up to 5 m/s with gusts |
| Avionics power / energy for 30 min | 31.6 W average / 15.8 Wh (battery 19.5 Wh usable) |

---

## 4. Toolchain

| Discipline | Tool | Used for |
|---|---|---|
| Flight dynamics, GNC | Python (NumPy, SciPy) | Simulator, EKF, guidance, Monte Carlo |
| Flight software | C (gcc) | State machine and unit tests |
| Mechanical CAD | FreeCAD 1.0 | Riser lug, avionics box, lid, entry module, canopy wing |
| Structural analysis | FreeCAD FEM (Gmsh + CalculiX), CalculiX 2.21, own 3-D solver | Lug stress, three-way comparison |
| Aircraft design / aerodynamics | OpenVSP and VSPAERO | Canopy geometry and lifting-surface analysis |
| Airflow | Python panel method | Inviscid airfoil flow |
| Visualisation | ParaView 5.11 | All field and geometry renders |
| Orbit | NASA GMAT, Python vis-viva | Deorbit burn |
| Propulsion | NASA CEA (CEARUN), OpenRocket | Propellant performance, a small sounding-rocket model |
| Electronics | KiCad 7 | Avionics schematic, netlist, electrical rules check |

---

## 5. Repository layout

```
sim/            parafoil simulator, EKF, guidance, Monte Carlo
mission/        orbit, entry, propulsion and canopy aerodynamics calculations
fem/            own hexahedral FE solver, CalculiX post-processing, FreeCAD result converter
cad/            FreeCAD macros (01 parts, 02 FEM, 03 screenshots); output/ holds .FCStd, .step, .stl
cfd/            panel method and OpenFOAM case set-up
flight_sw/      C state machine, tests and Makefile
avionics/       KiCad schematic generator and files, connection list, mass and power budgets
openvsp/        OpenVSP / VSPAERO script
paraview/       render script for all ParaView images
gmat/           GMAT deorbit script
propulsion/     RocketCEA script
openrocket/     OpenRocket design notes
docs/           nine-stage run guide, requirements, FMEA, report, slides
results/        simulation plots and data
run_outputs/    tool outputs and screenshots shown in this document
stages.py       runs all nine stages end to end
run_all.py      Monte Carlo and report generation
```

### Quick start

```
pip install -r requirements.txt
python stages.py all           # nine stages, writes stages_output/
python run_all.py --quick      # 50-flight Monte Carlo, about one minute
python run_all.py              # 500-flight Monte Carlo, about five minutes
cd flight_sw && make test      # C state-machine tests
```

Step-by-step instructions for each external tool are in `docs/RUN_9_STAGES.md`.

---

## 6. Requirements and verification

| ID | Requirement | Result |
|---|---|---|
| R1 | Median miss < 100 m, nominal conditions | 67.5 m, pass |
| R2 | 90th percentile miss < 200 m, nominal | 173.5 m, pass |
| R3 | Median miss < 150 m with GPS lost below 200 m | 80.6 m, pass |
| R4 | Filter position error below raw GPS error | 0.96 m against 3.54 m, pass |

Monte Carlo of 500 flights per case, seeds 0 to 499. Guidance gains were tuned on a separate seed range (1000 to 1059).

| Case | Median miss | 90th percentile | Within 100 m |
|---|---|---|---|
| Guided | 67.5 m | 173.5 m | 68 % |
| GPS lost below 500 m | 127.0 m | 234.2 m | 33 % |
| GPS lost below 200 m | 80.6 m | 169.2 m | 62 % |
| Unguided | 2312.6 m | 3440.8 m | 0 % |

| Distribution of miss distance | Landing scatter, guided |
|---|---|
| ![](results/miss_cdf.png) | ![](results/scatter_guided.png) |

![Single flight: ground track, height, wind estimate and brake command](results/single_run.png)

A failure-mode analysis (`docs/fmea.csv`) lists ten failure modes with detection and response. Several responses are documented but not yet implemented in code and are marked as such in the file.

---

## 7. Results by discipline

### 7.1 Orbit and deorbit (GMAT)

![GMAT differential corrector converged](run_outputs/gmat/gmat_deorbit_converged.png)

GMAT's differential corrector converged on a retrograde burn of 102.5 m/s that places perigee at 6428.137 km radius (50 km altitude); the achieved value is 6428.144 km. The two-body vis-viva result is 102.3 m/s.

![Orbit and deorbit path](run_outputs/paraview/stage1_orbit.png)

### 7.2 Atmospheric entry

| Entry trajectory (altitude exaggerated 6x) | Heating along the path |
|---|---|
| ![](run_outputs/paraview/stage2_entry.png) | ![](run_outputs/paraview/stage2_entry_heating.png) |

Ballistic coefficient 99.5 kg/m², peak 7.39 g, stagnation heat flux 74 W/cm² (Sutton-Graves), total heat load 129.5 MJ/m², downrange 3110 km, speed at 6 km altitude 55 m/s.

![Entry history](results/entry.png)

### 7.3 Propulsion (NASA CEA, OpenRocket)

Equilibrium performance of monomethylhydrazine with nitrogen tetroxide at 150 psia chamber pressure and an area ratio of 50:

| O/F | Chamber T (K) | c* (m/s) | Ivac (m/s) | Isp, matched exit (m/s) |
|---|---|---|---|---|
| 1.6 | 3060.7 | 1752.3 | 3288.6 | 3170.6 |
| 1.8 | 3150.3 | 1750.4 | 3335.8 | 3209.2 |
| 2.0 | 3194.6 | 1737.3 | 3366.5 | 3229.9 |
| 2.2 | 3209.0 | 1718.1 | 3381.5 | 3233.3 |

The ideal vacuum specific impulse at O/F 2.2 is about 345 s. These are ideal values; delivered performance of a small thruster is considerably lower. The raw output is in `run_outputs/cearun/`.

Deorbit propellant for 102.3 m/s on a 200 kg module, by system type:

![Propellant comparison](results/propellant.png)

An OpenRocket model (75 cm long, 5 cm diameter, 239 g with motor, stability 1.45 calibers, apogee 272 m, maximum velocity 75.9 m/s) was built to exercise the rocket design and simulation workflow.

![OpenRocket design](run_outputs/openrocket/openrocket_rocket_design.png)
![OpenRocket simulation](run_outputs/openrocket/openrocket_simulation_plot.png)

### 7.4 Canopy design and aerodynamics (OpenVSP, VSPAERO, panel method)

| OpenVSP canopy wing | VSPAERO polar |
|---|---|
| ![](run_outputs/paraview/openvsp_canopy.png) | ![](run_outputs/openvsp/vspaero_polar.png) |

Run on a Windows PC with OpenVSP 3.46.0: a VSPAERO sweep from -2 to 14 degrees at Mach 0.04 and Reynolds number 1e7 gives CL rising from about 0.11 to 0.83, a lift-curve slope of about 0.045 per degree (roughly 2.6 per radian, read from the plot). The earlier sweep on the Linux build gave 2.68 per radian, and the finite-wing formula used in the simulator gives 2.63 per radian. The three agree within about 5 %; the small differences come from the solver settings.

![OpenVSP geometry window](run_outputs/openvsp/openvsp_geometry_window.png)
![VSPAERO Results Manager sweep](run_outputs/openvsp/openvsp_results_manager_sweep.png)

VSPAERO drag includes only induced and skin-friction drag, so its lift-to-drag ratio (about 8 at CL 0.6) is not the system glide ratio of 3.0, which also carries line and payload drag.

| Inviscid airfoil flow (NACA 4415, 4°) | Drag polar and glide ratio |
|---|---|
| ![](results/panel_cp.png) | ![](results/canopy_polar.png) |

The airfoil section was analysed with a Hess-Smith panel method (Cl 1.02 at 4°, two-dimensional). This is an inviscid solution and is not a substitute for a viscous CFD run.

![Pressure on the airfoil section](run_outputs/paraview/stage4_airfoil_cp.png)

### 7.5 Space vehicle surface pressure

![Capsule surface pressure, modified Newtonian](run_outputs/paraview/stage6_capsule_pressure.png)

Modified Newtonian theory gives a drag coefficient of 1.43 against the 1.20 assumed in the entry model, a 19 % difference that is carried as an uncertainty.

### 7.6 Mechanical design (FreeCAD)

Five parts were built parametrically and exported as `.FCStd`, `.step` and `.stl` (`cad/output/`).

| | | |
|---|---|---|
| ![](run_outputs/freecad/freecad_riser_lug.png) | ![](run_outputs/freecad/freecad_enclosure_base.png) | ![](run_outputs/freecad/freecad_enclosure_lid.png) |
| Riser lug | Avionics box, base | Avionics box, lid |
| ![](run_outputs/freecad/freecad_entry_module.png) | ![](run_outputs/freecad/freecad_canopy_wing.png) | ![](run_outputs/freecad/freecad_fem_mesh.png) |
| Entry module | Canopy wing | Lug tetrahedral mesh (FEM workbench) |

### 7.7 Structural analysis (FEA)

The riser lug (Al 7075-T6, 3924 N, equal to 8 g on 50 kg) was analysed three ways.

| Solver | Peak von Mises | Max displacement |
|---|---|---|
| FreeCAD FEM (Gmsh tetrahedra, CalculiX) | 129.4 MPa | 0.0277 mm |
| CalculiX 2.21, hexahedral deck | 152.2 MPa | 0.0297 mm |
| Own 3-D solver, same deck | 153.4 MPa | 0.0297 mm |

The two hexahedral analyses agree within 1 %. A four-level mesh study of the own solver shows the peak stress converging (122, 141, 149, 153 MPa; the last refinement changes it by 3.1 %). The FreeCAD tetrahedral model gives a lower peak because its mesh and load distribution differ; it has not been through a mesh-convergence study. Hand checks give 33 MPa net-section stress and 125 MPa peak pin pressure. The safety factor on yield is 3.28.

| FreeCAD FEM | CalculiX | Own solver |
|---|---|---|
| ![](run_outputs/paraview/freecad_fem_von_mises.png) | ![](run_outputs/paraview/stage5_lug_calculix.png) | ![](run_outputs/paraview/stage5_lug_own_solver.png) |

![FreeCAD FEM displacement](run_outputs/paraview/freecad_fem_displacement.png)

The FreeCAD result images are ParaView renders of the result exported by FreeCAD (`fem/vtu_to_vtk.py` converts the file).

### 7.8 Avionics (KiCad)

![Avionics schematic](run_outputs/kicad/kicad_schematic.png)

The schematic connects an ESP32 board, IMU with magnetometer, barometer, GNSS receiver, two brake-servo outputs, microSD, LoRa radio, release breakwire and a 3S battery with a voltage divider (12.6 V to 2.68 V at the ADC). The exported netlist contains 17 nets, and the KiCad electrical rules check reports no errors. Mass and power budgets are in `avionics/`.

---

## 8. Limitations

The study is a design-stage analysis. The following limits apply to every result above.

- **Canopy model.** The parafoil is a point model with a first-order turn lag. Pendulum motion, opening dynamics and flare are not modelled. The canopy coefficients (CL 0.6, CD 0.2) are assumptions, so the simulator and its aerodynamic model are consistent with each other by construction and are not independently validated.
- **Test conditions.** Release is at 1 km within 800 m of the target, in wind up to 5 m/s with simple gusts. Stronger wind will degrade performance.
- **Entry dispersion.** Entry spans roughly 3000 km downrange and its dispersion is not modelled. A flight system would need to control entry or open the canopy much higher.
- **Entry model.** Round non-rotating Earth, no lift, constant drag coefficient. Heating is a stagnation-point convective estimate only.
- **GPS loss.** With GPS lost below 500 m the median miss is 127 m, which is outside the 100 m goal. Only the 200 m case is a stated requirement.
- **Control activity.** The brake command often saturates and reverses quickly. A real winch and line system would need a smoother law.
- **Requirements history.** R1 was set before coding. R2 to R4 were set during development after early results had been seen.
- **CFD.** The airflow analysis is an inviscid panel method. An OpenFOAM case is set up (mesh and dictionaries) but has not been solved, so there are no viscous CFD results.
- **Structure.** The lug carries the full load with an assumed cosine pin pressure. Fatigue and contact are not analysed. The FreeCAD FEM model has not had a mesh study.
- **Propulsion.** The stage 3 propellant mass uses an assumed 220 s hydrazine specific impulse. The CEA results are for a different propellant pair and are shown as a trade study. The OpenRocket model is a small model rocket and does not represent the orbital propulsion system.
- **Aerodynamics.** The VSPAERO drag excludes line and payload drag and is not used as the system glide ratio.
- **Hardware.** The avionics are a design concept. No board has been built and the flight software has not run on target hardware.
- **Toolchain.** The ParaView renders, the FreeCAD GUI screenshots and the first OpenVSP sweep were produced on a Linux build. The stage runner, C tests, FreeCAD scripts, OpenVSP 3.46.0 with VSPAERO, GMAT, OpenRocket, CEARUN and the KiCad rules check were run on Windows. The rules check is the only electrical verification of the schematic.

## 9. Roadmap

1. Drone-drop test to identify the real canopy turn rate and glide ratio.
2. Wind from a forecast, and a flare manoeuvre.
3. Hardware-in-the-loop on the ESP32.
4. Solve the OpenFOAM case and compare with the panel method.
5. Mesh study on the FreeCAD FEM model and a fatigue assessment of the lug.
6. Implement the remaining FMEA responses (barometer cross-check, magnetometer down-weighting, servo-jam handling, watchdog).
