"""Topics 2 and 6: ballistic (no lift) entry over a round, non-rotating Earth,
with Sutton-Graves stagnation-point convective heating."""
import json
import numpy as np
from scipy.integrate import solve_ivp
from common import *

MASS, DIAM, CD, NOSE_R = 60.0, 0.8, 1.2, 0.6     # our assumed entry module
AREA = np.pi * DIAM ** 2 / 4
BETA = MASS / (CD * AREA)


def density(h):
    """1976 US Standard Atmosphere density, log-interpolated from table values."""
    hk = [0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120]
    rho = [1.225, 0.7364, 0.4135, 0.1948, 0.08891, 0.04008, 0.01841, 3.996e-3, 1.027e-3,
           3.097e-4, 8.283e-5, 1.846e-5, 3.416e-6, 5.604e-7, 9.708e-8, 2.222e-8]
    return float(np.exp(np.interp(h / 1000, hk, np.log(rho))))


def rhs(t, y):
    v, gam, h, s = y
    r = RE + h
    g = MU / r ** 2
    drag = 0.5 * density(h) * v ** 2 / BETA
    return [-drag - g * np.sin(gam),
            (v / r - g / v) * np.cos(gam),
            v * np.sin(gam),
            v * np.cos(gam) * RE / r]


def stop(t, y): return y[2] - 6000.0          # drogue opens at 6 km
stop.terminal = True

orb = json.load(open(OUT / "orbit.json"))
y0 = [orb["speed_at_120km_mps"], np.radians(orb["flight_path_angle_deg"]), H_INTERFACE, 0]
sol = solve_ivp(rhs, (0, 3000), y0, events=stop, max_step=0.5, rtol=1e-8)
t, (v, gam, h, s) = sol.t, sol.y
rho = np.array([density(x) for x in h])
decel = 0.5 * rho * v ** 2 / BETA / G0
q = 1.7415e-4 * np.sqrt(rho / NOSE_R) * v ** 3            # W/m^2
heat_load = float(np.sum((q[1:] + q[:-1]) / 2 * np.diff(t)))

fig, ax = plt.subplots(2, 2, figsize=(11, 8))
for a, (x, y, xl, yl) in zip(ax.flat, [(t, h / 1000, "time (s)", "altitude (km)"),
                                       (v / 1000, h / 1000, "speed (km/s)", "altitude (km)"),
                                       (t, decel, "time (s)", "drag deceleration (g)"),
                                       (t, q / 1e4, "time (s)", "heat flux (W/cm^2)")]):
    a.plot(x, y); a.set(xlabel=xl, ylabel=yl); a.grid(alpha=0.3)
fig.suptitle("Ballistic entry (engineering estimate)"); fig.tight_layout(); fig.savefig(OUT / "entry.png", dpi=150)
save("entry", {"ballistic_coefficient_kgm2": float(BETA), "peak_decel_g": float(decel.max()),
               "peak_heat_flux_Wcm2": float(q.max() / 1e4), "total_heat_load_MJm2": heat_load / 1e6,
               "time_to_6km_s": float(t[-1]), "speed_at_6km_mps": float(v[-1]),
               "downrange_km": float(s[-1] / 1000)})
