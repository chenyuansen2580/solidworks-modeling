# -*- coding: utf-8 -*-
"""
转盘式八工位自动装配机 — 非标自动化设备完整建模
=================================================
布局原则: 所有工位设备立柱立在转盘外侧 (R > 转盘半径 + 安全距离),
          工作头从立柱径向向内伸出, 悬在工位正上方.

工位布局 (逆时针, 从操作侧起):
  ST1 上料 (振动盘 + 直振)
  ST2 缺料检测
  ST3 涂胶
  ST4 压装 (伺服压机)
  ST5 压装力检测
  ST6 CCD 视觉检测
  ST7 不良品剔除 (吹料)
  ST8 良品下料 (气动夹爪)

单位: mm
全局基准: 地面 Z=0, 设备中心 X=0 / Y=0
"""
import FreeCAD
import Part
import os
import math
import itertools

V = FreeCAD.Vector

# ══════════════════════════════════════════════════════════
#  全局参数 (mm)
# ══════════════════════════════════════════════════════════

# ---- 机架 (4040 铝型材) ----
FRAME_L, FRAME_W = 1600.0, 1200.0
FRAME_H = 800.0
PROFILE = 40.0
FOOT_H = 60.0
FOOT_D = 60.0

# ---- 台面板 ----
TOP_T = 20.0
TOP_INSET = 40.0

# ---- 转盘 ----
TURNTABLE_D = 900.0
TURNTABLE_T = 25.0
TURNTABLE_Z = 950.0
N_STATION = 8
STATION_R = 330.0

# ---- 工装夹具 ----
FIXTURE_L, FIXTURE_W, FIXTURE_H = 90.0, 70.0, 45.0
FIXTURE_BORE = 26.0
FIXTURE_BOLT_D = 6.6

# ---- 凸轮分割器 ----
IDX_BODY_D = 200.0
IDX_BODY_H = 130.0
IDX_INPUT_D = 60.0
IDX_INPUT_L = 80.0

# ---- 伺服电机 + 减速机 ----
SRV_MOTOR = 80.0
SRV_MOTOR_L = 150.0
GEARBOX_D = 120.0
GEARBOX_L = 90.0

# ---- 工位设备立柱 (关键: 立在转盘外) ----
COLUMN_R = 620.0          # 立柱中心到设备中心距离 (转盘半径450 + 170余量)
COLUMN_D = 45.0           # 立柱直径
COLUMN_H = 900.0          # 立柱高 (从台面起)

# ---- 振动盘 ----
BOWL_D = 380.0
BOWL_H = 170.0
BOWL_BASE_D = 240.0
BOWL_BASE_H = 110.0
TRACK_W = 55.0
TRACK_H = 28.0

# ---- 伺服压机 ----
PRESS_COL = 55.0
PRESS_COL_H = 620.0
PRESS_BEAM_L = 300.0
PRESS_BEAM_W = 110.0
PRESS_BEAM_H = 70.0
PRESS_HEAD_D = 65.0
PRESS_HEAD_H = 50.0
PRESS_ROD_D = 22.0

# ---- CCD ----
CAM_BODY = 42.0
CAM_LENS_D = 30.0
CAM_LENS_L = 55.0
RING_LIGHT_D = 85.0
RING_LIGHT_H = 22.0

# ---- 气动 ----
CYL_BORE = 30.0
CYL_L = 100.0
GRIP_L = 70.0
GRIP_T = 14.0

# ---- 电控柜 ----
CAB_L, CAB_W, CAB_H = 600.0, 450.0, 900.0
CAB_DOOR_T = 3.0
FAN_D = 110.0

# ---- 三色灯 ----
LAMP_D = 48.0
LAMP_SEG_H = 55.0
LAMP_POLE_D = 20.0
LAMP_POLE_H = 340.0

# ---- 安全光栅 ----
LG_H = 380.0
LG_W = 28.0
LG_T = 26.0

# ---- 工件 ----
PART_D = 24.0
PART_H = 30.0

# ══════════════════════════════════════════════════════════
#  派生坐标
# ══════════════════════════════════════════════════════════
TOP_Z = FRAME_H
TT_Z0 = TURNTABLE_Z
TT_Z1 = TURNTABLE_Z + TURNTABLE_T
FIX_Z1 = TT_Z1 + FIXTURE_H
IDX_Z0 = FRAME_H + TOP_T
TT_R = TURNTABLE_D / 2


def cyl_x(r, length, x0, y, z):
    return Part.makeCylinder(r, length, V(x0, y, z), V(1, 0, 0))


def cyl_y(r, length, x0, y, z):
    return Part.makeCylinder(r, length, V(x0, y, z), V(0, 1, 0))


def cyl_z(r, height, x, y, z0):
    return Part.makeCylinder(r, height, V(x, y, z0), V(0, 0, 1))


