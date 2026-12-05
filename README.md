# Rotary Assembly Machine — 转盘式八工位自动装配机

**非标自动化设备完整建模 · 纯 Python 参数化 · 25 个部件 · 41 个实体 · 双引擎验证**

![Overview](docs/rotary-overview.png)

一台完整的非标自动化装配设备，从零用 Python 代码生成。没有在 CAD 软件里点过一根线。

---

## 设备构成

### 八工位工艺流程（逆时针）

| 工位 | 名称 | 机构 |
|---|---|---|
| **ST1** | 上料 | 振动盘 + 直振轨道 |
| **ST2** | 缺料检测 | 对射光电（立柱 + 横梁） |
| **ST3** | 涂胶 | 点胶阀（立柱 + 悬臂 + 针头） |
| **ST4** | 压装 | 伺服压机（双立柱 + 横梁 + 压头） |
| **ST5** | 压装力检测 | 压力传感器 |
| **ST6** | CCD 视觉检测 | 相机 + 镜头 + 环形光源 |
| **ST7** | 不良品剔除 | 吹料气管 |
| **ST8** | 良品下料 | 气动夹爪 + 气缸 |

### 主要机构

| 部件 | 特征 |
|---|---|
| **机架** | 4040 铝型材 · 4 立柱 · 上下框 · 中间横撑 · 脚杯 |
| **台面板** | 20mm 铝板 · 中央避让孔 · 8×分割器安装孔 · 四角固定孔 · 倒角 |
| **凸轮分割器** | 本体 · 输出法兰（8 螺栓孔）· 输入轴 · 输入法兰 |
| **转盘** | ⌀900 · 中心孔 · 8×减重孔 · 8 组工装安装孔（32 个） |
| **工装夹具 ×8** | 底板 · 中心定位孔（⌀26）· 顶部导向倒角 · 4×M6 安装孔 |
| **伺服驱动** | 行星减速机 + NEMA 伺服电机 |
| **振动盘** | 底座 + 料斗（带内腔）+ 直振轨道（带导槽） |
| **伺服压机** | 双立柱 · 横梁 · 伺服电缸 · 压杆 · 压头 |
| **CCD** | 立柱 · 悬臂 · 相机本体 · 镜头 · 环形光源 |
| **气动下料** | 立柱 · 悬臂 · 气缸 · 双片夹爪 |
| **电控柜** | 空心柜体 · 门板 + 把手 · 散热风扇 · 4×脚轮 |
| **三色灯** | 底座 · 立杆 · 三层灯罩 · 顶盖 |
| **安全光栅** | 左右两段 · 支撑柱 |

**总计：25 个部件 · 41 个实体 · 78,154 个三角面 · 体积 128,014,191 mm³ · 包围盒 2060 × 1537 × 1602 mm**

---

## 技术亮点

### 1. 径向布局算法

非标转盘机的核心是**工位沿圆周均布**。所有工位设备都遵循同一条布局规则：

```python
COLUMN_R = 620.0   # 立柱在转盘外（转盘半径 450 + 170 余量）
STATION_R = 330.0  # 工位中心半径

def station_angle(i):
    return -math.pi/2 + i * 2*math.pi / 8
```

立柱立在转盘外侧，悬臂**径向向内**伸到工位正上方。这保证了：
- 立柱不侵占转盘旋转空间
- 工作头精确对准工位中心
- 八个工位互不干涉

### 2. 径向棱柱构造

沿任意角度放置的长方体是最容易出错的地方。用极坐标构造多边形再拉伸：

```python
def radial_prism(i, r0, r1, width, height, z0):
    a = station_angle(i)
    ca, sa = math.cos(a), math.sin(a)
    tx, ty = -sa, ca          # 切向单位向量
    p0 = (r0*ca + width/2*tx, r0*sa + width/2*ty)
    ...
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(V(0, 0, height))
```

### 3. 三级穿模审计

25 个部件的装配，靠肉眼查穿模是不可能的。审计分三级：

| 类别 | 判定 | 例子 |
|---|---|---|
| **配合件** `MATE_PAIRS` | 跳过 | 分割器-转盘、工件-工装 |
| **允许接触** `ALLOWED_TOUCH` | 重叠 <40% 放行 | 悬臂横跨转盘、立柱立台面 |
| **非预期穿插** | 重叠 >5% 报警 | 真实干涉 |

