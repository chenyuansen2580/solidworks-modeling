# -*- coding: utf-8 -*-
"""转盘式八工位自动装配机 — 多视角渲染"""
import FreeCAD
import Part
import os
import importlib.util

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

spec = importlib.util.spec_from_file_location(
    "m", os.path.join(os.getcwd(), "rotary_assembly_machine.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def tess(shape, tol=1.5):
    verts, facets = shape.tessellate(tol)
    pts = [(v.x, v.y, v.z) if hasattr(v, 'x') else tuple(v) for v in verts]
    V = np.asarray(pts, dtype=np.float64)
    tri = [[int(i) for i in f] if hasattr(f, '__iter__') else int(f) for f in facets]
    F = np.asarray(tri, dtype=np.int32)
    if F.ndim == 1:
        F = F.reshape(-1, 3)
    return V, F


print("building...")
parts = m.build_all()
comp = Part.makeCompound([s for _, s in parts])
print("valid:", comp.isValid(), "solids:", len(comp.Solids))

print("tessellating...")
V, F = tess(comp, 2.0)
print("triangles:", len(F))

bb = comp.BoundBox
print("bbox: %.0f x %.0f x %.0f" % (bb.XLength, bb.YLength, bb.ZLength))

fig = plt.figure(figsize=(22, 16))

views = [
    ("Isometric", 24, -58, None),
    ("Front (XZ)", 2, -90, None),
    ("Top (XY)", 89, -90, None),
    ("Right (YZ)", 2, 0, None),
]

for i, (title, elev, azim, lim) in enumerate(views, 1):
    ax = fig.add_subplot(2, 2, i, projection="3d")
    pc = Poly3DCollection(V[F], alpha=1.0, facecolor="#a8c4dc",
                          edgecolor="#1a2632", linewidths=0.04)
    ax.add_collection3d(pc)
    ax.set_xlim(bb.XMin, bb.XMax)
    ax.set_ylim(bb.YMin, bb.YMax)
    ax.set_zlim(bb.ZMin, bb.ZMax)
    ax.set_box_aspect([bb.XLength, bb.YLength, bb.ZLength])
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title, fontsize=13, pad=10)
    ax.tick_params(labelsize=7)
    ax.set_xlabel("X", fontsize=8)
    ax.set_ylabel("Y", fontsize=8)
    ax.set_zlabel("Z", fontsize=8)

plt.tight_layout()
out = os.path.join(os.getcwd(), "rotary_overview.png")
plt.savefig(out, dpi=100, facecolor="white", bbox_inches="tight")
print("RENDER=" + out)
print("DONE_OK")
