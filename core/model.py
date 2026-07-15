"""模型类"""
import numpy as np
from utils.math_utils import Transform
from utils.geometry_utils import create_cube, create_sphere
from utils.star_catalog_loader import build_star_colors


class Model:
    """3D模型类"""
    
    def __init__(self, name="Model", model_type="cube"):
        """
        初始化模型
        
        Args:
            name: 模型名称
            model_type: 模型类型 (cube, sphere, custom)
        """
        self.name = name
        self.model_type = model_type
        
        self.transform = Transform()
        
        # 模型几何数据
        self.vertices = None
        self.indices = None
        self.colors = None
        self.normals = None
        self.render_mode = "triangles"
        self.point_size = 6.0
        self.geometry_version = 0
        
        # 生成默认模型
        self._generate_model(model_type)
        
        # 材质参数
        self.material_color = np.array([0.7, 0.7, 0.7], dtype=np.float32)
        self.ambient = np.array([0.2, 0.2, 0.2], dtype=np.float32)
        self.diffuse = np.array([0.8, 0.8, 0.8], dtype=np.float32)
        self.specular = np.array([1.0, 1.0, 1.0], dtype=np.float32)
        self.shininess = 32.0
        
        # 显示参数
        self.visible = True
        self.is_star_background = False
        self.wireframe = False
        
        # 包围盒
        self.bounding_box_min = None
        self.bounding_box_max = None
        self._update_bounding_box()
    
    def _generate_model(self, model_type):
        """生成模型几何数据"""
        if model_type == "cube":
            self.vertices, self.indices, self.colors = create_cube(1.0)
        elif model_type == "sphere":
            self.vertices, self.indices = create_sphere(1.0, 32, 32)
            self.colors = np.ones((len(self.vertices), 3), dtype=np.float32) * 0.7
        else:
            # 默认立方体
            self.vertices, self.indices, self.colors = create_cube(1.0)
        
        # 计算法向量
        self._compute_normals()
    
    def _compute_normals(self):
        """计算顶点法向量"""
        if self.vertices is None or self.indices is None:
            if self.vertices is not None:
                self.normals = np.zeros_like(self.vertices, dtype=np.float32)
            return
        
        self.normals = np.zeros_like(self.vertices)
        
        for i in range(0, len(self.indices), 3):
            i0, i1, i2 = self.indices[i:i+3]
            
            v0 = self.vertices[i0]
            v1 = self.vertices[i1]
            v2 = self.vertices[i2]
            
            edge1 = v1 - v0
            edge2 = v2 - v0
            normal = np.cross(edge1, edge2)
            
            self.normals[i0] += normal
            self.normals[i1] += normal
            self.normals[i2] += normal
        
        # 归一化
        for i in range(len(self.normals)):
            norm = np.linalg.norm(self.normals[i])
            if norm > 0:
                self.normals[i] /= norm
    
    def _update_bounding_box(self):
        """更新包围盒"""
        if self.vertices is None or len(self.vertices) == 0:
            return

        self.bounding_box_min = np.min(self.vertices, axis=0)
        self.bounding_box_max = np.max(self.vertices, axis=0)

        # 对于星表模型，扩大包围盒以便更好地相机操作
        if self.model_type == "star_catalog":
            center = (self.bounding_box_max + self.bounding_box_min) / 2
            size = self.bounding_box_max - self.bounding_box_min
            max_size = np.max(size)
            # 将包围盒扩大到最大尺寸的80倍，以容纳大尺寸模型
            self.bounding_box_min = center - max_size * 40
            self.bounding_box_max = center + max_size * 40

    def load_from_file(self, filepath):
        """从文件加载模型"""
        from utils.file_loader import ModelLoader
        
        try:
            result = ModelLoader.load_model(filepath)
            if len(result) == 3:
                vertices, indices, mtl_info = result
            else:
                vertices, indices = result
                mtl_info = None

            self.vertices = vertices
            self.indices = indices
            # 不设置默认顶点颜色，使用材质颜色
            self.colors = None

            # 如果有材质信息但不自动加载
            # 材质将通过单独的load_material方法加载

            self._compute_normals()
            self._update_bounding_box()
            self.geometry_version += 1
            
            return True
        except Exception as e:
            print(f"加载模型失败: {e}")
            return False

    def set_point_cloud(self, points, colors=None, point_size=6.0, star_magnitudes=None):
        """Set the model geometry from point-cloud data."""
        points_array = np.asarray(points, dtype=np.float32)
        if points_array.ndim != 2 or points_array.shape[1] != 3:
            raise ValueError("Point cloud data must be shaped as (n, 3).")

        self.model_type = "star_catalog"
        self.render_mode = "points"
        self.point_size = float(point_size)
        self.vertices = points_array
        self.indices = None
        self.colors = (
            np.asarray(colors, dtype=np.float32)
            if colors is not None
            else build_star_colors(points_array)
        )
        if star_magnitudes is None:
            self.star_magnitudes = None
        else:
            self.star_magnitudes = np.asarray(star_magnitudes, dtype=np.float32).reshape(-1)
            if len(self.star_magnitudes) != len(self.vertices):
                raise ValueError("Star magnitudes must have one value per point.")
        self.normals = np.zeros_like(self.vertices, dtype=np.float32)
        self._update_bounding_box()
        self.geometry_version += 1

    def refresh_star_colors(self, color_mode="temperature", temperature_range=(2800, 10000)):
        """Rebuild colours for a star point cloud without reloading its geometry."""
        if self.model_type != "star_catalog" or self.vertices is None:
            return False
        self.colors = build_star_colors(
            self.vertices,
            magnitudes=getattr(self, "star_magnitudes", None),
            mode=color_mode,
            temperature_range=temperature_range,
        )
        self.geometry_version += 1
        return True
    
    def set_material_color(self, r, g, b):
        """设置材质颜色"""
        self.material_color = np.array([r, g, b], dtype=np.float32)
    
    def toggle_wireframe(self):
        """切换线框模式"""
        self.wireframe = not self.wireframe
    
    def get_world_vertices(self):
        """获取世界坐标顶点"""
        transform_matrix = self.transform.get_matrix()
        vertices_homogeneous = np.hstack([
            self.vertices,
            np.ones((len(self.vertices), 1))
        ])
        world_vertices = vertices_homogeneous @ transform_matrix.T
        return world_vertices[:, :3]
    
    def get_world_bounding_box(self):
        """获取世界坐标包围盒"""
        if self.bounding_box_min is None or self.bounding_box_max is None:
            # 如果没有预计算的包围盒，则从顶点计算
            world_vertices = self.get_world_vertices()
            return np.min(world_vertices, axis=0), np.max(world_vertices, axis=0)
        
        # 使用预计算的包围盒并应用变换
        transform_matrix = self.transform.get_matrix()
        
        # 获取包围盒的8个顶点
        bbox_corners = np.array([
            [self.bounding_box_min[0], self.bounding_box_min[1], self.bounding_box_min[2], 1.0],
            [self.bounding_box_min[0], self.bounding_box_min[1], self.bounding_box_max[2], 1.0],
            [self.bounding_box_min[0], self.bounding_box_max[1], self.bounding_box_min[2], 1.0],
            [self.bounding_box_min[0], self.bounding_box_max[1], self.bounding_box_max[2], 1.0],
            [self.bounding_box_max[0], self.bounding_box_min[1], self.bounding_box_min[2], 1.0],
            [self.bounding_box_max[0], self.bounding_box_min[1], self.bounding_box_max[2], 1.0],
            [self.bounding_box_max[0], self.bounding_box_max[1], self.bounding_box_min[2], 1.0],
            [self.bounding_box_max[0], self.bounding_box_max[1], self.bounding_box_max[2], 1.0]
        ])
        
        # 应用变换
        world_corners = bbox_corners @ transform_matrix.T
        world_corners = world_corners[:, :3]
        
        return np.min(world_corners, axis=0), np.max(world_corners, axis=0)
    
    def translate(self, dx, dy, dz):
        """平移模型"""
        self.transform.translate(dx, dy, dz)
    
    def rotate(self, rx, ry, rz):
        """旋转模型（欧拉角增量）"""
        self.transform.rotate(rx, ry, rz)
    
    def scale(self, sx, sy, sz):
        """缩放模型"""
        self.transform.scale[0] *= sx
        self.transform.scale[1] *= sy
        self.transform.scale[2] *= sz

    def load_material(self, filepath):
        """从MTL文件加载材质"""
        from utils.file_loader import ModelLoader

        try:
            result = ModelLoader.load_mtl(filepath)

            # 检查返回值格式 - load_mtl返回(materials, error_msg)当出错时，返回materials当成功时
            if isinstance(result, tuple):
                materials, error_msg = result
                return False, error_msg
            else:
                materials = result

            # 应用第一个材质
            if materials:
                first_material = next(iter(materials.values()))
                self.ambient = np.array(first_material['ambient'], dtype=np.float32)
                self.diffuse = np.array(first_material['diffuse'], dtype=np.float32)
                self.specular = np.array(first_material['specular'], dtype=np.float32)
                self.shininess = first_material['shininess']
                # 设置材质颜色为漫反射颜色
                self.material_color = self.diffuse.copy()

                return True, f"材质加载成功: {len(materials)}个材质"
            else:
                return False, "MTL文件中没有找到材质定义"

        except Exception as e:
            return False, f"材质加载失败: {e}"