开发过程中，这个审计抓到并修复了 **17 处真实干涉**：

```
indexer        <-> feeder         7.4%    振动盘轨道伸进转盘
turntable      <-> ccd           10.7%    CCD 立柱立在转盘内
fixture_0      <-> feeder       100.0%    轨道压在工装上
servo_drive    <-> feeder       100.0%    伺服电机撞振动盘
press          <-> light_curtain 31.2%    压机立柱撞安全光栅
...
```

修复方式：把所有工位设备的立柱统一移到 `COLUMN_R = 620`（转盘外），工作头改为径向悬臂。

### 4. 悬空检测

除穿模外，还检查每个部件是否有支撑：

```python
def audit_floating(parts):
    for name, s in parts:
        bb = s.BoundBox
        # 找 ZMax 接近本件 ZMin 且有 XY 重叠的部件
        ...
```

已知例外：工件坐落在工装定位孔内（底面与工装顶面齐平），标记为 `SEATED_IN_HOLE`。

### 5. 双引擎交叉验证

| 引擎 | 体积 | 实体数 |
|---|---|---|
| FreeCAD | 128,014,190.69 mm³ | 41 |
| SolidWorks 2022 | 127,796,439.89 mm³ | 41 |
| **偏差** | **0.17%** | 一致 |

0.17% 的差异来自 STEP 转换时的曲面离散化（圆柱 → 多边形逼近），属正常范围。

---

## 渲染验证

### 总览（四视图）

![overview](docs/rotary-overview.png)

### 关键部件特写

![details](docs/rotary-details.png)

从左上到右下：
- **转盘 + 8 组工装** — 放射状布局、减重孔、中心孔
- **分割器 + 伺服驱动** — 输入轴连接减速机
- **压机（ST4）** — 双立柱、横梁、压头
- **CCD（ST6）** — 立柱、悬臂、镜头、环形光源
- **振动盘（ST1）** — 料斗内腔、直振轨道
- **转盘俯视** — 8 工位均布验证

---

## 快速开始

```bash
# 生成模型
python -c "import sys; sys.path.insert(0,'src'); import rotary_assembly_machine as m; m.main()"
```

Windows + 中文路径必须用 FreeCAD 无头模式：

```powershell
& "C:\Program Files\FreeCAD\bin\freecadcmd.exe" -c "exec(open('src/rotary_assembly_machine.py', encoding='utf-8').read())"
```

输出：
```
rotary_assembly_machine.step     # STEP AP214
rotary_assembly_machine.FCStd    # FreeCAD 原生
```

### 渲染

```bash
python scripts/render_rotary.py         # 四视图总览
python scripts/render_rotary_detail.py  # 部件特写
```

### SolidWorks 联动

```bash
python scripts/open_in_sw.py rotary_assembly_machine.step
```

---

## 参数化定制

所有尺寸集中在脚本顶部，改一个数字整个设备重建：

```python
# ---- 转盘 ----
TURNTABLE_D = 900.0        # 转盘直径
N_STATION = 8              # 工位数（改这个自动重排所有工位）
STATION_R = 330.0          # 工装分布半径

# ---- 工位设备立柱 ----
COLUMN_R = 620.0           # 必须 > TURNTABLE_D/2 + 安全距离
COLUMN_H = 900.0
```

**改成 6 工位**：只改 `N_STATION = 6`，所有工位角度、工装位置、悬臂方向自动重算。

---

## 踩过的坑

### 1. 径向棱柱的包围盒陷阱

`radial_prism` 生成沿径向的棱柱，但**包围盒是轴对齐的**。一个 45° 方向的悬臂，包围盒会覆盖整个矩形区域，导致审计误判。

解决：审计时对"悬臂类"部件放宽到 40% 重叠阈值，并加入 `ALLOWED_TOUCH` 白名单。

### 2. 融合后 `isValid()` 返回 False

25 个部件 fuse 后几何无效（OpenCASCADE 布尔运算的累积误差）。

