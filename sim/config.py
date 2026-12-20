"""All design values in one place. These are OUR OWN assumptions, not Inbound Aerospace data."""
import numpy as np

G = 9.80665
RHO = 1.225                 # kg/m^3, sea-level air density

# Vehicle under canopy
MASS = 57.0                 # kg (50 kg payload module + 7 kg canopy and lines)
S = 10.0                    # m^2 canopy area
SPAN = 4.5                  # m
CHORD = S / SPAN            # m
CL = 0.60                   # assumed lift coefficient at trim
CD = 0.20                   # assumed total drag coefficient (canopy + lines + payload)

GLIDE = CL / CD
V_TOTAL = np.sqrt(2 * MASS * G / (RHO * S * np.hypot(CL, CD)))
VA = V_TOTAL * np.cos(np.arctan(1 / GLIDE))   # m/s horizontal airspeed
VZ = V_TOTAL * np.sin(np.arctan(1 / GLIDE))   # m/s sink rate

# Turn response
MAX_YAW_RATE = np.radians(20.0)   # rad/s at full one-side brake
TAU_TURN = 1.0                    # s
BRAKE_RATE = 1.5                  # full-scale brake per second (winch speed limit, assumed)

# Mission
RELEASE_ALT = 1000.0        # m above target
RELEASE_RADIUS = 800.0      # m, release point is random inside this circle
REQ_MEDIAN_MISS = 100.0     # m, requirement R1

DT = 0.1                    # s

# Guidance tuning
KP, KD = 1.2, 1.0
LOITER_R = 42.0             # m
H_FINAL = 82.0              # m, start of final approach
WIND_FACTOR = 0.9           # fraction of present wind expected over the rest of the descent
ENTRY_FACTOR = 0.99
S_TURN = 52.0               # m of spare path that triggers an S-turn
OVERSHOOT = 25.0            # m
LINE_GAIN = 35.0            # m, line-following look-ahead
