"""主窗口"""
from datetime import datetime
from pathlib import Path

import numpy as np

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QMenuBar, QMenu,
    QAction, QDockWidget, QStatusBar, QToolBar, QPushButton, QLabel, QSpinBox,
    QDialog, QDialogButtonBox, QDoubleSpinBox, QCheckBox, QGroupBox
)
from PyQt5.QtCore import Qt, QTimer, QEvent
from PyQt5.QtGui import QIcon

from core import Scene
import config
from ui.gl_widget import GLWidget
from ui.control_panel import ControlPanel
from utils.serial_star_receiver import SerialStarReceiver
from utils.star_catalog_loader import (
    convert_star_catalog_to_points,
    find_star_catalog_file,
    load_star_catalog,
    select_brightest_stars,
)

class ModelParametersDialog(QDialog):
    """模型参数输入对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置模型参数")
        self.setModal(True)
        self.setup_ui()
    
    def setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout()
        
        # 位置参数
        pos_group = QGroupBox("位置")
        pos_layout = QHBoxLayout()
        
        pos_layout.addWidget(QLabel("X:"))
        self.pos_x = QDoubleSpinBox()
        self.pos_x.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_x.setValue(0.0)
        self.pos_x.setSingleStep(0.1)
        pos_layout.addWidget(self.pos_x)
        
        pos_layout.addWidget(QLabel("Y:"))
        self.pos_y = QDoubleSpinBox()
        self.pos_y.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_y.setValue(0.0)
        self.pos_y.setSingleStep(0.1)
        pos_layout.addWidget(self.pos_y)
        
        pos_layout.addWidget(QLabel("Z:"))
        self.pos_z = QDoubleSpinBox()
        self.pos_z.setRange(-config.SCENE_POSITION_LIMIT, config.SCENE_POSITION_LIMIT)
        self.pos_z.setValue(0.0)
        self.pos_z.setSingleStep(0.1)
        pos_layout.addWidget(self.pos_z)
        
        pos_group.setLayout(pos_layout)
        layout.addWidget(pos_group)
        
        # 旋转参数
        rot_group = QGroupBox("旋转 (度)")
        rot_layout = QHBoxLayout()
        
        rot_layout.addWidget(QLabel("X:"))
        self.rot_x = QDoubleSpinBox()
        self.rot_x.setRange(-360, 360)
        self.rot_x.setValue(0.0)
        self.rot_x.setSingleStep(1.0)
        rot_layout.addWidget(self.rot_x)
        
        rot_layout.addWidget(QLabel("Y:"))
        self.rot_y = QDoubleSpinBox()
        self.rot_y.setRange(-360, 360)
        self.rot_y.setValue(0.0)
        self.rot_y.setSingleStep(1.0)
        rot_layout.addWidget(self.rot_y)
        
        rot_layout.addWidget(QLabel("Z:"))
        self.rot_z = QDoubleSpinBox()
        self.rot_z.setRange(-360, 360)
        self.rot_z.setValue(0.0)
        self.rot_z.setSingleStep(1.0)
        rot_layout.addWidget(self.rot_z)
        
        rot_group.setLayout(rot_layout)
        layout.addWidget(rot_group)
        
        # 缩放参数
        scale_group = QGroupBox("缩放")
        scale_layout = QVBoxLayout()
        
        self.uniform_scale_check = QCheckBox("统一缩放")
        self.uniform_scale_check.setChecked(True)
        scale_layout.addWidget(self.uniform_scale_check)
        
        scale_spin_layout = QHBoxLayout()
        
        scale_spin_layout.addWidget(QLabel("X:"))
        self.scale_x = QDoubleSpinBox()
        self.scale_x.setRange(0.01, 100)
        self.scale_x.setValue(1.0)
        self.scale_x.setSingleStep(0.1)
        scale_spin_layout.addWidget(self.scale_x)
        
        scale_spin_layout.addWidget(QLabel("Y:"))
        self.scale_y = QDoubleSpinBox()
        self.scale_y.setRange(0.01, 100)
        self.scale_y.setValue(1.0)
        self.scale_y.setSingleStep(0.1)
        scale_spin_layout.addWidget(self.scale_y)
        
        scale_spin_layout.addWidget(QLabel("Z:"))
        self.scale_z = QDoubleSpinBox()
        self.scale_z.setRange(0.01, 100)
        self.scale_z.setValue(1.0)
        self.scale_z.setSingleStep(0.1)
        scale_spin_layout.addWidget(self.scale_z)
        
        scale_layout.addLayout(scale_spin_layout)
        scale_group.setLayout(scale_layout)
        layout.addWidget(scale_group)
        
        # 材质颜色
        # color_group = QGroupBox("材质颜色")
        # color_layout = QHBoxLayout()

        # color_layout.addWidget(QLabel("R:"))
        # self.color_r = QDoubleSpinBox()
        # self.color_r.setRange(0.0, 1.0)
        # self.color_r.setValue(0.7)
        # self.color_r.setSingleStep(0.1)
        # color_layout.addWidget(self.color_r)

        # color_layout.addWidget(QLabel("G:"))
        # self.color_g = QDoubleSpinBox()
        # self.color_g.setRange(0.0, 1.0)
        # self.color_g.setValue(0.7)
        # self.color_g.setSingleStep(0.1)
        # color_layout.addWidget(self.color_g)

        # color_layout.addWidget(QLabel("B:"))
        # self.color_b = QDoubleSpinBox()
        # self.color_b.setRange(0.0, 1.0)
        # self.color_b.setValue(0.7)
        # self.color_b.setSingleStep(0.1)
        # color_layout.addWidget(self.color_b)

        # color_group.setLayout(color_layout)
        # layout.addWidget(color_group)

        # 连接统一缩放信号
        self.uniform_scale_check.stateChanged.connect(self.on_uniform_scale_changed)
        self.scale_x.valueChanged.connect(self.on_scale_changed)
        
        # 按钮
        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def on_uniform_scale_changed(self, checked):
        """统一缩放改变"""
        if checked:
            self.scale_y.setValue(self.scale_x.value())
            self.scale_z.setValue(self.scale_x.value())
    
    def on_scale_changed(self, value):
        """缩放改变"""
        if self.uniform_scale_check.isChecked():
            self.scale_y.blockSignals(True)
            self.scale_z.blockSignals(True)
            self.scale_y.setValue(value)
            self.scale_z.setValue(value)
            self.scale_y.blockSignals(False)
            self.scale_z.blockSignals(False)
    
    def get_parameters(self):
        """获取参数"""
        return {
            'position': (self.pos_x.value(), self.pos_y.value(), self.pos_z.value()),
            'rotation': (self.rot_x.value(), self.rot_y.value(), self.rot_z.value()),
            'scale': (self.scale_x.value(), self.scale_y.value(), self.scale_z.value())
        }


class MainWindow(QMainWindow):
    """主应用窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 创建场景（调用core.scene）
        self.scene = Scene()
        self._initial_status_message = "就绪"
        self.view_mode = "god"
        self._god_camera_state = None
        self._god_follow_midpoint = None
        self._telemetry_home_state = None
        self._telemetry_home_midpoint = None
        self._load_initial_scene()
        self._setup_serial_receiver()
        
        # 设置窗口属性
        self.setWindowTitle(config.WINDOW_TITLE)
        self.setGeometry(100, 100, 1400, 900)
        
        # 创建中央OpenGL渲染部件
        self.gl_widget = GLWidget(self.scene)
        self.setCentralWidget(self.gl_widget)
        self._setup_telemetry_overlay()
        
        # 创建控制面板（右侧Dock）
        self.control_panel = ControlPanel(self.scene)
        self.control_panel.camera_changed.connect(self.on_camera_changed)
        self.control_panel.light_changed.connect(self.on_light_changed)
        self.control_panel.model_changed.connect(self.on_model_changed)
        self.control_panel.scene_changed.connect(self.on_scene_changed)
        self.control_panel.telemetry_received.connect(self.on_panel_telemetry_received)
        self.control_panel.set_gl_widget(self.gl_widget)
        
        # 添加控制面板为Dock窗口
        self.control_dock = QDockWidget("参数控制")
        self.control_dock.setWidget(self.control_panel)
        self.control_dock.setAllowedAreas(Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.RightDockWidgetArea, self.control_dock)
        
        # 创建菜单栏
        self.create_menus()
        
        # 创建工具栏
        self.create_toolbar()
        
        # 创建状态栏
        self.statusBar().showMessage(self._initial_status_message)

    def _setup_telemetry_overlay(self):
        self.telemetry_overlay = QLabel(self.gl_widget)
        self.telemetry_overlay.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.telemetry_overlay.setTextFormat(Qt.PlainText)
        self.telemetry_overlay.setStyleSheet(
            "QLabel {"
            " background-color: rgba(15, 20, 25, 195);"
            " color: #eaf2f8;"
            " padding: 8px 10px;"
            " border: 1px solid rgba(120, 150, 170, 180);"
            " border-radius: 6px;"
            " font-family: Consolas, 'Microsoft YaHei';"
            " font-size: 10.5pt;"
            "}"
        )
        self.telemetry_overlay.hide()
        self.gl_widget.installEventFilter(self)

    def _position_telemetry_overlay(self):
        if not hasattr(self, "telemetry_overlay"):
            return
        self.telemetry_overlay.adjustSize()
        x = 12
        y = max(12, self.gl_widget.height() - self.telemetry_overlay.height() - 12)
        self.telemetry_overlay.move(x, y)

    def eventFilter(self, watched, event):
        if watched is getattr(self, "gl_widget", None) and event.type() == QEvent.Resize:
            QTimer.singleShot(0, self._position_telemetry_overlay)
        return super().eventFilter(watched, event)

    def _update_telemetry_overlay(self):
        target_eci = self.scene.get_telemetry_target_eci()
        chaser_eci = self.scene.get_telemetry_chaser_eci()
        distance = self.scene.get_telemetry_distance()
        if target_eci is None or chaser_eci is None or distance is None:
            self.telemetry_overlay.hide()
            return

        self.telemetry_overlay.setText(
            "目标星 ECI: "
            f"({target_eci[0]:.3f}, {target_eci[1]:.3f}, {target_eci[2]:.3f}) m\n"
            "追踪星 ECI: "
            f"({chaser_eci[0]:.3f}, {chaser_eci[1]:.3f}, {chaser_eci[2]:.3f}) m\n"
            f"两星距离: {distance:.3f} m"
        )
        self.telemetry_overlay.show()
        self.telemetry_overlay.raise_()
        self._position_telemetry_overlay()

    def _load_initial_scene(self):
        """Load the star catalog into the scene on startup when available."""
        catalog_path = find_star_catalog_file()
        if catalog_path is None:
            cube = self.scene.create_model("立方体", "cube")
            cube.transform.set_position(0, 0, 0)

            sphere = self.scene.create_model("球体", "sphere")
            sphere.transform.set_position(3, 0, 0)
            return

        try:
            raw_data = load_star_catalog(catalog_path)
            max_visible_points = 60000 if len(raw_data) > 100000 else None
            visible_data = select_brightest_stars(
                raw_data,
                max_visible_points,
                magnitude_min=config.STAR_MAGNITUDE_MIN,
                magnitude_max=config.STAR_MAGNITUDE_MAX,
            )
            points, colors = convert_star_catalog_to_points(
                visible_data,
                radius=200.0,  # 进一步扩大星表半径，让星表更明显
                max_points=None,
            )
            star_model = self.scene.create_model("星表", "custom")
            star_model.is_star_background = True
            point_size = 3.5 if len(points) > 30000 else 7.0
            star_model.set_point_cloud(
                points, colors=colors, point_size=point_size, star_magnitudes=visible_data[:, 2]
            )
            self.scene.frame_all()
            self._initial_status_message = (
                f"已加载星表: {catalog_path.name} "
                f"(显示 {len(points)} / {len(raw_data)} 个点，星等 "
                f"{config.STAR_MAGNITUDE_MIN:g} 至 "
                f"{config.STAR_MAGNITUDE_MAX:+g})"
            )
        except Exception as exc:
            cube = self.scene.create_model("立方体", "cube")
            cube.transform.set_position(0, 0, 0)
            self._initial_status_message = f"星表加载失败，已回退默认模型: {exc}"
    
    def _setup_serial_receiver(self):
        """Set up the serial listener used by the main-window toolbar."""
        self.serial_receiver = SerialStarReceiver(self)
        self.serial_receiver.set_max_rows(config.SERIAL_RECEIVE_MAX_ROWS)
        self.serial_receiver.status_changed.connect(self.on_serial_status_changed)
        self.serial_receiver.rows_changed.connect(self.on_serial_rows_changed)
        self.serial_receiver.frame_ready.connect(self.on_serial_frame_ready)
        self.serial_receiver.telemetry_received.connect(self.on_serial_telemetry_received)
        self.serial_receiver.error.connect(self.on_serial_error)

        self._serial_pending_apply = False
        self._serial_has_framed = False
        self._serial_apply_timer = QTimer(self)
        self._serial_apply_timer.setSingleShot(True)
        self._serial_apply_timer.setInterval(800)
        self._serial_apply_timer.timeout.connect(self.apply_serial_star_data)

    def _select_serial_port(self):
        ports = SerialStarReceiver.available_ports()
        if not ports:
            return None, None

        default_port = config.SERIAL_DEFAULT_PORT.upper()
        for port_name, label in ports:
            if port_name.upper() == default_port:
                return port_name, label

        for port_name, label in ports:
            if "USB" in label.upper():
                return port_name, label

        return ports[0]

    def start_serial_listener(self):
        port_name, label = self._select_serial_port()
        if port_name is None:
            self.statusBar().showMessage("未检测到可监听的串口")
            self._set_serial_listen_ui(False)
            return

        self.serial_receiver.clear()
        if not self.serial_receiver.open_port(port_name, config.SERIAL_DEFAULT_BAUD):
            self._set_serial_listen_ui(False)
            return

        self._serial_has_framed = False
        self._set_serial_listen_ui(True)
        self.statusBar().showMessage(
            f"正在监听 {label}，波特率 {config.SERIAL_DEFAULT_BAUD}"
        )

    def stop_serial_listener(self):
        self._serial_apply_timer.stop()
        self._serial_pending_apply = False
        self.serial_receiver.close_port()
        self._set_serial_listen_ui(False)
        self.statusBar().showMessage("串口监听已停止")

    def toggle_serial_listener(self, checked):
        if checked:
            self.start_serial_listener()
        else:
            self.stop_serial_listener()

    def _set_serial_listen_ui(self, listening):
        text = "停止监听" if listening else "监听串口"

        self.listen_serial_action.blockSignals(True)
        self.listen_serial_action.setChecked(listening)
        self.listen_serial_action.setText(text)
        self.listen_serial_action.blockSignals(False)

        if hasattr(self, "listen_serial_button"):
            self.listen_serial_button.blockSignals(True)
            self.listen_serial_button.setChecked(listening)
            self.listen_serial_button.setText(text)
            self.listen_serial_button.blockSignals(False)

    def on_serial_status_changed(self, message):
        self.statusBar().showMessage(message)

    def on_serial_rows_changed(self, row_count):
        self._serial_pending_apply = True
        self.statusBar().showMessage(f"串口监听中，已接收 {row_count} 行星表数据")
        self._serial_apply_timer.start()

    def on_serial_frame_ready(self, data):
        self._serial_pending_apply = False
        self._serial_apply_timer.stop()
        self.apply_serial_star_data(data)

    def on_serial_telemetry_received(self, frame):
        self._serial_pending_apply = False
        self._serial_apply_timer.stop()
        is_first = self.serial_receiver.telemetry_frame_count == 1
        target_model = self.scene.update_telemetry_target(
            frame.chaser_position,
            frame.target_position,
            reset_reference=is_first,
        )
        if target_model is None:
            self.statusBar().showMessage(
                "收到串口遥测，但未找到名称包含 AEHF 的目标模型"
            )
            return

        self._handle_telemetry_visual_update(frame, is_first)
        if self.view_mode != "camera":
            self.statusBar().showMessage(
                f"串口遥测：已接收 {self.serial_receiver.telemetry_frame_count} 帧，"
                f"当前时间 {frame.time:.3f} s"
            )

    def on_panel_telemetry_received(self, frame, is_first):
        self._handle_telemetry_visual_update(frame, is_first)

    def on_serial_error(self, message):
        self.statusBar().showMessage(f"串口错误: {message}")
        if not self.serial_receiver.is_open and hasattr(self, "listen_serial_action"):
            self._set_serial_listen_ui(False)

    def apply_serial_star_data(self, data=None):
        raw_data = data if data is not None else self.serial_receiver.rows_as_array()
        if raw_data is None or len(raw_data) == 0:
            return

        max_points = config.SERIAL_MAX_POINTS if config.SERIAL_MAX_POINTS > 0 else None
        try:
            visible_data = select_brightest_stars(
                raw_data,
                max_points,
                magnitude_min=config.STAR_MAGNITUDE_MIN,
                magnitude_max=config.STAR_MAGNITUDE_MAX,
            )
            points, colors = convert_star_catalog_to_points(
                visible_data,
                radius=config.SERIAL_STAR_RADIUS,
                max_points=None,
            )
            star_model = self._get_or_create_serial_star_model()
            star_model.set_point_cloud(
                points,
                colors=colors,
                point_size=config.SERIAL_STAR_POINT_SIZE,
                star_magnitudes=visible_data[:, 2],
            )
            self.scene.select_model(star_model)

            if not self._serial_has_framed:
                self.scene.frame_all()
                self._serial_has_framed = True

            self.control_panel.update_panels()
            self.gl_widget.update()

            message = (
                f"已通过串口导入星表 "
                f"(显示 {len(points)} / {len(raw_data)} 个点，星等 "
                f"{config.STAR_MAGNITUDE_MIN:g} 至 "
                f"{config.STAR_MAGNITUDE_MAX:+g})"
            )
            self.statusBar().showMessage(message)
        except Exception as exc:
            self.statusBar().showMessage(f"串口星表解析失败: {exc}")

    def _get_or_create_serial_star_model(self):
        for model in self.scene.models:
            if model.name == "串口星表":
                return model
        return self.scene.create_model("串口星表", "custom")

    def create_menus(self):
        """创建菜单"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        open_action = QAction("打开模型(&O)", self)
        open_action.triggered.connect(self.open_model)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&E)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑(&E)")
        
        reset_action = QAction("重置视图(&R)", self)
        reset_action.triggered.connect(self.reset_view)
        edit_menu.addAction(reset_action)
        
        frame_action = QAction("框选所有(&F)", self)
        frame_action.triggered.connect(self.frame_all)
        edit_menu.addAction(frame_action)
        
        # 视图菜单
        view_menu = menubar.addMenu("视图(&V)")
        
        self.show_grid_action = QAction("显示网格(&G)", self, checkable=True)
        self.show_grid_action.setChecked(False)
        self.show_grid_action.triggered.connect(self.toggle_grid)
        view_menu.addAction(self.show_grid_action)
        
        self.show_axes_action = QAction("显示坐标轴(&A)", self, checkable=True)
        self.show_axes_action.setChecked(False)
        self.show_axes_action.triggered.connect(self.toggle_axes)
        view_menu.addAction(self.show_axes_action)
        
        self.show_lights_action = QAction("显示光源(&L)", self, checkable=True)
        self.show_lights_action.setChecked(False)
        self.show_lights_action.triggered.connect(self.toggle_lights)
        view_menu.addAction(self.show_lights_action)

        self.show_control_panel_action = self.control_dock.toggleViewAction()
        self.show_control_panel_action.setText("显示参数控制")
        view_menu.addAction(self.show_control_panel_action)

        serial_menu = menubar.addMenu("串口(&S)")
        self.listen_serial_action = QAction("监听串口", self, checkable=True)
        self.listen_serial_action.triggered.connect(self.toggle_serial_listener)
        serial_menu.addAction(self.listen_serial_action)
    
    def create_toolbar(self):
        """创建工具栏"""
        toolbar = self.addToolBar("工具")
        self.listen_serial_button = QPushButton("监听串口")
        self.listen_serial_button.setCheckable(True)
        self.listen_serial_button.clicked.connect(self.toggle_serial_listener)
        toolbar.addWidget(self.listen_serial_button)
        
        reset_btn = QPushButton("重置视图")
        reset_btn.clicked.connect(self.reset_view)
        toolbar.addWidget(reset_btn)
        
        frame_btn = QPushButton("框选所有")
        frame_btn.clicked.connect(self.frame_all)
        toolbar.addWidget(frame_btn)

        self.god_view_button = QPushButton("上帝视角")
        self.god_view_button.setCheckable(True)
        self.god_view_button.setChecked(True)
        self.god_view_button.clicked.connect(lambda: self.set_view_mode("god"))
        toolbar.addWidget(self.god_view_button)

        self.camera_view_button = QPushButton("相机视角")
        self.camera_view_button.setCheckable(True)
        self.camera_view_button.clicked.connect(lambda: self.set_view_mode("camera"))
        toolbar.addWidget(self.camera_view_button)

        self.save_camera_frame_button = QPushButton("保存相机帧")
        self.save_camera_frame_button.setToolTip(
            "将当前相机视角画面保存到 picture 文件夹"
        )
        self.save_camera_frame_button.setEnabled(False)
        self.save_camera_frame_button.clicked.connect(self.save_camera_frame)
        toolbar.addWidget(self.save_camera_frame_button)

    def _capture_camera_state(self):
        camera = self.scene.camera
        return {
            "position": camera.transform.position.copy(),
            "target": camera.target.copy(),
            "up": camera.up.copy(),
            "rotation_x": camera.rotation_x,
            "rotation_y": camera.rotation_y,
            "distance": camera.distance,
            "fov": camera.fov,
            "focal_length": camera.focal_length,
            "near": camera.near,
            "far": camera.far,
        }

    def _restore_camera_state(self, state):
        camera = self.scene.camera
        camera.transform.position = state["position"].copy()
        camera.target = state["target"].copy()
        camera.up = state["up"].copy()
        camera.rotation_x = state["rotation_x"]
        camera.rotation_y = state["rotation_y"]
        camera.distance = state["distance"]
        camera.fov = state["fov"]
        camera.focal_length = state["focal_length"]
        camera.near = state.get("near", config.DEFAULT_CAMERA_NEAR)
        camera.far = state["far"]

    @staticmethod
    def _clone_camera_state(state):
        return {
            key: value.copy() if isinstance(value, np.ndarray) else value
            for key, value in state.items()
        }

    def _build_external_camera_state(self, camera_position, target_position):
        camera_position = np.asarray(camera_position, dtype=np.float64)
        target_position = np.asarray(target_position, dtype=np.float64)
        midpoint = 0.5 * (camera_position + target_position)
        separation = max(float(np.linalg.norm(target_position - camera_position)), 10.0)
        offset = np.array(
            [0.9 * separation, 0.45 * separation, 1.1 * separation],
            dtype=np.float64,
        )
        position = (midpoint + offset).astype(np.float32)
        target = midpoint.astype(np.float32)

        direction = target - position
        norm = float(np.linalg.norm(direction))
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        if norm > 1e-6 and abs(float(np.dot(direction / norm, up))) > 0.99:
            up = np.array([0.0, 0.0, 1.0], dtype=np.float32)

        camera = self.scene.camera
        return {
            "position": position,
            "target": target,
            "up": up,
            "rotation_x": 0.0,
            "rotation_y": 0.0,
            "distance": float(np.linalg.norm(target - position)),
            "fov": camera.fov,
            "focal_length": camera.focal_length,
            "near": camera.near,
            "far": camera.far,
        }

    @staticmethod
    def _translate_camera_state(state, delta):
        delta = np.asarray(delta, dtype=np.float32)
        state["position"] = (state["position"] + delta).astype(np.float32)
        state["target"] = (state["target"] + delta).astype(np.float32)
        state["distance"] = float(np.linalg.norm(state["target"] - state["position"]))

    def _apply_telemetry_camera_view(self):
        camera_model = self.scene.get_telemetry_camera_model()
        target_model = self.scene.get_telemetry_target_model()
        if camera_model is None or target_model is None:
            self.scene.telemetry_camera_view_active = False
            return False

        camera_model.visible = False
        self.scene.telemetry_camera_view_active = True
        self.scene.camera.look_from(
            camera_model.transform.position,
            target_model.transform.position,
        )
        return True

    def _handle_telemetry_visual_update(self, frame, is_first):
        camera_model = self.scene.get_telemetry_camera_model()
        target_model = self.scene.get_telemetry_target_model()
        if camera_model is None or target_model is None:
            return

        origin = self.scene.get_telemetry_origin_eci()
        camera_position = camera_model.transform.position.copy()
        target_position = target_model.transform.position.copy()
        midpoint = 0.5 * (
            camera_position.astype(np.float64)
            + target_position.astype(np.float64)
        )

        if is_first or self._god_follow_midpoint is None:
            external_state = self._build_external_camera_state(
                camera_position,
                target_position,
            )
            self._telemetry_home_state = self._clone_camera_state(external_state)
            self._telemetry_home_midpoint = midpoint.copy()
            self._god_follow_midpoint = midpoint
            if self.view_mode == "god":
                self._restore_camera_state(external_state)
                self.control_panel.camera_panel.update_ui()
            else:
                self._god_camera_state = external_state
        else:
            delta = midpoint - self._god_follow_midpoint
            if self.view_mode == "god":
                camera = self.scene.camera
                camera.transform.position = (
                    camera.position + delta
                ).astype(np.float32)
                camera.target = (camera.target + delta).astype(np.float32)
                camera.update_distance()
                self.control_panel.camera_panel.update_ui()
            elif self._god_camera_state is not None:
                self._translate_camera_state(self._god_camera_state, delta)
            self._god_follow_midpoint = midpoint

        if self.view_mode == "camera":
            if self._apply_telemetry_camera_view():
                self.scene.ensure_camera_far_for_star_background()
                self.control_panel.camera_panel.update_ui(origin, origin)
                self._update_telemetry_overlay()
        else:
            camera_model.visible = True
            self.scene.ensure_camera_far_for_star_background()
            self.telemetry_overlay.hide()

        if self.control_panel.model_panel.current_model in (
            target_model,
            camera_model,
        ):
            self.control_panel.model_panel.update_model_params()
        telemetry_light = self.scene.get_telemetry_light()
        if (
            telemetry_light is not None
            and self.control_panel.light_panel.current_light is telemetry_light
        ):
            self.control_panel.light_panel.update_light_params()
        self.gl_widget.update()

    def set_view_mode(self, mode):
        if mode not in {"god", "camera"}:
            return

        self.god_view_button.setChecked(mode == "god")
        self.camera_view_button.setChecked(mode == "camera")
        self.save_camera_frame_button.setEnabled(mode == "camera")
        if self.view_mode == mode:
            return

        if mode == "camera":
            self._god_camera_state = self._capture_camera_state()
            self.view_mode = "camera"
            self.gl_widget.camera_controls_enabled = False
            if self._apply_telemetry_camera_view():
                origin = self.scene.get_telemetry_origin_eci()
                self.control_panel.camera_panel.update_ui(origin, origin)
                self.scene.ensure_camera_far_for_star_background()
                self._update_telemetry_overlay()
                self.statusBar().showMessage("已切换到相机视角")
            else:
                self.statusBar().showMessage("已切换到相机视角，等待遥测数据")
        else:
            self.view_mode = "god"
            self.scene.telemetry_camera_view_active = False
            self.gl_widget.camera_controls_enabled = True
            camera_model = self.scene.get_telemetry_camera_model()
            if camera_model is not None:
                camera_model.visible = True
            if self._god_camera_state is not None:
                self._restore_camera_state(self._god_camera_state)
                self._god_camera_state = None
            self.scene.ensure_camera_far_for_star_background()
            self.telemetry_overlay.hide()
            self.control_panel.update_panels()
            self.statusBar().showMessage("已切换到上帝视角")

        self.gl_widget.update()

    def save_camera_frame(self):
        """Save the current telemetry-camera frame to the local picture folder."""
        if (
            self.view_mode != "camera"
            or not self.scene.telemetry_camera_view_active
        ):
            self.statusBar().showMessage("当前没有可保存的相机视角遥测画面")
            return None

        try:
            output_dir = Path(config.PICTURE_PATH)
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            output_path = output_dir / f"camera_{timestamp}.png"
            camera = self.scene.camera
            image = self.gl_widget.capture_frame(
                camera.image_width,
                camera.image_height,
            )
            if image.isNull():
                raise RuntimeError("抓取到的图像为空")
            if not image.save(str(output_path), "PNG"):
                raise RuntimeError("PNG 保存失败")
            self.statusBar().showMessage(f"相机帧已保存: {output_path}")
            return output_path
        except Exception as exc:
            self.statusBar().showMessage(f"保存相机帧失败: {exc}")
            return None
    
    def open_model(self):
        """打开模型"""
        from PyQt5.QtWidgets import QFileDialog
        
        filepath, _ = QFileDialog.getOpenFileName(
            self,
            "打开模型",
            "",
            "模型文件 (*.obj *.stl *.step *.stp *.iges *.igs);;所有文件 (*.*)"
        )
        
        if filepath:
            try:
                # 显示参数输入对话框
                dialog = ModelParametersDialog(self)
                if dialog.exec_() == QDialog.Accepted:
                    params = dialog.get_parameters()

                    # 创建模型
                    model = self.scene.create_model(Path(filepath).name, "custom")
                    if model.load_from_file(filepath):
                        # 应用参数
                        model.transform.set_position(*params['position'])
                        model.transform.set_rotation(*params['rotation'])
                        model.transform.set_scale(*params['scale'])
                        # model.set_material_color(*params['color'])  # 材质颜色已从MTL文件加载

                        # STL/CAD 模型的坐标尺度可能远大于默认场景。仅框选本次
                        # 导入模型，避免星表背景或其他对象把相机拉离目标。
                        bounds_min, bounds_max = model.get_world_bounding_box()
                        self.scene.camera.frame_all(bounds_min, bounds_max)

                        self.statusBar().showMessage(f"已加载: {filepath}")
                        self.control_panel.update_panels()
                    else:
                        self.statusBar().showMessage(f"加载失败: {filepath}")
                else:
                    # 用户取消
                    pass
            except Exception as e:
                self.statusBar().showMessage(f"加载模型时出错: {str(e)}")
                print(f"模型加载错误: {e}")

    def reset_view(self):
        """重置视图"""
        home_state = None
        current_midpoint = self._god_follow_midpoint
        if self._telemetry_home_state is not None and current_midpoint is not None:
            home_state = self._clone_camera_state(self._telemetry_home_state)
            delta = (
                current_midpoint.astype(np.float64)
                - self._telemetry_home_midpoint.astype(np.float64)
            ).astype(np.float32)
            home_state["position"] = (home_state["position"] + delta).astype(np.float32)
            home_state["target"] = (home_state["target"] + delta).astype(np.float32)
            home_state["distance"] = float(
                np.linalg.norm(home_state["target"] - home_state["position"])
            )

        if home_state is None:
            self.scene.camera.reset()
            self._god_camera_state = None
            self.control_panel.update_panels()
        elif self.view_mode == "god":
            self._restore_camera_state(home_state)
            self._god_camera_state = None
            self.scene.ensure_camera_far_for_star_background()
            self.control_panel.update_panels()
        else:
            self._god_camera_state = home_state
            self._apply_telemetry_camera_view()
            origin = self.scene.get_telemetry_origin_eci()
            self.control_panel.camera_panel.update_ui(origin, origin)
            self.scene.ensure_camera_far_for_star_background()
            self._update_telemetry_overlay()

        self.gl_widget.update()
        self.statusBar().showMessage("视图已重置")
    
    def frame_all(self):
        """框选所有对象"""
        self.scene.frame_all()
        self.control_panel.update_panels()
    
    def toggle_grid(self):
        """切换网格显示"""
        self.scene.show_grid = self.show_grid_action.isChecked()
    
    def toggle_axes(self):
        """切换坐标轴显示"""
        self.scene.show_axes = self.show_axes_action.isChecked()
    
    def toggle_lights(self):
        """切换光源指示器显示"""
        self.scene.show_light_indicators = self.show_lights_action.isChecked()

    def closeEvent(self, event):
        if hasattr(self, "serial_receiver"):
            self.serial_receiver.close_port()
        super().closeEvent(event)
    
    def on_camera_changed(self):
        """相机参数改变"""
        self.gl_widget.update()
    
    def on_light_changed(self):
        """光照参数改变"""
        self.gl_widget.update()

    def on_model_changed(self):
        """模型参数改变"""
        if self.view_mode == "camera":
            if self._apply_telemetry_camera_view():
                origin = self.scene.get_telemetry_origin_eci()
                self.control_panel.camera_panel.update_ui(origin, origin)
                self.scene.ensure_camera_far_for_star_background()
                self._update_telemetry_overlay()
            else:
                self.statusBar().showMessage("相机视角等待遥测数据")

        target_model = self.scene.get_telemetry_target_model()
        camera_model = self.scene.get_telemetry_camera_model()
        if self.control_panel.model_panel.current_model in (
            target_model,
            camera_model,
        ):
            self.control_panel.model_panel.update_model_params()
        self.gl_widget.update()

    def on_scene_changed(self):
        """场景显示参数改变（背景、星色等）"""
        self.gl_widget.update()
