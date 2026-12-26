"""控制面板 - 参数编辑"""
import sys
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QSpinBox, QDoubleSpinBox,
    QPushButton, QCheckBox, QComboBox, QSlider, QTabWidget, QListWidget, 
    QListWidgetItem, QTableWidget, QTableWidgetItem, QProgressBar, QLineEdit,
    QTextEdit
)   
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QColor
import numpy as np
import config
from core import Camera, Light
from utils.serial_star_receiver import SerialStarReceiver
from utils.star_catalog_loader import convert_star_catalog_to_points, select_brightest_stars


class CameraPanel(QWidget):
    """相机控制面板"""
    
    camera_changed = pyqtSignal()
    
    def __init__(self, camera, parent=None):
        super().__init__(parent)
        self.camera = camera
        self.position_offset = np.zeros(3, dtype=np.float64)
        self.target_offset = np.zeros(3, dtype=np.float64)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()
        
        # 相机位置
        pos_group = QGroupBox("相机位置")
        pos_layout = QHBoxLayout()
        
        self.pos_x = QDoubleSpinBox()
        self.pos_x.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_x.setValue(self.camera.position[0])
        self.pos_x.setSingleStep(0.1)
        self.pos_x.valueChanged.connect(self.on_camera_param_changed)
        
        self.pos_y = QDoubleSpinBox()
        self.pos_y.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_y.setValue(self.camera.position[1])
        self.pos_y.setSingleStep(0.1)
        self.pos_y.valueChanged.connect(self.on_camera_param_changed)
        
        self.pos_z = QDoubleSpinBox()
        self.pos_z.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_z.setValue(self.camera.position[2])
        self.pos_z.setSingleStep(0.1)
        self.pos_z.valueChanged.connect(self.on_camera_param_changed)
        
        pos_layout.addWidget(QLabel("X:"))
        pos_layout.addWidget(self.pos_x)
        pos_layout.addWidget(QLabel("Y:"))
        pos_layout.addWidget(self.pos_y)
        pos_layout.addWidget(QLabel("Z:"))
        pos_layout.addWidget(self.pos_z)
        pos_group.setLayout(pos_layout)
        layout.addWidget(pos_group)
        
        # 观察目标
        target_group = QGroupBox("观察目标")
        target_layout = QHBoxLayout()
        
        self.target_x = QDoubleSpinBox()
        self.target_x.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.target_x.setValue(self.camera.target[0])
        self.target_x.setSingleStep(0.1)
        self.target_x.valueChanged.connect(self.on_camera_param_changed)
        
        self.target_y = QDoubleSpinBox()
        self.target_y.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.target_y.setValue(self.camera.target[1])
        self.target_y.setSingleStep(0.1)
        self.target_y.valueChanged.connect(self.on_camera_param_changed)
        
        self.target_z = QDoubleSpinBox()
        self.target_z.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.target_z.setValue(self.camera.target[2])
        self.target_z.setSingleStep(0.1)
        self.target_z.valueChanged.connect(self.on_camera_param_changed)
        
        target_layout.addWidget(QLabel("X:"))
        target_layout.addWidget(self.target_x)
        target_layout.addWidget(QLabel("Y:"))
        target_layout.addWidget(self.target_y)
        target_layout.addWidget(QLabel("Z:"))
        target_layout.addWidget(self.target_z)
        target_group.setLayout(target_layout)
        layout.addWidget(target_group)

        # 保留天区指向精度，避免编辑其他坐标时将目标点截断为两位小数。
        for field in (self.pos_x, self.pos_y, self.pos_z,
                      self.target_x, self.target_y, self.target_z):
            field.setDecimals(6)

        sky_group = QGroupBox("天区指向")
        sky_layout = QVBoxLayout()
        coordinates = QHBoxLayout()
        self.right_ascension = QDoubleSpinBox()
        self.right_ascension.setDecimals(6)
        self.right_ascension.setRange(0.0, 360.0)
        self.right_ascension.setSuffix("°")
        self.declination = QDoubleSpinBox()
        self.declination.setDecimals(6)
        self.declination.setRange(-90.0, 90.0)
        self.declination.setSuffix("°")
        coordinates.addWidget(QLabel("赤经:"))
        coordinates.addWidget(self.right_ascension)
        coordinates.addWidget(QLabel("赤纬:"))
        coordinates.addWidget(self.declination)
        self.apply_sky_button = QPushButton("应用")
        self.apply_sky_button.clicked.connect(self.apply_equatorial_direction)
        coordinates.addWidget(self.apply_sky_button)
        sky_layout.addLayout(coordinates)
        note = QLabel("应用后相机移至原点，保持视场角；星表须保持默认变换。")
        note.setWordWrap(True)
        sky_layout.addWidget(note)
        sky_group.setLayout(sky_layout)
        layout.addWidget(sky_group)
        
        # 相机参数
        param_group = QGroupBox("相机参数")
        param_layout = QVBoxLayout()
        
        # FOV
        fov_layout = QHBoxLayout()
        self.fov_slider = QSlider(Qt.Horizontal)
        self.fov_slider.setRange(1, 179)
        self.fov_slider.setValue(int(self.camera.fov))
        self.fov_slider.valueChanged.connect(self.on_fov_changed)
        
        self.fov_label = QLabel(f"视场角: {self.camera.fov:.1f}°")
        fov_layout.addWidget(self.fov_label)
        fov_layout.addWidget(self.fov_slider)
        param_layout.addLayout(fov_layout)
        
        # 焦距
        focal_layout = QHBoxLayout()
        self.focal_length = QDoubleSpinBox()
        self.focal_length.setRange(1, 500)
        self.focal_length.setValue(self.camera.focal_length)
        self.focal_length.setSingleStep(0.1)
        self.focal_length.valueChanged.connect(self.on_focal_changed)
        
        focal_layout.addWidget(QLabel("焦距 (mm):"))
        focal_layout.addWidget(self.focal_length)
        param_layout.addLayout(focal_layout)

        pixel_layout = QHBoxLayout()
        self.pixel_size_x = QDoubleSpinBox()
        self.pixel_size_x.setDecimals(3)
        self.pixel_size_x.setRange(0.001, 1000.0)
        self.pixel_size_x.setValue(self.camera.pixel_size_x)
        self.pixel_size_x.setSingleStep(0.1)
        self.pixel_size_x.setSuffix(" μm")
        self.pixel_size_x.valueChanged.connect(self.on_pixel_size_changed)
        self.pixel_size_y = QDoubleSpinBox()
        self.pixel_size_y.setDecimals(3)
        self.pixel_size_y.setRange(0.001, 1000.0)
        self.pixel_size_y.setValue(self.camera.pixel_size_y)
        self.pixel_size_y.setSingleStep(0.1)
        self.pixel_size_y.setSuffix(" μm")
        self.pixel_size_y.valueChanged.connect(self.on_pixel_size_changed)
        pixel_layout.addWidget(QLabel("像元尺寸:"))
        pixel_layout.addWidget(self.pixel_size_x)
        pixel_layout.addWidget(QLabel("×"))
        pixel_layout.addWidget(self.pixel_size_y)
        param_layout.addLayout(pixel_layout)

        resolution_layout = QHBoxLayout()
        self.image_width = QSpinBox()
        self.image_width.setRange(1, 16384)
        self.image_width.setValue(self.camera.image_width)
        self.image_width.valueChanged.connect(self.on_image_resolution_changed)
        self.image_height = QSpinBox()
        self.image_height.setRange(1, 16384)
        self.image_height.setValue(self.camera.image_height)
        self.image_height.valueChanged.connect(self.on_image_resolution_changed)
        resolution_layout.addWidget(QLabel("图像分辨率:"))
        resolution_layout.addWidget(self.image_width)
        resolution_layout.addWidget(QLabel("×"))
        resolution_layout.addWidget(self.image_height)
        param_layout.addLayout(resolution_layout)
        
        param_group.setLayout(param_layout)
        layout.addWidget(param_group)
        
        # 按钮
        btn_layout = QHBoxLayout()
        reset_btn = QPushButton("重置")
        reset_btn.clicked.connect(self.reset_camera)
        
        btn_layout.addWidget(reset_btn)
        layout.addLayout(btn_layout)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def apply_equatorial_direction(self):
        """原子更新相机、坐标输入框和视口。"""
        self.camera.set_equatorial_direction(
            self.right_ascension.value(), self.declination.value()
        )
        self.update_ui()
        self.camera_changed.emit()

    def on_camera_param_changed(self):
        """相机参数改变"""
        position = np.array(
            [self.pos_x.value(), self.pos_y.value(), self.pos_z.value()],
            dtype=np.float64,
        ) - self.position_offset
        target = np.array(
            [self.target_x.value(), self.target_y.value(), self.target_z.value()],
            dtype=np.float64,
        ) - self.target_offset
        self.camera.position = position.astype(np.float32)
        self.camera.set_target(*target.astype(np.float32))
        self.camera.update_distance()
        self.camera_changed.emit()
    
    def on_fov_changed(self, value):
        """FOV改变"""
        self.camera.set_fov(float(value))
        self.fov_label.setText(f"视场角: {self.camera.fov:.1f}°")
        self.camera_changed.emit()
    
    def on_focal_changed(self, value):
        """焦距改变"""
        self.camera.set_focal_length(value)
        self.camera_changed.emit()

    def on_pixel_size_changed(self, _value=None):
        """像元尺寸改变"""
        self.camera.set_pixel_size(
            self.pixel_size_x.value(),
            self.pixel_size_y.value(),
        )
        self.camera_changed.emit()

    def on_image_resolution_changed(self, _value=None):
        """图像分辨率改变"""
        self.camera.set_image_resolution(
            self.image_width.value(),
            self.image_height.value(),
        )
        self.camera_changed.emit()
    
    def reset_camera(self):
        """重置相机"""
        self.camera.reset()
        self.update_ui()
        self.camera_changed.emit()
    
    def update_ui(self, position_offset=None, target_offset=None):
        """更新UI显示"""
        self.position_offset = (
            np.zeros(3, dtype=np.float64)
            if position_offset is None
            else np.asarray(position_offset, dtype=np.float64)
        )
        self.target_offset = (
            np.zeros(3, dtype=np.float64)
            if target_offset is None
            else np.asarray(target_offset, dtype=np.float64)
        )
        position = np.asarray(self.camera.position, dtype=np.float64) + self.position_offset
        target = np.asarray(self.camera.target, dtype=np.float64) + self.target_offset

        self.pos_x.blockSignals(True)
        self.pos_y.blockSignals(True)
        self.pos_z.blockSignals(True)
        self.target_x.blockSignals(True)
        self.target_y.blockSignals(True)
        self.target_z.blockSignals(True)
        self.fov_slider.blockSignals(True)
        self.focal_length.blockSignals(True)
        self.pixel_size_x.blockSignals(True)
        self.pixel_size_y.blockSignals(True)
        self.image_width.blockSignals(True)
        self.image_height.blockSignals(True)
        
        self.pos_x.setValue(position[0])
        self.pos_y.setValue(position[1])
        self.pos_z.setValue(position[2])
        self.target_x.setValue(target[0])
        self.target_y.setValue(target[1])
        self.target_z.setValue(target[2])
        self.fov_slider.setValue(int(self.camera.fov))
        self.focal_length.setValue(self.camera.focal_length)
        self.pixel_size_x.setValue(self.camera.pixel_size_x)
        self.pixel_size_y.setValue(self.camera.pixel_size_y)
        self.image_width.setValue(self.camera.image_width)
        self.image_height.setValue(self.camera.image_height)
        
        self.pos_x.blockSignals(False)
        self.pos_y.blockSignals(False)
        self.pos_z.blockSignals(False)
        self.target_x.blockSignals(False)
        self.target_y.blockSignals(False)
        self.target_z.blockSignals(False)
        self.fov_slider.blockSignals(False)
        self.focal_length.blockSignals(False)
        self.pixel_size_x.blockSignals(False)
        self.pixel_size_y.blockSignals(False)
        self.image_width.blockSignals(False)
        self.image_height.blockSignals(False)

    def update_params(self, position_offset=None, target_offset=None):
        """更新相机参数显示（别名）"""
        self.update_ui(position_offset, target_offset)


