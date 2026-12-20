"""Topic 5: riser attachment lug. Own 3-D finite element solver (8-node brick with
incompatible modes, same family as CalculiX C3D8I) + hand calculation + CalculiX deck.

Geometry (mm): plate 40 wide, 4 thick, y from -40 (bolted end) to +20 (free end),
hole diameter 10 at the origin. Load 3924 N = 50 kg x 8 g, pulling in +y."""
import json
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results"; OUT.mkdir(exist_ok=True)
W, T, D, Y_FIX, Y_END = 40.0, 4.0, 10.0, -40.0, 20.0
P = 3924.0
E, NU, YIELD = 71700.0, 0.33, 503.0        # Al 7075-T6 (handbook typical values), MPa


def mesh(nt, nr, nz):
    """nt: elements per side of the square around the hole (even)."""
    half = W / 2
    s = np.linspace(-half, half, nt + 1)[:-1]
    outer = np.vstack([np.c_[np.full(nt, half), s], np.c_[-s, np.full(nt, half)],
                       np.c_[np.full(nt, -half), -s], np.c_[s, np.full(nt, -half)]])
    n_ang = len(outer)
    ang = np.arctan2(outer[:, 1], outer[:, 0])
    inner = D / 2 * np.c_[np.cos(ang), np.sin(ang)]
    f = (np.linspace(0, 1, nr + 1)) ** 1.5                  # finer near the hole
    pts = [tuple(inner[j] + fi * (outer[j] - inner[j])) for fi in f for j in range(n_ang)]
    quads = []
    for i in range(nr):
        for j in range(n_ang):
            a, b = i * n_ang + j, i * n_ang + (j + 1) % n_ang
            quads.append([a, a + n_ang, b + n_ang, b])      # counter-clockwise
    # rectangular strip below the square
    bottom = sorted([k for k in range(nr * n_ang, (nr + 1) * n_ang) if abs(pts[k][1] + half) < 1e-9]
                    + [k for k in range(nr * n_ang, (nr + 1) * n_ang)
                       if abs(pts[k][0] - half) < 1e-9 and abs(pts[k][1] + half) < 1e-9],
                    key=lambda k: pts[k][0])
    bottom = list(dict.fromkeys(bottom))
    corner = nr * n_ang + 0                                 # (+half, -half) is point 0 of side 1
    if abs(pts[corner][0] - half) < 1e-9 and abs(pts[corner][1] + half) < 1e-9 and corner not in bottom:
        bottom.append(corner)
    ny = max(2, int(round((-half - Y_FIX) / (W / nt))))
    prev = bottom
    for m in range(1, ny + 1):
        y = -half + (Y_FIX + half) * m / ny
        row = []
        for k in bottom:
            row.append(len(pts)); pts.append((pts[k][0], y))
        for i in range(len(bottom) - 1):
            quads.append([row[i], row[i + 1], prev[i + 1], prev[i]])
        prev = row
    pts = np.array(pts)
    n2 = len(pts)
    nodes = np.array([[x, y, T * k / nz] for k in range(nz + 1) for x, y in pts])
    elems = np.array([[q[0] + k * n2, q[1] + k * n2, q[2] + k * n2, q[3] + k * n2,
                       q[0] + (k + 1) * n2, q[1] + (k + 1) * n2, q[2] + (k + 1) * n2, q[3] + (k + 1) * n2]
                      for k in range(nz) for q in quads])
    hole = [k * n2 + j for k in range(nz + 1) for j in range(n_ang)]
    return nodes, elems, hole, n2, quads


