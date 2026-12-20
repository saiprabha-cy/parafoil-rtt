"""Plot one flight (path, height, wind estimate) and make an animated GIF.
Usage: python single_run.py [seed]"""
import sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from simulate import fly

OUT = Path(__file__).resolve().parent.parent / "results"; OUT.mkdir(exist_ok=True)
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 3
r = fly(seed, log=True); L = r["log"]
t, n, e, h, en, ee, wn, we, ewn, ewe, u, ph = L.T
print(f"seed {seed}: miss {r['miss']:.1f} m, flight {r['time']:.0f} s, wind {r['wind']:.1f} m/s")

fig, ax = plt.subplots(2, 2, figsize=(11, 9))
for i, (name, col) in enumerate(zip(["HOMING", "LOITER", "FINAL"], ["C0", "C1", "C2"])):
    m = ph == i; ax[0, 0].plot(e[m], n[m], ".", ms=2, color=col, label=name)
ax[0, 0].plot(0, 0, "r+", ms=14); ax[0, 0].plot(e[0], n[0], "ko", label="release")
ax[0, 0].set(xlabel="East (m)", ylabel="North (m)", title="Ground track", aspect="equal"); ax[0, 0].legend()
ax[0, 1].plot(t, h); ax[0, 1].set(xlabel="time (s)", ylabel="height (m)", title="Height")
ax[1, 0].plot(t, wn, "C0", lw=0.8, label="true N"); ax[1, 0].plot(t, ewn, "C0--", label="estimated N")
ax[1, 0].plot(t, we, "C1", lw=0.8, label="true E"); ax[1, 0].plot(t, ewe, "C1--", label="estimated E")
ax[1, 0].set(xlabel="time (s)", ylabel="wind (m/s)", title="Wind estimate"); ax[1, 0].legend(fontsize=8)
ax[1, 1].plot(t, u, lw=0.8); ax[1, 1].set(xlabel="time (s)", ylabel="brake command", title="Control")
for a in ax.flat: a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(OUT / "single_run.png", dpi=150); plt.close(fig)

fig, a = plt.subplots(figsize=(5, 5))
lim = 1.1 * max(np.abs(e).max(), np.abs(n).max())
a.set(xlim=(-lim, lim), ylim=(-lim, lim), aspect="equal", xlabel="East (m)", ylabel="North (m)")
a.plot(0, 0, "r+", ms=14); a.grid(alpha=0.3)
line, = a.plot([], [], lw=1); dot, = a.plot([], [], "ko")
def frame(i):
    line.set_data(e[:i + 1], n[:i + 1]); dot.set_data([e[i]], [n[i]])
    a.set_title(f"t={t[i]:.0f} s   height={h[i]:.0f} m"); return line, dot
FuncAnimation(fig, frame, frames=range(0, len(t), 25)).save(OUT / "flight.gif", writer=PillowWriter(fps=12))
