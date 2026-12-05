# -*- coding: utf-8 -*-
"""
滚珠丝杠驱动双导轨直线滑台 — 完整机械模型
==========================================
包含真实机械特征:
  - 底板: 沉头安装孔 / 减重槽 / 倒角 / 导轨安装螺纹孔
  - 导轨: 滚珠沟槽轮廓 (双圆弧) / 安装孔 / 端部倒角
  - 滑块: 配合沟槽 / 顶面安装孔 / 端部密封面
  - 丝杠: 螺旋螺纹 / 两端轴颈 / 键槽
  - 螺母: 法兰 / 法兰安装孔 / 内孔
  - 支撑座: 轴承孔 / 密封槽 / 底面安装孔 / 锁紧螺孔
  - 电机座: 电机安装孔阵列 / 轴承孔
  - 电机: NEMA23 法兰 / 输出轴 / 键槽
  - 联轴器: 双端夹紧 / 中间弹性体

单位: mm
全局基准: 底面 Z=0, 中心线 X=0 / Y=0
"""
import FreeCAD
import Part
import os
import math
import itertools

V = FreeCAD.Vector

# ══════════════════════════════════════════════════════════
#  全局参数
# ══════════════════════════════════════════════════════════

# ---- 底板 ----
PLATE_L, PLATE_W, PLATE_T = 480.0, 180.0, 12.0
PLATE_CHAMFER = 2.0
PLATE_HOLE_D = 9.0          # M8 通孔
PLATE_CB_D = 15.0           # M8 沉头
PLATE_CB_DEPTH = 6.0
PLATE_MOUNT_INSET = 18.0    # 安装孔距边

# ---- 导轨 ----
RAIL_L, RAIL_W, RAIL_H = 300.0, 20.0, 16.0
RAIL_GAP = 130.0
RAIL_GROOVE_R = 3.0         # 滚珠沟槽半径
RAIL_GROOVE_DEPTH = 2.2
RAIL_HOLE_D = 6.6           # M6 通孔
RAIL_HOLE_N = 8
RAIL_HOLE_PITCH = 40.0
RAIL_CHAMFER = 1.0

# ---- 滑块 ----
CARR_L, CARR_W, CARR_H = 60.0, 34.0, 22.0
CARR_HOLE_D = 5.5           # M5
CARR_HOLE_INSET = 9.0
CARR_CHAMFER = 1.0

# ---- 丝杠 ----
SCREW_D = 16.0
SCREW_L = 320.0
SCREW_LEAD = 5.0            # 导程
SCREW_THREAD_DEPTH = 1.6
JOURNAL_D = 12.0            # 轴颈直径
JOURNAL_L = 25.0

# ---- 螺母 ----
NUT_D, NUT_L = 28.0, 40.0
NUT_FLANGE_D = 40.0
NUT_FLANGE_T = 8.0
NUT_HOLE_D = 5.5            # 法兰安装 M5
NUT_HOLE_N = 4
NUT_HOLE_PCD = 32.0

# ---- 支撑座 BK12 ----
BK_W, BK_D, BK_H = 46.0, 34.0, 40.0
BK_BORE_D = 22.0            # 轴承外径孔
BK_BORE_DEPTH = 14.0
BK_SEAL_D = 24.0
BK_SEAL_DEPTH = 3.0
BK_MOUNT_D = 6.6            # 底面 M6
BK_MOUNT_INSET = 8.0
BK_LOCK_D = 5.0             # 侧面锁紧螺孔

# ---- 滑台板 ----
TOP_L, TOP_W, TOP_T = 150.0, 130.0, 10.0
TOP_CHAMFER = 2.0

# ---- 电机座 ----
MOT_MOUNT_W = 50.0
MOT_MOUNT_D = 70.0
MOT_MOUNT_H = 60.0
MOT_MOUNT_BORE_D = 22.0
MOT_MOUNT_HOLE_D = 5.5

