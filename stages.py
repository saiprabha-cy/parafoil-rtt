"""Run the project one topic at a time.
    python stages.py 1        run stage 1        python stages.py all      run all nine
Each stage writes into stages_output/stageN_.../ (plots, numbers, ParaView .vtk files)."""
import contextlib, io, json, os, shutil, subprocess, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
RES, STG = ROOT / "results", ROOT / "stages_output"
for sub in ("sim", "mission", "fem", "cfd"):
    sys.path.insert(0, str(ROOT / sub))


def run(folder, script, *args):
    """Run a script quietly; show its output only if it fails."""
    r = subprocess.run([sys.executable, script, *args], cwd=ROOT / folder, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout + r.stderr)
        raise SystemExit("FAILED: %s/%s" % (folder, script))
    return r.stdout


def quiet_import(name):
    """Import a project script (some of them run when imported) without printing its output."""
    with contextlib.redirect_stdout(io.StringIO()):
        return __import__(name)


def show(path, *keys):
    """Print chosen numbers from a results json file."""
    d = json.load(open(RES / path))
    for k in keys:
        v = d[k]
        print("  %-34s %s" % (k, ("%.4g" % v) if isinstance(v, float) else v))


def keep(out, *names):
    for n in names:
        if (RES / n).exists():
            shutil.copy(RES / n, out / n)


def vtk(path, points, cells, cell_type=None, point_data=None, cell_data=None):
    """Legacy ASCII VTK. cell_type None = polylines (POLYDATA), else unstructured grid."""
    with open(path, "w") as f:
        f.write("# vtk DataFile Version 3.0\nparafoil_rtt\nASCII\n")
        f.write("DATASET %s\nPOINTS %d float\n" % ("POLYDATA" if cell_type is None else "UNSTRUCTURED_GRID", len(points)))
        np.savetxt(f, points, fmt="%.6g")
        size = sum(len(c) + 1 for c in cells)
        f.write("%s %d %d\n" % ("LINES" if cell_type is None else "CELLS", len(cells), size))
        for c in cells:
            f.write("%d %s\n" % (len(c), " ".join(str(int(i)) for i in c)))
        if cell_type is not None:
            f.write("CELL_TYPES %d\n" % len(cells) + "\n".join([str(cell_type)] * len(cells)) + "\n")
        for label, data, n in (("POINT_DATA", point_data, len(points)), ("CELL_DATA", cell_data, len(cells))):
            if not data:
                continue
            f.write("%s %d\n" % (label, n))
            for name, arr in data.items():
                arr = np.asarray(arr, float)
                if arr.ndim == 1:
                    f.write("SCALARS %s float 1\nLOOKUP_TABLE default\n" % name)
                else:
                    f.write("VECTORS %s float\n" % name)
                np.savetxt(f, arr, fmt="%.6g")


def line(n):
    return [list(range(n))]


def stage1(out):
    """Orbital vehicle design and simulation"""
    run("mission", "orbit_deorbit.py"); keep(out, "orbit.json")
    show("orbit.json", "deorbit_dv_mps", "speed_at_120km_mps", "flight_path_angle_deg")
    from common import RE, H_ORBIT, H_PERIGEE, H_INTERFACE
    ra, rp = RE + H_ORBIT, RE + H_PERIGEE
    e, p = (ra - rp) / (ra + rp), 2 * ra * rp / (ra + rp)
    ri = RE + H_INTERFACE
    nu_i = 2 * np.pi - np.arccos((p / ri - 1) / e)
    nu = np.linspace(np.pi, nu_i, 300)                  # burn at apogee down to 120 km
    r = p / (1 + e * np.cos(nu))
    for name, rr, a in (("circular_orbit", np.full(361, ra), np.linspace(0, 2 * np.pi, 361)), ("deorbit_path", r, nu)):
        pts = np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a] / 1000
        vtk(out / (name + ".vtk"), pts, line(len(pts)), point_data={"altitude_km": (rr - RE) / 1000})
    lat, lon = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 37), np.linspace(0, 2 * np.pi, 73), indexing="ij")
    pts = (RE / 1000) * np.c_[(np.cos(lat) * np.cos(lon)).ravel(), (np.cos(lat) * np.sin(lon)).ravel(), np.sin(lat).ravel()]
    q = [[i * 73 + j, i * 73 + j + 1, (i + 1) * 73 + j + 1, (i + 1) * 73 + j] for i in range(36) for j in range(72)]
    vtk(out / "earth.vtk", pts, q, cell_type=9)


