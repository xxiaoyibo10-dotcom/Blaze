"""光照模块"""
import numpy as np
from utils.math_utils import Transform


class Light:
    """光源类 - 支持多种光源类型"""
    
    LIGHT_TYPE_POINT = 0      # 点光源
    LIGHT_TYPE_DIRECTIONAL = 1  # 方向光
    LIGHT_TYPE_SPOT = 2       # 聚光灯
    
    def __init__(self, light_type=LIGHT_TYPE_POINT, name="Light"):
        """
        初始化光源
        
        Args:
            light_type: 光源类型
            name: 光源名称
        """
        self.name = name
        self.light_type = light_type
        
        self.transform = Transform(position=[5.0, 5.0, 5.0])
        
        # 光照参数
        self.color = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        self.intensity = 1.0                # 光照强度（0-2）
        self.energy = 1000.0                # 能量值（瓦特）
        
        # 环境光、漫反射、镜面反射
        self.ambient = np.array([0.2, 0.2, 0.2], dtype=np.float32)
        self.diffuse = np.array([0.8, 0.8, 0.8], dtype=np.float32)
        self.specular = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        
        # 衰减参数
        self.constant = 1.0
        self.linear = 0.09
        self.quadratic = 0.032
        
        # 聚光灯参数
        self.direction = np.array([0.0, -1.0, 0.0], dtype=np.float32)
        self.direction_angles = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.inner_angle = 12.5             # 内圆锥角（度）
        self.outer_angle = 17.5             # 外圆锥角（度）
        
        # 是否启用
        self.enabled = True
        
        # 是否可见（用于编辑）
        self.visible = True
    
    @property
    def position(self):
        """获取光源位置"""
        return self.transform.position
    
    @position.setter
    def position(self, value):
        """设置光源位置"""
        self.transform.position = np.array(value, dtype=np.float32)
    
    def set_color(self, r, g, b):
        """设置光源颜色"""
        self.color = np.array([r, g, b], dtype=np.float32)
        self._update_light_components()
    
    def set_intensity(self, intensity):
        """设置光照强度"""
        self.intensity = max(0.0, min(2.0, intensity))
        self._update_light_components()
    
    def set_energy(self, energy):
        """设置能量值"""
        self.energy = max(0.0, energy)
        self._update_light_components()
    
    def _update_light_components(self):
        """根据颜色和强度更新光照分量"""
        ambient_factor = 0.2 * self.intensity
        diffuse_factor = 0.8 * self.intensity
        specular_factor = 1.0 * self.intensity
        
        self.ambient = self.color * ambient_factor
        self.diffuse = self.color * diffuse_factor
        self.specular = self.color * specular_factor
    
    def set_attenuation(self, constant=1.0, linear=0.09, quadratic=0.032):
        """设置衰减参数"""
        self.constant = max(0.0, constant)
        self.linear = max(0.0, linear)
        self.quadratic = max(0.0, quadratic)
    
    def set_spot_angles(self, inner, outer):
        """设置聚光灯角度"""
        self.inner_angle = max(0.0, min(90.0, inner))
        self.outer_angle = max(self.inner_angle, min(90.0, outer))
    
    def set_direction(self, x, y, z):
        """设置光源方向（用于方向光或聚光灯）"""
        direction = np.array([x, y, z], dtype=np.float32)
        norm = np.linalg.norm(direction)
        if norm > 0:
            self.direction = direction / norm

    def set_direction_angles(self, x, y, z):
        """Set a directional-light vector from XYZ Euler angles in degrees."""
        self.direction_angles = np.mod(
            np.array([x, y, z], dtype=np.float32), 360.0
        )
        angle_x, angle_y, angle_z = np.radians(self.direction_angles)
        cos_x, sin_x = np.cos(angle_x), np.sin(angle_x)
        cos_y, sin_y = np.cos(angle_y), np.sin(angle_y)
        cos_z, sin_z = np.cos(angle_z), np.sin(angle_z)
        rotate_x = np.array(
            [[1.0, 0.0, 0.0], [0.0, cos_x, -sin_x], [0.0, sin_x, cos_x]],
            dtype=np.float32,
        )
        rotate_y = np.array(
            [[cos_y, 0.0, sin_y], [0.0, 1.0, 0.0], [-sin_y, 0.0, cos_y]],
            dtype=np.float32,
        )
        rotate_z = np.array(
            [[cos_z, -sin_z, 0.0], [sin_z, cos_z, 0.0], [0.0, 0.0, 1.0]],
            dtype=np.float32,
        )
        self.direction = rotate_z @ rotate_y @ rotate_x @ np.array(
            [0.0, -1.0, 0.0], dtype=np.float32
        )
    
    def get_position_vector(self):
        """获取齐次坐标位置向量"""
        if self.light_type == Light.LIGHT_TYPE_DIRECTIONAL:
            # 方向光：w = 0
            return np.array([*self.position, 0.0], dtype=np.float32)
        else:
            # 点光源和聚光灯：w = 1
            return np.array([*self.position, 1.0], dtype=np.float32)
    
    def toggle(self):
        """切换光源启用状态"""
        self.enabled = not self.enabled


class LightManager:
    """光源管理器"""
    
    def __init__(self):
        """初始化光源管理器"""
        self.lights = []
        self.max_lights = 8  # 最多支持8个光源
        
        # 添加默认光源
        default_light = Light(Light.LIGHT_TYPE_POINT, "默认光源")
        self.add_light(default_light)
    
    def add_light(self, light):
        """添加光源"""
        if len(self.lights) < self.max_lights:
            self.lights.append(light) # 添加光源至列表
            return True
        return False
    
    def remove_light(self, index):
        """移除光源"""
        if 0 <= index < len(self.lights) and len(self.lights) > 1:
            self.lights.pop(index)
            return True
        return False
    
    def get_light(self, index):
        """获取指定光源"""
        if 0 <= index < len(self.lights):
            return self.lights[index]
        return None
    
    def get_enabled_lights(self):
        """获取所有启用的光源"""
        return [light for light in self.lights if light.enabled]
    
    def clear(self):
        """清空所有光源"""
        self.lights.clear()
    
    @property
    def count(self):
        """光源数量"""
        return len(self.lights)
