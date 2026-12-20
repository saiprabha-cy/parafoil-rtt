"""Topic 3: deorbit propellant from the rocket equation."""
import json
import numpy as np
from common import *

dv = json.load(open(OUT / "orbit.json"))["deorbit_dv_mps"]
WET = 200.0                       # kg, assumed spacecraft mass before the burn
THRUST = 4 * 22.0                 # N, assumed four 22 N-class thrusters
options = {"cold gas N2 (Isp 70 s, assumed)": 70, "hydrazine monoprop (Isp 220 s, assumed)": 220,
           "bipropellant (Isp 290 s, assumed)": 290}
out = {}
fig, ax = plt.subplots(figsize=(8, 4.5))
for name, isp in options.items():
    mp = WET * (1 - np.exp(-dv / (isp * G0)))
    out[name + " propellant_kg"] = float(mp)
    out[name + " burn_time_s"] = float(mp * isp * G0 / THRUST)
    ax.bar(name.split(" (")[0], mp); ax.text(name.split(" (")[0], mp + 0.3, f"{mp:.1f} kg", ha="center")
ax.set(ylabel="propellant (kg)", title=f"Deorbit propellant, delta-v {dv:.1f} m/s, {WET:.0f} kg")
fig.tight_layout(); fig.savefig(OUT / "propellant.png", dpi=150)
save("propulsion", out)