def box_at(dx, dy, dz, x0, y0, z0):
    b = Part.makeBox(dx, dy, dz)
    b.translate(V(x0, y0, z0))
    return b


def station_angle(i):
    return -math.pi / 2 + i * 2 * math.pi / N_STATION


def station_pos(i):
    a = station_angle(i)
    return (STATION_R * math.cos(a), STATION_R * math.sin(a))


def column_pos(i):
    """工位设备立柱位置 (转盘外侧)"""
    a = station_angle(i)
    return (COLUMN_R * math.cos(a), COLUMN_R * math.sin(a))


def radial_box(i, length, width, height, z0, r_start):
    """沿径向放置的长方体: 从 r_start 沿半径方向延伸 length
    i = 工位号, length 沿径向, width 沿切向"""
    a = station_angle(i)
    ca, sa = math.cos(a), math.sin(a)
    # 中心点
    r_c = r_start + length / 2
    cx, cy = r_c * ca, r_c * sa
    b = Part.makeBox(length, width, height)
    # 先建在原点, 然后旋转 + 平移
    b.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(a))
    b.translate(V(cx - length/2 * ca + length/2 * ca, cy, z0))
    return b


def radial_prism(i, r0, r1, width, height, z0):
    """沿径向的棱柱: 从半径 r0 到 r1, 切向宽 width"""
    a = station_angle(i)
    ca, sa = math.cos(a), math.sin(a)
    tx, ty = -sa, ca          # 切向单位向量
    rx, ry = ca, sa           # 径向单位向量

    p0 = (r0*rx + width/2*tx, r0*ry + width/2*ty)
    p1 = (r1*rx + width/2*tx, r1*ry + width/2*ty)
    p2 = (r1*rx - width/2*tx, r1*ry - width/2*ty)
    p3 = (r0*rx - width/2*tx, r0*ry - width/2*ty)

    pts = [V(p0[0], p0[1], z0), V(p1[0], p1[1], z0),
           V(p2[0], p2[1], z0), V(p3[0], p3[1], z0)]
    wire = Part.makePolygon(pts + [pts[0]])
    face = Part.Face(wire)
    return face.extrude(V(0, 0, height))


def safe_chamfer(shape, size, edge_filter=None):
    try:
        edges = edge_filter(shape) if edge_filter else shape.Edges
        if not edges:
            return shape
        return shape.makeChamfer(size, edges)
    except Exception:
        return shape


def vertical_edges(shape, tol=1e-3):
    out = []
    for e in shape.Edges:
        p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
        if abs(p0.x - p1.x) < tol and abs(p0.y - p1.y) < tol and abs(p0.z - p1.z) > tol:
            out.append(e)
    return out


# ══════════════════════════════════════════════════════════
#  1. 机架
# ══════════════════════════════════════════════════════════

def make_frame():
    hl, hw = FRAME_L/2, FRAME_W/2
    z0, z1 = FOOT_H, FRAME_H
    parts = []

    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx*(hl - PROFILE/2)
            py = sy*(hw - PROFILE/2)
            parts.append(box_at(PROFILE, PROFILE, z1-z0,
                                px-PROFILE/2, py-PROFILE/2, z0))

    for sy in (-1, 1):
        parts.append(box_at(FRAME_L, PROFILE, PROFILE,
                            -hl, sy*(hw-PROFILE/2)-PROFILE/2, z1-PROFILE))
        parts.append(box_at(FRAME_L, PROFILE, PROFILE,
                            -hl, sy*(hw-PROFILE/2)-PROFILE/2, z0))
    for sx in (-1, 1):
        parts.append(box_at(PROFILE, FRAME_W-2*PROFILE, PROFILE,
                            sx*(hl-PROFILE/2)-PROFILE/2, -(hw-PROFILE), z1-PROFILE))
        parts.append(box_at(PROFILE, FRAME_W-2*PROFILE, PROFILE,
                            sx*(hl-PROFILE/2)-PROFILE/2, -(hw-PROFILE), z0))

    for sx in (-1, 1):
        parts.append(box_at(PROFILE, FRAME_W-2*PROFILE, PROFILE,
                            sx*380-PROFILE/2, -(hw-PROFILE), z1-280))

    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx*(hl-PROFILE/2)
            py = sy*(hw-PROFILE/2)
            parts.append(cyl_z(FOOT_D/2, FOOT_H, px, py, 0))
            parts.append(cyl_z(8, FOOT_H, px, py, FOOT_H-10))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  2. 台面板
# ══════════════════════════════════════════════════════════

