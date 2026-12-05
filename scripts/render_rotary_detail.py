# -*- coding: utf-8 -*-
"""转盘式自动装配机 — 局部特写"""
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


def tess(shape, tol=1.2):
    verts, facets = shape.tessellate(tol)
    pts = [(v.x, v.y, v.z) if hasattr(v, 'x') else tuple(v) for v in verts]
    V = np.asarray(pts, dtype=np.float64)
    tri = [[int(i) for i in f] if hasattr(f, '__iter__') else int(f) for f in facets]
    F = np.asarray(tri, dtype=np.int32)
    if F.ndim == 1:
        F = F.reshape(-1, 3)
    return V, F


# 关键部件
turntable = m.make_turntable()
fixtures = [m.make_fixture(i) for i in range(8)]
idx = m.make_indexer()
press = m.make_press()
ccd = m.make_ccd()
feeder = m.make_feeder()

groups = [
    ("Turntable + 8 Fixtures", [turntable] + fixtures, (32, -50), None),
    ("Indexer + Servo Drive", [idx, m.make_servo_drive()], (18, -60), None),
    ("Press Station (ST4)", [press], (20, -55), None),
    ("CCD Station (ST6)", [ccd], (18, -50), None),
    ("Feeder + Track (ST1)", [feeder], (25, -60), None),
    ("Turntable Top View", [turntable] + fixtures, (89, -90), None),
]

fig = plt.figure(figsize=(21, 13))

for i, (title, shapes, view, lim) in enumerate(groups, 1):
    ax = fig.add_subplot(2, 3, i, projection="3d")
    comp = Part.makeCompound(shapes)
    V, F = tess(comp, 1.2)
    pc = Poly3DCollection(V[F], alpha=1.0, facecolor="#b8d0e4",
                          edgecolor="#16202b", linewidths=0.15)
    ax.add_collection3d(pc)

    bb = comp.BoundBox
    cx = (bb.XMin + bb.XMax) / 2
    cy = (bb.YMin + bb.YMax) / 2
    cz = (bb.ZMin + bb.ZMax) / 2
    sx = bb.XLength * 0.6
    sy = bb.YLength * 0.6
    sz = bb.ZLength * 0.6
    ax.set_xlim(cx-sx, cx+sx)
    ax.set_ylim(cy-sy, cy+sy)
    ax.set_zlim(cz-sz, cz+sz)
    ax.set_box_aspect([bb.XLength, bb.YLength, max(bb.ZLength, 1)])
    ax.view_init(elev=view[0], azim=view[1])
    ax.set_title("%s\n%d tris" % (title, len(F)), fontsize=10, pad=6)
    ax.tick_params(labelsize=6)

plt.tight_layout()
out = os.path.join(os.getcwd(), "rotary_details.png")
plt.savefig(out, dpi=105, facecolor="white", bbox_inches="tight")
print("RENDER=" + out)
print("DONE_OK")
