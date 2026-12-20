"""Re-create every result:  python run_all.py   (about 5 minutes).  --quick uses 50 flights."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
n = "50" if "--quick" in sys.argv else "500"
steps = [("mission", "orbit_deorbit.py"), ("mission", "entry.py"), ("mission", "propulsion.py"),
         ("mission", "canopy_aero.py"), ("fem", "lug_fem.py"), ("cfd", "make_mesh.py"),
         ("cfd", "panel_method.py"), ("sim", "single_run.py"), ("sim", "montecarlo.py", n)]
for folder, script, *args in steps:
    print(f"\n=== {folder}/{script} ===", flush=True)
    subprocess.run([sys.executable, script, *args], cwd=ROOT / folder, check=True)
print("\nDone. See the results folder.")
