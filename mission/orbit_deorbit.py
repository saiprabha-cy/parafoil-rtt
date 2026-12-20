"""Topic 1: one retrograde burn from a 400 km circular orbit to a 50 km perigee."""
import numpy as np
from common import *

r1, rp, ri = RE + H_ORBIT, RE + H_PERIGEE, RE + H_INTERFACE
a = (r1 + rp) / 2
v_circ = np.sqrt(MU / r1)
v_after = np.sqrt(MU * (2 / r1 - 1 / a))
dv = v_circ - v_after
# state at entry interface (120 km) from energy and angular momentum
v_i = np.sqrt(MU * (2 / ri - 1 / a))
gamma = -np.degrees(np.arccos(r1 * v_after / (ri * v_i)))
# time from apogee to interface (Kepler)
ecc = (r1 - rp) / (r1 + rp)
E = np.arccos((1 - ri / a) / ecc)           # eccentric anomaly at ri (first half of orbit)
M = E - ecc * np.sin(E)
period = 2 * np.pi * np.sqrt(a ** 3 / MU)
coast = (np.pi - M) * np.sqrt(a ** 3 / MU)
save("orbit", {"circular_speed_mps": float(v_circ), "deorbit_dv_mps": float(dv),
               "speed_at_120km_mps": float(v_i), "flight_path_angle_deg": float(gamma),
               "coast_to_interface_min": float(coast / 60),
               "orbit_period_min": float(2 * np.pi * np.sqrt(r1 ** 3 / MU) / 60)})
