from pathlib import Path
import json
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent.parent / "results"; OUT.mkdir(exist_ok=True)
MU = 398600.4418e9      # m^3/s^2, Earth
RE = 6378137.0          # m
G0 = 9.80665
H_ORBIT = 400e3
H_PERIGEE = 50e3
H_INTERFACE = 120e3


def save(name, data):
    json.dump(data, open(OUT / f"{name}.json", "w"), indent=2)
    for k, v in data.items():
        print(f"  {k}: {v:.4g}" if isinstance(v, float) else f"  {k}: {v}")