class LightPanel(QWidget):
    """光源控制面板"""
    
    light_changed = pyqtSignal() # 定义信号
    
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.current_light = None
        self.position_offset = np.zeros(3, dtype=np.float64)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()
        
        # 光源列表
        list_layout = QHBoxLayout()
        list_layout.addWidget(QLabel("光源:"))
        
        # 创建光源下拉列表
        self.light_list = QComboBox()
        self.light_list.currentIndexChanged.connect(self.on_light_selected)
        list_layout.addWidget(self.light_list)
        
        # 添加按钮
        add_btn = QPushButton("添加")
        add_btn.clicked.connect(self.add_light)
        list_layout.addWidget(add_btn)
        
        del_btn = QPushButton("删除")
        del_btn.clicked.connect(self.delete_light)
        list_layout.addWidget(del_btn)
        
        layout.addLayout(list_layout)
        
        # 光源参数
        self.param_group = QGroupBox("光源参数")
        param_layout = QVBoxLayout()
        
        # 启用状态
        self.enabled_check = QCheckBox("启用")
        self.enabled_check.stateChanged.connect(self.on_param_changed)
        param_layout.addWidget(self.enabled_check)
        
        # 光源类型
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("类型:"))
        self.light_type = QComboBox()
        self.light_type.addItem("点光源", Light.LIGHT_TYPE_POINT) 
        self.light_type.addItem("平面光", Light.LIGHT_TYPE_DIRECTIONAL)
        self.light_type.addItem("聚光灯", Light.LIGHT_TYPE_SPOT)
        self.light_type.currentIndexChanged.connect(self.on_light_type_changed) # 连接信号
        type_layout.addWidget(self.light_type)
        param_layout.addLayout(type_layout)
        
        # 位置
        pos_group = QGroupBox("位置") # 位置组
        pos_layout = QHBoxLayout()
        
        self.light_pos_x = QDoubleSpinBox() # X坐标
        self.light_pos_x.setRange(
            -config.SCENE_POSITION_LIMIT,
            config.SCENE_POSITION_LIMIT,
        )
        self.light_pos_x.setSingleStep(0.1) # 步长
        self.light_pos_x.valueChanged.connect(self.on_param_changed) # 连接信号
        
        self.light_pos_y = QDoubleSpinBox()
        self.light_pos_y.setRange(
            -config.SCENE_POSITION_LIMIT,
            config.SCENE_POSITION_LIMIT,
        )
        self.light_pos_y.setSingleStep(0.1)
        self.light_pos_y.valueChanged.connect(self.on_param_changed)
        
        self.light_pos_z = QDoubleSpinBox()
        self.light_pos_z.setRange(
            -config.SCENE_POSITION_LIMIT,
            config.SCENE_POSITION_LIMIT,
        )
        self.light_pos_z.setSingleStep(0.1)
        self.light_pos_z.valueChanged.connect(self.on_param_changed)
        
        pos_layout.addWidget(QLabel("X:"))
        pos_layout.addWidget(self.light_pos_x)
        pos_layout.addWidget(QLabel("Y:"))
        pos_layout.addWidget(self.light_pos_y)
        pos_layout.addWidget(QLabel("Z:"))
        pos_layout.addWidget(self.light_pos_z)
        pos_group.setLayout(pos_layout) # 设置位置组
        # param_layout.addLayout(pos_layout) # 原代码
        param_layout.addWidget(pos_group) # 添加位置组（组件Widget>布局Layout？）
        
        # 强度
        intensity_layout = QHBoxLayout()
        
        self.intensity = QDoubleSpinBox()
        self.intensity.setRange(0, 2.0)
        self.intensity.setSingleStep(0.1)
        self.intensity.setValue(1.0)
        self.intensity.valueChanged.connect(self.on_param_changed)
        intensity_layout.addWidget(QLabel("强度:"))
        intensity_layout.addWidget(self.intensity)
        
        # 颜色
        self.color_btn = QPushButton("颜色")
        self.color_btn.clicked.connect(self.choose_color)
        self.color_btn.setFixedWidth(100)
        intensity_layout.addWidget(self.color_btn)

        param_layout.addLayout(intensity_layout)

        # 平面光专用参数
        self.directional_group = QGroupBox("平面光参数")
        directional_layout = QVBoxLayout()
        # 这里添加方向光特有的参数控件
        dir_layout = QHBoxLayout()
        self.dir_x = QDoubleSpinBox()
        self.dir_x.setRange(0.0, 360.0)
        self.dir_x.setSingleStep(1.0)
        self.dir_x.setDecimals(1)
        self.dir_x.setValue(0.0)
        self.dir_x.valueChanged.connect(self.on_param_changed)

        self.dir_y = QDoubleSpinBox()
        self.dir_y.setRange(0.0, 360.0)
        self.dir_y.setSingleStep(1.0)
        self.dir_y.setDecimals(1)
        self.dir_y.setValue(0.0)
        self.dir_y.valueChanged.connect(self.on_param_changed)

        self.dir_z = QDoubleSpinBox()
        self.dir_z.setRange(0.0, 360.0)
        self.dir_z.setSingleStep(1.0)
        self.dir_z.setDecimals(1)
        self.dir_z.setValue(0.0)
        self.dir_z.valueChanged.connect(self.on_param_changed)

        dir_layout.addWidget(QLabel("旋转角度 (°):"))
        dir_layout.addWidget(QLabel("X:"))
        dir_layout.addWidget(self.dir_x)
        dir_layout.addWidget(QLabel("Y:"))
        dir_layout.addWidget(self.dir_y)
        dir_layout.addWidget(QLabel("Z:"))
        dir_layout.addWidget(self.dir_z)

        directional_layout.addLayout(dir_layout)
        self.directional_group.setLayout(directional_layout)

        param_layout.addWidget(self.directional_group)
        self.directional_group.setVisible(False) # 默认隐藏

        # 聚光灯专用参数
        self.spot_group = QGroupBox("聚光灯参数")
        spot_layout = QVBoxLayout()
        # 这里添加聚光灯特有的参数控件
        # 聚光灯方向
        spot_dir_layout = QHBoxLayout()
        self.spot_dir_x = QDoubleSpinBox()
        self.spot_dir_x.setRange(-1.0, 1.0)
        self.spot_dir_x.setSingleStep(0.1)
        self.spot_dir_x.setValue(0.0)
        self.spot_dir_x.valueChanged.connect(self.on_param_changed)

        self.spot_dir_y = QDoubleSpinBox()
        self.spot_dir_y.setRange(-1.0, 1.0)
        self.spot_dir_y.setSingleStep(0.1)
        self.spot_dir_y.setValue(-1.0)
        self.spot_dir_y.valueChanged.connect(self.on_param_changed)

        self.spot_dir_z = QDoubleSpinBox()
        self.spot_dir_z.setRange(-1.0, 1.0)
        self.spot_dir_z.setSingleStep(0.1)
        self.spot_dir_z.setValue(0.0)
        self.spot_dir_z.valueChanged.connect(self.on_param_changed)

        spot_dir_layout.addWidget(QLabel("方向:"))
        spot_dir_layout.addWidget(QLabel("X:"))
        spot_dir_layout.addWidget(self.spot_dir_x)
        spot_dir_layout.addWidget(QLabel("Y:"))
        spot_dir_layout.addWidget(self.spot_dir_y)
        spot_dir_layout.addWidget(QLabel("Z:"))
        spot_dir_layout.addWidget(self.spot_dir_z)

        spot_layout.addLayout(spot_dir_layout)
        self.spot_group.setLayout(spot_layout)

        param_layout.addWidget(self.spot_group)
        self.spot_group.setVisible(False) # 默认隐藏

        # 聚光灯角度
        spot_angle_layout = QHBoxLayout()
        self.inner_angle = QDoubleSpinBox()
        self.inner_angle.setRange(0.0, 90.0)
        self.inner_angle.setSingleStep(1.0)
        self.inner_angle.setValue(12.5)
        self.inner_angle.valueChanged.connect(self.on_param_changed)

        self.outer_angle = QDoubleSpinBox()
        self.outer_angle.setRange(0.0, 90.0)
        self.outer_angle.setSingleStep(1.0)
        self.outer_angle.setValue(17.5)
        self.outer_angle.valueChanged.connect(self.on_param_changed)

        spot_angle_layout.addWidget(QLabel("内角:"))
        spot_angle_layout.addWidget(self.inner_angle)
        spot_angle_layout.addWidget(QLabel("外角:"))
        spot_angle_layout.addWidget(self.outer_angle)
        spot_layout.addLayout(spot_angle_layout)

        self.spot_group.setLayout(spot_layout)
        param_layout.addWidget(self.spot_group)
        self.spot_group.setVisible(False) # 默认隐藏

        self.param_group.setLayout(param_layout)
        layout.addWidget(self.param_group)

        layout.addStretch()
        self.setLayout(layout)
        
        self.update_light_list()
    
    def update_light_list(self):
        """更新光源列表"""
        selected_light = self.current_light if self.current_light in self.scene.light_manager.lights else None
        self.light_list.blockSignals(True) # 阻止信号
        self.light_list.clear() # 清空列表
        
        # 遍历场景中所有光源
        for i, light in enumerate(self.scene.light_manager.lights):
            self.light_list.addItem(light.name, i)
        
        # 保留当前选择，避免每次刷新都错误地显示第一个方向光辅助平面。
        if len(self.scene.light_manager.lights) > 0:
            current_index = self.scene.light_manager.lights.index(selected_light) if selected_light else 0
            self.light_list.setCurrentIndex(current_index)
            self.current_light = self.scene.light_manager.lights[current_index]
            self.scene.select_light(self.current_light)
            self.update_light_params()
        else:
            self.current_light = None
            self.scene.select_light(None)
            self.param_group.setEnabled(False) # 禁用参数组
        
        self.light_list.blockSignals(False)
    
    def on_light_selected(self, index):
        """选择光源"""
        if 0 <= index < len(self.scene.light_manager.lights):
            self.current_light = self.scene.light_manager.lights[index]
            self.scene.select_light(self.current_light)
            self.update_light_params()
        else:
            self.current_light = None # 无光源
            self.param_group.setEnabled(False) # 禁用参数组
    
    def update_light_params(self, position_offset=None):
        """更新光源参数显示"""
        if self.current_light is None:
            self.param_group.setEnabled(False) # 禁用参数组
            return

        if position_offset is None:
            origin = self.scene.get_telemetry_origin_eci()
            telemetry_light = self.scene.get_telemetry_light()
            position_offset = (
                origin
                if origin is not None and self.current_light is telemetry_light
                else None
            )
        self.position_offset = (
            np.zeros(3, dtype=np.float64)
            if position_offset is None
            else np.asarray(position_offset, dtype=np.float64)
        )
        position = (
            np.asarray(self.current_light.position, dtype=np.float64)
            + self.position_offset
        )
        
        self.param_group.setEnabled(True) # 确保参数组始终启用
        
        # 阻止信号
        self.enabled_check.blockSignals(True)
        self.light_type.blockSignals(True)
        self.light_pos_x.blockSignals(True)
        self.light_pos_y.blockSignals(True)
        self.light_pos_z.blockSignals(True)
        # 强度与颜色
        self.intensity.blockSignals(True)
        self.color_btn.blockSignals(True)
        # 方向光参数
        self.dir_x.blockSignals(True)
        self.dir_y.blockSignals(True)
        self.dir_z.blockSignals(True)
        # 聚光灯参数
        self.spot_dir_x.blockSignals(True)
        self.spot_dir_y.blockSignals(True)
        self.spot_dir_z.blockSignals(True)
        self.inner_angle.blockSignals(True)
        self.outer_angle.blockSignals(True)

        # 基础参数
        self.enabled_check.setChecked(self.current_light.enabled)
        self.light_type.setCurrentIndex(self.light_type.findData(self.current_light.light_type))
        self.light_pos_x.setValue(position[0])
        self.light_pos_y.setValue(position[1])
        self.light_pos_z.setValue(position[2])
        self.intensity.setValue(self.current_light.intensity)
        
        self.enabled_check.blockSignals(False)
        self.light_type.blockSignals(False)
        self.light_pos_x.blockSignals(False)
        self.light_pos_y.blockSignals(False)
        self.light_pos_z.blockSignals(False)
        self.intensity.blockSignals(False)
        
        # 更新颜色按钮
        r, g, b = self.current_light.color
        self.color_btn.setStyleSheet(f"background-color: rgb({int(r*255)}, {int(g*255)}, {int(b*255)});")

        # 根据光源类型显示相应参数
        if self.current_light.light_type == Light.LIGHT_TYPE_POINT:
            self.directional_group.setVisible(False)
            self.spot_group.setVisible(False)
        elif self.current_light.light_type == Light.LIGHT_TYPE_DIRECTIONAL:
            self.directional_group.setVisible(True)
            self.spot_group.setVisible(False)
            # 方向光参数
            angles = self.current_light.direction_angles
            self.dir_x.blockSignals(True)
            self.dir_y.blockSignals(True)
            self.dir_z.blockSignals(True)
            self.dir_x.setValue(angles[0])
            self.dir_y.setValue(angles[1])
            self.dir_z.setValue(angles[2])
            self.dir_x.blockSignals(False)
            self.dir_y.blockSignals(False)
            self.dir_z.blockSignals(False)
        elif self.current_light.light_type == Light.LIGHT_TYPE_SPOT:
            self.directional_group.setVisible(False)
            self.spot_group.setVisible(True)
            # 聚光灯参数
            dir = self.current_light.direction
            self.spot_dir_x.blockSignals(True)
            self.spot_dir_y.blockSignals(True)
            self.spot_dir_z.blockSignals(True)
            self.spot_dir_x.setValue(dir[0]) 
            self.spot_dir_y.setValue(dir[1])
            self.spot_dir_z.setValue(dir[2])
            self.spot_dir_x.blockSignals(False)
            self.spot_dir_y.blockSignals(False)
            self.spot_dir_z.blockSignals(False)

            self.inner_angle.blockSignals(True)
            self.outer_angle.blockSignals(True)
            self.inner_angle.setValue(self.current_light.inner_angle)
            self.outer_angle.setValue(self.current_light.outer_angle)
            self.inner_angle.blockSignals(False)
            self.outer_angle.blockSignals(False)
    
    def on_param_changed(self):
        """参数改变"""
        if self.current_light is None:
            return
        
        self.current_light.enabled = self.enabled_check.isChecked()
        position = np.array(
            [
                self.light_pos_x.value(),
                self.light_pos_y.value(),
                self.light_pos_z.value(),
            ],
            dtype=np.float64,
        ) - self.position_offset
        self.current_light.position = position.astype(np.float32)
        self.current_light.set_intensity(self.intensity.value())
        
        # 根据光源类型更新特定参数
        if self.current_light.light_type == Light.LIGHT_TYPE_DIRECTIONAL:
            self.current_light.set_direction_angles(
                self.dir_x.value(), self.dir_y.value(), self.dir_z.value()
            )
        elif self.current_light.light_type == Light.LIGHT_TYPE_SPOT:
            self.current_light.set_direction(
                self.spot_dir_x.value(), self.spot_dir_y.value(), self.spot_dir_z.value()
            )
            self.current_light.inner_angle = self.inner_angle.value()
            self.current_light.outer_angle = self.outer_angle.value()

        self.light_changed.emit()
    
    def on_light_type_changed(self):
        """光源类型改变"""
        if self.current_light is None:
            return
        
        new_type = self.light_type.currentData() 
        old_type = self.current_light.light_type
        # 仅在类型改变时更新
        if new_type != old_type:
            self.current_light.light_type = new_type
            # 更新参数显示
            self.update_light_params()
            self.light_changed.emit()
    
    def add_light(self):
        """添加光源"""
        # 调用场景方法create_light创建光源
        light = self.scene.create_light(Light.LIGHT_TYPE_POINT, f"Light {self.scene.light_count}") # 默认点光源
        self.update_light_list() # 更新列表
        self.light_changed.emit() # 发出信号（通知主窗口）
    
    def delete_light(self):
        """删除光源"""
        if self.current_light and len(self.scene.light_manager.lights) > 1:
            index = self.light_list.currentIndex()
            self.scene.remove_light(index)
            self.update_light_list()
            self.light_changed.emit()
    
    def choose_color(self):
        """选择颜色"""
        from PyQt5.QtWidgets import QColorDialog
        
        if self.current_light is None:
            return
        
        current_color = QColor(
            int(self.current_light.color[0] * 255),
            int(self.current_light.color[1] * 255),
            int(self.current_light.color[2] * 255)
        )
        
        color = QColorDialog.getColor(current_color, self, "选择光源颜色")
        if color.isValid():
            self.current_light.set_color(
                color.red() / 255.0,
                color.green() / 255.0,
                color.blue() / 255.0
            )
            self.update_light_params()
            self.light_changed.emit()