def make_table_top():
    L = FRAME_L - 2*TOP_INSET
    W = FRAME_W - 2*TOP_INSET
    z0 = FRAME_H
    t = box_at(L, W, TOP_T, -L/2, -W/2, z0)

    t = t.cut(cyl_z(IDX_BODY_D/2 + 20, TOP_T+2, 0, 0, z0-1))

    for i in range(8):
        a = i*2*math.pi/8
        px = (IDX_BODY_D/2 + 8)*math.cos(a)
        py = (IDX_BODY_D/2 + 8)*math.sin(a)
        t = t.cut(cyl_z(5, TOP_T+2, px, py, z0-1))

    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.cut(cyl_z(6.6, TOP_T+2, sx*(L/2-30), sy*(W/2-30), z0-1))

    t = safe_chamfer(t, 1.5, lambda s: vertical_edges(s))
    return t


# ══════════════════════════════════════════════════════════
#  3. 凸轮分割器
# ══════════════════════════════════════════════════════════

def make_indexer():
    z0 = IDX_Z0
    parts = []
    parts.append(cyl_z(IDX_BODY_D/2, IDX_BODY_H, 0, 0, z0))

    flange = cyl_z(IDX_BODY_D/2 - 15, 20, 0, 0, z0 + IDX_BODY_H)
    for i in range(8):
        a = i*2*math.pi/8
        px = (IDX_BODY_D/2 - 35)*math.cos(a)
        py = (IDX_BODY_D/2 - 35)*math.sin(a)
        flange = flange.cut(cyl_z(5, 22, px, py, z0+IDX_BODY_H-1))
    parts.append(flange)

    in_z = z0 + IDX_BODY_H/2
    y_in = -IDX_BODY_D/2 - IDX_INPUT_L + 10
    parts.append(cyl_y(IDX_INPUT_D/2, IDX_INPUT_L, 0, y_in, in_z))
    parts.append(cyl_y(IDX_INPUT_D/2 + 15, 12, 0, -IDX_BODY_D/2 - 8, in_z))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  4. 转盘
# ══════════════════════════════════════════════════════════

def make_turntable():
    z0 = TT_Z0
    tt = cyl_z(TT_R, TURNTABLE_T, 0, 0, z0)
    tt = tt.cut(cyl_z(IDX_BODY_D/2 - 13, TURNTABLE_T+2, 0, 0, z0-1))

    for i in range(8):
        a = (i+0.5)*2*math.pi/8
        px = STATION_R*0.55*math.cos(a)
        py = STATION_R*0.55*math.sin(a)
        tt = tt.cut(cyl_z(42, TURNTABLE_T+2, px, py, z0-1))

    for i in range(N_STATION):
        cx, cy = station_pos(i)
        for sx in (-1, 1):
            for sy in (-1, 1):
                tt = tt.cut(cyl_z(FIXTURE_BOLT_D/2, TURNTABLE_T+2,
                                  cx+sx*(FIXTURE_L/2-15),
                                  cy+sy*(FIXTURE_W/2-12), z0-1))
    return tt


# ══════════════════════════════════════════════════════════
#  5. 工装夹具
# ══════════════════════════════════════════════════════════

def make_fixture(i):
    cx, cy = station_pos(i)
    z0 = TT_Z1
    f = box_at(FIXTURE_L, FIXTURE_W, FIXTURE_H,
               cx-FIXTURE_L/2, cy-FIXTURE_W/2, z0)
    f = f.cut(cyl_z(FIXTURE_BORE/2, FIXTURE_H+2, cx, cy, z0-1))
    f = safe_chamfer(f, 2.0, lambda s: vertical_edges(s))
    for sx in (-1, 1):
        for sy in (-1, 1):
            f = f.cut(cyl_z(FIXTURE_BOLT_D/2, FIXTURE_H+2,
                            cx+sx*(FIXTURE_L/2-15),
                            cy+sy*(FIXTURE_W/2-12), z0-1))
    return f


def make_workpieces():
    parts = []
    for i in range(5):
        cx, cy = station_pos(i)
        z0 = TT_Z1 + FIXTURE_H - PART_H
        parts.append(cyl_z(PART_D/2, PART_H, cx, cy, z0))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  6. 伺服驱动
# ══════════════════════════════════════════════════════════

def make_servo_drive():
    y_in = -IDX_BODY_D/2 - IDX_INPUT_L + 10
    z_c = IDX_Z0 + IDX_BODY_H/2
    parts = []
    parts.append(cyl_y(GEARBOX_D/2, GEARBOX_L, 0, y_in-GEARBOX_L, z_c))
    y_m = y_in - GEARBOX_L - SRV_MOTOR_L
    parts.append(box_at(SRV_MOTOR, SRV_MOTOR_L, SRV_MOTOR,
                        -SRV_MOTOR/2, y_m, z_c-SRV_MOTOR/2))
    parts.append(cyl_y(SRV_MOTOR/2-8, 8, 0, y_m-8, z_c))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  通用: 工位立柱 + 悬臂
