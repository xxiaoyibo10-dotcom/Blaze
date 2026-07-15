"""测试脚本"""
import sys
import os

# 确保当前目录在Python路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    # 测试导入
    print("测试模块导入...")
    from config import *
    print("✓ config导入成功")
    
    from utils.math_utils import Transform
    print("✓ math_utils导入成功")
    
    from utils.geometry_utils import create_cube, create_sphere
    print("✓ geometry_utils导入成功")
    
    from core.camera import Camera
    print("✓ Camera导入成功")
    
    from core.light import Light, LightManager
    print("✓ Light导入成功")
    
    from core.model import Model
    print("✓ Model导入成功")
    
    from core.scene import Scene
    print("✓ Scene导入成功")
    
    # 测试场景创建
    print("\n测试场景创建...")
    scene = Scene()
    print("✓ Scene创建成功")
    
    cube = scene.create_model("立方体", "cube")
    print(f"✓ Model创建成功: {cube.name}")
    
    light = scene.create_light()
    print(f"✓ Light创建成功: {light.name}")
    
    # 测试相机
    print("\n测试相机...")
    print(f"  相机位置: {scene.camera.position}")
    print(f"  视场角: {scene.camera.fov}")
    print(f"  焦距: {scene.camera.focal_length}")
    
    # 测试模型变换
    print("\n测试模型变换...")
    cube.transform.set_position(1, 2, 3)
    print(f"  模型位置: {cube.transform.position}")
    
    cube.transform.set_rotation(45, 45, 0)
    print(f"  模型旋转: {cube.transform.rotation}")
    
    # 测试光源
    print("\n测试光源...")
    print(f"  光源位置: {light.position}")
    print(f"  光源强度: {light.intensity}")
    print(f"  光源颜色: {light.color}")
    
    light.set_intensity(1.5)
    light.set_color(1.0, 0.5, 0.0)
    print(f"  更新后强度: {light.intensity}")
    print(f"  更新后颜色: {light.color}")
    
    print("\n✅ 所有导入和基础功能测试通过！")
    print("\n现在启动GUI...")
    
    from PyQt5.QtWidgets import QApplication
    from ui.main_window import MainWindow
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())
    
except Exception as e:
    import traceback
    print(f"\n❌ 错误: {e}")
    traceback.print_exc()
    sys.exit(1)
