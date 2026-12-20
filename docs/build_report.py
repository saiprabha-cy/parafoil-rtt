"""Builds report.docx and slides.pptx from results/*.json.  pip install python-docx python-pptx"""
import csv, json
from pathlib import Path
from docx import Document
from docx.shared import Inches
from pptx import Presentation
from pptx.util import Inches as In, Pt

R = Path(__file__).resolve().parent.parent
res = R / "results"
J = lambda n: json.load(open(res / f"{n}.json"))
mc, orb, ent, prop, fem, aero, pan = (J(n) for n in ["summary", "orbit", "entry", "propulsion", "fem", "aero", "panel"])
s = mc["summary"]
TITLE = "Return-to-Target: GNC and avionics for guided parafoil recovery of an orbital payload module"

d = Document()
d.add_heading(TITLE, 0)
d.add_paragraph("Independent software-in-the-loop study. Author: [your name]. Not affiliated with any company; all vehicle values are assumed.")
def h(t): d.add_heading(t, 1)
def p(t): d.add_paragraph(t)
def fig(n, w=6.0): d.add_picture(str(res / n), width=Inches(w))
def table(rows):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, v in enumerate(row): t.cell(i, j).text = str(v)

h("1. Summary")
g = s["guided"]
p(f"Over {g['runs']} simulated flights from 1 km, the guided canopy had a median miss of {g['median_m']:.0f} m "
  f"and a 90th percentile of {g['p90_m']:.0f} m; {g['within_100m_pct']:.0f}% landed within 100 m. "
  f"Unguided drops had a median miss of {s['unguided']['median_m']:.0f} m. With GPS lost below 500 m the median rose to "
  f"{s['gps_lost_below_500m']['median_m']:.0f} m, which does not meet the 100 m target.")
h("2. Requirements")
table([["Requirement", "Result"]] + [[k, "PASS" if v else "FAIL"] for k, v in mc["requirements"].items()])
p("R1 was set before coding; R2 to R4 were set during development. Gains were tuned on seeds separate from the reported ones.")
h("3. Mission analysis")
p(f"Deorbit from 400 km to a 50 km perigee needs {orb['deorbit_dv_mps']:.0f} m/s. Interface at 120 km: "
  f"{orb['speed_at_120km_mps']:.0f} m/s at {orb['flight_path_angle_deg']:.2f} degrees. With 220 s specific impulse and a "
  f"200 kg spacecraft the propellant is {prop['hydrazine monoprop (Isp 220 s, assumed) propellant_kg']:.1f} kg.")
p(f"Ballistic entry of a 60 kg, 0.8 m module: peak {ent['peak_decel_g']:.1f} g, peak stagnation heat flux about "
  f"{ent['peak_heat_flux_Wcm2']:.0f} W/cm^2, heat load {ent['total_heat_load_MJm2']:.0f} MJ/m^2 (Sutton-Graves estimate). "
  f"Downrange distance is {ent['downrange_km']:.0f} km; entry dispersion is outside this study.")
fig("entry.png")
h("4. Simulator, sensors and filter")
p("Point-mass parafoil with turn lag, sink penalty in turns, sheared wind with gusts and random canopy errors. "
  "GPS 5 Hz; barometer, magnetometer and gyro 10 Hz. Eight-state extended Kalman filter: position, height, heading, "
  f"wind, gyro bias and sink rate. Position RMS error {g['ekf_rmse_m']:.1f} m against {g['gps_rmse_m']:.1f} m for raw GPS.")
fig("single_run.png")
h("5. Guidance and results")
p("Three phases: home to a point downwind of the drift-corrected target, circle to lose height, then fly a final line into wind.")
table([["Case", "Median m", "90th pct m", "Max m", "Within 100 m %"]] +
      [[k, f"{v['median_m']:.0f}", f"{v['p90_m']:.0f}", f"{v['max_m']:.0f}", f"{v['within_100m_pct']:.0f}"] for k, v in s.items()])
fig("scatter_guided.png", 4.5); fig("miss_cdf.png", 5.5)
p(f"Weaknesses: the longest miss was {g['max_m']:.0f} m, and the median touchdown heading was "
  f"{g['median_heading_error_from_upwind_deg']:.0f} degrees off the wind.")
h("6. Aerodynamics")
p(f"Finite-wing estimate: aspect ratio {aero['aspect_ratio']:.2f}, glide ratio {aero['glide_ratio_at_CL0.6']:.2f} at CL 0.6 "
  "(assumed drag terms were chosen to represent a parafoil, so this is consistency, not validation). "
  f"2-D panel method on NACA 4415: CL {pan['cl_at_0deg']:.2f} at 0 degrees. An OpenFOAM case is prepared; no viscous results are reported.")
