# -*- coding: utf-8 -*-
"""零件特写 — 稳健版: 三角化失败则跳过, 并打印诊断"""
import FreeCAD
import Part
import os
import importlib.util
import traceback

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

spec = importlib.util.spec_from_file_location('lsf', os.path.join(os.getcwd(), 'linear_stage_full.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def tess(shape, tol=0.25):
    """返回 (N,3) 顶点数组和 (M,3) 索引数组"""
    raw = shape.tessellate(tol)
    if isinstance(raw, (tuple, list)) and len(raw) == 2:
        verts, facets = raw
    else:
        raise ValueError("unexpected tessellate return: %r" % (type(raw),))

    pts = []
    for v in verts:
        if hasattr(v, 'x'):
            pts.append((v.x, v.y, v.z))
        elif hasattr(v, 'X'):
            pts.append((v.X, v.Y, v.Z))
        else:
            pts.append(tuple(v))
    V = np.asarray(pts, dtype=np.float64)

    tri = []
    for f in facets:
        if hasattr(f, '__iter__'):
            tri.append([int(i) for i in f])
        else:
            tri.append(int(f))
    F = np.asarray(tri, dtype=np.int32)

    if F.ndim == 1:
        # 扁平索引列表 -> 每3个一组
        F = F.reshape(-1, 3)
    return V, F


def section(shape, box_origin, box_size):
    """用一个大盒子切掉一部分, 露出内部"""
    cutter = Part.makeBox(box_size[0], box_size[1], box_size[2],
                          FreeCAD.Vector(*box_origin))
    return shape.cut(cutter)


mm = m.make_motor_mount()
mm_sec = section(mm, (180, 0, 0), (200, 200, 200))

nut = m.make_nut()
nut_sec = section(nut, (-60, 0, 0), (120, 120, 120))

carr = m.make_carriage(m.RAIL_Y_L)
carr_sec = section(carr, (-50, m.RAIL_Y_L, 20), (100, 100, 100))

targets = [
    ("Motor Mount (section)", mm_sec, (22, -62), (200, 262, -40, 40, 5, 78)),
    ("Nut (section)", nut_sec, (25, -58), (-35, 35, -28, 28, 10, 55)),
    ("Carriage (section)", carr_sec, (32, -48), (-34, 34, -30, 30, 26, 54)),
    ("Base Plate (top)", m.make_base_plate(), (58, -70), (-250, 250, -95, 95, -5, 20)),
    ("Rail (end view)", m.make_rail(m.RAIL_Y_L), (16, -84), (-158, -138, -14, 14, 8, 36)),
    ("Screw (thread zoom)", m.make_screw(), (10, -60), (-80, 40, -12, 12, 18, 48)),
]

fig = plt.figure(figsize=(20, 13))
plot_idx = 0

for title, shape, view, lim in targets:
    try:
        Vv, Ff = tess(shape, 0.25)
        if len(Ff) == 0:
            print("SKIP (no faces):", title)
            continue
    except Exception as e:
        print("SKIP (tess fail): %s -> %s" % (title, e))
        continue

    plot_idx += 1
    ax = fig.add_subplot(2, 3, plot_idx, projection="3d")
    pc = Poly3DCollection(Vv[Ff], alpha=1.0, facecolor="#c2d8ea",
                          edgecolor="#16202b", linewidths=0.25)
    ax.add_collection3d(pc)

    x0, x1, y0, y1, z0, z1 = lim
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_zlim(z0, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
    ax.view_init(elev=view[0], azim=view[1])
    ax.set_title(title, fontsize=11, pad=6)
    ax.tick_params(labelsize=6)
    print("OK:", title, "tris=", len(Ff))

plt.tight_layout()
out = os.path.join(os.getcwd(), "parts_section.png")
plt.savefig(out, dpi=105, facecolor="white", bbox_inches="tight")
print("RENDER=" + out)
print("DONE_OK")
