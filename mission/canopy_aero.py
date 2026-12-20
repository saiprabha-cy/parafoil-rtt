"""Topic 7: drag polar of the parafoil system from finite-wing theory
(Helmbold lift slope for low aspect ratio + induced, profile, line and payload drag).
All coefficients marked 'assumed' are typical textbook-level guesses, not measurements."""
import numpy as np
from common import *

S, B = 10.0, 4.5
AR = B ** 2 / S
E_OSWALD = 0.75            # assumed
CL0 = 0.25                 # assumed lift coefficient at zero incidence (cambered section, rigged)
CD_PROFILE = 0.06          # assumed (ram-air canopy with open leading edge)
CD_LINES = 0.04            # assumed, referred to S
CDA_PAYLOAD = 0.25         # m^2, assumed

a2d = 2 * np.pi
a = a2d / (np.sqrt(1 + (a2d / (np.pi * AR)) ** 2) + a2d / (np.pi * AR))
alpha = np.radians(np.linspace(-2, 14, 161))
CL = CL0 + a * alpha
CD = CD_PROFILE + CD_LINES + CDA_PAYLOAD / S + CL ** 2 / (np.pi * AR * E_OSWALD)
glide = CL / CD
i = int(np.argmin(abs(CL - 0.60)))
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
ax[0].plot(CD, CL); ax[0].plot(CD[i], CL[i], "ro"); ax[0].set(xlabel="CD", ylabel="CL", title="Drag polar")
ax[1].plot(np.degrees(alpha), glide); ax[1].set(xlabel="incidence (deg)", ylabel="glide ratio", title="Glide ratio")
for x in ax: x.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(OUT / "canopy_polar.png", dpi=150)
save("aero", {"aspect_ratio": AR, "lift_slope_per_rad": float(a), "CD_at_CL0.6": float(CD[i]),
              "glide_ratio_at_CL0.6": float(glide[i]), "simulator_glide_ratio": 3.0,
              "max_glide_ratio": float(glide.max())})
