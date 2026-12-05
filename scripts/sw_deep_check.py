# -*- coding: utf-8 -*-
"""SolidWorks 模型完整性深度校验"""
import win32com.client
import pythoncom

sw = win32com.client.Dispatch("SldWorks.Application")
sw.Visible = True
model = sw.ActiveDoc
if model is None:
    raise RuntimeError("no doc")

print("=" * 62)
print("SOLIDWORKS 深度校验")
print("=" * 62)
print("文档标题   :", model.GetTitle)
print("文档类型   :", model.GetType, "(1=Part, 2=Assembly, 3=Drawing)")

bodies = model.GetBodies2(0, True)
print("实体数量   :", len(bodies) if bodies else 0)

# 每个实体的详细信息
if bodies:
    for i, b in enumerate(bodies):
        try:
            name = b.Name
        except Exception:
            name = "body%d" % i
        try:
            vol = b.GetVolume() if hasattr(b, 'GetVolume') else None
        except Exception:
            vol = None
        try:
            nf = b.GetFaceCount() if hasattr(b, 'GetFaceCount') else None
        except Exception:
            nf = None
        print("  实体%d: name=%-20s faces=%s" % (i, name, nf))

# 质量属性
mp = model.Extension.CreateMassProperty
print()
print("体积       : %.2f mm^3" % (mp.Volume * 1e9))
print("表面积     : %.2f mm^2" % (mp.SurfaceArea * 1e6))
print("质心       : (%.2f, %.2f, %.2f) mm" % (
    mp.CenterOfMass[0] * 1000,
    mp.CenterOfMass[1] * 1000,
    mp.CenterOfMass[2] * 1000))

# 包围盒
try:
    box = model.Extension.GetBox(0)
    if box:
        print("包围盒     : %s" % (box,))
except Exception:
    pass

# 特征树统计
print()
try:
    feat = model.FirstFeature
    n_feat = 0
    names = []
    while feat and n_feat < 50:
        names.append(feat.Name)
        feat = feat.GetNextFeature
        n_feat += 1
    print("特征数     :", n_feat)
    print("特征列表   :", ", ".join(names[:15]))
except Exception as e:
    print("特征树读取 :", e)

# 面统计 (按类型)
print()
try:
    fcount = {}
    for b in (bodies or []):
        for f in b.GetFaces():
            t = f.GetSurface().GetType() if hasattr(f, 'GetSurface') else 'unknown'
            fcount[t] = fcount.get(t, 0) + 1
    print("面类型分布 :", fcount)
except Exception as e:
    print("面统计失败 :", e)

print("=" * 62)
print("DONE_OK")
