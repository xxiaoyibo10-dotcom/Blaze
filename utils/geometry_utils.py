"""几何工具模块"""
import numpy as np


def create_cube(size=1.0):
    """创建立方体顶点和面"""
    s = size / 2.0
    
    vertices = np.array([
        [-s, -s, -s], [s, -s, -s], [s, s, -s], [-s, s, -s],  # 后面
        [-s, -s, s], [s, -s, s], [s, s, s], [-s, s, s]        # 前面
    ], dtype=np.float32)
    
    indices = np.array([
        0, 1, 2, 2, 3, 0,  # 后面
        4, 6, 5, 4, 7, 6,  # 前面
        0, 4, 5, 5, 1, 0,  # 底面
        2, 6, 7, 7, 3, 2,  # 顶面
        0, 3, 7, 7, 4, 0,  # 左面
        1, 5, 6, 6, 2, 1   # 右面
    ], dtype=np.uint32)
    
    colors = np.array([
        [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0],
        [1, 0, 1], [0, 1, 1], [1, 1, 1], [0.5, 0.5, 0.5]
    ], dtype=np.float32)
    
    return vertices, indices, colors


def create_sphere(radius=1.0, slices=32, stacks=32):
    """创建球体顶点"""
    vertices = []
    indices = []
    
    for i in range(stacks + 1):
        stack_angle = np.pi / 2 - i * np.pi / stacks
        xy = radius * np.cos(stack_angle)
        z = radius * np.sin(stack_angle)
        
        for j in range(slices + 1):
            slice_angle = j * 2 * np.pi / slices
            x = xy * np.cos(slice_angle)
            y = xy * np.sin(slice_angle)
            vertices.append([x, y, z])
    
    for i in range(stacks):
        k1 = i * (slices + 1)
        k2 = k1 + slices + 1
        
        for j in range(slices):
            if i != 0:
                indices.extend([k1, k2, k1 + 1])
            if i != (stacks - 1):
                indices.extend([k1 + 1, k2, k2 + 1])
            k1 += 1
            k2 += 1
    
    return np.array(vertices, dtype=np.float32), np.array(indices, dtype=np.uint32)


def create_grid(size=10, step=1):
    """创建网格顶点"""
    vertices = []
    
    for i in range(-size, size + 1, step):
        # X方向线
        vertices.append([i, 0, -size])
        vertices.append([i, 0, size])
        
        # Z方向线
        vertices.append([-size, 0, i])
        vertices.append([size, 0, i])
    
    return np.array(vertices, dtype=np.float32)


def create_axes(size=2.0):
    """创建坐标轴"""
    vertices = np.array([
        [0, 0, 0], [size, 0, 0],  # X轴
        [0, 0, 0], [0, size, 0],  # Y轴
        [0, 0, 0], [0, 0, size]   # Z轴
    ], dtype=np.float32)
    
    colors = np.array([
        [1, 0, 0], [1, 0, 0],  # 红色X轴
        [0, 1, 0], [0, 1, 0],  # 绿色Y轴
        [0, 0, 1], [0, 0, 1]   # 蓝色Z轴
    ], dtype=np.float32)
    
    return vertices, colors


def ray_box_intersection(ray_origin, ray_direction, box_min, box_max):
    """计算射线与AABB包围盒的交点"""
    t_min = -np.inf
    t_max = np.inf
    
    for i in range(3):
        if abs(ray_direction[i]) > 1e-6:
            t1 = (box_min[i] - ray_origin[i]) / ray_direction[i]
            t2 = (box_max[i] - ray_origin[i]) / ray_direction[i]
            
            if t1 > t2:
                t1, t2 = t2, t1
            
            t_min = max(t_min, t1)
            t_max = min(t_max, t2)
            
            if t_min > t_max:
                return None
    
    if t_min < 0 < t_max:
        return ray_origin + t_max * ray_direction
    elif t_min > 0:
        return ray_origin + t_min * ray_direction
    
    return None
