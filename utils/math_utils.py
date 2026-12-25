"""数学工具模块"""
import numpy as np
import math


class Transform:
    """3D变换类 - 处理位置、旋转、缩放"""
    
    def __init__(self, position=None, rotation=None, scale=None):
        """
        Args:
            position: [x, y, z] 世界坐标位置
            rotation: [rx, ry, rz] 欧拉角（度）
            scale: [sx, sy, sz] 缩放因子
        """
        self.position = np.array(position if position is not None else [0.0, 0.0, 0.0], dtype=np.float32)
        self.rotation = np.array(rotation if rotation is not None else [0.0, 0.0, 0.0], dtype=np.float32)
        self.scale = np.array(scale if scale is not None else [1.0, 1.0, 1.0], dtype=np.float32)
    
    def get_matrix(self):
        """获取变换矩阵"""
        # 创建平移矩阵
        T = np.identity(4, dtype=np.float32)
        T[0:3, 3] = self.position
        
        # 创建旋转矩阵（ZYX欧拉角）
        rx, ry, rz = np.radians(self.rotation)
        
        # 绕X轴旋转
        Rx = np.identity(4, dtype=np.float32)
        Rx[1, 1] = np.cos(rx)
        Rx[1, 2] = -np.sin(rx)
        Rx[2, 1] = np.sin(rx)
        Rx[2, 2] = np.cos(rx)
        
        # 绕Y轴旋转
        Ry = np.identity(4, dtype=np.float32)
        Ry[0, 0] = np.cos(ry)
        Ry[0, 2] = np.sin(ry)
        Ry[2, 0] = -np.sin(ry)
        Ry[2, 2] = np.cos(ry)
        
        # 绕Z轴旋转
        Rz = np.identity(4, dtype=np.float32)
        Rz[0, 0] = np.cos(rz)
        Rz[0, 1] = -np.sin(rz)
        Rz[1, 0] = np.sin(rz)
        Rz[1, 1] = np.cos(rz)
        
        R = Rz @ Ry @ Rx
        
        # 创建缩放矩阵
        S = np.identity(4, dtype=np.float32)
        S[0, 0] = self.scale[0]
        S[1, 1] = self.scale[1]
        S[2, 2] = self.scale[2]
        
        # 组合：T * R * S
        return T @ R @ S
    
    def set_position(self, x, y, z):
        """设置位置"""
        self.position = np.array([x, y, z], dtype=np.float32)
    
    def set_rotation(self, rx, ry, rz):
        """设置旋转（欧拉角，度）"""
        self.rotation = np.array([rx, ry, rz], dtype=np.float32)
    
    def set_scale(self, sx, sy, sz):
        """设置缩放"""
        self.scale = np.array([sx, sy, sz], dtype=np.float32)
    
    def translate(self, dx, dy, dz):
        """平移"""
        self.position += np.array([dx, dy, dz])
    
    def rotate(self, drx, dry, drz):
        """旋转增量"""
        self.rotation += np.array([drx, dry, drz])


def normalize_vector(v):
    """归一化向量"""
    norm = np.linalg.norm(v)
    if norm == 0:
        return v
    return v / norm


def quaternion_to_euler_zyx(q0, q1, q2, q3):
    """Convert a scalar-first quaternion to Transform's XYZ Euler angles."""
    norm = math.sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3)
    if norm <= 1e-12:
        raise ValueError("Quaternion must have non-zero norm.")

    w, x, y, z = q0 / norm, q1 / norm, q2 / norm, q3 / norm
    rotation = np.array(
        [
            [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - w * z), 2.0 * (x * z + w * y)],
            [2.0 * (x * y + w * z), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - w * x)],
            [2.0 * (x * z - w * y), 2.0 * (y * z + w * x), 1.0 - 2.0 * (x * x + y * y)],
        ],
        dtype=np.float64,
    )

    pitch = math.asin(float(np.clip(-rotation[2, 0], -1.0, 1.0)))
    roll = math.atan2(rotation[2, 1], rotation[2, 2])
    yaw = math.atan2(rotation[1, 0], rotation[0, 0])
    return (
        math.degrees(roll),
        math.degrees(pitch),
        math.degrees(yaw),
    )


def cross_product(a, b):
    """叉积"""
    return np.cross(a, b)


def dot_product(a, b):
    """点积"""
    return np.dot(a, b)


def perspective_matrix(fov, aspect, near, far):
    """创建透视投影矩阵"""
    f = 1.0 / np.tan(np.radians(fov) / 2.0)
    
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = f / aspect
    matrix[1, 1] = f
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    
    return matrix


def look_at_matrix(eye, target, up):
    """创建相机视图矩阵"""
    forward = normalize_vector(target - eye)
    right = normalize_vector(cross_product(forward, up))
    actual_up = cross_product(right, forward)
    
    matrix = np.identity(4, dtype=np.float32)
    matrix[0, 0:3] = right
    matrix[1, 0:3] = actual_up
    matrix[2, 0:3] = -forward
    
    matrix[0, 3] = -dot_product(right, eye)
    matrix[1, 3] = -dot_product(actual_up, eye)
    matrix[2, 3] = dot_product(forward, eye)
    
    return matrix