class SceneAppearancePanel(QWidget):
    """Configure exportable scene background and star-catalog appearance."""

    scene_changed = pyqtSignal()

    COLOR_MODES = (
        ("温度色（推荐）", "temperature"),
        ("偏暖星空", "warm"),
        ("偏冷星空", "cool"),
        ("中性白色", "neutral"),
    )

    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout()

        background_group = QGroupBox("背景颜色")
        background_layout = QHBoxLayout()
        self.background_button = QPushButton("选择背景颜色")
        self.background_button.clicked.connect(self.choose_background_color)
        background_layout.addWidget(self.background_button)
        background_layout.addStretch()
        background_group.setLayout(background_layout)
        layout.addWidget(background_group)

        stars_group = QGroupBox("恒星颜色")
        stars_layout = QVBoxLayout()
        self.show_star_background = QCheckBox("显示星空背景")
        self.show_star_background.setChecked(self.scene.show_star_background)
        self.show_star_background.toggled.connect(self.toggle_star_background)
        stars_layout.addWidget(self.show_star_background)
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("配色方案:"))
        self.star_color_mode = QComboBox()
        for label, value in self.COLOR_MODES:
            self.star_color_mode.addItem(label, value)
        self.star_color_mode.currentIndexChanged.connect(self.apply_star_appearance)
        mode_layout.addWidget(self.star_color_mode)
        stars_layout.addLayout(mode_layout)

        range_layout = QHBoxLayout()
        range_layout.addWidget(QLabel("温度范围 (K):"))
        self.temperature_min = QSpinBox()
        self.temperature_min.setRange(1000, 30000)
        self.temperature_min.setValue(config.STAR_TEMPERATURE_MIN_K)
        self.temperature_min.setSingleStep(100)
        self.temperature_min.valueChanged.connect(self.apply_star_appearance)
        range_layout.addWidget(self.temperature_min)
        range_layout.addWidget(QLabel("至"))
        self.temperature_max = QSpinBox()
        self.temperature_max.setRange(1100, 40000)
        self.temperature_max.setValue(config.STAR_TEMPERATURE_MAX_K)
        self.temperature_max.setSingleStep(100)
        self.temperature_max.valueChanged.connect(self.apply_star_appearance)
        range_layout.addWidget(self.temperature_max)
        stars_layout.addLayout(range_layout)

        self.star_note = QLabel("无光谱数据时，温度色为稳定的视觉模拟，不代表实测星色。")
        self.star_note.setWordWrap(True)
        self.star_note.setStyleSheet("color: #666;")
        stars_layout.addWidget(self.star_note)
        stars_group.setLayout(stars_layout)
        layout.addWidget(stars_group)
        layout.addStretch()
        self.setLayout(layout)
        self.update_controls()

    def update_controls(self):
        color = QColor.fromRgbF(*self.scene.background_color[:3])
        self.background_button.setStyleSheet(
            f"background-color: {color.name()}; color: {'white' if color.lightness() < 128 else 'black'};"
        )

    def choose_background_color(self):
        from PyQt5.QtWidgets import QColorDialog

        current = QColor.fromRgbF(*self.scene.background_color[:3])
        color = QColorDialog.getColor(current, self, "选择场景背景颜色")
        if color.isValid():
            self.scene.set_background_color((color.redF(), color.greenF(), color.blueF(), 1.0))
            self.update_controls()
            self.scene_changed.emit()

    def apply_star_appearance(self):
        low = min(self.temperature_min.value(), self.temperature_max.value())
        high = max(self.temperature_min.value(), self.temperature_max.value())
        mode = self.star_color_mode.currentData()
        updated = False
        for model in self.scene.models:
            updated = model.refresh_star_colors(mode, (low, high)) or updated
        if updated:
            self.scene_changed.emit()

    def toggle_star_background(self, visible):
        self.scene.set_star_background_visible(visible)
        self.scene_changed.emit()

