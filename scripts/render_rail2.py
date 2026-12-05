# -*- coding: utf-8 -*-
"""导轨端面特写 — 看滚珠沟槽轮廓"""
import FreeCAD
import Part
import os
import importlib.util

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

spec = importlib.util.spec_from_file_location('lsf', os.path.join(os.getcwd(), 'linear_stage_full.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def tess(shape, tol=0.15):
    verts, facets = shape.tessellate(tol)
    pts = [(v.x, v.y, v.z) if hasattr(v, 'x') else tuple(v) for v in verts]
    V = np.asarray(pts, dtype=np.float64)
    tri = [[int(i) for i in f] if hasattr(f, '__iter__') else int(f) for f in facets]
    F = np.asarray(tri, dtype=np.int32)
    if F.ndim == 1:
        F = F.reshape(-1, 3)
    return V, F


rail = m.make_rail(m.RAIL_Y_L)
bb = rail.BoundBox
print("rail bbox X %.1f..%.1f Y %.1f..%.1f Z %.1f..%.1f" % (
    bb.XMin, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax))

# 切掉前半段, 露出端面
rail_short = rail.cut(Part.makeBox(300, 200, 200,
                                   FreeCAD.Vector(bb.XMin + 20, bb.YMin - 10, 0)))

fig = plt.figure(figsize=(16, 7))

# 1) 端面正视图 — 看沟槽轮廓
ax1 = fig.add_subplot(1, 2, 1, projection="3d")
V, F = tess(rail_short, 0.12)
pc = Poly3DCollection(V[F], alpha=1.0, facecolor="#c2d8ea",
                      edgecolor="#16202b", linewidths=0.4)
ax1.add_collection3d(pc)
c = V.mean(axis=0)
span = V.max(axis=0) - V.min(axis=0)
# 只框住端面附近
ax1.set_xlim(bb.XMin - 3, bb.XMin + 30)
ax1.set_ylim(bb.YMin - 3, bb.YMax + 3)
ax1.set_zlim(bb.ZMin - 2, bb.ZMax + 3)
ax1.set_box_aspect((33, bb.YLength + 6, bb.ZLength + 5))
ax1.view_init(elev=8, azim=-88)
ax1.set_title("Rail end face — ball grooves", fontsize=12)
ax1.tick_params(labelsize=7)

# 2) 等轴测短段
ax2 = fig.add_subplot(1, 2, 2, projection="3d")
pc2 = Poly3DCollection(V[F], alpha=1.0, facecolor="#c2d8ea",
                       edgecolor="#16202b", linewidths=0.4)
ax2.add_collection3d(pc2)
ax2.set_xlim(bb.XMin - 3, bb.XMin + 60)
ax2.set_ylim(bb.YMin - 4, bb.YMax + 4)
ax2.set_zlim(bb.ZMin - 2, bb.ZMax + 4)
ax2.set_box_aspect((63, bb.YLength + 8, bb.ZLength + 6))
ax2.view_init(elev=22, azim=-58)
ax2.set_title("Rail segment — grooves + holes", fontsize=12)
ax2.tick_params(labelsize=7)

plt.tight_layout()
out = os.path.join(os.getcwd(), "rail_groove.png")
plt.savefig(out, dpi=130, facecolor="white", bbox_inches="tight")
print("RENDER=" + out)
print("DONE_OK")