fig("canopy_polar.png")
h("7. Structure")
p(f"Al 7075-T6 riser lug, 40 x 4 mm, 10 mm hole, 3924 N (50 kg at an assumed 8 g). Peak von Mises "
  f"{fem['mesh_study'][-1]['max_von_mises_MPa']:.0f} MPa, safety factor {fem['safety_factor_on_yield']:.1f} on yield; "
  f"last refinement changed the peak by {fem['change_last_refinement_pct']:.1f}%. Own solver, not yet cross-checked in CalculiX.")
table([["Elements", "Peak von Mises MPa", "Max displacement mm"]] +
      [[m["elements"], f"{m['max_von_mises_MPa']:.1f}", f"{m['max_displacement_mm']:.4f}"] for m in fem["mesh_study"]])
fig("fem_lug.png", 3.3)
h("8. Avionics, software and safety")
p("ESP32 concept design with GNSS, IMU, barometer, two brake winches, logging and telemetry. A C state machine with fault flags passes its unit tests.")
fig("avionics_block.png")
rows = list(csv.reader(open(R / "docs" / "fmea.csv")))
table([[r[0], r[1], r[3], r[-1]] for r in rows])
h("9. Limits and next steps")
for line in (R / "docs" / "REQUIREMENTS.md").read_text().split("## Limits of the study")[1].strip().split("\n- "):
    d.add_paragraph(line.lstrip("- ").replace("\n", " "), style="List Bullet")
p("Next: drone-drop tests to identify canopy behaviour, flare control, wind forecast input, hardware-in-the-loop.")
d.save(R / "docs" / "report.docx")

pr = Presentation(); pr.slide_width, pr.slide_height = In(13.333), In(7.5)
def slide(title, bullets, image=None):
    sl = pr.slides.add_slide(pr.slide_layouts[6])
    def text(x, y, w, hh, t, size, bold=False):
        tf = sl.shapes.add_textbox(In(x), In(y), In(w), In(hh)).text_frame; tf.word_wrap = True
        for i, line in enumerate(t):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.text = line; para.font.size = Pt(size); para.font.bold = bold; para.space_after = Pt(12)
    text(0.6, 0.4, 12.1, 1.0, [title], 28, True)
    text(0.6, 1.7, 5.2 if image else 12.0, 5.3, bullets, 18)
    if image:
        pic = sl.shapes.add_picture(str(res / image), In(6.2), In(1.6))
        k = min(In(6.6) / pic.width, In(5.5) / pic.height)
        pic.width, pic.height = int(pic.width * k), int(pic.height * k)

slide("Return-to-Target", ["GNC and avionics for guided parafoil recovery of an orbital payload module", "[your name], ECE", "Independent software-in-the-loop study with assumed vehicle values"])
slide("Problem and requirements", ["Land a 50 kg returning module near a chosen point", "Median miss under 100 m from a 1 km release", "Keep working through sensor noise, wind and GPS loss"], "avionics_block.png")
slide("Mission context", [f"Deorbit: {orb['deorbit_dv_mps']:.0f} m/s", f"Entry peak: {ent['peak_decel_g']:.1f} g", f"Heat flux estimate: {ent['peak_heat_flux_Wcm2']:.0f} W/cm^2"], "entry.png")
slide("Sensor fusion and guidance", ["8-state extended Kalman filter", f"Position error {g['ekf_rmse_m']:.1f} m vs GPS {g['gps_rmse_m']:.1f} m", "Home, loiter, final into wind"], "single_run.png")
slide(f"Results: median miss {g['median_m']:.0f} m over {g['runs']} flights", [f"90th percentile {g['p90_m']:.0f} m", f"{g['within_100m_pct']:.0f}% within 100 m", f"Unguided median {s['unguided']['median_m']:.0f} m"], "scatter_guided.png")
slide("Where it falls short", [f"GPS lost below 500 m: median {s['gps_lost_below_500m']['median_m']:.0f} m", f"Longest miss {g['max_m']:.0f} m", "No flight test; canopy values assumed"], "miss_cdf.png")
slide("Structure", [f"Riser lug peak {fem['mesh_study'][-1]['max_von_mises_MPa']:.0f} MPa", f"Safety factor {fem['safety_factor_on_yield']:.1f} on yield", "Four mesh levels"], "fem_lug.png")
slide("What I would test next", ["Drone-drop tests to measure turn rate and glide", "Hardware-in-the-loop on a microcontroller", "Flare and wind-forecast input", "OpenFOAM and CalculiX cross-checks"])
pr.save(R / "docs" / "slides.pptx")
print("report.docx and slides.pptx written")