class ModelPanel(QWidget):
    """模型控制面板"""
    model_changed = pyqtSignal() # 定义信号
    
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.current_model = None
        self.position_offset = np.zeros(3, dtype=np.float64)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()

        # 模型列表
        list_layout = QHBoxLayout()
        list_layout.addWidget(QLabel("模型:"))
        
        self.model_list = QComboBox()
        self.model_list.currentIndexChanged.connect(self.on_model_selected)
        list_layout.addWidget(self.model_list)

        self.del_btn = QPushButton("删除")
        self.del_btn.clicked.connect(self.delete_model)
        list_layout.addWidget(self.del_btn)
        
        layout.addLayout(list_layout)

        # 材质导入
        material_layout = QHBoxLayout()
        material_layout.addWidget(QLabel("材质:"))
        
        self.import_material_btn = QPushButton("导入MTL")
        self.import_material_btn.clicked.connect(self.import_material)
        material_layout.addWidget(self.import_material_btn)
        
        material_layout.addStretch()
        layout.addLayout(material_layout)

        # 模型参数
        self.param_group = QGroupBox("模型参数")
        param_layout = QVBoxLayout()

        # 模型位置
        pos_group = QGroupBox("模型位置")
        pos_layout = QHBoxLayout()

        self.pos_x = QDoubleSpinBox()
        self.pos_x.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_x.setSingleStep(0.1)
        self.pos_x.setDecimals(2)
        self.pos_x.valueChanged.connect(self.on_model_param_changed)

        self.pos_y = QDoubleSpinBox()
        self.pos_y.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_y.setSingleStep(0.1)
        self.pos_y.setDecimals(2)
        self.pos_y.valueChanged.connect(self.on_model_param_changed)

        self.pos_z = QDoubleSpinBox()
        self.pos_z.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_z.setSingleStep(0.1)
        self.pos_z.setDecimals(2)
        self.pos_z.valueChanged.connect(self.on_model_param_changed)

        pos_layout.addWidget(QLabel("X:"))
        pos_layout.addWidget(self.pos_x)
        pos_layout.addWidget(QLabel("Y:"))
        pos_layout.addWidget(self.pos_y)
        pos_layout.addWidget(QLabel("Z:"))
        pos_layout.addWidget(self.pos_z)
        pos_group.setLayout(pos_layout)
        param_layout.addWidget(pos_group)

        # 模型欧拉角
        rot_group = QGroupBox("模型欧拉角")
        rot_layout = QHBoxLayout()

        self.rot_x = QDoubleSpinBox()
        self.rot_x.setRange(-360, 360)
        self.rot_x.setSingleStep(1.0)
        self.rot_x.setDecimals(1)
        self.rot_x.valueChanged.connect(self.on_model_param_changed)

        self.rot_y = QDoubleSpinBox()
        self.rot_y.setRange(-360, 360)
        self.rot_y.setSingleStep(1.0)
        self.rot_y.setDecimals(1)
        self.rot_y.valueChanged.connect(self.on_model_param_changed)

        self.rot_z = QDoubleSpinBox()
        self.rot_z.setRange(-360, 360)
        self.rot_z.setSingleStep(1.0)
        self.rot_z.setDecimals(1)
        self.rot_z.valueChanged.connect(self.on_model_param_changed)

        rot_layout.addWidget(QLabel("X:"))
        rot_layout.addWidget(self.rot_x)
        rot_layout.addWidget(QLabel("Y:"))
        rot_layout.addWidget(self.rot_y)
        rot_layout.addWidget(QLabel("Z:"))
        rot_layout.addWidget(self.rot_z)
        rot_group.setLayout(rot_layout)
        param_layout.addWidget(rot_group)

        # 模型缩放
        scale_group = QGroupBox("模型缩放")
        scale_layout = QHBoxLayout()

        self.scale_x = QDoubleSpinBox()
        self.scale_x.setRange(0.01, 100)
        self.scale_x.setValue(1.0)
        self.scale_x.setSingleStep(0.1)
        self.scale_x.setDecimals(2)
        self.scale_x.valueChanged.connect(self.on_model_param_changed)

        self.scale_y = QDoubleSpinBox()
        self.scale_y.setRange(0.01, 100)
        self.scale_y.setValue(1.0)
        self.scale_y.setSingleStep(0.1)
        self.scale_y.setDecimals(2)
        self.scale_y.valueChanged.connect(self.on_model_param_changed)

        self.scale_z = QDoubleSpinBox()
        self.scale_z.setRange(0.01, 100)
        self.scale_z.setValue(1.0)
        self.scale_z.setSingleStep(0.1)
        self.scale_z.setDecimals(2)
        self.scale_z.valueChanged.connect(self.on_model_param_changed)
        
        # 统一缩放按钮
        self.uniform_scale_check = QCheckBox("统一缩放")
        self.uniform_scale_check.setChecked(True)
        scale_layout.addWidget(QLabel("X:"))
        scale_layout.addWidget(self.scale_x)
        scale_layout.addWidget(QLabel("Y:"))
        scale_layout.addWidget(self.scale_y)
        scale_layout.addWidget(QLabel("Z:"))
        scale_layout.addWidget(self.scale_z)
        scale_layout.addWidget(self.uniform_scale_check)
        scale_group.setLayout(scale_layout)
        param_layout.addWidget(scale_group)

        self.param_group.setLayout(param_layout)
        layout.addWidget(self.param_group)

        # 模型信息 
        info_group = QGroupBox("模型信息")
        info_layout = QVBoxLayout()
        
        self.info_label = QLabel("选择模型以查看信息")
        self.info_label.setWordWrap(True)
        info_layout.addWidget(self.info_label)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        layout.addStretch()
        self.setLayout(layout)
        self.update_model_list()

    def update_model_list(self):
        """更新模型列表"""
        self.model_list.blockSignals(True) 
        self.model_list.clear() 
        for i, model in enumerate(self.scene.models):
            self.model_list.addItem(model.name, i)
        
        # 如果还有模型，选择第一个；否则清空当前选择
        if len(self.scene.models) > 0:
            self.model_list.setCurrentIndex(0)
            self.current_model = self.scene.models[0]
            self.scene.select_model(self.current_model)  # 同步更新场景中的选中模型
            self.update_model_params()
        else:
            self.current_model = None
            self.scene.deselect_model()  # 取消场景中的选择
            self.param_group.setEnabled(False)
        
        # 只有模型多于1个时才能删除
        self.del_btn.setEnabled(len(self.scene.models) > 1)
        
        self.model_list.blockSignals(False)

    def on_model_selected(self, index):
        """选择模型"""
        if 0 <= index < len(self.scene.models):
            self.current_model = self.scene.models[index]
            self.scene.select_model(self.current_model)  # 同步更新场景中的选中模型
            self.update_model_params()
        else:
            self.current_model = None
            self.scene.deselect_model()  # 取消场景中的选择
            self.param_group.setEnabled(False)

    def update_model_params(self, position_offset=None):
        """更新模型参数显示"""
        if self.current_model is None:
            self.param_group.setEnabled(False)
            self.info_label.setText("未选择模型")
            return

        if position_offset is None:
            origin = self.scene.get_telemetry_origin_eci()
            telemetry_models = (
                self.scene.get_telemetry_target_model(),
                self.scene.get_telemetry_camera_model(),
            )
            position_offset = origin if self.current_model in telemetry_models else None
        self.position_offset = (
            np.zeros(3, dtype=np.float64)
            if position_offset is None
            else np.asarray(position_offset, dtype=np.float64)
        )
        position = (
            np.asarray(self.current_model.transform.position, dtype=np.float64)
            + self.position_offset
        )
        
        self.param_group.setEnabled(True)
        
        # 阻止信号以避免循环更新
        self.pos_x.blockSignals(True)
        self.pos_y.blockSignals(True)
        self.pos_z.blockSignals(True)
        self.rot_x.blockSignals(True)
        self.rot_y.blockSignals(True)
        self.rot_z.blockSignals(True)
        self.scale_x.blockSignals(True)
        self.scale_y.blockSignals(True)
        self.scale_z.blockSignals(True)
        
        # 更新值
        self.pos_x.setValue(position[0])
        self.pos_y.setValue(position[1])
        self.pos_z.setValue(position[2])
        
        self.rot_x.setValue(self.current_model.transform.rotation[0])
        self.rot_y.setValue(self.current_model.transform.rotation[1])
        self.rot_z.setValue(self.current_model.transform.rotation[2])
        
        self.scale_x.setValue(self.current_model.transform.scale[0])
        self.scale_y.setValue(self.current_model.transform.scale[1])
        self.scale_z.setValue(self.current_model.transform.scale[2])
        
        self.pos_x.blockSignals(False)
        self.pos_y.blockSignals(False)
        self.pos_z.blockSignals(False)
        self.rot_x.blockSignals(False)
        self.rot_y.blockSignals(False)
        self.rot_z.blockSignals(False)
        self.scale_x.blockSignals(False)
        self.scale_y.blockSignals(False)
        self.scale_z.blockSignals(False)
        
        # 更新信息标签
        bbox_min, bbox_max = self.current_model.get_world_bounding_box()
        bbox_size = bbox_max - bbox_min
        info_text = (
            f"名称: {self.current_model.name}\n"
            f"类型: {self.current_model.model_type}\n"
            f"顶点数: {len(self.current_model.vertices) if self.current_model.vertices is not None else 0}\n"
            f"包围盒尺寸: {bbox_size[0]:.3f} x {bbox_size[1]:.3f} x {bbox_size[2]:.3f}"
        )
        self.info_label.setText(info_text)

    def on_model_param_changed(self):
        # 更新模型参数
        if self.current_model is None:
            return
        
        """模型位置改变"""
        position = np.array(
            [self.pos_x.value(), self.pos_y.value(), self.pos_z.value()],
            dtype=np.float64,
        ) - self.position_offset
        self.current_model.transform.set_position(
            *position.astype(np.float32)
        )
        """模型旋转改变"""
        self.current_model.transform.set_rotation(
            self.rot_x.value(),
            self.rot_y.value(),
            self.rot_z.value()
        )
        """模型缩放改变"""
        if self.uniform_scale_check.isChecked():
            # 统一缩放
            scale_val = self.scale_x.value()
            self.scale_y.blockSignals(True)
            self.scale_z.blockSignals(True)
            self.scale_y.setValue(scale_val)
            self.scale_z.setValue(scale_val)
            self.scale_y.blockSignals(False)
            self.scale_z.blockSignals(False)

        self.current_model.transform.set_scale(
            self.scale_x.value(),
            self.scale_y.value(),
            self.scale_z.value()
        )
        self.model_changed.emit()

    def delete_model(self):
        """删除模型"""
        if self.current_model and len(self.scene.models) > 1:
            self.scene.remove_model(self.current_model)
            self.update_model_list()
            self.model_changed.emit()

    def import_material(self):
        """导入材质"""
        from PyQt5.QtWidgets import QFileDialog
        
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "选择材质文件",
            "",
            "MTL文件 (*.mtl);;所有文件 (*.*)"
        )
        
        if filepath:
            # 调用场景的加载材质方法
            success, message = self.scene.load_material(filepath)
            
            if success:
                self.add_log(f"✓ 材质导入成功: {message}", "green")
                self.model_changed.emit()  # 通知场景更新
            else:
                self.add_log(f"✗ 材质导入失败: {message}", "red")
    
    def add_log(self, message, color="black"):
        """添加日志"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if color != "black":
            formatted = f'<span style="color:{color}">[{timestamp}] {message}</span>'
        else:
            formatted = f"[{timestamp}] {message}"
        
        # 在信息标签中显示
        self.info_label.setText(f"<pre>{self.info_label.text()}<br>{formatted}</pre>")
        
        # 自动滚动到底部
        # scrollbar = self.log_text.verticalScrollBar()
        # scrollbar.setValue(scrollbar.maximum())


class SerialPanel(QWidget):
    """Serial-port receiver for star-catalog data."""

    model_changed = pyqtSignal()
    telemetry_received = pyqtSignal(object, bool)

    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.receiver = SerialStarReceiver(self)
        self._pending_apply = False
        self._last_applied_count = 0
        self._has_framed_serial_model = False
        self._telemetry_target_warning_shown = False

        self.setup_ui()
        self._connect_receiver()

        self.apply_timer = QTimer(self)
        self.apply_timer.setInterval(500)
        self.apply_timer.timeout.connect(self._apply_pending_data)
        self.apply_timer.start()

        self.refresh_ports()

    def setup_ui(self):
        layout = QVBoxLayout()

        connection_group = QGroupBox("串口连接")
        connection_layout = QVBoxLayout()

        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("端口:"))
        self.port_combo = QComboBox()
        port_layout.addWidget(self.port_combo, 1)

        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self.refresh_ports)
        port_layout.addWidget(self.refresh_btn)
        connection_layout.addLayout(port_layout)

        baud_layout = QHBoxLayout()
        baud_layout.addWidget(QLabel("波特率:"))
        self.baud_combo = QComboBox()
        self.baud_combo.setEditable(True)
        self.baud_combo.addItems(
            ["9600", "19200", "38400", "57600", "115200", "230400", "460800", "921600"]
        )
        self.baud_combo.setCurrentText("115200")
        baud_layout.addWidget(self.baud_combo, 1)
        connection_layout.addLayout(baud_layout)

        button_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self.connect_serial)
        button_layout.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("断开")
        self.disconnect_btn.clicked.connect(self.disconnect_serial)
        self.disconnect_btn.setEnabled(False)
        button_layout.addWidget(self.disconnect_btn)
        connection_layout.addLayout(button_layout)

        self.status_label = QLabel("未连接")
        self.status_label.setWordWrap(True)
        connection_layout.addWidget(self.status_label)

        connection_group.setLayout(connection_layout)
        layout.addWidget(connection_group)

        parse_group = QGroupBox("数据解析")
        parse_layout = QVBoxLayout()

        format_layout = QHBoxLayout()
        format_layout.addWidget(QLabel("格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItem("星表 RA/Dec/Mag", "catalog")
        self.format_combo.addItem("XYZ 点云", "xyz")
        format_layout.addWidget(self.format_combo, 1)
        parse_layout.addLayout(format_layout)

        radius_layout = QHBoxLayout()
        radius_layout.addWidget(QLabel("半径:"))
        self.radius_spin = QDoubleSpinBox()
        self.radius_spin.setRange(1.0, 100000.0)
        self.radius_spin.setValue(200.0)
        self.radius_spin.setSingleStep(10.0)
        radius_layout.addWidget(self.radius_spin)

        radius_layout.addWidget(QLabel("点大小:"))
        self.point_size_spin = QDoubleSpinBox()
        self.point_size_spin.setRange(1.0, 64.0)
        self.point_size_spin.setValue(7.0)
        self.point_size_spin.setSingleStep(0.5)
        radius_layout.addWidget(self.point_size_spin)
        parse_layout.addLayout(radius_layout)

        limit_layout = QHBoxLayout()
        limit_layout.addWidget(QLabel("最大点数:"))
        self.max_points_spin = QSpinBox()
        self.max_points_spin.setRange(0, 1000000)
        self.max_points_spin.setValue(60000)
        self.max_points_spin.setSpecialValueText("不限")
        self.max_points_spin.valueChanged.connect(self._on_max_points_changed)
        limit_layout.addWidget(self.max_points_spin)
        parse_layout.addLayout(limit_layout)

        self.auto_apply_check = QCheckBox("自动更新到3D界面")
        self.auto_apply_check.setChecked(True)
        parse_layout.addWidget(self.auto_apply_check)

        self.frame_on_update_check = QCheckBox("首次接收后自动框选")
        self.frame_on_update_check.setChecked(True)
        parse_layout.addWidget(self.frame_on_update_check)

        parse_group.setLayout(parse_layout)
        layout.addWidget(parse_group)

        action_layout = QHBoxLayout()
        self.apply_btn = QPushButton("应用数据")
        self.apply_btn.clicked.connect(self.apply_received_data)
        action_layout.addWidget(self.apply_btn)

        self.clear_btn = QPushButton("清空接收")
        self.clear_btn.clicked.connect(self.clear_received_data)
        action_layout.addWidget(self.clear_btn)

        self.frame_btn = QPushButton("框选星表")
        self.frame_btn.clicked.connect(self.frame_serial_model)
        action_layout.addWidget(self.frame_btn)
        layout.addLayout(action_layout)

        self.stats_label = QLabel("已接收 0 行")
        self.stats_label.setWordWrap(True)
        layout.addWidget(self.stats_label)

        log_group = QGroupBox("串口日志")
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(180)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)

        hint = QLabel(
            "支持文本星表（BEGIN、每行 ra,dec,mag 或 x,y,z、END）"
            "以及 MATLAB send.m 的 119 字节遥测帧。"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        layout.addStretch()
        self.setLayout(layout)

    def _connect_receiver(self):
        self.receiver.status_changed.connect(self.on_status_changed)
        self.receiver.rows_changed.connect(self.on_rows_changed)
        self.receiver.frame_ready.connect(self.on_frame_ready)
        self.receiver.telemetry_received.connect(self.on_telemetry_received)
        self.receiver.error.connect(self.on_receiver_error)

    def refresh_ports(self):
        current_port = self.port_combo.currentData()
        self.port_combo.blockSignals(True)
        self.port_combo.clear()

        ports = SerialStarReceiver.available_ports()
        for port_name, label in ports:
            self.port_combo.addItem(label, port_name)

        if current_port:
            index = self.port_combo.findData(current_port)
            if index >= 0:
                self.port_combo.setCurrentIndex(index)

        self.port_combo.blockSignals(False)
        if ports:
            self.add_log(f"检测到 {len(ports)} 个串口")
        else:
            self.add_log("没有检测到可用串口", "orange")

    def connect_serial(self):
        port_name = self.port_combo.currentData()
        if not port_name:
            self.add_log("没有选择串口", "red")
            return

        try:
            baud_rate = int(self.baud_combo.currentText())
        except ValueError:
            self.add_log("波特率必须是整数", "red")
            return

        if self.receiver.open_port(port_name, baud_rate):
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.port_combo.setEnabled(False)
            self.baud_combo.setEnabled(False)

    def disconnect_serial(self):
        self.receiver.close_port()
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.port_combo.setEnabled(True)
        self.baud_combo.setEnabled(True)

    def clear_received_data(self):
        self.receiver.clear()
        self._pending_apply = False
        self._last_applied_count = 0
        self._has_framed_serial_model = False
        self._telemetry_target_warning_shown = False

    def on_status_changed(self, message):
        self.status_label.setText(message)
        self.add_log(message)

    def on_rows_changed(self, row_count):
        self.stats_label.setText(f"已接收 {row_count} 行")
        self._pending_apply = True

    def on_frame_ready(self, data):
        self._pending_apply = False
        self.apply_received_data(data)

    def on_telemetry_received(self, frame):
        self._pending_apply = False
        is_first = self.receiver.telemetry_frame_count == 1
        self.stats_label.setText(
            f"已接收 {self.receiver.telemetry_frame_count} 帧遥测数据"
            f"（当前时间 {frame.time:.3f} s）"
        )
        self.add_log(frame.format_log(), "green")

        target_model = self.scene.update_telemetry_target(
            frame.chaser_position,
            frame.target_position,
            reset_reference=is_first,
        )
        if target_model is None:
            if not self._telemetry_target_warning_shown:
                self.add_log(
                    "未找到名称包含 AEHF 的目标模型，请先打开 AEHF 模型。",
                    "orange",
                )
                self._telemetry_target_warning_shown = True
            return

        self._telemetry_target_warning_shown = False
        self.telemetry_received.emit(frame, is_first)

    def on_receiver_error(self, message):
        self.add_log(message, "red")

    def _on_max_points_changed(self, value):
        self.receiver.set_max_rows(value if value > 0 else 1_000_000)

    def _apply_pending_data(self):
        if self._pending_apply and self.auto_apply_check.isChecked():
            self._pending_apply = False
            self.apply_received_data()

    def apply_received_data(self, data=None):
        if self.receiver.stream_mode == "telemetry":
            self.add_log("当前为 119 字节遥测数据流，数据已自动显示在串口日志中。", "orange")
            return

        raw_data = data if data is not None else self.receiver.rows_as_array()
        if raw_data is None or len(raw_data) == 0:
            self.add_log("还没有收到可应用的数据", "orange")
            return

        try:
            points, colors, star_magnitudes = self._build_points(raw_data)
            model = self._get_or_create_serial_model()
            model.set_point_cloud(
                points,
                colors=colors,
                point_size=self.point_size_spin.value(),
                star_magnitudes=star_magnitudes,
            )
            self.scene.select_model(model)

            should_frame = (
                self.frame_on_update_check.isChecked()
                and not self._has_framed_serial_model
            )
            if should_frame:
                self.scene.frame_all()
                self._has_framed_serial_model = True

            self._last_applied_count = len(raw_data)
            self.stats_label.setText(
                f"已接收 {self.receiver.row_count} 行，已显示 {len(points)} 个点"
            )
            self.model_changed.emit()
            self.add_log(f"已更新串口星表: {len(points)} 个点", "green")
        except Exception as exc:
            self.add_log(f"应用串口数据失败: {exc}", "red")

    def _build_points(self, raw_data):
        max_points = self.max_points_spin.value()
        if max_points <= 0:
            max_points = None

        if self.format_combo.currentData() == "catalog":
            visible_data = select_brightest_stars(
                raw_data,
                max_points,
                magnitude_min=config.STAR_MAGNITUDE_MIN,
                magnitude_max=config.STAR_MAGNITUDE_MAX,
            )
            points, colors = convert_star_catalog_to_points(
                visible_data,
                radius=self.radius_spin.value(),
                max_points=None,
            )
            return points, colors, visible_data[:, 2]

        points = np.asarray(raw_data[:, :3], dtype=np.float32)
        if max_points is not None and len(points) > max_points:
            points = points[-max_points:]
        return points, None, None

    def _get_or_create_serial_model(self):
        for model in self.scene.models:
            if model.name == "串口星表":
                return model

        model = self.scene.create_model("串口星表", "custom")
        self.add_log("已创建串口星表模型")
        return model

    def frame_serial_model(self):
        model = self._get_or_create_serial_model()
        if model.vertices is None or len(model.vertices) == 0:
            self.add_log("串口星表还没有点数据", "orange")
            return

        self.scene.select_model(model)
        self.scene.frame_all()
        self._has_framed_serial_model = True
        self.model_changed.emit()

    def add_log(self, message, color="black"):
        from datetime import datetime

        timestamp = datetime.now().strftime("%H:%M:%S")
        if color != "black":
            self.log_text.append(f'<span style="color:{color}">[{timestamp}] {message}</span>')
        else:
            self.log_text.append(f"[{timestamp}] {message}")

        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())


class RenderPanel(QWidget):
    """渲染控制面板"""
    
    render_started = pyqtSignal()
    
    def __init__(self, gl_widget, scene, parent=None):
        super().__init__(parent)
        self.gl_widget = gl_widget
        self.scene = scene
        
        # 创建渲染引擎
        from core.render import RenderEngine
        self.render_engine = RenderEngine(gl_widget, scene)
        
        # 连接信号
        self.render_engine.progress_updated.connect(self.on_progress_updated)
        self.render_engine.render_complete.connect(self.on_render_complete)
        self.render_engine.frame_rendered.connect(self.on_frame_rendered)
        self.render_engine.log_message.connect(self.on_log_message)
        
        self.preview_window = None
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()
        
        # ========== 动画配置区 ==========
        anim_group = QGroupBox("动画配置")
        anim_layout = QVBoxLayout()
        
        # 导入脚本
        import_layout = QHBoxLayout()
        import_layout.addWidget(QLabel("动画脚本:"))
        self.script_path = QLabel("未选择")
        self.script_path.setStyleSheet("color: gray;")
        import_layout.addWidget(self.script_path, 1)
        
        import_btn = QPushButton("导入JSON")
        import_btn.clicked.connect(self.import_animation)
        import_layout.addWidget(import_btn)
        
        template_btn = QPushButton("生成模板")
        template_btn.clicked.connect(self.generate_template)
        import_layout.addWidget(template_btn)
        
        anim_layout.addLayout(import_layout)
        
        # 帧范围设置
        frame_layout = QHBoxLayout()
        
        frame_layout.addWidget(QLabel("起始帧:"))
        self.start_frame = QSpinBox()
        self.start_frame.setRange(0, 1000000)
        self.start_frame.setValue(0)
        frame_layout.addWidget(self.start_frame)
        
        frame_layout.addWidget(QLabel("结束帧:"))
        self.end_frame = QSpinBox()
        self.end_frame.setRange(1, 1000000)
        self.end_frame.setValue(1000)
        self.end_frame.setToolTip("不包含结束帧；起始 0、结束 1 仅输出第 0 帧")
        frame_layout.addWidget(self.end_frame)
        
        frame_layout.addWidget(QLabel("总帧数:"))
        self.total_frames_label = QLabel("1000")
        frame_layout.addWidget(self.total_frames_label)
        
        anim_layout.addLayout(frame_layout)
        
        # 连接信号更新总帧数
        self.start_frame.valueChanged.connect(self.update_total_frames)
        self.end_frame.valueChanged.connect(self.update_total_frames)
        
        anim_group.setLayout(anim_layout)
        layout.addWidget(anim_group)
        
        # ========== 输出设置区 ==========
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout()
        
        # 分辨率
        res_layout = QHBoxLayout()
        res_layout.addWidget(QLabel("分辨率:"))
        
        self.resolution_preset = QComboBox()
        self.resolution_preset.addItem("720p (1280x720)", [1280, 720])
        self.resolution_preset.addItem("1080p (1920x1080)", [1920, 1080])
        self.resolution_preset.addItem("2K (2560x1440)", [2560, 1440])
        self.resolution_preset.addItem("4K (3840x2160)", [3840, 2160])
        self.resolution_preset.addItem("自定义", None)
        self.resolution_preset.setCurrentIndex(1)  # 默认1080p
        self.resolution_preset.currentIndexChanged.connect(self.on_resolution_changed)
        res_layout.addWidget(self.resolution_preset)
        
        res_layout.addWidget(QLabel("宽:"))
        self.custom_width = QSpinBox()
        self.custom_width.setRange(100, 7680)
        self.custom_width.setValue(1920)
        self.custom_width.setEnabled(False)
        res_layout.addWidget(self.custom_width)
        
        res_layout.addWidget(QLabel("高:"))
        self.custom_height = QSpinBox()
        self.custom_height.setRange(100, 4320)
        self.custom_height.setValue(1080)
        self.custom_height.setEnabled(False)
        res_layout.addWidget(self.custom_height)
        
        output_layout.addLayout(res_layout)
        
        # 格式和质量
        format_layout = QHBoxLayout()
        
        format_layout.addWidget(QLabel("格式:"))
        self.output_format = QComboBox()
        self.output_format.addItem("PNG", "png")
        self.output_format.addItem("JPEG", "jpg")
        self.output_format.addItem("BMP", "bmp")
        format_layout.addWidget(self.output_format)
        
        format_layout.addWidget(QLabel("JPEG质量:"))
        self.jpeg_quality = QSpinBox()
        self.jpeg_quality.setRange(1, 100)
        self.jpeg_quality.setValue(95)
        format_layout.addWidget(self.jpeg_quality)
        
        output_layout.addLayout(format_layout)
        
        # 输出路径
        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("输出路径:"))
        
        self.output_path = QLabel(config.EXPORT_PATH)
        self.output_path.setStyleSheet("border: 1px solid gray; padding: 2px;")
        path_layout.addWidget(self.output_path, 1)
        
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self.browse_output_path)
        path_layout.addWidget(browse_btn)
        
        output_layout.addLayout(path_layout)
        
        # 文件命名
        naming_layout = QHBoxLayout()
        naming_layout.addWidget(QLabel("文件名模式:"))
        
        self.filename_pattern = QLineEdit("frame_{:05d}")
        self.filename_pattern.setPlaceholderText("例: frame_{:05d}")
        naming_layout.addWidget(self.filename_pattern)
        
        naming_layout.addWidget(QLabel("示例:"))
        self.filename_example = QLabel("frame_00001.png")
        self.filename_example.setStyleSheet("color: blue;")
        naming_layout.addWidget(self.filename_example)
        
        # 连接信号更新示例
        self.filename_pattern.textChanged.connect(self.update_filename_example)
        self.output_format.currentIndexChanged.connect(self.update_filename_example)
        
        output_layout.addLayout(naming_layout)
        
        output_group.setLayout(output_layout)
        layout.addWidget(output_group)
        
        # ========== 渲染控制区 ==========
        control_group = QGroupBox("渲染控制")
        control_layout = QVBoxLayout()
        
        # 按钮行
        btn_layout = QHBoxLayout()
        
        self.render_btn = QPushButton("开始渲染")
        self.render_btn.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;")
        self.render_btn.clicked.connect(self.start_render)
        btn_layout.addWidget(self.render_btn)
        
        self.pause_btn = QPushButton("暂停")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.pause_render)
        btn_layout.addWidget(self.pause_btn)
        
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_render)
        btn_layout.addWidget(self.cancel_btn)
        
        control_layout.addLayout(btn_layout)
        
        # 进度条
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_label = QLabel("就绪")
        self.progress_label.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(self.progress_label)
        
        control_layout.addLayout(progress_layout)
        
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)
        
        # ========== 高级选项区 ==========
        advanced_group = QGroupBox("高级选项")
        advanced_layout = QVBoxLayout()
        
        # GPU加速
        self.gpu_check = QCheckBox("启用GPU加速 (OpenGL)")
        self.gpu_check.setChecked(True)
        advanced_layout.addWidget(self.gpu_check)
        
        # 批处理
        batch_layout = QHBoxLayout()
        batch_layout.addWidget(QLabel("批处理大小:"))
        self.batch_size = QSpinBox()
        self.batch_size.setRange(1, 100)
        self.batch_size.setValue(1)
        self.batch_size.setToolTip("每批渲染的帧数（暂未实现）")
        batch_layout.addWidget(self.batch_size)
        batch_layout.addStretch()
        advanced_layout.addLayout(batch_layout)
        
        # 预览按钮
        preview_btn_layout = QHBoxLayout()
        
        preview_btn_layout.addWidget(QLabel("预览帧:"))
        self.preview_frame_input = QSpinBox()
        self.preview_frame_input.setRange(0, 1000000)
        self.preview_frame_input.setValue(0)
        preview_btn_layout.addWidget(self.preview_frame_input)
        
        preview_btn = QPushButton("预览")
        preview_btn.clicked.connect(self.preview_frame)
        preview_btn_layout.addWidget(preview_btn)
        
        preview_btn_layout.addStretch()
        advanced_layout.addLayout(preview_btn_layout)
        
        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)
        
        # ========== 反馈窗口 ==========
        feedback_group = QGroupBox("日志")
        feedback_layout = QVBoxLayout()
        
        from PyQt5.QtWidgets import QTextEdit
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        feedback_layout.addWidget(self.log_text)
        
        clear_log_btn = QPushButton("清空日志")
        clear_log_btn.clicked.connect(self.log_text.clear)
        feedback_layout.addWidget(clear_log_btn)
        
        feedback_group.setLayout(feedback_layout)
        layout.addWidget(feedback_group)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def update_total_frames(self):
        """更新总帧数显示"""
        total = self.end_frame.value() - self.start_frame.value()
        self.total_frames_label.setText(str(total))
    
    def on_resolution_changed(self, index):
        """分辨率预设改变"""
        preset = self.resolution_preset.currentData()
        if preset is None:  # 自定义
            self.custom_width.setEnabled(True)
            self.custom_height.setEnabled(True)
        else:
            self.custom_width.setEnabled(False)
            self.custom_height.setEnabled(False)
            self.custom_width.setValue(preset[0])
            self.custom_height.setValue(preset[1])
    
    def update_filename_example(self):
        """更新文件名示例"""
        try:
            pattern = self.filename_pattern.text()
            if not pattern:
                pattern = "frame_{:05d}"
            
            format_ext = self.output_format.currentData()
            example = pattern.format(1)
            if not example.endswith(f'.{format_ext}'):
                example += f'.{format_ext}'
            
            self.filename_example.setText(example)
            self.filename_example.setStyleSheet("color: blue;")
        except Exception:
            self.filename_example.setText("格式错误")
            self.filename_example.setStyleSheet("color: red;")
    
    def browse_output_path(self):
        """浏览输出路径"""
        from PyQt5.QtWidgets import QFileDialog
        
        path = QFileDialog.getExistingDirectory(
            self,
            "选择输出目录",
            self.output_path.text()
        )
        
        if path:
            self.output_path.setText(path)
    
    def import_animation(self):
        """导入动画脚本"""
        from PyQt5.QtWidgets import QFileDialog
        
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "选择动画脚本",
            "",
            "JSON文件 (*.json);;所有文件 (*.*)"
        )
        
        if filepath:
            success, message = self.render_engine.load_animation(filepath)
            
            if success:
                self.script_path.setText(filepath)
                self.script_path.setStyleSheet("color: green;")
                
                # 更新帧范围
                total = self.render_engine.animation_controller.total_frames
                self.end_frame.setValue(total)
                
                self.add_log(f"✓ {message}", "green")
            else:
                self.add_log(f"✗ {message}", "red")
    
    def generate_template(self):
        """生成动画模板"""
        from PyQt5.QtWidgets import QFileDialog
        import json
        
        # 创建模板数据
        template = {
            "total_frames": 1000,
            "render_settings": {
                "resolution": [1920, 1080],
                "format": "png",
                "quality": 95,
                "fps": 30
            },
            "animations": {}
        }
        
        # 为场景中的每个模型创建模板
        for model in self.scene.models:
            template["animations"][model.name] = {
                "keyframes": [
                    {
                        "frame": 0,
                        "position": list(model.transform.position),
                        "rotation": list(model.transform.rotation),
                        "scale": list(model.transform.scale)
                    },
                    {
                        "frame": 1000,
                        "position": list(model.transform.position),
                        "rotation": list(model.transform.rotation),
                        "scale": list(model.transform.scale)
                    }
                ],
                "interpolation": "linear"
            }


        # 保存模板文件
        filepath, _ = QFileDialog.getSaveFileName(
            self,
            "保存动画模板",
            "",
            "JSON文件 (*.json);;所有文件 (*.*)"
        )

        if filepath:
            try:
                with open(filepath, 'w') as f:
                    json.dump(template, f, indent=4)
                self.add_log(f"✓ 模板已保存: {filepath}", "green")
            except Exception as e:
                self.add_log(f"✗ 保存模板失败: {str(e)}", "red")
    
    def start_render(self):
        """开始渲染"""
        if self.render_engine.is_rendering:
            return
        start = self.start_frame.value()
        end = self.end_frame.value()
        if end <= start:
            self.add_log("结束帧必须大于起始帧（结束帧不包含在输出中）", "red")
            return
        pattern = self.filename_pattern.text().strip() or "frame_{:05d}"
        try:
            pattern.format(start)
        except (ValueError, IndexError, KeyError) as exc:
            self.add_log(f"文件名模式无效: {exc}", "red")
            return
        self.render_engine.update_config({
            'start_frame': start,
            'end_frame': end,
            'total_frames': end - start,
            'resolution': [self.custom_width.value(), self.custom_height.value()],
            'format': self.output_format.currentData(),
            'quality': self.jpeg_quality.value(),
            'output_path': self.output_path.text(),
            'filename_pattern': pattern,
            'use_gpu': self.gpu_check.isChecked(),
            'batch_size': self.batch_size.value(),
        })
        self.progress_bar.setValue(0)
        self.render_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        self.render_started.emit()
        success, message = self.render_engine.start_render()
        if not success:
            self.on_render_complete(False, message)

    def pause_render(self):
        """暂停渲染"""
        self.render_engine.pause_render()
        self.pause_btn.setEnabled(False)
        self.render_btn.setEnabled(True)

    def cancel_render(self):
        """取消渲染"""
        self.render_engine.cancel_render()
        self.pause_btn.setEnabled(False)
        self.render_btn.setEnabled(True)

    def preview_frame(self):
        """预览单帧"""
        frame = self.preview_frame_input.value()
        self.render_engine.render_frame(frame, preview=True)

    def on_progress_updated(self, completed, total):
        """更新渲染进度"""
        progress = int(completed * 100 / total) if total else 0
        self.progress_bar.setValue(progress)
        self.progress_label.setText(f"渲染中... {completed}/{total} 帧 ({progress}%)")

    def on_render_complete(self, success, message):
        """渲染完成"""
        if success:
            self.progress_bar.setValue(100)
        self.progress_label.setText(message)
        self.add_log(message, "green" if success else "red")
        self.render_btn.setEnabled(True)
        self.pause_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)

    def on_frame_rendered(self, frame):
        """帧渲染完成"""
        self.add_log(f"帧 {frame} 渲染完成")

    def on_log_message(self, message, color="black"):
        """日志消息"""
        self.add_log(message, color)

    def add_log(self, message, color="black"):
        """添加日志"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")

        if color != "black":
            formatted = f'<span style="color:{color}">[{timestamp}] {message}</span>'
        else:
            formatted = f"[{timestamp}] {message}"

        # 在信息标签中显示
        self.log_text.append(formatted)

        # 自动滚动到底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