解决：加回退逻辑 —— fuse 失败则用 `makeCompound`，并逐个实体单独校验：

```python
fused = Part.makeCompound(shapes)
fused = fused.removeSplitter()
bad = [i for i, s in enumerate(fused.Solids) if not s.isValid()]
```

### 3. SolidWorks `ActivateDoc3` 类型不匹配

```python
# 错误
sw.ActivateDoc3(title, True, 0, 0)

# 正确
sw.ActivateDoc(title)
```

### 4. `SaveAs2` 返回 0 但 `SaveAs` 成功

多实体文档在某些情况下 `SaveAs2` 失败，回退到 `SaveAs`：

```python
ok = model.SaveAs2(out, 0, True, False)
if not ok:
    ok = model.SaveAs(out)
```

### 5. FreeCAD 保存的 FCStd 在 GUI 中打开是空白

这是本项目最隐蔽的坑。

**现象**：`freecadcmd` 生成的 `.FCStd`，用 FreeCAD GUI 打开后模型树有对象、但 3D 视图完全空白。

**原因**：`Part::Feature` 的 `ViewObject`（显示属性：`DisplayMode` / `ShapeColor` / `LineColor`）属于 GUI 层。`freecadcmd` 无 GUI，`obj.ViewObject` 为 `None`，这些属性从未被写入文件。GUI 打开时读不到，就不渲染。

**验证**：用 `freecadcmd` 读回来，几何完全正常：

```
objects: 1
  RotaryAssemblyMachine  shape=True solids=41
```

41 个实体、体积正确，只是不显示。

**修复**：脚本里加 ViewObject 初始化，并在 GUI 环境下额外生成一份修复版：

```python
def _has_gui():
    try:
        import FreeCADGui
        return hasattr(FreeCADGui, "ActiveDocument") and FreeCADGui.ActiveDocument is not None
    except Exception:
        return False

def _init_view_object(obj):
    vo = obj.ViewObject
    if vo is None:
        return   # freecadcmd 环境, 正常
    vo.Visibility = True
    vo.DisplayMode = "Flat Lines"
    vo.ShapeColor = (0.65, 0.75, 0.85, 0.0)
    vo.LineColor = (0.10, 0.15, 0.20, 0.0)
```

**使用建议**：
- `*.FCStd` —— freecadcmd 生成，用于程序化处理，GUI 打开会空白
- `*_fixed.FCStd` —— GUI 生成，**用这个在 FreeCAD 里看**

![FreeCAD GUI](docs/freecad-gui.png)

---

## 项目结构

```
linear-stage-cad/
├── src/
│   ├── linear_stage_full.py          # 直线滑台（13 零件）
│   └── rotary_assembly_machine.py    # 转盘装配机（25 部件）★
├── scripts/
│   ├── open_in_sw.py                 # STEP → SolidWorks
│   ├── sw_verify_full.py             # 体积复算
│   ├── sw_deep_check.py              # 深度校验
│   ├── render_full.py                # 滑台总览
│   ├── render_section.py             # 滑台剖切
│   ├── render_rail2.py               # 导轨沟槽特写
│   ├── render_rotary.py              # 转盘机总览
│   └── render_rotary_detail.py       # 转盘机特写
├── docs/                             # 渲染图
├── linear_stage_full.step / .FCStd / .SLDPRT
├── rotary_assembly_machine.step / .FCStd / _fixed.FCStd / .SLDPRT
└── README.md
```

### 打开方式

| 文件 | 用途 |
|---|---|
| `rotary_assembly_machine_fixed.FCStd` | **FreeCAD GUI 打开这个**（视图正常） |
| `rotary_assembly_machine.FCStd` | freecadcmd 产物，程序化处理用 |
| `*.step` | 通用格式，任何 CAD 都能导入 |
| `*.SLDPRT` | SolidWorks 2022+ |

---

## 技术栈

- **FreeCAD Part API** — BRep 建模，OpenCASCADE 内核
- **OpenCASCADE** — 布尔运算、倒角、拉伸
- **matplotlib** — 三角化渲染验证
- **win32com** — SolidWorks COM 自动化

零第三方建模库。没有 CadQuery，没有 build123d。

---

## License

MIT
