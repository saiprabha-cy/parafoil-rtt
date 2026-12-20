"""Writes an OpenFOAM O-grid mesh around a NACA 4415 section (chord 2.22 m) directly
into case/constant/polyMesh, and checks every cell is closed with positive volume.
Run:  python make_mesh.py"""
from pathlib import Path
import numpy as np

CHORD, SPAN_Z = 2.22, 0.1
NS, NR = 100, 80          # cells per surface (upper/lower), radial cells
FIRST = 2.8e-3            # m, first cell height (wall functions, y+ about 50)
R_FAR = 20 * CHORD


def surface():
    m, p, t = 0.04, 0.4, 0.15
    x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, NS + 1)))
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    yc = np.where(x < p, m / p**2 * (2 * p * x - x**2), m / (1 - p)**2 * (1 - 2 * p + 2 * p * x - x**2))
    th = np.arctan(np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p)**2 * (p - x)))
    up = np.c_[x - yt * np.sin(th), yc + yt * np.cos(th)]
    lo = np.c_[x + yt * np.sin(th), yc - yt * np.cos(th)]
    # loop: trailing edge -> lower side -> leading edge -> upper side (clockwise)
    return np.vstack([lo[::-1][:-1], up[:-1]]) * CHORD


def stretch():
    lo, hi = 1.0001, 2.0
    for _ in range(100):
        r = (lo + hi) / 2
        total = FIRST * (r**NR - 1) / (r - 1)
        lo, hi = (r, hi) if total < R_FAR else (lo, r)
    d = FIRST * (r ** np.arange(NR + 1) - 1) / (r - 1)
    return d / d[-1] * R_FAR


