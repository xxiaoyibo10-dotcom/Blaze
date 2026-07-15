"""快速开始指南"""

# ==================== 运行应用 ====================
# 方法1：运行主程序（纯启动）
D:/Anaconda/Anaconda3/envs/pyopengl/python.exe main.py

# 方法2：运行测试脚本（包含功能验证）
D:/Anaconda/Anaconda3/envs/pyopengl/python.exe test.py


# ==================== 基础使用 ====================

# 1. 创建场景和模型
from core.scene import Scene

scene = Scene()
cube = scene.create_model("立方体", "cube")
sphere = scene.create_model("球体", "sphere")

# 2. 设置模型位置
cube.transform.set_position(0, 0, 0)
sphere.transform.set_position(3, 0, 0)

# 3. 旋转和缩放
cube.transform.set_rotation(45, 45, 0)  # 欧拉角 (度)
sphere.transform.set_scale(1.5, 1.5, 1.5)

# 4. 添加和配置光源
light1 = scene.create_light()
light1.position = [5, 5, 5]
light1.set_color(1.0, 0.8, 0.6)
light1.set_intensity(1.5)

# 5. 配置相机
scene.camera.position = [10, 8, 10]
scene.camera.target = [0, 0, 0]
scene.camera.set_fov(45)  # 视场角

# 6. 框选所有对象（自动调整视图）
scene.frame_all()


# ==================== 相机控制 ====================

# 通过UI（右侧面板）直接编辑所有参数，实时预览

# 或通过代码：
camera = scene.camera

# 旋转（围绕观察目标）
camera.rotate(dx=10, dy=5)  # dx, dy 像素增量

# 缩放
camera.zoom(amount=1)  # 正值放大，负值缩小

# 平移
camera.pan(dx=10, dy=5)  # 平移整个场景

# 焦距和视场角（相互转换）
camera.set_focal_length(35)  # mm
print(camera.fov)  # 自动更新

camera.set_fov(60)  # 度
print(camera.focal_length)  # 自动更新


# ==================== 光源管理 ====================

from core.light import Light

# 添加多个光源
light2 = scene.create_light(Light.LIGHT_TYPE_DIRECTIONAL, "方向光")
light3 = scene.create_light(Light.LIGHT_TYPE_SPOT, "聚光灯")

# 配置光源
light2.position = [10, 10, 0]
light2.set_color(0.5, 0.8, 1.0)  # 蓝色
light2.set_intensity(2.0)

# 启用/禁用
light2.enabled = False

# 移除光源
scene.remove_light(1)


# ==================== 模型管理 ====================

# 加载外部模型
imported = scene.create_model("导入", "custom")
success = imported.load_from_file("D:/path/to/model.obj")

# 修改材质
cube.material_color = [0.9, 0.1, 0.1]  # 红色
cube.shininess = 64.0

# 线框模式
cube.toggle_wireframe()

# 隐藏显示
cube.visible = False

# 选择模型
scene.select_model(sphere)


# ==================== 世界坐标系统 ====================

"""
世界坐标系：
    Y (绿)
    ↑  Z (蓝)
    | /
    →X (红)

所有对象（模型、相机、光源）都定义在世界坐标系中。
相机的移动不改变模型坐标。
"""

# 获取模型的世界坐标顶点
world_vertices = cube.get_world_vertices()

# 获取世界坐标包围盒
bbox_min, bbox_max = cube.get_world_bounding_box()

# 获取场景所有对象的包围盒
scene_min, scene_max = scene.get_all_bounds()


# ==================== 场景操作 ====================

# 清空场景
scene.clear()

# 重置场景
scene.reset()

# 显示/隐藏网格和坐标轴
scene.show_grid = False
scene.show_axes = True
scene.show_light_indicators = True


# ==================== 矩阵和变换 ====================

from utils.math_utils import Transform, perspective_matrix, look_at_matrix
import numpy as np

# 创建变换
transform = Transform(position=[1, 2, 3], rotation=[45, 0, 0])

# 获取变换矩阵
matrix = transform.get_matrix()

# 创建投影矩阵
proj = perspective_matrix(fov=45, aspect=16/9, near=0.1, far=1000)

# 创建视图矩阵
eye = np.array([10, 8, 10])
target = np.array([0, 0, 0])
up = np.array([0, 1, 0])
view = look_at_matrix(eye, target, up)


# ==================== 几何形状 ====================

from utils.geometry_utils import (
    create_cube, create_sphere, create_grid, create_axes
)

# 创建基本形状的顶点
cube_verts, cube_inds, cube_colors = create_cube(size=1.0)
sphere_verts, sphere_inds = create_sphere(radius=1.0, slices=32, stacks=32)
grid_verts = create_grid(size=10, step=1)
axes_verts, axes_colors = create_axes(size=2.0)


# ==================== 文件操作 ====================

from utils.file_loader import ModelLoader, ImageExporter

# 加载模型
try:
    vertices, indices = ModelLoader.load_model("model.obj")
except Exception as e:
    print(f"加载失败: {e}")

# 导出图像（功能完善中）
exporter = ImageExporter()
# exporter.export_screenshot("output.png", width=1920, height=1080)


# ==================== 快捷键 ====================

"""
鼠标交互：
  - 左键拖动：旋转相机（围绕观察目标）
  - Shift+左键拖动：平移相机
  - 滚轮：缩放（改变距离）

菜单快捷：
  - A：切换网格显示
  - G：切换坐标轴显示
  - L：切换光源指示器显示
  - 重置：将视图恢复到默认状态
  - 框选所有：自动调整相机以显示所有对象
"""