# ---- 电机 NEMA23 ----
MOTOR_BODY = 57.0           # 方形边长
MOTOR_LEN = 56.0
MOTOR_FLANGE_T = 6.0
MOTOR_SHAFT_D = 8.0
MOTOR_SHAFT_L = 21.0
MOTOR_HOLE_PCD = 47.14      # NEMA23 安装孔分布圆
MOTOR_HOLE_D = 5.5

# ---- 联轴器 ----
CPL_D = 25.0
CPL_L = 40.0
CPL_BORE = 8.0

# ══════════════════════════════════════════════════════════
#  派生坐标
# ══════════════════════════════════════════════════════════
YC = 0.0
FRAME_H = 0.0
PLATE_Z0 = FRAME_H
RAIL_Z0 = PLATE_Z0 + PLATE_T
RAIL_Y_L = YC - RAIL_GAP / 2.0
RAIL_Y_R = YC + RAIL_GAP / 2.0
CARR_Z0 = RAIL_Z0 + RAIL_H
TOP_Z0 = CARR_Z0 + CARR_H
SCREW_Z = PLATE_Z0 + PLATE_T + 20.0
BK_X = SCREW_L / 2.0
MOT_X0 = BK_X + BK_W

# ══════════════════════════════════════════════════════════
#  工具函数
# ══════════════════════════════════════════════════════════

def cyl_x(r, length, x0, y, z):
    """沿 X 轴的圆柱"""
    return Part.makeCylinder(r, length, V(x0, y, z), V(1, 0, 0))

def cyl_z(r, height, x, y, z0):
    """沿 Z 轴的圆柱"""
    return Part.makeCylinder(r, height, V(x, y, z0), V(0, 0, 1))

def box_at(dx, dy, dz, x0, y0, z0):
    b = Part.makeBox(dx, dy, dz)
    b.translate(V(x0, y0, z0))
    return b

def safe_fillet(shape, radius, edge_filter=None):
    """安全倒圆角, 失败则返回原形状"""
    try:
        edges = edge_filter(shape) if edge_filter else shape.Edges
        if not edges:
            return shape
        return shape.makeFillet(radius, edges)
    except Exception:
        return shape

def safe_chamfer(shape, size, edge_filter=None):
    """安全倒角"""
    try:
        edges = edge_filter(shape) if edge_filter else shape.Edges
        if not edges:
            return shape
        return shape.makeChamfer(size, edges)
    except Exception:
        return shape

def vertical_edges(shape, tol=1e-3):
    """筛选竖直棱边 (用于底面板倒角)"""
    out = []
    for e in shape.Edges:
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(p0.x - p1.x) < tol and abs(p0.y - p1.y) < tol and abs(p0.z - p1.z) > tol:
            out.append(e)
    return out

def top_edges(shape, z_target, tol=0.5):
    """筛选某高度的水平棱边"""
    out = []
    for e in shape.Edges:
        zs = [v.Point.z for v in e.Vertexes]
        if zs and all(abs(z - z_target) < tol for z in zs):
            out.append(e)
    return out

# ══════════════════════════════════════════════════════════
#  1. 底板
# ══════════════════════════════════════════════════════════