def grid():
    s = surface(); n = len(s)
    tang = np.roll(s, -1, 0) - np.roll(s, 1, 0)
    nrm = np.c_[-tang[:, 1], tang[:, 0]]
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    centre = np.array([0.5 * CHORD, 0.0])
    nrm[0] = [1.0, 0.0]                                        # sharp trailing edge
    if np.dot(nrm[n // 2], s[n // 2] - centre) < 0:
        nrm = -nrm; nrm[0] = [1.0, 0.0]
    ang = np.unwrap(np.arctan2(nrm[:, 1], nrm[:, 0]))
    uniform = ang[0] + np.sign(ang[-1] - ang[0]) * 2 * np.pi * np.arange(n) / n
    far_ang = 0.5 * ang + 0.5 * uniform
    far = centre + R_FAR * np.c_[np.cos(far_ang), np.sin(far_ang)]
    d = stretch()
    g = np.zeros((NR + 1, n, 2))
    for i, di in enumerate(d):
        w = min(1.0, di / (3 * CHORD))
        w = w * w * (3 - 2 * w)                                 # smooth blend
        straight = s + (di / R_FAR) * (far - s)
        g[i] = (1 - w) * (s + di * nrm) + w * straight
    g[-1] = far
    return g


def build():
    g = grid(); n = g.shape[1]
    a0 = g[0, :, 0], g[0, :, 1]
    area = 0.5 * np.sum(g[0, :, 0] * np.roll(g[0, :, 1], -1) - np.roll(g[0, :, 0], -1) * g[0, :, 1])
    if area < 0:                  # orient the loop so that (radial, loop, z) is right-handed
        g = np.concatenate([g[:, :1], g[:, :0:-1]], axis=1)
    pts = np.array([[x, y, z] for z in (0.0, SPAN_Z) for i in range(NR + 1) for x, y in g[i]])
    per = (NR + 1) * n
    P = lambda i, j, k: k * per + i * n + j % n
    C = lambda i, j: i * n + j % n
    internal, wall, outer, sides = [], [], [], []
    for i in range(NR):
        for j in range(n):
            c = C(i, j)
            if i < NR - 1:      # face towards increasing radius
                internal.append((c, C(i + 1, j), [P(i+1,j,0), P(i+1,j+1,0), P(i+1,j+1,1), P(i+1,j,1)]))
            nb = C(i, j + 1)    # face towards increasing loop index
            f = [P(i,j+1,0), P(i,j+1,1), P(i+1,j+1,1), P(i+1,j+1,0)]
            internal.append((c, nb, f) if c < nb else (nb, c, f[::-1]))
            sides.append((c, [P(i,j,0), P(i,j+1,0), P(i+1,j+1,0), P(i+1,j,0)]))
            sides.append((c, [P(i,j,1), P(i+1,j,1), P(i+1,j+1,1), P(i,j+1,1)]))
    for j in range(n):
        wall.append((C(0, j), [P(0,j,0), P(0,j,1), P(0,j+1,1), P(0,j+1,0)]))
        outer.append((C(NR - 1, j), [P(NR,j,0), P(NR,j+1,0), P(NR,j+1,1), P(NR,j,1)]))
    internal.sort(key=lambda t: (t[0], t[1]))
    return pts, internal, wall, outer, sides, NR * n


def check(pts, internal, wall, outer, sides, nc):
    """Outward face normals must sum to zero for each cell; volumes must be positive."""
    faces = [f for *_, f in internal] + [f for _, f in wall + outer + sides]
    own = [t[0] for t in internal] + [c for c, _ in wall + outer + sides]
    q = pts[np.array(faces)]
    Sf = 0.5 * np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    Cf = q.mean(axis=1)
    closure, vol = np.zeros((nc, 3)), np.zeros(nc)
    flux = np.einsum("ij,ij->i", Sf, Cf) / 3
    np.add.at(closure, own, Sf); np.add.at(vol, own, flux)
    nb = [t[1] for t in internal]
    np.add.at(closure, nb, -Sf[:len(nb)]); np.add.at(vol, nb, -flux[:len(nb)])
    assert np.abs(closure).max() < 1e-8, "open cell"
    assert vol.min() > 0, f"negative volume, min {vol.min()}, bad cells {(vol <= 0).sum()}"
    r = SPAN_Z * np.pi * R_FAR**2
    assert 0.98 < vol.sum() / r < 1.01, f"total volume ratio {vol.sum() / r}"
    return vol


def header(cls, obj):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    location \"constant/polyMesh\";\n    object {obj};\n}}\n\n"


def write(out, pts, internal, wall, outer, sides, nc):
    faces = [f for *_, f in internal] + [f for _, f in wall + outer + sides]
    own = [t[0] for t in internal] + [c for c, _ in wall + outer + sides]
    nb = [t[1] for t in internal]
    lst = lambda items: f"{len(items)}\n(\n" + "\n".join(items) + "\n)\n"
    (out / "points").write_text(header("vectorField", "points") + lst([f"({x:.9g} {y:.9g} {z:.9g})" for x, y, z in pts]))
    (out / "faces").write_text(header("faceList", "faces") + lst([f"4({' '.join(map(str, f))})" for f in faces]))
    (out / "owner").write_text(header("labelList", "owner") + lst(list(map(str, own))))
    (out / "neighbour").write_text(header("labelList", "neighbour") + lst(list(map(str, nb))))
    start, blocks = len(internal), []
    for name, typ, group in (("airfoil", "wall", wall), ("farfield", "patch", outer), ("frontAndBack", "empty", sides)):
        blocks.append(f"    {name}\n    {{\n        type {typ};\n        nFaces {len(group)};\n        startFace {start};\n    }}")
        start += len(group)
    (out / "boundary").write_text(header("polyBoundaryMesh", "boundary") + "3\n(\n" + "\n".join(blocks) + "\n)\n")


if __name__ == "__main__":
    data = build()
    vol = check(data[0], *data[1:])
    out = Path(__file__).resolve().parent / "case" / "constant" / "polyMesh"
    out.mkdir(parents=True, exist_ok=True)
    write(out, *data)
    print(f"mesh OK: {data[-1]} cells, all closed, min volume {vol.min():.2e} m^3")
