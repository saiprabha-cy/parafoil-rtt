"""Read a CalculiX result (lug.frd) next to its input deck (lug.inp) and write lug_ccx.vtk for ParaView.
Usage:  python ccx_post.py <folder containing lug.inp and lug.frd>   (writes lug_ccx.vtk and ccx_summary.json there)"""
import json, sys
from pathlib import Path
import numpy as np

folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
inp = (folder / "lug.inp").read_text().splitlines()
nodes, elems, mode = [], [], None
for line in inp:
    if line.startswith("*"):
        mode = "N" if line.upper().startswith("*NODE,") else "E" if line.upper().startswith("*ELEMENT") else None
        continue
    p = line.replace(",", " ").split()
    if mode == "N" and len(p) == 4:
        nodes.append([float(x) for x in p[1:]])
    elif mode == "E" and len(p) == 9:
        elems.append([int(x) - 1 for x in p[1:]])
nodes, elems = np.array(nodes), np.array(elems)


def parse(name):
    res, on = {}, False
    for l in (folder / "lug.frd").read_text().splitlines():
        if l.startswith(" -4  " + name):
            on = True
        elif on and l.startswith(" -3"):
            break
        elif on and l.startswith(" -1"):
            n = int(l[3:13]); res[n] = [float(l[13 + 12 * k:25 + 12 * k]) for k in range((len(l) - 13) // 12)]
    return np.array([res[i + 1] for i in range(len(nodes))])


S, U = parse("STRESS"), parse("DISP")[:, :3]
vm = np.sqrt(0.5 * ((S[:, 0] - S[:, 1]) ** 2 + (S[:, 1] - S[:, 2]) ** 2 + (S[:, 2] - S[:, 0]) ** 2)
             + 3 * (S[:, 3] ** 2 + S[:, 4] ** 2 + S[:, 5] ** 2))
with open(folder / "lug_ccx.vtk", "w") as f:
    f.write("# vtk DataFile Version 3.0\nCalculiX lug\nASCII\nDATASET UNSTRUCTURED_GRID\n")
    f.write("POINTS %d float\n" % len(nodes)); np.savetxt(f, nodes, fmt="%.6g")
    f.write("CELLS %d %d\n" % (len(elems), 9 * len(elems)))
    for e in elems: f.write("8 " + " ".join(map(str, e)) + "\n")
    f.write("CELL_TYPES %d\n" % len(elems) + "12\n" * len(elems))
    f.write("POINT_DATA %d\nSCALARS von_mises_MPa float 1\nLOOKUP_TABLE default\n" % len(nodes)); np.savetxt(f, vm, fmt="%.6g")
    f.write("VECTORS displacement_mm float\n"); np.savetxt(f, U, fmt="%.6g")
out = {"nodes": len(nodes), "elements": len(elems), "max_von_mises_MPa_nodal": float(vm.max()),
       "max_displacement_mm": float(np.linalg.norm(U, axis=1).max())}
json.dump(out, open(folder / "ccx_summary.json", "w"), indent=2); print(out)