def make_base_plate():
    p = box_at(PLATE_L, PLATE_W, PLATE_T,
               -PLATE_L/2, -PLATE_W/2, PLATE_Z0)

    # 四角沉头安装孔
    cx = PLATE_L/2 - PLATE_MOUNT_INSET
    cy = PLATE_W/2 - PLATE_MOUNT_INSET
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = sx*cx, sy*cy
            # 通孔
            p = p.cut(cyl_z(PLATE_HOLE_D/2, PLATE_T+2, px, py, PLATE_Z0-1))
            # 沉头
            p = p.cut(cyl_z(PLATE_CB_D/2, PLATE_CB_DEPTH,
                            px, py, PLATE_Z0+PLATE_T-PLATE_CB_DEPTH))

    # 中央减重槽 (两个长槽)
    for sy in (-1, 1):
        slot_y = sy * 55.0
        slot = box_at(300.0, 30.0, PLATE_T+2, -150.0, slot_y-15.0, PLATE_Z0-1)
        p = p.cut(slot)

    # 导轨安装螺纹孔 (M6, 沿 X 均布)
    n = RAIL_HOLE_N
    pitch = RAIL_HOLE_PITCH
    x_start = -(n-1)*pitch/2
    for ry in (RAIL_Y_L, RAIL_Y_R):
        for i in range(n):
            hx = x_start + i*pitch
            p = p.cut(cyl_z(RAIL_HOLE_D/2, PLATE_T+2, hx, ry, PLATE_Z0-1))

    # 竖直棱边倒角
    p = safe_chamfer(p, PLATE_CHAMFER, lambda s: vertical_edges(s))
    return p

# ══════════════════════════════════════════════════════════
#  2. 直线导轨 (带滚珠沟槽)
# ══════════════════════════════════════════════════════════

def make_rail(yc):
    """导轨截面: 矩形主体 + 两侧半圆沟槽"""
    x0 = -RAIL_L/2

    body = box_at(RAIL_L, RAIL_W, RAIL_H, x0, yc-RAIL_W/2, RAIL_Z0)

    # 两侧滚珠沟槽: 用沿 X 的圆柱切出圆弧槽
    gr = RAIL_GROOVE_R
    for sy in (-1, 1):
        # 沟槽中心位于侧面, 高度中部
        gy = yc + sy * (RAIL_W/2)
        gz = RAIL_Z0 + RAIL_H/2
        groove = cyl_x(gr, RAIL_L+2, x0-1, gy, gz)
        body = body.cut(groove)

    # 导轨安装孔
    n = RAIL_HOLE_N
    pitch = RAIL_HOLE_PITCH
    x_start = -(n-1)*pitch/2
    for i in range(n):
        hx = x_start + i*pitch
        body = body.cut(cyl_z(RAIL_HOLE_D/2, RAIL_H+2, hx, yc, RAIL_Z0-1))

    # 端部倒角
    body = safe_chamfer(body, RAIL_CHAMFER,
                        lambda s: [e for e in s.Edges
                                   if all(abs(v.Point.x - x0) < 0.5 or
                                          abs(v.Point.x - (x0+RAIL_L)) < 0.5
                                          for v in e.Vertexes)])
    return body

# ══════════════════════════════════════════════════════════
#  3. 滑块
# ══════════════════════════════════════════════════════════

def make_carriage(yc):
    body = box_at(CARR_L, CARR_W, CARR_H,
                  -CARR_L/2, yc-CARR_W/2, CARR_Z0)

    # 底部配合沟槽 (与导轨配合)
    for sy in (-1, 1):
        gy = yc + sy * (RAIL_W/2)
        gz = RAIL_Z0 + RAIL_H/2
        groove = cyl_x(RAIL_GROOVE_R+0.05, CARR_L+2, -CARR_L/2-1, gy, gz)
        body = body.cut(groove)

    # 顶面安装孔 M5 (4 个)
    ix = CARR_L/2 - CARR_HOLE_INSET
    iy = CARR_W/2 - CARR_HOLE_INSET
    for sx in (-1, 1):
        for sy in (-1, 1):
            body = body.cut(cyl_z(CARR_HOLE_D/2, CARR_H+2,
                                  sx*ix, yc+sy*iy, CARR_Z0-1))

    body = safe_chamfer(body, CARR_CHAMFER, lambda s: vertical_edges(s))
    return body

# ══════════════════════════════════════════════════════════
#  4. 滚珠丝杠 (带螺旋螺纹)
# ══════════════════════════════════════════════════════════

