# 渲染系统集成指南

## 文件结构

```
project/
├── rendering/
│   ├── __init__.py
│   └── render.py          # 新建：渲染引擎核心
├── ui/
│   └── control_panel.py   # 修改：添加RenderPanel类
├── exports/               # 渲染输出目录
└── templates/             # 新建：存放动画模板
    ├── animation_template.json
    └── animation_example.json
```

## 集成步骤

### 1. 创建渲染模块目录

```bash
mkdir rendering
touch rendering/__init__.py
```

### 2. 创建 `rendering/render.py`

将提供的 `render.py` 代码复制到该文件。

### 3. 修改 `ui/control_panel.py`

在文件末尾添加 `RenderPanel` 类的完整代码。

### 4. 修改 `main_window.py`

在 `MainWindow` 类中添加渲染面板：

```python
# 在 __init__ 方法中添加
def __init__(self):
    # ... 现有代码 ...
    
    # 创建渲染面板（添加到控制面板的标签页中）
    from ui.control_panel import RenderPanel
    self.render_panel = RenderPanel(self.gl_widget, self.scene)
    
    # 如果控制面板使用了QTabWidget，添加新标签页
    # 假设在control_panel.py的ControlPanel类中有tabs
    # 需要修改ControlPanel类来暴露tabs
```

**推荐方式**：修改 `control_panel.py` 的 `ControlPanel` 类：

```python
class ControlPanel(QWidget):
    # ... 现有信号 ...
    
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.gl_widget = None  # 稍后设置
        self.setup_ui()
    
    def set_gl_widget(self, gl_widget):
        """设置GL Widget（用于渲染面板）"""
        self.gl_widget = gl_widget
        
        # 创建渲染面板
        if hasattr(self, 'tabs'):
            self.render_panel = RenderPanel(gl_widget, self.scene)
            self.tabs.addTab(self.render_panel, "渲染")
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()
        
        # 创建标签页
        self.tabs = QTabWidget()  # 改为实例变量
        
        # 相机标签页
        self.camera_panel = CameraPanel(self.scene.camera)
        # ... 其余代码 ...
```

然后在 `main_window.py` 中：

```python
def __init__(self):
    # ... 现有代码 ...
    
    # 创建GL部件
    self.gl_widget = GLWidget(self.scene)
    self.setCentralWidget(self.gl_widget)
    
    # 创建控制面板
    self.control_panel = ControlPanel(self.scene)
    self.control_panel.set_gl_widget(self.gl_widget)  # 设置GL widget
    
    # ... 其余代码 ...
```

### 5. 创建模板目录

```bash
mkdir templates
```

将 `animation_template.json` 和 `animation_example.json` 放入该目录。

## 使用流程

### 1. 准备动画脚本

**方法A：使用生成器**
1. 在渲染面板点击"生成模板"
2. 保存为JSON文件
3. 使用文本编辑器修改关键帧数据

**方法B：手动创建**
1. 复制 `animation_template.json`
2. 修改模型名称（必须与场景中的模型名称匹配）
3. 设置关键帧位置、旋转、缩放
4. 选择插值方法

### 2. 配置渲染参数

1. **导入脚本**：点击"导入JSON"选择动画脚本
2. **设置帧范围**：起始帧、结束帧（自动从脚本读取总帧数）
3. **选择分辨率**：预设或自定义
4. **选择格式**：PNG/JPEG/BMP
5. **设置输出路径**：选择导出目录
6. **自定义文件名**：使用Python格式化语法

### 3. 开始渲染

1. 点击"开始渲染"
2. 观察进度条和日志
3. 可以随时暂停/继续/取消
4. 完成后图像保存在输出目录

### 4. 预览功能

- 输入帧号
- 点击"预览"按钮
- 在弹出窗口查看该帧渲染效果

## JSON脚本格式说明

```json
{
  "total_frames": 总帧数(整数),
  "render_settings": {  // 可选
    "resolution": [宽度, 高度],
    "format": "png|jpg|bmp",
    "quality": JPEG质量(1-100),
    "fps": 帧率参考值
  },
  "animations": {
    "模型名称1": {
      "keyframes": [
        {
          "frame": 帧号,
          "position": [x, y, z],    // 世界坐标
          "rotation": [rx, ry, rz], // 欧拉角(度)
          "scale": [sx, sy, sz]     // 缩放因子
        }
        // 更多关键帧...
      ],
      "interpolation": "linear|ease-in|ease-out|ease-in-out"
    },
    "模型名称2": { ... }
  }
}
```

### 关键点说明

1. **模型名称**：必须与场景中的模型名称完全匹配
2. **frame**：关键帧所在的帧号（0 到 total_frames-1）
3. **插值方法**：
   - `linear`: 线性插值（匀速）
   - `ease-in`: 缓入（慢→快）
   - `ease-out`: 缓出（快→慢）
   - `ease-in-out`: 缓入缓出（慢→快→慢）

## 技术要点

### FBO离屏渲染

- 使用 `glGenFramebuffers` 创建FBO
- 纹理附件存储颜色数据
- 渲染缓冲存储深度数据
- 通过 `glReadPixels` 读取像素

### OpenGL上下文管理

```python
# 渲染前
self.gl_widget.makeCurrent()

# 执行OpenGL操作
# ...

# 渲染后
self.gl_widget.doneCurrent()
```

### 内存管理

- 每帧渲染后立即导出
- 不在内存中累积大量图像
- 渲染完成后清理FBO资源

### 错误处理

- JSON解析异常
- 模型名称不匹配
- 文件写入失败
- FBO初始化失败

## 性能优化建议

1. **降低分辨率**：测试时使用720p
2. **减少帧数**：先渲染少量帧验证
3. **关闭不必要的显示**：网格、坐标轴、光源指示器
4. **使用GPU加速**：确保OpenGL硬件加速启用

## 常见问题

### Q: 渲染速度很慢？
A: 
- 降低分辨率
- 减少场景复杂度
- 检查是否启用GPU加速

### Q: 模型没有动画？
A: 
- 检查JSON中的模型名称是否匹配
- 确认关键帧数据正确
- 查看日志中的错误信息

### Q: 导出的图像是黑色的？
A: 
- 检查FBO初始化是否成功
- 确认OpenGL上下文正确
- 检查相机设置

### Q: 如何创建循环动画？
A: 
- 确保第一帧和最后一帧的参数相同
- 或使用脚本后处理

## 示例：创建旋转动画

```json
{
  "total_frames": 360,
  "animations": {
    "立方体": {
      "keyframes": [
        {
          "frame": 0,
          "position": [0, 0, 0],
          "rotation": [0, 0, 0],
          "scale": [1, 1, 1]
        },
        {
          "frame": 360,
          "position": [0, 0, 0],
          "rotation": [0, 360, 0],  // 绕Y轴旋转360度
          "scale": [1, 1, 1]
        }
      ],
      "interpolation": "linear"
    }
  }
}
```

这将创建一个360帧的动画，立方体绕Y轴完整旋转一周。
