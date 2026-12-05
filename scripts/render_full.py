# -*- coding: utf-8 -*-
"""渲染完整模型 — 多视角 + 局部特写"""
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
    "lsf", os.path.join(os.getcwd(), "linear_stage_full.py"))
lsf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lsf)

parts = lsf.build_all()
shapes = [s for _, s in parts]
comp = Part.makeCompound(shapes)

print("Valid:", comp.isValid())
print("Solids:", len(comp.Solids))

verts, facets = comp.tessellate(0.35)
V = np.array([[v.x, v.y, v.z] for v in verts])
F = np.array(facets)
print("Triangles:", len(F))

fig = plt.figure(figsize=(20, 15))

views = [
    ("Isometric", 26, -58, None),
    ("Front (XZ)", 2, -90, None),
    ("Top (XY)", 88, -90, None),
    ("Right (YZ)", 2, 0, None),
    ("Detail: Motor+Coupling", 18, -35, (160, 300, -40, 40, 10, 70)),
    ("Detail: Nut+TopPlate", 22, -50, (-80, 80, -40, 40, 20, 75)),
]

for i, (title, elev, azim, lim) in enumerate(views, 1):
    ax = fig.add_subplot(2, 3, i, projection="3d")
    tris = V[F]
    pc = Poly3DCollection(tris, alpha=1.0, facecolor="#a8c4dc",
                          edgecolor="#1e2d3d", linewidths=0.08)
    ax.add_collection3d(pc)

    if lim:
        x0, x1, y0, y1, z0, z1 = lim
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_zlim(z0, z1)
        ax.set_box_aspect((x1-x0, y1-y0, z1-z0))
    else:
        ax.set_xlim(V[:, 0].min(), V[:, 0].max())
        ax.set_ylim(V[:, 1].min(), V[:, 1].max())
        ax.set_zlim(V[:, 2].min(), V[:, 2].max())
        ax.set_box_aspect([V[:, 0].ptp(), V[:, 1].ptp(), V[:, 2].ptp()])

    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title, fontsize=12, pad=8)
    ax.set_xlabel("X", fontsize=8)
    ax.set_ylabel("Y", fontsize=8)
    ax.set_zlabel("Z", fontsize=8)
    ax.tick_params(labelsize=7)

plt.tight_layout()
out = os.path.join(os.getcwd(), "full_render.png")
plt.savefig(out, dpi=100, facecolor="white", bbox_inches="tight")
print("RENDER=" + out)
print("DONE_OK")