def stage2(out):
    """Flight vehicle design and computational analysis"""
    run("mission", "orbit_deorbit.py"); run("mission", "entry.py"); keep(out, "entry.json", "entry.png")
    show("entry.json", "peak_decel_g", "peak_heat_flux_Wcm2", "total_heat_load_MJm2", "downrange_km")
    E = quiet_import("entry")
    t, (v, gam, h, s) = E.sol.t, E.sol.y
    pts = np.c_[s / 1000, 0 * s, h / 1000]
    vtk(out / "entry_path.vtk", pts, line(len(pts)),
        point_data={"time_s": t, "speed_kms": v / 1000, "decel_g": E.decel, "heat_Wcm2": E.q / 1e4})


def stage3(out):
    """Rocket design and propulsion technology"""
    run("mission", "orbit_deorbit.py"); run("mission", "propulsion.py"); keep(out, "propulsion.json", "propellant.png")
    show("propulsion.json", "hydrazine monoprop (Isp 220 s, assumed) propellant_kg")
    print("Then do CEARUN and OpenRocket by hand: docs/RUN_9_STAGES.md, stage 3.")


def stage4(out):
    """CFD and flow simulation"""
    run("cfd", "make_mesh.py"); run("cfd", "panel_method.py"); keep(out, "panel.json", "panel_cp.png")
    show("panel.json", "cl_at_4deg", "lift_slope_per_deg")
    M, PM = quiet_import("make_mesh"), quiet_import("panel_method")
    a = np.radians(4.0)
    n = PM.n
    A = np.zeros((n + 1, n + 1)); b = np.zeros(n + 1)
    A[:n, :n], A[:n, n], b[:n] = PM.An, PM.Bn, -np.sin(a - PM.th)
    A[n, :n], A[n, n] = PM.At[0] + PM.At[-1], PM.Bt[0] + PM.Bt[-1]
    b[n] = -(np.cos(a - PM.th[0]) + np.cos(a - PM.th[-1]))
    x = np.linalg.solve(A, b)
    g = M.grid()[1:46]                                   # near-field layers, just off the surface
    nr, nl = g.shape[:2]
    P = g.reshape(-1, 2)
    dx, dy = P[:, None, 0] - PM.p1[None, :, 0], P[:, None, 1] - PM.p1[None, :, 1]
    dx2, dy2 = P[:, None, 0] - PM.p2[None, :, 0], P[:, None, 1] - PM.p2[None, :, 1]
    beta = np.arctan2(dx * dy2 - dy * dx2, dx * dx2 + dy * dy2)
    lnr = np.log(np.hypot(dx2, dy2) / np.hypot(dx, dy))
    c, s = np.cos(PM.th), np.sin(PM.th)
    q, gam = x[:n], x[n]
    ul = (-lnr * q + beta * gam) / (2 * np.pi)           # local panel frame
    vl = (beta * q + lnr * gam) / (2 * np.pi)
    u = np.cos(a) + (ul * c - vl * s).sum(1)
    w = np.sin(a) + (ul * s + vl * c).sum(1)
    cells = [[i * nl + j, (i + 1) * nl + j, (i + 1) * nl + (j + 1) % nl, i * nl + (j + 1) % nl]
             for i in range(nr - 1) for j in range(nl)]
    vtk(out / "airfoil_flow_4deg.vtk", np.c_[P, 0 * P[:, 0]], cells, cell_type=9,
        point_data={"Cp": 1 - u * u - w * w, "velocity_over_Vinf": np.c_[u, w, 0 * u]})
    print("This flow field is the INVISCID panel method, not OpenFOAM. For viscous CFD see stage 4 in the guide.")


