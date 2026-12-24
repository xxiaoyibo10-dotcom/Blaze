# Blaze

Blaze 是一个基于 PyQt5 与 PyOpenGL 的三维光学图像模拟器，支持模型加载、点光源/平面光/聚光灯、星表背景、串口星表输入，以及离屏序列帧导出。

## 2.1.1 更新

- 支持接收并解析 MATLAB 发送的 119 字节二进制遥测帧；
- 根据遥测中的追踪星和目标星位置，以真实米制坐标实时更新遥测相机与 AEHF 模型；
- 增加“上帝视角”和“相机视角”：上帝视角使用外部自由主相机，相机视角从遥测相机位置观察目标；
- 模型位置、相机位置和观察目标参数随遥测实时刷新，并扩大坐标输入范围以覆盖整份 Excel 数据；
- MATLAB 发送脚本移动到 `matlab/send.m`，测试数据保存在 `telemetry_data/`。

## 1.9.3 更新

- 修复自定义渲染分辨率未应用的问题，支持按设置输出 2048×2048 等尺寸。
- 修复帧范围未应用的问题：包含起始帧、不包含结束帧，0–1 仅输出一帧；同步修正进度显示。
- 在“相机 → 天区指向”中输入赤经、赤纬（度），点击“应用”，同步更新相机坐标与视口。相机移至原点，保留视场角；星表须保持默认变换。

[1.9.3 发布说明](https://github.com/cnasdjlufhbasfu/Blaze/releases/tag/1.9.3) · [源码 ZIP](https://github.com/cnasdjlufhbasfu/Blaze/releases/download/1.9.3/Blaze-1.9.3-source.zip)（不含 Python 环境及本地模型、星表数据）

## 功能

- OBJ、STL、STEP/STP 等模型的加载与基本光照渲染；
- 基于星表的点云背景，支持温度色、偏暖、偏冷和中性白配色；
- 可选择的场景背景颜色，编辑视图与导出图像保持一致；
- 选中平面光时显示发光平面及其照射方向；
- JSON 动画脚本和 PNG/JPEG/BMP 序列帧导出；
- 串口接收文本星表数据或 119 字节二进制遥测数据。

## 环境

建议使用 Anaconda 环境 `pyOpenGL_OCC`，并确保其中已安装：

```text
PyQt5
PyOpenGL
numpy
Pillow
openpyxl
pyserial
```

## 运行

```powershell
conda activate pyOpenGL_OCC
python main.py
```

在右侧“场景”标签页可设置背景颜色和星色；在“光源”标签页选择平面光时，会显示发光平面及其照射方向。模型和星表数据需由使用者自行准备并通过界面或串口导入；示例动画文件保留在仓库中。

## 说明

`exports/`、`F/`、`F1/` 和 `star_table_data/` 为本地渲染输出、模型或星表数据目录，默认不提交到版本控制。