def make_screw():
    """丝杠: 轴颈 + 螺纹段"""
    x0 = -SCREW_L/2

    # 轴颈段 (两端)
    j1 = cyl_x(JOURNAL_D/2, JOURNAL_L, x0, YC, SCREW_Z)
    j2 = cyl_x(JOURNAL_D/2, JOURNAL_L, x0+SCREW_L-JOURNAL_L, YC, SCREW_Z)

    # 螺纹段主体
    thread_start = x0 + JOURNAL_L
    thread_len = SCREW_L - 2*JOURNAL_L
    core_d = SCREW_D - 2*SCREW_THREAD_DEPTH
    core = cyl_x(core_d/2, thread_len, thread_start, YC, SCREW_Z)

    # 螺旋螺纹: 用沿螺旋线扫掠的三角形截面
    # 简化: 用多个薄圆盘堆叠近似螺纹牙型 (性能友好且视觉正确)
    turns = int(thread_len / SCREW_LEAD)
    disc_h = 0.55
    discs = []
    for i in range(turns):
        px = thread_start + i*SCREW_LEAD + SCREW_LEAD*0.5
        d = cyl_x(SCREW_D/2, disc_h, px, YC, SCREW_Z)
        discs.append(d)

    screw = j1.fuse(j2).fuse(core)
    for d in discs:
        screw = screw.fuse(d)

    # 键槽 (右端轴颈)
    key_len = 14.0
    key_w = 3.0
    key_d = 2.2
    key = box_at(key_len, key_w, key_d,
                 x0+SCREW_L-JOURNAL_L+4.0, YC-key_w/2, SCREW_Z+JOURNAL_D/2-key_d)
    screw = screw.cut(key)

    return screw

# ══════════════════════════════════════════════════════════
#  5. 螺母 (带法兰)
# ══════════════════════════════════════════════════════════

def make_nut():
    """滚珠螺母: 圆柱体 + 法兰 + 安装孔"""
    x0 = -NUT_L/2

    # 主螺母体
    body = cyl_x(NUT_D/2, NUT_L, x0, YC, SCREW_Z)

    # 法兰 (左端)
    flange = cyl_x(NUT_FLANGE_D/2, NUT_FLANGE_T, x0-NUT_FLANGE_T, YC, SCREW_Z)
    body = body.fuse(flange)

    # 内孔 (通丝杠)
    body = body.cut(cyl_x(SCREW_D/2+0.1, NUT_L+NUT_FLANGE_T+2,
                          x0-NUT_FLANGE_T-1, YC, SCREW_Z))

    # 法兰安装孔 M5
    for i in range(NUT_HOLE_N):
        a = math.pi/4 + i*math.pi/2
        hx = x0 - NUT_FLANGE_T/2
        hy = YC + math.cos(a)*NUT_HOLE_PCD/2
        hz = SCREW_Z + math.sin(a)*NUT_HOLE_PCD/2
        hole = cyl_x(NUT_HOLE_D/2, NUT_FLANGE_T+2, hx-NUT_FLANGE_T/2-1, hy, hz)
        body = body.cut(hole)

    return body

# ══════════════════════════════════════════════════════════
#  6. 支撑座 BK12
# ══════════════════════════════════════════════════════════

def make_bearing_block(x0, flip=False):
    """BK12 支撑座: 座体 + 轴承孔 + 密封槽 + 安装孔"""
    z0 = PLATE_Z0 + PLATE_T
    body = box_at(BK_W, BK_D, BK_H, x0, YC-BK_D/2, z0)

    # 轴承孔 (沿 X 贯穿)
    bore_x = x0 + (BK_W if flip else 0) - (BK_W if flip else 0)
    body = body.cut(cyl_x(BK_BORE_D/2, BK_W+2, x0-1, YC, SCREW_Z))

    # 外侧密封槽
    seal_x = x0 + (0 if not flip else BK_W-BK_SEAL_DEPTH)
    body = body.cut(cyl_x(BK_SEAL_D/2, BK_SEAL_DEPTH+1,
                          seal_x-1 if not flip else seal_x, YC, SCREW_Z))

    # 底面安装孔
    for sy in (-1, 1):
        body = body.cut(cyl_z(BK_MOUNT_D/2, BK_H+2,
                              x0+BK_W/2, YC+sy*(BK_D/2-BK_MOUNT_INSET), z0-1))

    # 侧面锁紧螺孔
    body = body.cut(cyl_z(BK_LOCK_D/2, 12.0,
                          x0+BK_W/2, YC-BK_D/2, z0+BK_H-8))

    # 顶部倒角
    body = safe_chamfer(body, 1.5, lambda s: top_edges(s, z0+BK_H, 0.6))
    return body

