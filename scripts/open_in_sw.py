# -*- coding: utf-8 -*-
"""在 SolidWorks 2022 中打开 STEP 文件"""
import sys
import os
import time
import win32com.client
import pythoncom


def open_in_solidworks(step_path):
    step_path = os.path.abspath(step_path)
    if not os.path.exists(step_path):
        raise FileNotFoundError(step_path)

    print("[1/4] 连接 SolidWorks COM ...")
    sw = win32com.client.Dispatch("SldWorks.Application")
    sw.Visible = True
    print("      已连接, 版本:", sw.RevisionNumber)

    print("[2/4] 配置 STEP 导入参数 ...")
    import_data = sw.GetImportFileData(step_path)
    if import_data is None:
        print("      [警告] GetImportFileData 返回 None, 使用默认导入")

    print("[3/4] LoadFile4 打开 ...")
    err = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    # LoadFile4(FileName, ArgString, ImportData, Errors)
    model = sw.LoadFile4(step_path, "r", import_data, err)
    if model is None:
        raise RuntimeError("LoadFile4 返回 None, Errors=%s" % err.value)

    print("[4/4] 校验模型 ...")
    title = model.GetTitle
    path = model.GetPathName
    # 统计实体
    bodies = model.GetBodies2(0, True)  # swSolidBody=0
    n_bodies = len(bodies) if bodies else 0
    print("      标题     :", title)
    print("      路径     :", path)
    print("      实体数   :", n_bodies)

    print("")
    print("SW_TITLE=" + str(title))
    print("SW_PATH=" + str(path))
    print("SW_BODIES=%d" % n_bodies)
    print("DONE_OK")
    return model


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else r"F:\媒体文件\cad\linear_stage.step"
    open_in_solidworks(target)
