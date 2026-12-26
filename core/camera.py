"""相机模块"""
import numpy as np
import math
import config
from utils.math_utils import Transform, normalize_vector, look_at_matrix


class Camera:
    """3D相机类 - 类似Blender的相机系统"""
    
    def __init__(self, position=None, target=None):
        """
        初始化相机
        
        Args:
            position: 相机位置 [x, y, z]
            target: 观察目标 [x, y, z]
        """
        self.transform = Transform(
            position=position if position is not None else [10.0, 8.0, 10.0]
        )
        self.target = np.array(target if target is not None else [0.0, 0.0, 0.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        
        # 相机参数
        self.fov = config.DEFAULT_CAMERA_FOV
        self.near = 0.1                    # 近裁剪面
        self.far = 1000.0                  # 远裁剪面
        self.aspect_ratio = 1.0            # 宽高比
        self.focal_length = config.DEFAULT_CAMERA_FOCAL_LENGTH
        self.pixel_size_x, self.pixel_size_y = config.DEFAULT_CAMERA_PIXEL_SIZE
        self.image_width, self.image_height = config.DEFAULT_CAMERA_RESOLUTION
        self.sensor_width = 0.0
        self.sensor_height = 0.0
        self._update_sensor_size()
        
        # 交互状态
        self.distance = np.linalg.norm(self.transform.position - self.target)
        self.rotation_x = 0.0              # X轴旋转
        self.rotation_y = 0.0              # Y轴旋转
        
    @property
    def position(self):
        """获取相机位置"""
        return self.transform.position
    
    @position.setter
    def position(self, value):
        """设置相机位置"""
        self.transform.position = np.array(value, dtype=np.float32)
        self.update_distance()
    
    def update_distance(self):
        """更新相机与目标的距离"""
        self.distance = np.linalg.norm(self.position - self.target)
    
    def set_focal_length(self, mm):
        """设置焦距（毫米）"""
        self.focal_length = mm
    
    def set_fov(self, fov):
        """独立设置视场角（度）"""
        self.fov = max(1.0, min(179.0, fov))

    def set_pixel_size(self, pixel_size_x_um, pixel_size_y_um):
        """设置像元尺寸（微米）并更新物理传感器尺寸。"""
        self.pixel_size_x = max(0.001, float(pixel_size_x_um))
        self.pixel_size_y = max(0.001, float(pixel_size_y_um))
        self._update_sensor_size()

    def set_image_resolution(self, width, height):
        """设置相机图像分辨率（像素）并更新物理传感器尺寸。"""
        self.image_width = max(1, int(width))
        self.image_height = max(1, int(height))
        self._update_sensor_size()

    def _update_sensor_size(self):
        """像元尺寸乘以分辨率，换算为毫米。"""
        self.sensor_width = self.image_width * self.pixel_size_x / 1000.0
        self.sensor_height = self.image_height * self.pixel_size_y / 1000.0
    
    def set_target(self, x, y, z):
        """设置观察目标"""
        self.target = np.array([x, y, z], dtype=np.float32)
        self.update_distance()

    def look_from(self, position, target):
        """Place the camera at position and look directly at target."""
        self.transform.position = np.asarray(position, dtype=np.float32)
        self.target = np.asarray(target, dtype=np.float32)

        direction = self.target - self.transform.position
        norm = float(np.linalg.norm(direction))
        if norm <= 1e-6:
            self.update_distance()
            return

        direction /= norm
        up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        if abs(float(np.dot(direction, up))) > 0.99:
            up = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        self.up = up
        self.update_distance()
    
    def get_view_matrix(self):
        """获取视图矩阵"""
        return look_at_matrix(self.position, self.target, self.up)

    def set_equatorial_direction(self, ra_degrees, dec_degrees):
        """从星表中心观察指定赤经、赤纬（度）；不改变视场角。"""
        if not (math.isfinite(ra_degrees) and math.isfinite(dec_degrees)):
            raise ValueError("赤经和赤纬必须是有限数值")
        if not -90.0 <= dec_degrees <= 90.0:
            raise ValueError("赤纬必须在 -90° 到 +90° 之间")
        ra = math.radians(ra_degrees % 360.0)
        dec = math.radians(dec_degrees)
        direction = np.array([
            math.cos(dec) * math.cos(ra),
            math.sin(dec),
            math.cos(dec) * math.sin(ra),
        ], dtype=np.float32)
        self.transform.position = np.zeros(3, dtype=np.float32)
        self.target = direction * 200.0
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        # 两极的视线与世界 Y 轴平行，使用赤纬切向量避免视图矩阵退化。
        if abs(math.cos(dec)) < 1e-6:
            self.up = np.array([
                -math.sin(dec) * math.cos(ra), 0.0,
                -math.sin(dec) * math.sin(ra),
            ], dtype=np.float32)
        self.update_distance()
        self.rotation_x = -dec_degrees
        self.rotation_y = math.degrees(math.atan2(-direction[0], -direction[2]))
    
    def rotate(self, dx, dy):
        """通过球面坐标旋转相机（围绕目标点）"""
        self.rotation_x += dy * 0.5
        self.rotation_y += dx * 0.5
        
        # 限制X轴旋转（防止翻转）
        self.rotation_x = max(-89.0, min(89.0, self.rotation_x))
        
        # 计算新位置
        rad_x = math.radians(self.rotation_x)
        rad_y = math.radians(self.rotation_y)
        
        offset = np.array([
            self.distance * math.sin(rad_y) * math.cos(rad_x),
            self.distance * math.sin(rad_x),
            self.distance * math.cos(rad_y) * math.cos(rad_x)
        ], dtype=np.float32)
        
        self.transform.position = self.target + offset
    
    def zoom(self, amount):
        """缩放（改变与目标的距离）"""
        self.distance *= (1.0 - amount * 0.05)
        self.distance = max(0.1, min(500.0, self.distance))
        
        # 更新位置
        direction = self.position - self.target
        direction = normalize_vector(direction)
        self.transform.position = self.target + direction * self.distance
    
    def pan(self, dx, dy):
        """平移相机（平移目标和相机位置）"""
        forward = self.target - self.position
        forward = normalize_vector(forward)
        right = np.cross(forward, self.up)
        right = normalize_vector(right)
        actual_up = np.cross(right, forward)
        
        move_speed = self.distance * 0.001
        delta = -right * dx * move_speed + actual_up * dy * move_speed
        
        self.target += delta
        self.transform.position += delta
    
    def frame_all(self, bounds_min, bounds_max, padding=1.2):
        """框选所有对象（自动调整相机以显示完整场景）"""
        center = (bounds_min + bounds_max) / 2.0
        size = np.linalg.norm(bounds_max - bounds_min) / 2.0
        
        self.target = center
        
        # 计算所需距离
        view_angle = self.fov / 2.0
        self.distance = size / math.sin(math.radians(view_angle)) * padding

        # 大尺度导入模型可能需要把相机放到默认远裁剪面之外。若不扩大
        # far，模型会在已经正确取景后仍被 OpenGL 裁掉。
        self.far = max(self.far, self.distance + size * padding)
        
        # 更新位置
        direction = self.position - center
        direction = normalize_vector(direction)
        self.transform.position = center + direction * self.distance
    
    def reset(self):
        """重置相机为默认位置"""
        self.transform.position = np.array([10.0, 8.0, 10.0], dtype=np.float32)
        self.target = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.up = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        self.rotation_x = 0.0
        self.rotation_y = 0.0
        self.fov = config.DEFAULT_CAMERA_FOV
        self.focal_length = config.DEFAULT_CAMERA_FOCAL_LENGTH
        self.pixel_size_x, self.pixel_size_y = config.DEFAULT_CAMERA_PIXEL_SIZE
        self.image_width, self.image_height = config.DEFAULT_CAMERA_RESOLUTION
        self._update_sensor_size()
        self.update_distance()
