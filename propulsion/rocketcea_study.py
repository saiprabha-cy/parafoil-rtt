"""NOT RUN in the package build (needs:  pip install rocketcea ).
Ideal vacuum Isp of MMH / N2O4 against mixture ratio, using NASA CEA."""
from rocketcea.cea_obj import CEA_Obj
import matplotlib.pyplot as plt

PC_PSIA, EPS = 150, 50            # chamber pressure and nozzle area ratio (assumed)
cea = CEA_Obj(oxName="N2O4", fuelName="MMH")
mr = [1.0 + 0.1 * i for i in range(16)]
isp = [cea.get_Isp(Pc=PC_PSIA, MR=m, eps=EPS) for m in mr]
best = max(range(len(mr)), key=lambda i: isp[i])
print(f"best O/F = {mr[best]:.1f}, ideal vacuum Isp = {isp[best]:.1f} s (real engines are lower)")
plt.plot(mr, isp); plt.xlabel("O/F mass ratio"); plt.ylabel("ideal vacuum Isp (s)"); plt.grid()
plt.savefig("cea_isp.png", dpi=150)
