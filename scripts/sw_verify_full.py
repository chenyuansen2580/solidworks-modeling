# -*- coding: utf-8 -*-
"""SolidWorks 校验与另存 (完整版)"""
import win32com.client
import pythoncom
import os

sw = win32com.client.Dispatch("SldWorks.Application")
sw.Visible = True
model = sw.ActiveDoc
if model is None:
    raise RuntimeError("no active document")

print("=" * 58)
print("SolidWorks verification")
print("=" * 58)
print("title   :", model.GetTitle)

bodies = model.GetBodies2(0, True)
n = len(bodies) if bodies else 0
print("bodies  :", n)

vol = None
try:
    mp = model.Extension.CreateMassProperty
    if mp:
        vol = mp.Volume * 1e9
        print("volume  : %.2f mm^3" % vol)
        print("area    : %.2f mm^2" % (mp.SurfaceArea * 1e6))
except Exception as e:
    print("massprop: %s" % e)

out = os.path.join(os.getcwd(), "linear_stage_full.SLDPRT")
saved = False
try:
    ok = model.SaveAs2(out, 0, True, False)
    if ok and os.path.exists(out):
        saved = True
        print("saved   :", out, "(%d bytes)" % os.path.getsize(out))
except Exception as e:
    print("SaveAs2 :", e)

if not saved:
    try:
        ok = model.SaveAs(out)
        if ok and os.path.exists(out):
            saved = True
            print("saved   :", out, "(%d bytes)" % os.path.getsize(out))
    except Exception as e:
        print("SaveAs  :", e)

# 视图
try:
    model.ShowNamedView2("*Isometric", 7)
    model.ViewZoomtofit2()
except Exception:
    pass

print("=" * 58)
print("DONE_OK")