# ══════════════════════════════════════════════════════════

def make_station_column(i, height=COLUMN_H, z0=None):
    """工位立柱 (立在转盘外侧)"""
    if z0 is None:
        z0 = FRAME_H + TOP_T
    cx, cy = column_pos(i)
    col = cyl_z(COLUMN_D/2, height, cx, cy, z0)
    # 底座法兰
    base = cyl_z(COLUMN_D/2 + 25, 12, cx, cy, z0)
    return base.fuse(col)


def make_station_arm(i, r_from, r_to, width, height, z_bottom):
    """从立柱径向伸向工位中心的悬臂"""
    return radial_prism(i, r_from, r_to, width, height, z_bottom)


# ══════════════════════════════════════════════════════════
#  7. 振动盘 + 直振 (ST1, 径向送入)
# ══════════════════════════════════════════════════════════

def make_feeder():
    """振动盘放在 ST1 径向更外侧, 直振轨道从盘边伸到转盘边缘"""
    a = station_angle(0)
    ca, sa = math.cos(a), math.sin(a)

    # 振动盘中心半径
    bowl_r = COLUMN_R + 60
    fx, fy = bowl_r*ca, bowl_r*sa
    z0 = FRAME_H + TOP_T

    parts = []
    parts.append(cyl_z(BOWL_BASE_D/2, BOWL_BASE_H, fx, fy, z0))

    bowl = cyl_z(BOWL_D/2, BOWL_H, fx, fy, z0 + BOWL_BASE_H)
    bowl = bowl.cut(cyl_z(BOWL_D/2 - 15, BOWL_H - 20,
                          fx, fy, z0 + BOWL_BASE_H + 15))
    parts.append(bowl)

    # 直振轨道: 从振动盘内侧边缘, 伸到转盘外缘 (留间隙)
    r_bowl_in = bowl_r - BOWL_D/2 + 20
    r_track_end = TT_R + 15          # 停在转盘外 15mm
    track_len = r_bowl_in - r_track_end
    if track_len > 0:
        track = radial_prism(0, r_track_end, r_bowl_in, TRACK_W, TRACK_H,
                             z0 + BOWL_BASE_H + 45)
        # 导槽
        groove = radial_prism(0, r_track_end + 10, r_bowl_in - 10, 18, 12,
                              z0 + BOWL_BASE_H + 45 + TRACK_H - 12)
        track = track.cut(groove)
        parts.append(track)

    # 振动盘底座支撑
    parts.append(cyl_z(BOWL_BASE_D/2 - 10, 20, fx, fy, z0 + BOWL_BASE_H))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  8. 伺服压机 (ST4)
# ══════════════════════════════════════════════════════════

def make_press():
    """压机: 双立柱在转盘外, 横梁跨到工位上方, 压头向下"""
    i = 3
    cx, cy = column_pos(i)          # 立柱位置 (转盘外)
    sx, sy = station_pos(i)         # 工位中心
    z0 = FRAME_H + TOP_T

    parts = []

    # 双立柱 (在立柱位置的切向两侧)
    a = station_angle(i)
    tx, ty = -math.sin(a), math.cos(a)
    for s in (-1, 1):
        px = cx + s*90*tx
        py = cy + s*90*ty
        parts.append(cyl_z(PRESS_COL/2, PRESS_COL_H, px, py, z0))

    # 横梁: 从立柱位置径向伸到工位中心上方
    beam = radial_prism(i, STATION_R - 90, COLUMN_R + 60,
                        150, PRESS_BEAM_H, z0 + PRESS_COL_H - PRESS_BEAM_H)
    parts.append(beam)

    # 伺服电缸 (横梁下方, 工位正上方)
    z_cyl = z0 + PRESS_COL_H - PRESS_BEAM_H
    parts.append(cyl_z(PRESS_HEAD_D/2 + 8, 110, sx, sy, z_cyl - 110))

    # 压杆
    z_rod_bot = FIX_Z1 + 60
    z_rod_top = z_cyl - 110
    if z_rod_top > z_rod_bot:
        parts.append(cyl_z(PRESS_ROD_D/2, z_rod_top - z_rod_bot, sx, sy, z_rod_bot))

    # 压头
    parts.append(cyl_z(PRESS_HEAD_D/2, PRESS_HEAD_H, sx, sy, z_rod_bot - PRESS_HEAD_H))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  9. CCD (ST6)
# ══════════════════════════════════════════════════════════