def stage5(out):
    """FEA, stress and structural performance"""
    L = quiet_import("lug_fem")
    run("fem", "lug_fem.py"); keep(out, "fem.json", "fem_lug.png")
    f = json.load(open(RES / "fem.json"))
    print("  finest mesh: %d elements, peak von Mises %.1f MPa, safety factor %.2f"
          % (f["mesh_study"][-1]["elements"], f["mesh_study"][-1]["max_von_mises_MPa"], f["safety_factor_on_yield"]))
    nodes, elems, vm, U, *_ = L.solve(16, 12, 3)
    vtk(out / "lug_stress.vtk", nodes, elems, cell_type=12,
        point_data={"displacement_mm": U.reshape(-1, 3)}, cell_data={"von_mises_MPa": vm})
    shutil.copy(ROOT / "fem" / "lug.inp", out / "lug.inp")


def stage6(out):
    """Space vehicle aerodynamics and heating"""
    run("mission", "orbit_deorbit.py"); run("mission", "entry.py"); keep(out, "entry.png", "entry.json")
    Rn, rmax, rtop, length = 0.6, 0.4, 0.2, 0.5
    half = np.arcsin(rmax / Rn)
    th = np.linspace(0, half, 80)
    prof = np.vstack([np.c_[Rn * np.sin(th), Rn * (1 - np.cos(th))],
                      np.c_[np.linspace(rmax, rtop, 30), np.linspace(Rn * (1 - np.cos(half)), length, 30)][1:]])
    nphi = 72
    phi = np.linspace(0, 2 * np.pi, nphi, endpoint=False)
    pts = np.array([[r * np.cos(a), r * np.sin(a), z] for r, z in prof for a in phi])
    cells = [[i * nphi + j, i * nphi + (j + 1) % nphi, (i + 1) * nphi + (j + 1) % nphi, (i + 1) * nphi + j]
             for i in range(len(prof) - 1) for j in range(nphi)]
    q = pts[np.array(cells)]
    S = 0.5 * np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    area = np.linalg.norm(S, axis=1)
    nrm = S / area[:, None]
    if nrm[5 * nphi, 2] > 0:                  # make normals point outward (nose faces -z)
        nrm = -nrm
    cp_max = 1.84                                        # modified Newtonian, high Mach
    cp = np.where(nrm[:, 2] < 0, cp_max * nrm[:, 2] ** 2, 0.0)
    cd = float(np.sum(cp * -nrm[:, 2] * area) / (np.pi * rmax ** 2))
    vtk(out / "capsule_pressure.vtk", pts, cells, cell_type=9, cell_data={"Cp_newtonian": cp})
    text = ("Modified Newtonian drag coefficient: %.2f\nValue assumed in entry.py: 1.20\nDifference: %.0f %%\n"
            "State this difference in your report. Newtonian theory holds only at hypersonic speed.\n"
            % (cd, 100 * (cd / 1.2 - 1)))
    (out / "drag_check.txt").write_text(text); print(text)


