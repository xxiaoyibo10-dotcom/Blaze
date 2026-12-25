"""文件加载模块"""
import os
import struct
import numpy as np


class ModelLoader:
    """模型加载器 - 支持OBJ, STEP等格式"""
    
    @staticmethod
    def load_obj(filepath):
        """加载OBJ文件"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"OBJ文件不存在: {filepath}")
        
        vertices = []
        indices = []
        mtl_file = None

        try:
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    parts = line.split()
                    if not parts:
                        continue
                    
                    if parts[0] == 'v':
                        # 顶点
                        vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
                    elif parts[0] == 'f':
                        # 面
                        face_indices = [
                            int(part.split('/')[0]) - 1
                            for part in parts[1:]
                        ]
                        if len(face_indices) >= 3:
                            v1 = face_indices[0]
                            for i in range(1, len(face_indices) - 1):
                                v2 = face_indices[i]
                                v3 = face_indices[i + 1]
                                indices.extend([v1, v2, v3])
                    elif parts[0] == 'mtllib':
                        # 材质库文件
                        mtl_file = parts[1]

            # 返回顶点、索引和MTL文件名（如果存在）
            return np.array(vertices, dtype=np.float32), np.array(indices, dtype=np.uint32), mtl_file

        except Exception as e:
            raise RuntimeError(f"OBJ文件加载失败: {e}")

    @staticmethod
    def load_stl(filepath):
        """加载二进制或 ASCII STL 文件。"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"STL文件不存在: {filepath}")

        try:
            file_size = os.path.getsize(filepath)
            with open(filepath, 'rb') as f:
                f.read(80)
                triangle_count_data = f.read(4)

                # 二进制 STL 的总长度可由三角面数量严格确定。不要仅以
                # "solid" 文件头判断，因为二进制 STL 的文件头也可能使用它。
                if len(triangle_count_data) == 4:
                    triangle_count = struct.unpack('<I', triangle_count_data)[0]
                    expected_size = 84 + triangle_count * 50
                    if expected_size == file_size:
                        records = f.read()
                        dtype = np.dtype([
                            ('normal', '<f4', (3,)),
                            ('vertices', '<f4', (3, 3)),
                            ('attribute', '<u2'),
                        ])
                        triangles = np.frombuffer(records, dtype=dtype, count=triangle_count)
                        vertices = np.empty((triangle_count * 3, 3), dtype=np.float32)
                        vertices[0::3] = triangles['vertices'][:, 0]
                        vertices[1::3] = triangles['vertices'][:, 1]
                        vertices[2::3] = triangles['vertices'][:, 2]
                        # STL 按三角面存储顶点。避免全局去重，因为它会为大型
                        # 模型分配额外的 int64 映射数组并造成不必要的导入失败。
                        indices = np.arange(len(vertices), dtype=np.uint32)
                        return (
                            vertices,
                            indices,
                            {},
                        )

            # ASCII STL 没有固定的二进制记录布局；按 vertex 行读取即可。
            ascii_vertices = []
            with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 4 and parts[0].lower() == 'vertex':
                        ascii_vertices.append([
                            float(parts[1]),
                            float(parts[2]),
                            float(parts[3]),
                        ])

            if not ascii_vertices or len(ascii_vertices) % 3 != 0:
                raise ValueError("STL文件未包含完整的三角面顶点数据")

            vertices = np.asarray(ascii_vertices, dtype=np.float32)
            indices = np.arange(len(vertices), dtype=np.uint32)
            return (
                vertices,
                indices,
                {},
            )
        except (OSError, struct.error, ValueError) as e:
            raise RuntimeError(f"STL文件加载失败: {e}")
    
    @staticmethod
    def load_step(filepath):
        """
        加载STEP文件
        
        Args:
            filepath: STEP文件路径
            
        Returns:
            (vertices, indices) - 顶点和索引数组
        """
        try:
            from OCC.Extend.DataExchange import read_step_file
            from OCC.Core.BRepMesh import BRepMesh_IncrementalMesh
            from OCC.Core.TopExp import TopExp_Explorer
            from OCC.Core.TopAbs import TopAbs_FACE
            from OCC.Core.TopoDS import topods
            from OCC.Core.BRep import BRep_Tool
            from OCC.Core.TopLoc import TopLoc_Location

            # 读取STEP文件
            shape = read_step_file(filepath)
            if shape is None:
                raise RuntimeError("无法读取STEP文件")

            # 网格化形状
            mesh = BRepMesh_IncrementalMesh(shape, 0.01, True, 0.5, False)
            mesh.Perform()  # 关键：执行网格化

            # 提取数据
            vertices = []
            indices = []
            vertex_map = {}
            vertex_counter = 0

            explorer = TopExp_Explorer(shape, TopAbs_FACE)

            while explorer.More():
                face = topods.Face(explorer.Current())
                loc = TopLoc_Location()
                triangulation = BRep_Tool.Triangulation(face, loc)

                if triangulation:
                    # 获取顶点
                    # nodes = triangulation.InternalNodes()
                    num_nodes = triangulation.NbNodes()
                    local_vertices = []

                    for i in range(1, num_nodes + 1):
                        pnt = triangulation.Node(i)
                        local_vertices.append((pnt.X(), pnt.Y(), pnt.Z()))

                    # 获取三角形
                    triangles = triangulation.Triangles()
                    for i in range(1, triangles.Length() + 1):
                        tri = triangles.Value(i)
                        # 处理三角形三个顶点的索引
                        for j in range(1, 4):
                            node_idx = tri.Value(j)
                            vertex = local_vertices[node_idx-1]

                            # 顶点去重（可选）
                            if vertex not in vertex_map:
                                vertex_map[vertex] = vertex_counter
                                vertices.append(vertex)
                                vertex_counter += 1

                            indices.append(vertex_map[vertex])

                explorer.Next()

            print(f"✓ STEP加载成功: {len(vertices)}顶点, {len(indices)//3}三角形")
            return np.array(vertices, dtype=np.float32), np.array(indices, dtype=np.uint32), {}

        except ImportError as e:
            raise ImportError(f"OCC库导入失败，请确保已正确安装pythonocc: {e}")
        except Exception as e:
            raise RuntimeError(f"STEP文件加载失败: {e}")

    @staticmethod
    def load_mtl(filepath):
        """加载MTL材质文件"""
        materials = {}
        current_material = None
        line_count = 0
        material_count = 0

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line in f:
                    line_count += 1
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue

                    parts = line.split()
                    if not parts:
                        continue

                    if parts[0] == 'newmtl':
                        current_material = parts[1]
                        materials[current_material] = {
                            'ambient': [0.2, 0.2, 0.2],
                            'diffuse': [0.8, 0.8, 0.8],
                            'specular': [1.0, 1.0, 1.0],
                            'shininess': 32.0
                        }
                        material_count += 1
                    elif current_material and parts[0] == 'Ka':
                        materials[current_material]['ambient'] = [float(parts[1]), float(parts[2]), float(parts[3])]
                    elif current_material and parts[0] == 'Kd':
                        materials[current_material]['diffuse'] = [float(parts[1]), float(parts[2]), float(parts[3])]
                    elif current_material and parts[0] == 'Ks':
                        materials[current_material]['specular'] = [float(parts[1]), float(parts[2]), float(parts[3])]
                    elif current_material and parts[0] == 'Ns':
                        materials[current_material]['shininess'] = float(parts[1])

            if not materials:
                # 检查文件是否为空或只有注释
                if line_count == 0:
                    return {}, "MTL文件为空"
                else:
                    return {}, f"MTL文件中未找到材质定义 (共{line_count}行，可能只包含注释)"

            return materials

        except Exception as e:
            raise RuntimeError(f"MTL文件加载失败: {e}")

    @staticmethod
    def load_model(filepath):
        """根据文件扩展名加载模型"""
        _, ext = os.path.splitext(filepath.lower())
        
        if ext == '.obj':
            return ModelLoader.load_obj(filepath)
        elif ext == '.stl':
            return ModelLoader.load_stl(filepath)
        elif ext in ['.step', '.stp']:
            return ModelLoader.load_step(filepath)
        elif ext in ['.iges', '.igs']:
            return ModelLoader.load_step(filepath)  # IGES也可用assimp加载
        else:
            raise ValueError(f"不支持的文件格式: {ext}")


class ImageExporter:
    """图像导出器"""
    
    @staticmethod
    def export_screenshot(filepath, width=1920, height=1080, dpi=300):
        """导出屏幕截图"""
        # 实现将由OpenGL部分处理
        pass