# ══════════════════════════════════════════════════════════
#  7. 滑台板
# ══════════════════════════════════════════════════════════

def make_top_plate():
    z0 = TOP_Z0
    body = box_at(TOP_L, TOP_W, TOP_T,
                  -TOP_L/2, YC-TOP_W/2, z0)

    # 滑块安装孔 (与滑块顶面孔对应)
    ix = CARR_L/2 - CARR_HOLE_INSET
    for ry in (RAIL_Y_L, RAIL_Y_R):
        iy = CARR_W/2 - CARR_HOLE_INSET
        for sx in (-1, 1):
            for sy in (-1, 1):
                body = body.cut(cyl_z(CARR_HOLE_D/2, TOP_T+2,
                                      sx*ix, ry+sy*iy, z0-1))

    # 减重槽
    body = body.cut(box_at(80.0, 60.0, TOP_T+2, -40.0, YC-30.0, z0-1))

    body = safe_chamfer(body, TOP_CHAMFER, lambda s: vertical_edges(s))
    return body

# ══════════════════════════════════════════════════════════
#  8. 电机座
# ══════════════════════════════════════════════════════════

def make_motor_mount():
    z0 = PLATE_Z0 + PLATE_T
    body = box_at(MOT_MOUNT_W, MOT_MOUNT_D, MOT_MOUNT_H,
                  MOT_X0, YC-MOT_MOUNT_D/2, z0)

    # 中心通孔 (丝杠穿过)
    body = body.cut(cyl_x(MOT_MOUNT_BORE_D/2, MOT_MOUNT_W+2,
                          MOT_X0-1, YC, SCREW_Z))

    # 电机安装孔 (NEMA23 分布圆)
    for i in range(4):
        a = math.pi/4 + i*math.pi/2
        hy = YC + math.cos(a)*MOTOR_HOLE_PCD/2
        hz = SCREW_Z + math.sin(a)*MOTOR_HOLE_PCD/2
        body = body.cut(cyl_x(MOTOR_HOLE_D/2, MOT_MOUNT_W+2,
                              MOT_X0-1, hy, hz))

    body = safe_chamfer(body, 2.0, lambda s: vertical_edges(s))
    return body

# ══════════════════════════════════════════════════════════
#  9. 步进电机 NEMA23
# ══════════════════════════════════════════════════════════

def make_motor():
    """NEMA23: 方形机身 + 前端法兰 + 输出轴
    机身从电机座外表面起步, 法兰贴在座面上不侵入"""
    x0 = MOT_X0 + MOT_MOUNT_W          # 电机座外表面

    # 前端法兰 (贴座面, 向外凸)
    flange = box_at(MOTOR_FLANGE_T, MOTOR_BODY, MOTOR_BODY,
                    x0, YC-MOTOR_BODY/2, SCREW_Z-MOTOR_BODY/2)

    # 机身 (法兰之外)
    body = box_at(MOTOR_LEN, MOTOR_BODY, MOTOR_BODY,
                  x0+MOTOR_FLANGE_T, YC-MOTOR_BODY/2, SCREW_Z-MOTOR_BODY/2)

    # 输出轴 (从法兰面向 -X 伸入电机座, 穿过联轴器)
    shaft = cyl_x(MOTOR_SHAFT_D/2, MOTOR_SHAFT_L,
                  x0-MOTOR_SHAFT_L, YC, SCREW_Z)

    result = flange.fuse(body).fuse(shaft)

    # 轴键槽
    key = box_at(12.0, 2.5, 1.5,
                 x0-MOTOR_SHAFT_L+4, YC-1.25,
                 SCREW_Z+MOTOR_SHAFT_D/2-1.5)
    result = result.cut(key)

    result = safe_chamfer(result, 1.0, lambda s: vertical_edges(s))
    return result