def stage7(out):
    """Aircraft design and aerodynamics"""
    run("mission", "canopy_aero.py"); keep(out, "aero.json", "canopy_polar.png")
    show("aero.json", "aspect_ratio", "glide_ratio_at_CL0.6")
    vsp = (out / "canopy.vsp3").as_posix()
    (out / "make_canopy.vspscript").write_text('''void main()
{
    string wing = AddGeom( "WING", "" );
    SetParmVal( wing, "Span", "XSec_1", 2.25 );
    SetParmVal( wing, "Root_Chord", "XSec_1", 2.22 );
    SetParmVal( wing, "Tip_Chord", "XSec_1", 2.22 );
    SetParmVal( wing, "Sweep", "XSec_1", 0.0 );
    SetParmVal( wing, "Dihedral", "XSec_1", 0.0 );
    Update();
    string surf = GetXSecSurf( wing, 0 );
    for ( int i = 0; i < GetNumXSec( surf ); i++ )
    {
        ChangeXSecShape( surf, i, XS_FOUR_SERIES );
        string xsec = GetXSec( surf, i );
        SetParmVal( GetXSecParm( xsec, "Camber" ), 0.04 );
        SetParmVal( GetXSecParm( xsec, "CamberLoc" ), 0.4 );
        SetParmVal( GetXSecParm( xsec, "ThickChord" ), 0.15 );
    }
    Update();
    WriteVSPFile( "%s", SET_ALL );
}
''' % vsp)
    print("OpenVSP script written (run it inside OpenVSP, see stage 7 of the guide).")


def stage8(out):
    """Autonomous aerial systems (core)"""
    print(run("sim", "single_run.py").strip())
    mc = run("sim", "montecarlo.py", "500")
    print("\n".join(l for l in mc.splitlines() if l.startswith(("PASS", "FAIL"))))
    summ = json.load(open(RES / "summary.json"))["summary"]
    for k, v in summ.items():
        print("  %-22s median %6.1f m   90%% %6.1f m   within 100 m: %3.0f %%" % (k, v["median_m"], v["p90_m"], v["within_100m_pct"]))
    keep(out, "single_run.png", "flight.gif", "summary.json", "scatter_guided.png", "miss_cdf.png",
         "scatter_gps_lost_below_500m.png", "mc_guided.csv")
    from simulate import fly
    L = fly(3, log=True)["log"]
    pts = np.c_[L[:, 2], L[:, 1], L[:, 3]]               # east, north, height
    vtk(out / "flight_path.vtk", pts, line(len(pts)),
        point_data={"time_s": L[:, 0], "phase": L[:, 11], "brake": L[:, 10]})
    ang = np.linspace(0, 2 * np.pi, 121)
    ring = np.c_[100 * np.cos(ang), 100 * np.sin(ang), 0 * ang]
    vtk(out / "target_100m.vtk", ring, line(len(ring)))
    if shutil.which("gcc"):
        exe = out / "test_fsm.exe"
        subprocess.run(["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "fsm.c", "test_fsm.c", "-o", str(exe), "-lm"],
                       cwd=ROOT / "flight_sw", check=True)
        subprocess.run([str(exe)], check=True)
    else:
        print("gcc not found: C tests skipped (see stage 8 in the guide).")


def stage9(out):
    """CAD, CAE and product development"""
    for name in ("mass_budget.csv", "power_budget.csv", "connections.csv"):
        shutil.copy(ROOT / "avionics" / name, out / name)
    shutil.copy(ROOT / "docs" / "fmea.csv", out / "fmea.csv")
    keep(out, "avionics_block.png")
    try:
        run("docs", "build_report.py")
        for name in ("report.docx", "slides.pptx"):
            shutil.copy(ROOT / "docs" / name, out / name)
    except subprocess.CalledProcessError:
        print("Report not rebuilt. Run stages 1-8 first and: pip install python-docx python-pptx")
    print("Now run the FreeCAD script and draw the KiCad schematic: stage 9 of the guide.")


STAGES = [stage1, stage2, stage3, stage4, stage5, stage6, stage7, stage8, stage9]
if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg not in [str(i) for i in range(1, 10)] + ["all"]:
        sys.exit(__doc__)
    RES.mkdir(exist_ok=True)
    for i in (range(1, 10) if arg == "all" else [int(arg)]):
        fn = STAGES[i - 1]
        out = STG / ("stage%d" % i)
        out.mkdir(parents=True, exist_ok=True)
        print("\n===== STAGE %d: %s =====" % (i, fn.__doc__), flush=True)
        fn(out)
        print("Files are in", out)
