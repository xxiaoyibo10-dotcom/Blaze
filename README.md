# Blaze

Blaze 是一个基于 PyQt5 与 PyOpenGL 的三维光学图像模拟器，支持模型加载、点光源/平面光/聚光灯、星表背景、串口星表输入，以及离屏序列帧导出。

## 功能

- OBJ、STL、STEP/STP 等模型的加载与基本光照渲染；
- 基于星表的点云背景，支持温度色、偏暖、偏冷和中性白配色；
- 可选择的场景背景颜色，编辑视图与导出图像保持一致；
- 选中平面光时显示发光平面及其照射方向；
- JSON 动画脚本和 PNG/JPEG/BMP 序列帧导出；
- 串口接收星表数据。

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