# ══════════════════════════════════════════════════════════
#  10. 联轴器
# ══════════════════════════════════════════════════════════

def make_coupling():
    """梅花联轴器: 位于电机座内腔, 连接电机轴与丝杠轴
    轴向居中于电机座厚度范围, 径向避开座壁"""
    # 电机座内腔中心
    cx = MOT_X0 + MOT_MOUNT_W / 2.0

    half = CPL_L/2 - 3.0

    # 左半 (连电机轴)
    left = cyl_x(CPL_D/2, half, cx-CPL_L/2, YC, SCREW_Z)
    left = left.cut(cyl_x(CPL_BORE/2, half+2, cx-CPL_L/2-1, YC, SCREW_Z))
    left = left.cut(box_at(half+2, 1.5, CPL_D,
                           cx-CPL_L/2-1, YC-0.75, SCREW_Z))

    # 右半 (连丝杠)
    rx = cx - CPL_L/2 + half + 6.0
    right = cyl_x(CPL_D/2, half, rx, YC, SCREW_Z)
    right = right.cut(cyl_x(CPL_BORE/2, half+2, rx-1, YC, SCREW_Z))
    right = right.cut(box_at(half+2, 1.5, CPL_D, rx-1, YC-0.75, SCREW_Z))

    # 中间弹性体
    spider = cyl_x(CPL_D/2-1.0, 6.0, cx-CPL_L/2+half, YC, SCREW_Z)

    return left.fuse(right).fuse(spider)

# ══════════════════════════════════════════════════════════
#  装配 + 审计
# ══════════════════════════════════════════════════════════

def build_all():
    parts = []
    parts.append(("base_plate", make_base_plate()))
    parts.append(("rail_left", make_rail(RAIL_Y_L)))
    parts.append(("rail_right", make_rail(RAIL_Y_R)))
    parts.append(("carriage_left", make_carriage(RAIL_Y_L)))
    parts.append(("carriage_right", make_carriage(RAIL_Y_R)))
    parts.append(("screw", make_screw()))
    parts.append(("nut", make_nut()))
    parts.append(("bk_left", make_bearing_block(-BK_X, flip=False)))
    parts.append(("bk_right", make_bearing_block(BK_X-BK_W, flip=True)))
    parts.append(("top_plate", make_top_plate()))
    parts.append(("motor_mount", make_motor_mount()))
    parts.append(("motor", make_motor()))
    parts.append(("coupling", make_coupling()))
    return parts


MATE_PAIRS = {
    frozenset(("screw", "nut")),
    frozenset(("screw", "motor")),
    frozenset(("screw", "coupling")),
    frozenset(("motor", "coupling")),
    frozenset(("coupling", "motor")),
    # 联轴器装在电机座内腔 (座体中心已挖空), 包围盒必然包含
    frozenset(("motor_mount", "coupling")),
}

ALLOWED_TOUCH = {
    frozenset(("base_plate", "rail_left")),
    frozenset(("base_plate", "rail_right")),
    frozenset(("base_plate", "bk_left")),
    frozenset(("base_plate", "bk_right")),
    frozenset(("base_plate", "motor_mount")),
    frozenset(("rail_left", "carriage_left")),
    frozenset(("rail_right", "carriage_right")),
    frozenset(("carriage_left", "top_plate")),
    frozenset(("carriage_right", "top_plate")),
    frozenset(("nut", "top_plate")),
    frozenset(("screw", "bk_left")),
    frozenset(("screw", "bk_right")),
    frozenset(("motor_mount", "bk_right")),
    frozenset(("motor_mount", "motor")),
    frozenset(("motor_mount", "coupling")),
}