XI = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
               [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
GP = XI / np.sqrt(3)


def dshape(p):
    d = np.zeros((8, 3))
    for i, (a, b, c) in enumerate(XI):
        x, y, z = p
        d[i] = [a * (1 + b * y) * (1 + c * z), b * (1 + a * x) * (1 + c * z), c * (1 + a * x) * (1 + b * y)]
    return d / 8


def bmat(dN):
    B = np.zeros((6, 3 * len(dN)))
    for i, (x, y, z) in enumerate(dN):
        B[:, 3 * i:3 * i + 3] = [[x, 0, 0], [0, y, 0], [0, 0, z], [y, x, 0], [0, z, y], [z, 0, x]]
    return B


lam = E * NU / ((1 + NU) * (1 - 2 * NU)); mu = E / (2 * (1 + NU))
Cm = np.zeros((6, 6)); Cm[:3, :3] = lam
Cm[np.arange(3), np.arange(3)] += 2 * mu; Cm[np.arange(3, 6), np.arange(3, 6)] = mu


def element(X):
    J0 = dshape((0, 0, 0)).T @ X
    det0, inv0 = np.linalg.det(J0), np.linalg.inv(J0)
    Kuu, Kua, Kaa, store = np.zeros((24, 24)), np.zeros((24, 9)), np.zeros((9, 9)), []
    for g in GP:
        J = dshape(g).T @ X
        det = np.linalg.det(J)
        assert det > 0, "inverted element"
        B = bmat(dshape(g) @ np.linalg.inv(J).T)
        dP = np.diag(-2 * g) @ inv0.T * (det0 / det)        # incompatible modes (Taylor correction)
        G = bmat(dP)
        Kuu += B.T @ Cm @ B * det; Kua += B.T @ Cm @ G * det; Kaa += G.T @ Cm @ G * det
        store.append((B, G))
    R = np.linalg.solve(Kaa, Kua.T)
    return Kuu - Kua @ R, R, store


def solve(nt, nr, nz):
    nodes, elems, hole, n2, quads = mesh(nt, nr, nz)
    ndof = 3 * len(nodes)
    rows, cols, vals, cache = [], [], [], []
    for el in elems:
        K, R, store = element(nodes[el])
        dofs = (3 * el[:, None] + np.arange(3)).ravel()
        rows.append(np.repeat(dofs, 24)); cols.append(np.tile(dofs, 24)); vals.append(K.ravel())
        cache.append((dofs, R, store))
    K = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (ndof, ndof)).tocsr()
    # pin bearing load: cosine pressure on the upper half of the hole
    F = np.zeros(ndof)
    zw = np.ones(nz + 1); zw[[0, -1]] = 0.5
    n_hole = len(hole) // (nz + 1)
    for idx, nd in enumerate(hole):
        x, y = nodes[nd, :2]
        th = np.arctan2(y, x)
        if np.sin(th) > 0:
            w = np.sin(th) * zw[idx // n_hole]
            F[3 * nd] += w * np.cos(th); F[3 * nd + 1] += w * np.sin(th)
    F *= P / F[1::3].sum()
    fixed = np.where(np.abs(nodes[:, 1] - Y_FIX) < 1e-9)[0]
    fdof = (3 * fixed[:, None] + np.arange(3)).ravel()
    free = np.setdiff1d(np.arange(ndof), fdof)
    U = np.zeros(ndof)
    U[free] = spsolve(K[free][:, free].tocsc(), F[free])
    reaction = (K @ U - F)[fdof].reshape(-1, 3).sum(axis=0)
    vm = []
    for dofs, R, store in cache:
        ue = U[dofs]; a = -R @ ue
        s = [Cm @ (B @ ue + G @ a) for B, G in store]
        vm.append(max(np.sqrt(0.5 * ((x - y) ** 2 + (y - z) ** 2 + (z - x) ** 2) + 3 * (u * u + v * v + w * w))
                      for x, y, z, u, v, w in s))
    return nodes, elems, np.array(vm), U, F, fixed, reaction, n2, quads


def write_ccx(path, nodes, elems, F, fixed):
    with open(path, "w") as f:
        f.write("** Riser lug, units mm, N, MPa. Run:  ccx lug\n*NODE, NSET=NALL\n")
        for i, (x, y, z) in enumerate(nodes, 1):
            f.write(f"{i}, {x:.6f}, {y:.6f}, {z:.6f}\n")
        f.write("*ELEMENT, TYPE=C3D8I, ELSET=LUG\n")
        for i, el in enumerate(elems, 1):
            f.write(f"{i}, " + ", ".join(str(n + 1) for n in el) + "\n")
        f.write("*NSET, NSET=FIXED\n" + "".join(f"{n + 1},\n" for n in fixed))
        f.write(f"*MATERIAL, NAME=AL7075\n*ELASTIC\n{E}, {NU}\n*SOLID SECTION, ELSET=LUG, MATERIAL=AL7075\n")
        f.write("*BOUNDARY\nFIXED, 1, 3\n*STEP\n*STATIC\n*CLOAD\n")
        for i, v in enumerate(F):
            if abs(v) > 1e-9:
                f.write(f"{i // 3 + 1}, {i % 3 + 1}, {v:.6f}\n")
        f.write("*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")


if __name__ == "__main__":
    levels = [(6, 4, 2), (10, 8, 2), (16, 12, 3), (24, 18, 3)]
    table = []
    for lv in levels:
        nodes, elems, vm, U, F, fixed, reac, n2, quads = solve(*lv)
        table.append({"elements": int(len(elems)), "nodes": int(len(nodes)), "max_von_mises_MPa": float(vm.max()),
                      "max_displacement_mm": float(np.linalg.norm(U.reshape(-1, 3), axis=1).max())})
        print(table[-1], "reaction", np.round(reac, 1))
    write_ccx(HERE / "lug.inp", nodes, elems, F, fixed)
    net = P / ((W - D) * T)
    hand = {"net_section_stress_MPa": net, "bearing_stress_MPa": P / (D * T),
            "peak_pin_pressure_MPa": 4 * P / (np.pi * D * T)}   # cosine distribution
    change = abs(table[-1]["max_von_mises_MPa"] / table[-2]["max_von_mises_MPa"] - 1) * 100
    res = {"mesh_study": table, "hand_calculation": hand, "change_last_refinement_pct": change,
           "safety_factor_on_yield": YIELD / table[-1]["max_von_mises_MPa"]}
    json.dump(res, open(OUT / "fem.json", "w"), indent=2)
    print(res["hand_calculation"], "change %.1f%%  SF %.2f" % (change, res["safety_factor_on_yield"]))
    top = vm[-len(quads):]
    fig, ax = plt.subplots(figsize=(5.5, 7))
    pc = PolyCollection([nodes[q, :2] for q in quads], array=top, cmap="turbo", edgecolors="k", linewidths=0.2)
    ax.add_collection(pc); ax.autoscale(); ax.set_aspect("equal")
    fig.colorbar(pc, label="von Mises stress (MPa)"); ax.set(xlabel="x (mm)", ylabel="y (mm)",
                                                            title="Riser lug, finest mesh")
    fig.tight_layout(); fig.savefig(OUT / "fem_lug.png", dpi=150)
