"""Independent check for the CFD: Hess-Smith panel method (inviscid, 2-D).
Viscous CFD should give somewhat LOWER lift than this."""
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from make_mesh import surface, CHORD

xy = surface()                               # clockwise loop from the trailing edge
p1, p2 = xy, np.roll(xy, -1, axis=0)
n = len(xy)
mid = (p1 + p2) / 2
d = p2 - p1
L = np.hypot(*d.T)
th = np.arctan2(d[:, 1], d[:, 0])

dx = mid[:, None, 0] - p1[None, :, 0]; dy = mid[:, None, 1] - p1[None, :, 1]
dx2 = mid[:, None, 0] - p2[None, :, 0]; dy2 = mid[:, None, 1] - p2[None, :, 1]
r1, r2 = np.hypot(dx, dy), np.hypot(dx2, dy2)
beta = np.arctan2(dx * dy2 - dy * dx2, dx * dx2 + dy * dy2)
np.fill_diagonal(beta, np.pi)
lnr = np.log(r2 / r1)
s, c = np.sin(th[:, None] - th[None, :]), np.cos(th[:, None] - th[None, :])
An = (s * lnr + c * beta) / (2 * np.pi)      # source -> normal velocity
At = (s * beta - c * lnr) / (2 * np.pi)      # source -> tangential velocity
Bn = (c * lnr - s * beta).sum(1) / (2 * np.pi)   # vortex -> normal
Bt = (c * beta + s * lnr).sum(1) / (2 * np.pi)   # vortex -> tangential


def solve(alpha_deg):
    a = np.radians(alpha_deg)
    A = np.zeros((n + 1, n + 1)); b = np.zeros(n + 1)
    A[:n, :n] = An; A[:n, n] = Bn; b[:n] = -np.sin(a - th)
    k, m = 0, n - 1                          # Kutta condition: panels at the trailing edge
    A[n, :n] = At[k] + At[m]; A[n, n] = Bt[k] + Bt[m]
    b[n] = -(np.cos(a - th[k]) + np.cos(a - th[m]))
    x = np.linalg.solve(A, b)
    vt = np.cos(a - th) + At @ x[:n] + Bt * x[n]
    cp = 1 - vt**2
    nrm = np.c_[-np.sin(th), np.cos(th)]     # outward for a clockwise loop
    F = -(cp * L)[:, None] * nrm / CHORD
    f = F.sum(0)
    return float(-f[0] * np.sin(a) + f[1] * np.cos(a)), cp


if __name__ == "__main__":
    OUT = Path(__file__).resolve().parent.parent / "results"
    alphas = [-4, 0, 4, 8]
    res = {f"cl_at_{a}deg": solve(a)[0] for a in alphas}
    res["lift_slope_per_deg"] = (res["cl_at_8deg"] - res["cl_at_-4deg"]) / 12
    json.dump(res, open(OUT / "panel.json", "w"), indent=2); print(res)
    cp = solve(4)[1]
    plt.figure(figsize=(7, 4)); plt.plot(mid[:, 0] / CHORD, cp); plt.gca().invert_yaxis()
    plt.xlabel("x/c"); plt.ylabel("Cp"); plt.title("NACA 4415, 4 deg, inviscid panel method"); plt.grid()
    plt.tight_layout(); plt.savefig(OUT / "panel_cp.png", dpi=150)