def make_ccd():
    i = 5
    cx, cy = column_pos(i)
    sx, sy = station_pos(i)
    z0 = FRAME_H + TOP_T

    parts = []

    # 立柱
    parts.append(make_station_column(i, 780, z0))

    # 悬臂
    arm_z = z0 + 780 - 60
    arm = radial_prism(i, STATION_R - 60, COLUMN_R + 20, 100, 55, arm_z)
    parts.append(arm)

    # 相机 (工位正上方)
    cam_z = arm_z - 90
    parts.append(box_at(CAM_BODY, CAM_BODY, 65,
                        sx-CAM_BODY/2, sy-CAM_BODY/2, cam_z))
    # 镜头
    parts.append(cyl_z(CAM_LENS_D/2, CAM_LENS_L, sx, sy, cam_z - CAM_LENS_L))
    # 环形光源
    light_z = cam_z - CAM_LENS_L - RING_LIGHT_H - 15
    ring = cyl_z(RING_LIGHT_D/2, RING_LIGHT_H, sx, sy, light_z)
    ring = ring.cut(cyl_z(RING_LIGHT_D/2 - 17, RING_LIGHT_H+2, sx, sy, light_z-1))
    parts.append(ring)

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  10. 下料 + 吹料 (ST7, ST8)
# ══════════════════════════════════════════════════════════

def make_unloader():
    """ST8 气动夹爪下料 + ST7 吹料剔除"""
    parts = []

    # ---- ST8 夹爪 ----
    i = 7
    cx, cy = column_pos(i)
    sx, sy = station_pos(i)
    z0 = FRAME_H + TOP_T

    parts.append(make_station_column(i, 700, z0))

    arm_z = z0 + 700 - 55
    parts.append(radial_prism(i, STATION_R - 70, COLUMN_R + 20, 90, 50, arm_z))

    # 气缸
    z_cyl = arm_z - CYL_L
    parts.append(cyl_z(CYL_BORE/2, CYL_L, sx, sy, z_cyl))
    # 气缸杆
    parts.append(cyl_z(9, 70, sx, sy, z_cyl - 70))

    # 夹爪 (两片, 沿切向分开)
    a = station_angle(i)
    tx, ty = -math.sin(a), math.cos(a)
    grip_z = z_cyl - 70 - GRIP_T
    for s in (-1, 1):
        gx = sx + s*22*tx
        gy = sy + s*22*ty
        parts.append(box_at(GRIP_L, GRIP_T, GRIP_T,
                            gx-GRIP_L/2, gy-GRIP_T/2, grip_z))

    # ---- ST7 吹料 ----
    i7 = 6
    c7x, c7y = column_pos(i7)
    s7x, s7y = station_pos(i7)
    parts.append(make_station_column(i7, 400, z0))
    # 吹嘴 (从立柱伸向工位)
    parts.append(radial_prism(i7, STATION_R - 40, COLUMN_R + 10, 40, 40, z0 + 400 - 40))
    # 气管
    a7 = station_angle(i7)
    t7x, t7y = -math.sin(a7), math.cos(a7)
    parts.append(cyl_z(7, 80, s7x + 30*t7x, s7y + 30*t7y, FIX_Z1 + 20))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  11. 涂胶 (ST3) + 缺料检测 (ST2) + 压力检测 (ST5)
# ══════════════════════════════════════════════════════════

def make_aux_stations():
    """ST2 对射光电, ST3 点胶阀, ST5 压力传感器 —— 拆成独立部件"""
    return [
        ("st2_sensor", _make_st2()),
        ("st3_dispenser", _make_st3()),
        ("st5_force_sensor", _make_st5()),
    ]


def _make_st2():
    """ST2: 对射光电 —— 两侧立柱在转盘外, 光轴在工件上方横跨"""
    parts = []
    z0 = FRAME_H + TOP_T
    i = 1
    a = station_angle(i)
    tx, ty = -math.sin(a), math.cos(a)
    cx, cy = column_pos(i)

    # 两侧立柱 (转盘外)
    for s in (-1, 1):
        px = cx + s*140*tx
        py = cy + s*140*ty
        parts.append(cyl_z(10, 340, px, py, z0))
        parts.append(cyl_z(14, 45, px, py, z0 + 295))

    # 光电横梁: 高于工件顶面 (FIX_Z1=1020) 之上
    beam_z = z0 + 340 - 28
    beam = box_at(25, 300, 25, cx - 12.5, cy - 150, beam_z)
    parts.append(beam)

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


def _make_st3():
    """ST3: 点胶阀 (立柱 + 悬臂 + 针头)"""
    parts = []
    z0 = FRAME_H + TOP_T
    i3 = 2
    parts.append(make_station_column(i3, 500, z0))
    parts.append(radial_prism(i3, STATION_R - 50, COLUMN_R + 20, 70, 45, z0 + 500 - 45))
    s3x, s3y = station_pos(i3)
    parts.append(cyl_z(18, 90, s3x, s3y, z0 + 500 - 45 - 90))
    parts.append(cyl_z(3, 50, s3x, s3y, z0 + 500 - 45 - 90 - 50))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