class ControlPanel(QWidget):
    """主控制面板 - 包含所有子面板的标签页"""

    camera_changed = pyqtSignal()
    light_changed = pyqtSignal()
    model_changed = pyqtSignal()
    scene_changed = pyqtSignal()
    telemetry_received = pyqtSignal(object, bool)

    def __init__(self, scene, parent=None):
        super().__init__(parent)
        self.scene = scene
        self.gl_widget = None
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
        self.tabs = QTabWidget()

        # 相机标签页
        self.camera_panel = CameraPanel(self.scene.camera)
        self.camera_panel.camera_changed.connect(self.camera_changed)
        self.tabs.addTab(self.camera_panel, "相机")

        # 光源标签页
        self.light_panel = LightPanel(self.scene)
        self.light_panel.light_changed.connect(self.light_changed)
        self.tabs.addTab(self.light_panel, "光源")

        # 场景外观标签页：设置会同时作用于编辑视图和离屏导出的图像。
        self.scene_appearance_panel = SceneAppearancePanel(self.scene)
        self.scene_appearance_panel.scene_changed.connect(self.scene_changed)
        self.tabs.addTab(self.scene_appearance_panel, "场景")

        # 模型标签页
        self.model_panel = ModelPanel(self.scene)
        self.model_panel.model_changed.connect(self.model_changed)
        self.tabs.addTab(self.model_panel, "模型")

        # 串口标签页
        self.serial_panel = SerialPanel(self.scene)
        self.serial_panel.model_changed.connect(self.model_changed)
        self.serial_panel.telemetry_received.connect(self.telemetry_received)
        self.tabs.addTab(self.serial_panel, "串口")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def update_panels(self):
        """更新所有面板"""
        self.camera_panel.update_params()
        self.light_panel.update_light_list()
        self.model_panel.update_model_list()
        self.scene_appearance_panel.update_controls()
