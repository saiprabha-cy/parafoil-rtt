"""Convert the FreeCAD-exported .vtu (zlib+base64 appended data) to a legacy .vtk that every ParaView version reads.
Usage: python vtu_to_vtk.py in.vtu out.vtk"""
import re, sys, zlib, base64, struct
import numpy as np

src = open(sys.argv[1], "rb").read()
head = src.decode("latin1")
app = src[src.index(b"<AppendedData"):]
data = app[app.index(b"_") + 1: app.rindex(b"</AppendedData>")].strip()
DT = {"Float64": "<f8", "Float32": "<f4", "Int64": "<i8", "Int32": "<i4", "UInt8": "u1", "UInt32": "<u4", "UInt64": "<u8", "Int8": "i1"}


def read(offset, dtype):
    p = offset
    hdr = base64.b64decode(data[p:p + 24])
    nb, bs, last = struct.unpack("<3I", hdr[:12])
    hlen = 4 * (3 + nb)
    nchar = (hlen + 2) // 3 * 4
    hdr = base64.b64decode(data[p:p + nchar])
    sizes = struct.unpack("<%dI" % nb, hdr[12:12 + 4 * nb])
    body = base64.b64decode(data[p + nchar:p + nchar + (sum(sizes) + 2) // 3 * 4])
    out, q = b"", 0
    for sz in sizes:
        out += zlib.decompress(body[q:q + sz]); q += sz
    return np.frombuffer(out, dtype=np.dtype(dtype))


arrs = {}
for m in re.finditer(r'<DataArray ([^>]*)>', head):
    a = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
    if "offset" not in a:
        continue
    v = read(int(a["offset"]), DT[a["type"]])
    nc = int(a.get("NumberOfComponents", 1))
    arrs[a["Name"]] = v.reshape(-1, nc) if nc > 1 else v
pts = arrs["Points"]; conn = arrs["connectivity"]; offs = arrs["offsets"]; types = arrs["types"]
n = len(offs)
with open(sys.argv[2], "w") as f:
    f.write("# vtk DataFile Version 3.0\nFreeCAD FEM result\nASCII\nDATASET UNSTRUCTURED_GRID\n")
    f.write("POINTS %d double\n" % len(pts)); np.savetxt(f, pts, fmt="%.9g")
    f.write("CELLS %d %d\n" % (n, len(conn) + n))
    s0 = 0
    for e in offs:
        f.write("%d %s\n" % (e - s0, " ".join(map(str, conn[s0:e])))); s0 = e
    f.write("CELL_TYPES %d\n" % n); np.savetxt(f, types, fmt="%d")
    f.write("POINT_DATA %d\n" % len(pts))
    for name, v in arrs.items():
        if name in ("Points", "connectivity", "offsets", "types") or len(v) != len(pts):
            continue
        tag = name.replace(" ", "_")
        if v.ndim == 1:
            f.write("SCALARS %s double 1\nLOOKUP_TABLE default\n" % tag); np.savetxt(f, v, fmt="%.9g")
        elif v.shape[1] == 3:
            f.write("VECTORS %s double\n" % tag); np.savetxt(f, v, fmt="%.9g")
vm = arrs["von Mises Stress"]; um = arrs["Displacement Magnitude"]
print("points", len(pts), "cells", n, "types", set(types.tolist()))
print("von Mises max %.4g (file units)  displacement max %.4g" % (vm.max(), um.max()))