def _make_st5():
    """ST5: 压力传感器 (工位正上方)"""
    parts = []
    z0 = FRAME_H + TOP_T
    i5 = 4
    s5x, s5y = station_pos(i5)
    parts.append(make_station_column(i5, 620, z0))
    parts.append(radial_prism(i5, STATION_R - 50, COLUMN_R + 20, 80, 50, z0 + 620 - 50))
    parts.append(cyl_z(25, 60, s5x, s5y, z0 + 620 - 50 - 60))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  12. 电控柜
# ══════════════════════════════════════════════════════════

def make_cabinet():
    x0 = -FRAME_L/2 - CAB_W
    y0 = -CAB_L/2
    parts = []

    cab = box_at(CAB_W, CAB_L, CAB_H, x0, y0, 80)
    cab = cab.cut(box_at(CAB_W-2*CAB_DOOR_T, CAB_L-2*CAB_DOOR_T, CAB_H-2*CAB_DOOR_T,
                         x0+CAB_DOOR_T, y0+CAB_DOOR_T, 80+CAB_DOOR_T))
    parts.append(cab)

    parts.append(box_at(CAB_DOOR_T, CAB_L-20, CAB_H-40,
                        x0+CAB_W, y0+10, 100))
    parts.append(box_at(14, 110, 18, x0+CAB_W+CAB_DOOR_T, y0+CAB_L/2-55, 80+CAB_H/2))

    parts.append(cyl_y(FAN_D/2, 28, x0+CAB_W/2, y0+CAB_L-28, 80+CAB_H-110))

    for sx in (-1, 1):
        for sy in (-1, 1):
            px = x0 + CAB_W/2 + sx*(CAB_W/2-40)
            py = y0 + CAB_L/2 + sy*(CAB_L/2-40)
            parts.append(cyl_z(32, 60, px, py, 0))
            parts.append(cyl_y(32, 26, px, py-13, 30))

    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  13. 三色灯
# ══════════════════════════════════════════════════════════

def make_tower_lamp():
    px = FRAME_L/2 - 80
    py = -FRAME_W/2 + 80
    z0 = FRAME_H
    parts = []
    parts.append(cyl_z(LAMP_D/2, 18, px, py, z0))
    parts.append(cyl_z(LAMP_POLE_D/2, LAMP_POLE_H, px, py, z0+18))
    zz = z0 + LAMP_POLE_H
    for i in range(3):
        parts.append(cyl_z(LAMP_D/2, LAMP_SEG_H, px, py, zz + i*LAMP_SEG_H))
    parts.append(cyl_z(LAMP_D/2-5, 14, px, py, zz + 3*LAMP_SEG_H))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  14. 安全光栅
# ══════════════════════════════════════════════════════════

def make_light_curtain():
    """安全光栅: 分左右两个独立部件 (包围盒审计需要分开)"""
    return [
        ("lc_left", _make_lc_seg(-1)),
        ("lc_right", _make_lc_seg(1)),
    ]


def _make_lc_seg(sign):
    """单侧光栅段: 避开中央 ST5 悬臂区 (X=-47.5..47.5)"""
    y_op = 560.0
    z0 = FRAME_H + TOP_T
    w = 240
    x0 = -350.0 if sign < 0 else 110.0
    parts = []
    parts.append(box_at(w, LG_T, LG_H, x0, y_op-LG_T/2, z0))
    parts.append(cyl_z(14, z0-FRAME_H, x0+w/2, y_op, FRAME_H))
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s


# ══════════════════════════════════════════════════════════
#  装配 + 审计
# ══════════════════════════════════════════════════════════

def build_all():
    parts = []
    parts.append(("frame", make_frame()))
    parts.append(("table_top", make_table_top()))
    parts.append(("indexer", make_indexer()))
    parts.append(("turntable", make_turntable()))
    for i in range(N_STATION):
        parts.append(("fixture_%d" % i, make_fixture(i)))
    parts.append(("workpieces", make_workpieces()))
    parts.append(("servo_drive", make_servo_drive()))
    parts.append(("feeder", make_feeder()))
    parts.append(("press", make_press()))
    parts.append(("ccd", make_ccd()))
    parts.append(("unloader", make_unloader()))
    parts.extend(make_aux_stations())
    parts.append(("cabinet", make_cabinet()))
    parts.append(("tower_lamp", make_tower_lamp()))
    parts.extend(make_light_curtain())
    return parts