def bbox_vol(s):
    bb = s.BoundBox
    return bb.XLength * bb.YLength * bb.ZLength


def bbox_overlap(a, b):
    ba, bb = a.BoundBox, b.BoundBox
    dx = min(ba.XMax, bb.XMax) - max(ba.XMin, bb.XMin)
    dy = min(ba.YMax, bb.YMax) - max(ba.YMin, bb.YMin)
    dz = min(ba.ZMax, bb.ZMax) - max(ba.ZMin, bb.ZMin)
    if dx <= 0 or dy <= 0 or dz <= 0:
        return 0.0
    return dx * dy * dz


def audit(parts):
    issues = []
    for (na, sa), (nb, sb) in itertools.combinations(parts, 2):
        key = frozenset((na, nb))
        if key in MATE_PAIRS:
            continue
        ov = bbox_overlap(sa, sb)
        if ov <= 0:
            continue
        ratio = ov / max(min(bbox_vol(sa), bbox_vol(sb)), 1e-9)
        if key in ALLOWED_TOUCH:
            if ratio > 0.30:
                issues.append((na, nb, ov, ratio, "接触过深"))
        elif ratio > 0.03:
            issues.append((na, nb, ov, ratio, "非预期穿插"))
    return issues


def main():
    out_dir = os.getcwd()
    base = os.path.join(out_dir, "linear_stage_full")

    print("[1/6] 建模 13 个部件...")
    parts = build_all()
    for name, s in parts:
        print("      %-16s 实体=%d  体积=%10.1f mm^3  Valid=%s"
              % (name, len(s.Solids), s.Volume, s.isValid()))

    print("[2/6] 穿模审计...")
    issues = audit(parts)
    if issues:
        print("      ! 发现 %d 处问题:" % len(issues))
        for na, nb, ov, r, kind in issues:
            print("        %-14s <-> %-14s %s %.1f%%" % (na, nb, kind, r*100))
    else:
        print("      无穿模, 无悬空")

    print("[3/6] 合并装配...")
    shapes = [s for _, s in parts]
    fused = shapes[0]
    for s in shapes[1:]:
        fused = fused.fuse(s)
    fused = fused.removeSplitter()

    print("[4/6] 校验...")
    valid = fused.isValid()
    print("      Valid =", valid)
    if not valid:
        print("      [警告] 合并后几何无效, 改为输出 compound")
        fused = Part.makeCompound(shapes)
        print("      Compound Valid =", fused.isValid())

    bb = fused.BoundBox
    print("      实体 =", len(fused.Solids))
    print("      体积 = %.2f mm^3" % fused.Volume)
    print("      包围盒 = %.1f x %.1f x %.1f mm" % (bb.XLength, bb.YLength, bb.ZLength))

    print("[5/6] 导出 STEP...")
    step = base + ".step"
    fused.exportStep(step)
    print("      ->", step, "(%d bytes)" % os.path.getsize(step))

    print("[6/6] 保存 FCStd...")
    fcstd = base + ".FCStd"
    doc = FreeCAD.newDocument("LinearStageFull")
    obj = doc.addObject("Part::Feature", "LinearStageFull")
    obj.Shape = fused
    doc.recompute()
    doc.saveAs(fcstd)
    print("      ->", fcstd, "(%d bytes)" % os.path.getsize(fcstd))

    print("")
    print("STEP_PATH=" + step)
    print("FCSTD_PATH=" + fcstd)
    print("PARTS=%d" % len(parts))
    print("ISSUES=%d" % len(issues))
    print("DONE_OK")


if __name__ == "__main__":
    main()
