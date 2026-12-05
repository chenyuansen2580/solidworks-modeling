# Linear Stage — 滚珠丝杠驱动双导轨直线滑台

**纯 Python 参数化机械建模 · FreeCAD 内核 · SolidWorks 联动 · 零手工建模**

![Overview](docs/overview.png)

一个完整的工业级直线滑台，从零用 Python 代码生成 —— 没有在 CAD 软件里点过一根线。

---

## 这是什么

13 个零件的完整装配体，每个零件都带真实机械特征：

| 零件 | 关键特征 |
|---|---|
| 底板 | 4×M8 沉头孔 · 2 条减重槽 · 16×导轨螺纹孔 · 四周倒角 |
| 直线导轨 ×2 | **双侧滚珠沟槽**（R3 圆弧）· 8×安装孔 · 端部倒角 |
| 滑块 ×2 | 底部配合沟槽 · 顶面 4×M5 孔 · 倒角 |
| 滚珠丝杠 | **64 圈螺旋螺纹** · 两端轴颈 · 键槽 |
| 滚珠螺母 | 法兰盘 · 4×法兰安装孔 · 内孔 |
| 支撑座 ×2 (BK12) | 轴承孔 · 密封槽 · 底面安装孔 · 侧面锁紧螺孔 |
| 滑台板 | 滑块安装孔 · 减重槽 · 倒角 |
| 电机座 | 中心通孔 · NEMA23 四孔阵列 |
| 步进电机 | NEMA23 方形机身 · 前端法兰 · 输出轴 · 键槽 |
| 梅花联轴器 | 双端夹紧缝 · 中间弹性体 |

**总计：13 个部件 · 541 个面 · 体积 1,763,801 mm³ · 包围盒 558 × 180 × 72 mm**

---

## 技术亮点

### 1. 代码即模型

所有尺寸集中在脚本顶部，改一个数字整个装配体重建：

```python
# ---- 导轨 ----
RAIL_L, RAIL_W, RAIL_H = 300.0, 20.0, 16.0
RAIL_GAP = 130.0        # 两导轨中心距
RAIL_GROOVE_R = 3.0     # 滚珠沟槽半径
```

没有"参数化设计"的噱头 —— 这是真正的程序化建模，版本控制友好，diff 可读。

### 2. 自动穿模审计

建模完成后自动做部件两两包围盒重叠检测，分三类判定：

| 类别 | 含义 | 处理 |
|---|---|---|
| **配合件** | 丝杠-螺母、电机轴-联轴器 | 包围盒必然重叠，跳过 |
| **允许接触** | 导轨-滑块、滑块-滑台板 | 重叠 <30% 放行 |
| **非预期穿插** | 其余所有 | 重叠 >3% 报警 |

开发过程中它抓到过 3 处真实缺陷（电机法兰反向侵入电机座 39.6%、联轴器穿座 57.5%、螺母与滑台板干涉），全部修复。

### 3. 双引擎交叉验证

FreeCAD 建模导出 STEP → SolidWorks 独立复算：

```
FreeCAD    体积 1,763,800.99 mm³
SolidWorks 体积 1,763,803.11 mm³
偏差       0.0001%
```

**两个完全独立的几何内核得出同一结果**，这是几何正确性的硬证据，不靠肉眼判断。

### 4. 剖切渲染验证

数字对不代表形状对。脚本会输出多视角 + 剖切图，肉眼确认孔、沟槽、内腔真实存在：

| 总览 | 剖切 |
|---|---|
| ![overview](docs/overview.png) | ![sections](docs/sections.png) |

| 导轨滚珠沟槽 | 导轨+滑块 |
|---|---|
| ![groove](docs/rail-groove.png) | ![carriage](docs/rail-carriage.png) |

---

## 快速开始

### 环境要求

| 组件 | 版本 | 用途 |
|---|---|---|
| Python | ≥3.9 | 运行脚本 |
| FreeCAD | 1.x | 几何内核 |
| SolidWorks | 2022+ | 可选，STEP 联动 |
| pywin32 | 最新 | 可选，COM 调用 |

### 生成模型

```bash
python -c "import sys; sys.path.insert(0,'src'); import linear_stage_full as m; m.main()"
```

或者用 FreeCAD 无头模式（推荐，Windows 中文路径必须这样）：

```powershell
& "C:\Program Files\FreeCAD\bin\freecadcmd.exe" -c "exec(open('src/linear_stage_full.py', encoding='utf-8').read())"
```

输出：
```
linear_stage_full.step      # STEP AP214
linear_stage_full.FCStd     # FreeCAD 原生
```

### 在 SolidWorks 中打开（可选）

```bash
python scripts/open_in_sw.py linear_stage_full.step
```

### 渲染验证图

```bash
# 多视角总览
python scripts/render_full.py

# 零件剖切
python scripts/render_section.py
```

---

## 踩过的坑（都写进代码了）

### 1. `exec()` 环境没有 `__file__`

FreeCAD 的 `-c "exec(open(...).read())"` 模式下，`__file__` 未定义。用 `os.getcwd()` 代替：

```python
out_dir = os.getcwd()   # 不要用 os.path.dirname(__file__)
```

### 2. PowerShell 写 UTF-8 会带 BOM

`Set-Content -Encoding utf8` 在 Windows PowerShell 5.1 下会写入 BOM，FreeCAD 直接报：

```
SyntaxError: invalid non-printable character U+FEFF
```

解决：

```powershell
[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
```

### 3. SolidWorks `LoadFile4` 第 4 参数必须是 VARIANT

```python
# 错误：直接传 0，报"类型不匹配"
sw.LoadFile4(path, "r", import_data, 0)

# 正确：
err = win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
sw.LoadFile4(path, "r", import_data, err)
```

### 4. `Extension.SaveAs` 参数类型对不上

用 `ModelDoc2.SaveAs2` 代替：

```python
model.SaveAs2(path, 0, True, False)   # 0=当前版本, True=静默
```

### 5. matplotlib 三角化索引必须是 int

```python
F = np.asarray(facets, dtype=np.int32)   # 不加 dtype 会 IndexError
```

---

## 项目结构

```
linear-stage-cad/
├── src/
│   └── linear_stage_full.py    # 核心建模脚本（23 KB）
├── scripts/
│   ├── open_in_sw.py           # STEP → SolidWorks
│   ├── sw_verify_full.py       # 体积复算校验
│   ├── render_full.py          # 多视角渲染
│   ├── render_section.py       # 零件剖切
│   └── render_rail2.py         # 导轨沟槽特写
├── docs/                       # 渲染图
├── linear_stage_full.step      # 通用格式（可导入任何 CAD）
├── linear_stage_full.SLDPRT    # SolidWorks 零件
└── README.md
```

---

## 技术栈

- **FreeCAD Part API** — 边界表示（BRep）建模，OpenCASCADE 内核
- **OpenCASCADE** — 几何运算（fuse/cut/fillet/chamfer）
- **matplotlib** — 三角化渲染验证
- **win32com** — SolidWorks COM 自动化

**零第三方建模库** —— 没有 CadQuery、没有 build123d，直接调 FreeCAD 原生 API。

---

## 为什么这么做

大部分"参数化建模"是在 CAD 软件里点参数，本质还是手工建模。

这个项目把整个设计过程变成了**可版本控制、可测试、可复现的代码**：

- 改尺寸 → 跑脚本 → 得到新模型，全程 3 秒
- 每个改动在 git diff 里清晰可见
- 几何正确性由双引擎交叉验证保证，不靠肉眼

---

## License

MIT