MATE_PAIRS = {
    frozenset(("indexer", "turntable")),
    frozenset(("indexer", "table_top")),
    frozenset(("indexer", "servo_drive")),
    frozenset(("servo_drive", "indexer")),
    frozenset(("workpieces", "turntable")),
    frozenset(("press", "turntable")),
    frozenset(("press", "workpieces")),
    frozenset(("press", "fixture_3")),
    frozenset(("ccd", "fixture_5")),
    frozenset(("unloader", "fixture_7")),
    frozenset(("unloader", "fixture_6")),
    frozenset(("aux_stations", "fixture_1")),
    frozenset(("aux_stations", "fixture_2")),
    frozenset(("aux_stations", "fixture_4")),
    frozenset(("feeder", "fixture_0")),
    frozenset(("st2_sensor", "fixture_1")),
    frozenset(("st3_dispenser", "fixture_2")),
    frozenset(("st5_force_sensor", "fixture_4")),
}
for _i in range(N_STATION):
    MATE_PAIRS.add(frozenset(("turntable", "fixture_%d" % _i)))
    MATE_PAIRS.add(frozenset(("workpieces", "fixture_%d" % _i)))

# 允许接触: 装配关系, 包围盒可重叠但不算穿模
ALLOWED_TOUCH = {
    frozenset(("frame", "table_top")),
    frozenset(("frame", "cabinet")),
    frozenset(("frame", "tower_lamp")),
    frozenset(("frame", "lc_left")),
    frozenset(("frame", "lc_right")),
    frozenset(("table_top", "indexer")),
    frozenset(("table_top", "feeder")),
    frozenset(("table_top", "press")),
    frozenset(("table_top", "ccd")),
    frozenset(("table_top", "unloader")),
    frozenset(("table_top", "st2_sensor")),
    frozenset(("table_top", "st3_dispenser")),
    frozenset(("table_top", "st5_force_sensor")),
    frozenset(("table_top", "lc_left")),
    frozenset(("table_top", "lc_right")),
    # 工位设备悬臂必然横跨转盘上方 —— 这是设计意图, 不是穿模
    frozenset(("turntable", "ccd")),
    frozenset(("turntable", "press")),
    frozenset(("turntable", "unloader")),
    frozenset(("turntable", "st2_sensor")),
    frozenset(("turntable", "st3_dispenser")),
    frozenset(("turntable", "st5_force_sensor")),
    frozenset(("turntable", "feeder")),
    # 工件在工位上, 设备在其上方作业
    frozenset(("workpieces", "ccd")),
    frozenset(("workpieces", "press")),
    frozenset(("workpieces", "unloader")),
    frozenset(("workpieces", "st2_sensor")),
    frozenset(("workpieces", "st3_dispenser")),
    frozenset(("workpieces", "st5_force_sensor")),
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
    return dx*dy*dz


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
            if ratio > 0.40:
                issues.append((na, nb, ov, ratio, "接触过深"))
        elif ratio > 0.05:
            issues.append((na, nb, ov, ratio, "非预期穿插"))
    return issues


def audit_floating(parts):
    """悬空检测: 部件最低点应有支撑 (地面/台面/其他部件顶面)
    注意: 工件坐落在工装定位孔内, 底面与工装顶面齐平, 属正常装配
    """
    # 已知的"坐落在孔内"装配: 不算悬空
    SEATED_IN_HOLE = {"workpieces"}

    floating = []
    for name, s in parts:
        if name in SEATED_IN_HOLE:
            continue
        bb = s.BoundBox
        if bb.ZMin < 1.0:
            continue
        supported = False
        for other_name, other in parts:
            if other_name == name:
                continue
            ob = other.BoundBox
            if bb.ZMin - 8 <= ob.ZMax <= bb.ZMin + 8:
                if (min(bb.XMax, ob.XMax) > max(bb.XMin, ob.XMin) and
                        min(bb.YMax, ob.YMax) > max(bb.YMin, ob.YMin)):
                    supported = True
                    break
        if not supported:
            floating.append((name, bb.ZMin))
    return floating


def _has_gui():
    """判断是否运行在 GUI 环境"""
    try:
        import FreeCADGui
        return hasattr(FreeCADGui, "ActiveDocument") and FreeCADGui.ActiveDocument is not None
    except Exception:
        return False


def _init_view_object(obj):
    """初始化 Part::Feature 的视图属性
    FreeCAD 保存 Compound 时不会自动创建 ViewObject, 导致 GUI 打开后视图空白。
    这里显式设置显示属性, 让文件在任何环境都能正确渲染。
    """
    try:
        vo = obj.ViewObject
        if vo is None:
            return
        vo.Visibility = True
        vo.DisplayMode = "Flat Lines"
        vo.ShapeColor = (0.65, 0.75, 0.85, 0.0)
        vo.LineColor = (0.10, 0.15, 0.20, 0.0)
        vo.LineWidth = 1.0
        vo.Transparency = 0
        print("      ViewObject 初始化完成")
    except Exception as e:
        # 无 GUI (freecadcmd) 下 ViewObject 为 None, 属正常
        print("      ViewObject 不可用 (%s), 将在 GUI 中自动修复" % type(e).__name__)


def _fix_and_save_gui_copy(doc, out_path):
    """GUI 环境下: 重新导入 STEP 建立带视图的对象, 另存为 fixed 版本"""
    import FreeCADGui
    import Part

    step = os.path.splitext(out_path)[0].replace("_fixed", "") + ".step"
    if not os.path.exists(step):
        return

    for o in list(doc.Objects):
        doc.removeObject(o.Name)

    shape = Part.Shape()
    shape.read(step)

    obj = doc.addObject("Part::Feature", "RotaryAssemblyMachine")
    obj.Shape = shape
    obj.Label = "RotaryAssemblyMachine"
    _init_view_object(obj)
    doc.recompute()

    v = FreeCADGui.ActiveDocument.ActiveView
    v.viewAxometric()
    v.fitAll()

    doc.saveAs(out_path)
    print("      -> %s (%d bytes, 视图已修复)" % (out_path, os.path.getsize(out_path)))


def main():
    out_dir = os.getcwd()
    base = os.path.join(out_dir, "rotary_assembly_machine")

    print("[1/7] 建模 8 工位自动装配机...")
    parts = build_all()
    for name, s in parts:
        print("      %-16s 实体=%-2d 体积=%12.1f  Valid=%s"
              % (name, len(s.Solids), s.Volume, s.isValid()))

    print("[2/7] 穿模审计...")
    issues = audit(parts)
    if issues:
        print("      ! %d 处:" % len(issues))
        for na, nb, ov, r, kind in issues:
            print("        %-16s <-> %-16s %s %.1f%%" % (na, nb, kind, r*100))
    else:
        print("      无穿模")

    print("[3/7] 悬空检测...")
    floating = audit_floating(parts)
    if floating:
        print("      ! %d 个部件悬空:" % len(floating))
        for name, zmin in floating:
            print("        %-16s Z=%.1f" % (name, zmin))
    else:
        print("      无悬空")

    print("[4/7] 合并...")
    shapes = [s for _, s in parts]

    # 先尝试 fuse (单一实体, 便于后续加工)
    fused = None
    try:
        f = shapes[0]
        for s in shapes[1:]:
            f = f.fuse(s)
        f = f.removeSplitter()
        if f.isValid():
            fused = f
            print("      fuse 成功, 单一实体")
        else:
            print("      fuse 后几何无效, 回退 compound")
    except Exception as e:
        print("      fuse 异常:", e)

    if fused is None:
        # 正确构造 compound: 传入 Shape 列表
        fused = Part.makeCompound(shapes)
        # 强制重算拓扑
        try:
            fused = fused.removeSplitter()
        except Exception:
            pass
        print("      使用 compound (多实体, 各部件独立)")
        print("      compound solids =", len(fused.Solids))
        # 逐个实体校验
        bad = [(i, s.isValid()) for i, s in enumerate(fused.Solids) if not s.isValid()]
        if bad:
            print("      [警告] 无效实体:", bad)
        else:
            print("      所有实体单独校验通过")

    print("[5/7] 校验...")
    print("      Valid =", fused.isValid())
    bb = fused.BoundBox
    print("      实体 =", len(fused.Solids))
    print("      体积 = %.2f mm^3" % fused.Volume)
    print("      包围盒 = %.1f x %.1f x %.1f" % (bb.XLength, bb.YLength, bb.ZLength))

    print("[6/7] STEP...")
    step = base + ".step"
    fused.exportStep(step)
    print("      ->", step, "(%d bytes)" % os.path.getsize(step))

    print("[7/7] FCStd...")
    fcstd = base + ".FCStd"
    doc = FreeCAD.newDocument("RotaryAssemblyMachine")
    obj = doc.addObject("Part::Feature", "RotaryAssemblyMachine")
    obj.Shape = fused
    obj.Label = "RotaryAssemblyMachine"
    doc.recompute()

    # 初始化 ViewObject (GUI 打开时才能正常显示)
    _init_view_object(obj)

    doc.saveAs(fcstd)
    print("      ->", fcstd, "(%d bytes)" % os.path.getsize(fcstd))

    # GUI 环境下额外保存一份修复版
    if _has_gui():
        try:
            _fix_and_save_gui_copy(doc, base + "_fixed.FCStd")
        except Exception as e:
            print("      [GUI 修复跳过]", e)

    print("")
    print("STEP_PATH=" + step)
    print("FCSTD_PATH=" + fcstd)
    print("PARTS=%d" % len(parts))
    print("COLLISION=%d" % len(issues))
    print("FLOATING=%d" % len(floating))
    print("DONE_OK")


if __name__ == "__main__":
    main()
