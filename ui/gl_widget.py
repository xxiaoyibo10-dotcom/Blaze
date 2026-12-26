"""OpenGL 渲染部件"""
import sys
import ctypes
import numpy as np
from PyQt5.QtWidgets import QOpenGLWidget
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtGui import (
    QImage,
    QSurfaceFormat,
    QMouseEvent,
    QWheelEvent,
)
from OpenGL.GL import *
from OpenGL.GLU import *

import config
from utils.geometry_utils import create_grid, create_axes
from utils.math_utils import Transform, perspective_matrix


class GLWidget(QOpenGLWidget):
    """OpenGL 渲染部件"""
    
    def __init__(self, scene, parent=None):
        super().__init__(parent)
        
        self.scene = scene
        
        # 设置OpenGL格式
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.CoreProfile)
        fmt.setDepthBufferSize(24)
        fmt.setStencilBufferSize(8)
        # Render multisampling is handled by an explicit FBO below so depth
        # and sample storage do not depend on QOpenGLWidget driver defaults.
        fmt.setSamples(0)
        self.setFormat(fmt)
        
        # 鼠标交互
        self.mouse_down = False
        self.last_mouse_pos = QPoint(0, 0)
        self.camera_controls_enabled = True
        self.setFocusPolicy(Qt.StrongFocus)
        
        # 定时器用于更新
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(16)  # 60fps
        
        # VAO/VBO
        self.vao_grid = None
        self.vao_axes = None
        self.vao_light_indicator = None
        self.vbo_grid = None
        self.vbo_axes = None
        self.grid_vertex_count = 0
        self.axes_vertex_count = 0
        
        # 着色器程序
        self.shader_program = None
        self.light_shader_program = None
        self.point_shader_program = None
        self._model_cache = {}
        self._point_model_cache = {}
        self._render_fbo = None
        self._gl_ready = False
        self._fbo_rebuild_pending = False
    
    def initializeGL(self):
        """初始化OpenGL"""
        glClearColor(*config.VIEWPORT_CLEAR_COLOR)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LESS)
        glDepthMask(GL_TRUE)
        glEnable(GL_MULTISAMPLE)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_PROGRAM_POINT_SIZE)
        
        # 编译着色器
        self._compile_shaders()
        
        # 准备几何数据
        self._prepare_grid()
        self._prepare_axes()
        self._prepare_light_indicator()
        self._gl_ready = True
    
    def _compile_shaders(self):
        """编译着色器程序"""
        # 基础着色器（用于模型）
        vertex_shader = """
        #version 330 core
        layout (location = 0) in vec3 aPosition;
        layout (location = 1) in vec3 aNormal;
        layout (location = 2) in vec3 aColor;
        
        uniform mat4 uModel;
        uniform mat4 uView;
        uniform mat4 uProjection;
        
        out VS_OUT {
            vec3 FragPos;
            vec3 Normal;
            vec3 Color;
        } vs_out;
        
        void main()
        {
            vs_out.FragPos = vec3(uModel * vec4(aPosition, 1.0));
            vs_out.Normal = mat3(transpose(inverse(uModel))) * aNormal;
            vs_out.Color = aColor;
            gl_Position = uProjection * uView * vec4(vs_out.FragPos, 1.0);
        }
        """
        
        fragment_shader = """
        #version 330 core

        struct Light {
            vec3 position;
            vec3 direction;
            vec3 color;
            float intensity;
            vec3 ambient;
            vec3 diffuse;
            vec3 specular;
            int type;        // 0=点光源, 1=平面光, 2=聚光灯
            float innerAngle;
            float outerAngle;
        };

        in VS_OUT {
            vec3 FragPos;
            vec3 Normal;
            vec3 Color;
        } fs_in;

        uniform Light lights[8];
        uniform int numLights;
        uniform vec3 viewPos;
        uniform vec3 materialAmbient;
        uniform vec3 materialDiffuse;
        uniform vec3 materialSpecular;
        uniform float shininess;
        uniform float modelFillStrength;

        out vec4 FragColor;

        vec3 calcPointLight(Light light, vec3 norm, vec3 viewDir)
        {
            vec3 ambient = light.ambient * materialAmbient;
            
            vec3 lightDir = normalize(light.position - fs_in.FragPos);
            float diff = max(dot(norm, lightDir), 0.0);
            vec3 diffuse = light.diffuse * diff * materialDiffuse;
            
            vec3 reflectDir = reflect(-lightDir, norm);
            float spec = pow(max(dot(viewDir, reflectDir), 0.0), shininess);
            vec3 specular = light.specular * spec * materialSpecular;
            
            float dist = length(light.position - fs_in.FragPos);
            float attenuation = 1.0 / (1.0 + 0.09 * dist + 0.032 * dist * dist);
            
            return (ambient + diffuse + specular) * attenuation * light.intensity;
        }

        vec3 calcPlaneLight(Light light, vec3 norm, vec3 viewDir)
        {
            // The plane emits only in light.direction.  Points behind the
            // plane receive no contribution from this light.
            float frontSide = dot(fs_in.FragPos - light.position, light.direction);
            if (frontSide <= 0.0)
                return vec3(0.0);

            vec3 ambient = light.ambient * materialAmbient;
            
            vec3 lightDir = normalize(-light.direction);
            float diff = max(dot(norm, lightDir), 0.0);
            vec3 diffuse = light.diffuse * diff * materialDiffuse;
            
            vec3 reflectDir = reflect(-lightDir, norm);
            float spec = pow(max(dot(viewDir, reflectDir), 0.0), shininess);
            vec3 specular = light.specular * spec * materialSpecular;
            
            return (ambient + diffuse + specular) * light.intensity;
        }

        vec3 calcSpotLight(Light light, vec3 norm, vec3 viewDir)
        {
            vec3 lightDir = normalize(light.position - fs_in.FragPos);
            float theta = dot(lightDir, normalize(-light.direction));
            float epsilon = cos(radians(light.outerAngle)) - cos(radians(light.innerAngle));
            float intensity = clamp((theta - cos(radians(light.outerAngle))) / epsilon, 0.0, 1.0);
            
            vec3 ambient = light.ambient * materialAmbient;
            
            float diff = max(dot(norm, lightDir), 0.0);
            vec3 diffuse = light.diffuse * diff * materialDiffuse;
            
            vec3 reflectDir = reflect(-lightDir, norm);
            float spec = pow(max(dot(viewDir, reflectDir), 0.0), shininess);
            vec3 specular = light.specular * spec * materialSpecular;
            
            float dist = length(light.position - fs_in.FragPos);
            float attenuation = 1.0 / (1.0 + 0.09 * dist + 0.032 * dist * dist);
            
            return (ambient + (diffuse + specular) * intensity) * attenuation * light.intensity;
        }

        void main()
        {
            vec3 norm = normalize(fs_in.Normal);
            if (!gl_FrontFacing) {
                norm = -norm;
            }
            vec3 viewDir = normalize(viewPos - fs_in.FragPos);
            
            vec3 result = vec3(0.0);
            
            for(int i = 0; i < numLights; i++)
            {
                if(lights[i].type == 0)
                    result += calcPointLight(lights[i], norm, viewDir);
                else if(lights[i].type == 1)
                    result += calcPlaneLight(lights[i], norm, viewDir);
                else if(lights[i].type == 2)
                    result += calcSpotLight(lights[i], norm, viewDir);
            }

            // A restrained viewer-side fill keeps dark/backlit CAD materials
            // readable in both god and telemetry-camera views.
            vec3 fillBase = materialDiffuse * 0.7 + vec3(0.16);
            float fillWrap = 0.5 + 0.5 * max(dot(norm, viewDir), 0.0);
            result += fillBase * modelFillStrength * fillWrap;

            // 如果没有启用光源，直接使用材质漫反射颜色
            if(numLights == 0) {
                result = materialDiffuse;
            }
            
            FragColor = vec4(result, 1.0);
        }
        """
        
        # 编译顶点着色器
        vs = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(vs, vertex_shader)
        glCompileShader(vs)
        
        # 检查顶点着色器编译
        if not glGetShaderiv(vs, GL_COMPILE_STATUS):
            print("顶点着色器编译失败:", glGetShaderInfoLog(vs).decode())
        
        # 编译片段着色器
        fs = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(fs, fragment_shader)
        glCompileShader(fs)
        
        # 检查片段着色器编译
        if not glGetShaderiv(fs, GL_COMPILE_STATUS):
            print("片段着色器编译失败:", glGetShaderInfoLog(fs).decode())
        
        # 链接着色器程序
        self.shader_program = glCreateProgram()
        glAttachShader(self.shader_program, vs)
        glAttachShader(self.shader_program, fs)
        glLinkProgram(self.shader_program)
        
        if not glGetProgramiv(self.shader_program, GL_LINK_STATUS):
            print("着色器链接失败:", glGetProgramInfoLog(self.shader_program).decode())
        
        glDeleteShader(vs)
        glDeleteShader(fs)
        
        # 简单着色器（用于网格和坐标轴）
        simple_vertex = """
        #version 330 core
        layout (location = 0) in vec3 aPosition;
        layout (location = 1) in vec3 aColor;
        
        uniform mat4 uModel;
        uniform mat4 uView;
        uniform mat4 uProjection;
        
        out vec3 vertexColor;
        
        void main()
        {
            vertexColor = aColor;
            gl_Position = uProjection * uView * uModel * vec4(aPosition, 1.0);
        }
        """
        
        simple_fragment = """
        #version 330 core
        in vec3 vertexColor;
        out vec4 FragColor;
        
        void main()
        {
            FragColor = vec4(vertexColor, 1.0);
        }
        """
        
        svs = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(svs, simple_vertex)
        glCompileShader(svs)
        
        sfs = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(sfs, simple_fragment)
        glCompileShader(sfs)
        
        self.light_shader_program = glCreateProgram()
        glAttachShader(self.light_shader_program, svs)
        glAttachShader(self.light_shader_program, sfs)
        glLinkProgram(self.light_shader_program)
        
        glDeleteShader(svs)
        glDeleteShader(sfs)

        point_vertex = """
        #version 330 core
        layout (location = 0) in vec3 aPosition;
        layout (location = 1) in vec3 aColor;

        uniform mat4 uModel;
        uniform mat4 uView;
        uniform mat4 uProjection;
        uniform float uPointSize;

        out vec3 vertexColor;

        void main()
        {
            vertexColor = aColor;
            gl_Position = uProjection * uView * uModel * vec4(aPosition, 1.0);
            gl_PointSize = uPointSize;
        }
        """

        point_fragment = """
        #version 330 core
        in vec3 vertexColor;
        out vec4 FragColor;

        void main()
        {
            vec2 centered = gl_PointCoord - vec2(0.5, 0.5);
            float distanceToCenter = length(centered);
            if (distanceToCenter > 0.5) {
                discard;
            }

            float glow = smoothstep(0.5, 0.0, distanceToCenter);
            vec3 color = vertexColor * (0.65 + glow * 0.75);
            FragColor = vec4(color, glow);
        }
        """

        pvs = glCreateShader(GL_VERTEX_SHADER)
        glShaderSource(pvs, point_vertex)
        glCompileShader(pvs)

        pfs = glCreateShader(GL_FRAGMENT_SHADER)
        glShaderSource(pfs, point_fragment)
        glCompileShader(pfs)

        self.point_shader_program = glCreateProgram()
        glAttachShader(self.point_shader_program, pvs)
        glAttachShader(self.point_shader_program, pfs)
        glLinkProgram(self.point_shader_program)

        glDeleteShader(pvs)
        glDeleteShader(pfs)
    
    def _prepare_grid(self):
        """准备网格几何数据"""
        from utils.geometry_utils import create_grid
        
        grid_vertices = create_grid(config.GRID_SIZE, config.GRID_STEP)
        grid_colors = np.full((len(grid_vertices), 3), config.GRID_COLOR, dtype=np.float32)
        
        self.vao_grid = glGenVertexArrays(1)
        glBindVertexArray(self.vao_grid)
        
        vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        
        # 合并顶点和颜色数据
        data = np.hstack([grid_vertices, grid_colors]).flatten()
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        
        # 位置属性
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        
        # 颜色属性
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(12))
        glEnableVertexAttribArray(1)
        
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)
        
        self.grid_vertex_count = len(grid_vertices)
    
    def _prepare_axes(self):
        """准备坐标轴几何数据"""
        from utils.geometry_utils import create_axes
        
        axes_vertices, axes_colors = create_axes(2.0)
        
        self.vao_axes = glGenVertexArrays(1)
        glBindVertexArray(self.vao_axes)
        
        vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        
        data = np.hstack([axes_vertices, axes_colors]).flatten()
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_STATIC_DRAW)
        
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(12))
        glEnableVertexAttribArray(1)
        
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)
        
        self.axes_vertex_count = len(axes_vertices)
    
    def _prepare_light_indicator(self):
        """准备光源指示器（球体）"""
        from utils.geometry_utils import create_sphere
        
        vertices, indices = create_sphere(0.2, 8, 8)
        colors = np.ones((len(vertices), 3), dtype=np.float32) * np.array([1.0, 1.0, 0.0])
        
        self.vao_light_indicator = glGenVertexArrays(1)
        glBindVertexArray(self.vao_light_indicator)
        
        vbo_vertices = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_vertices)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        
        vbo_colors = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_colors)
        glBufferData(GL_ARRAY_BUFFER, colors.nbytes, colors, GL_STATIC_DRAW)
        
        glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
        glEnableVertexAttribArray(2)
        
        vbo_indices = glGenBuffers(1)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vbo_indices)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
        
        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindVertexArray(0)
        
        self.light_indicator_index_count = len(indices)
    
    def _framebuffer_size(self):
        ratio = self.devicePixelRatioF()
        return (
            max(1, int(round(self.width() * ratio))),
            max(1, int(round(self.height() * ratio))),
        )

    def _create_render_fbo(self):
        width, height = self._framebuffer_size()
        requested_samples = config.MSAA_SAMPLES if config.ENABLE_MSAA else 0
        if requested_samples:
            requested_samples = min(
                requested_samples,
                max(0, int(glGetIntegerv(GL_MAX_SAMPLES))),
            )

        def allocate(samples):
            framebuffer = glGenFramebuffers(1)
            color_buffer = glGenRenderbuffers(1)
            depth_buffer = glGenRenderbuffers(1)
            glBindFramebuffer(GL_FRAMEBUFFER, framebuffer)

            glBindRenderbuffer(GL_RENDERBUFFER, color_buffer)
            if samples > 1:
                glRenderbufferStorageMultisample(
                    GL_RENDERBUFFER,
                    samples,
                    GL_RGBA8,
                    width,
                    height,
                )
            else:
                glRenderbufferStorage(
                    GL_RENDERBUFFER,
                    GL_RGBA8,
                    width,
                    height,
                )
            glFramebufferRenderbuffer(
                GL_FRAMEBUFFER,
                GL_COLOR_ATTACHMENT0,
                GL_RENDERBUFFER,
                color_buffer,
            )

            glBindRenderbuffer(GL_RENDERBUFFER, depth_buffer)
            if samples > 1:
                glRenderbufferStorageMultisample(
                    GL_RENDERBUFFER,
                    samples,
                    GL_DEPTH_COMPONENT24,
                    width,
                    height,
                )
            else:
                glRenderbufferStorage(
                    GL_RENDERBUFFER,
                    GL_DEPTH_COMPONENT24,
                    width,
                    height,
                )
            glFramebufferRenderbuffer(
                GL_FRAMEBUFFER,
                GL_DEPTH_ATTACHMENT,
                GL_RENDERBUFFER,
                depth_buffer,
            )

            status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
            if status != GL_FRAMEBUFFER_COMPLETE:
                glDeleteRenderbuffers(1, [color_buffer])
                glDeleteRenderbuffers(1, [depth_buffer])
                glDeleteFramebuffers(1, [framebuffer])
                return None
            return {
                "fbo": framebuffer,
                "color": color_buffer,
                "depth": depth_buffer,
                "width": width,
                "height": height,
                "samples": samples,
            }

        render_fbo = allocate(requested_samples)
        if render_fbo is None and requested_samples:
            render_fbo = allocate(0)
        if render_fbo is None:
            print("离屏渲染缓冲区创建失败，回退到默认帧缓冲区")
            self._render_fbo = None
            return None

        if self._render_fbo is not None:
            self._delete_render_fbo(self._render_fbo)
        self._render_fbo = render_fbo
        return render_fbo

    @staticmethod
    def _delete_render_fbo(render_fbo):
        glDeleteRenderbuffers(1, [render_fbo["color"]])
        glDeleteRenderbuffers(1, [render_fbo["depth"]])
        glDeleteFramebuffers(1, [render_fbo["fbo"]])

    def _rebuild_render_fbo(self):
        self._fbo_rebuild_pending = False
        context = self.context()
        if not self._gl_ready or context is None or not context.isValid():
            return
        self.makeCurrent()
        try:
            self._create_render_fbo()
            glBindFramebuffer(
                GL_FRAMEBUFFER,
                self.defaultFramebufferObject(),
            )
        finally:
            self.doneCurrent()
        self.update()

    def _schedule_render_fbo_rebuild(self):
        if self._fbo_rebuild_pending:
            return
        self._fbo_rebuild_pending = True
        QTimer.singleShot(0, self._rebuild_render_fbo)

    def paintGL(self):
        """Render into a depth-backed FBO, then resolve to the widget."""
        default_fbo = self.defaultFramebufferObject()
        width, height = self._framebuffer_size()
        render_fbo = self._render_fbo
        if (
            render_fbo is None
            or render_fbo["width"] != width
            or render_fbo["height"] != height
        ):
            self._schedule_render_fbo_rebuild()
            glBindFramebuffer(GL_FRAMEBUFFER, default_fbo)
            glViewport(0, 0, width, height)
            self._paint_scene(width, height)
            return

        width = render_fbo["width"]
        height = render_fbo["height"]
        glBindFramebuffer(GL_FRAMEBUFFER, render_fbo["fbo"])
        glViewport(0, 0, width, height)
        self._paint_scene(width, height)

        glBindFramebuffer(GL_READ_FRAMEBUFFER, render_fbo["fbo"])
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER, default_fbo)
        glBlitFramebuffer(
            0,
            0,
            width,
            height,
            0,
            0,
            width,
            height,
            GL_COLOR_BUFFER_BIT,
            GL_NEAREST,
        )
        glBindFramebuffer(GL_FRAMEBUFFER, default_fbo)

    def _paint_scene(self, w, h):
        """绘制场景"""
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LESS)
        glDepthMask(GL_TRUE)
        glClearColor(*self.scene.background_color)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # 获取投影矩阵
        aspect_ratio = w / h if h > 0 else 1.0
        self.scene.camera.aspect_ratio = aspect_ratio
        
        proj_matrix = perspective_matrix(
            self.scene.camera.fov,
            aspect_ratio,
            self.scene.camera.near,
            self.scene.camera.far
        )
        view_matrix = self.scene.camera.get_view_matrix()

        background_models = [
            model
            for model in self.scene.models
            if self.scene.is_model_renderable(model)
            and getattr(model, "is_star_background", False)
        ]
        if background_models:
            glDisable(GL_DEPTH_TEST)
            glDepthMask(GL_FALSE)
            background_projection = self._star_background_projection(aspect_ratio)
            for model in background_models:
                self._draw_model(model, view_matrix, background_projection)
            glDepthMask(GL_TRUE)
            glEnable(GL_DEPTH_TEST)
        
        # 绘制网格
        if self.scene.show_grid and self.vao_grid:
            self._draw_grid(view_matrix, proj_matrix)
        
        # 绘制坐标轴
        if self.scene.show_axes and self.vao_axes:
            self._draw_axes(view_matrix, proj_matrix)
        
        # 绘制模型
        for model in self.scene.models:
            if (
                self.scene.is_model_renderable(model)
                and not getattr(model, "is_star_background", False)
            ):
                self._draw_model(model, view_matrix, proj_matrix)
        
        # 绘制光源指示器
        if self.scene.show_light_indicators:
            for light in self.scene.light_manager.lights:
                if light.visible:
                    self._draw_light_indicator(light, view_matrix, proj_matrix)

    def capture_frame(self, width, height):
        """Render the current scene once at an explicit image resolution."""
        width = max(1, int(width))
        height = max(1, int(height))
        if not self._gl_ready:
            return QImage()

        self.makeCurrent()
        default_fbo = self.defaultFramebufferObject()
        framebuffer = color_buffer = depth_buffer = None
        try:
            framebuffer = glGenFramebuffers(1)
            color_buffer = glGenRenderbuffers(1)
            depth_buffer = glGenRenderbuffers(1)
            glBindFramebuffer(GL_FRAMEBUFFER, framebuffer)

            glBindRenderbuffer(GL_RENDERBUFFER, color_buffer)
            glRenderbufferStorage(
                GL_RENDERBUFFER,
                GL_RGBA8,
                width,
                height,
            )
            glFramebufferRenderbuffer(
                GL_FRAMEBUFFER,
                GL_COLOR_ATTACHMENT0,
                GL_RENDERBUFFER,
                color_buffer,
            )

            glBindRenderbuffer(GL_RENDERBUFFER, depth_buffer)
            glRenderbufferStorage(
                GL_RENDERBUFFER,
                GL_DEPTH_COMPONENT24,
                width,
                height,
            )
            glFramebufferRenderbuffer(
                GL_FRAMEBUFFER,
                GL_DEPTH_ATTACHMENT,
                GL_RENDERBUFFER,
                depth_buffer,
            )
            if glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
                raise RuntimeError("相机帧缓冲区不完整")

            glViewport(0, 0, width, height)
            self._paint_scene(width, height)
            glReadBuffer(GL_COLOR_ATTACHMENT0)
            pixels = glReadPixels(
                0,
                0,
                width,
                height,
                GL_RGBA,
                GL_UNSIGNED_BYTE,
            )
            image_data = np.frombuffer(
                pixels,
                dtype=np.uint8,
            ).reshape(height, width, 4)[::-1].copy()
            return QImage(
                image_data.data,
                width,
                height,
                width * 4,
                QImage.Format_RGBA8888,
            ).copy()
        finally:
            if color_buffer is not None:
                glDeleteRenderbuffers(1, [color_buffer])
            if depth_buffer is not None:
                glDeleteRenderbuffers(1, [depth_buffer])
            if framebuffer is not None:
                glDeleteFramebuffers(1, [framebuffer])
            glBindFramebuffer(GL_FRAMEBUFFER, default_fbo)
            self.doneCurrent()

    def _star_background_projection(self, aspect_ratio):
        """Use a dedicated depth range so distant stars remain visible."""
        radius = self.scene._star_background_radius
        if radius is None or radius <= 0.0:
            radius = config.STAR_BACKGROUND_MIN_RADIUS

        camera_distance = float(np.linalg.norm(self.scene.camera.position))
        min_distance = abs(camera_distance - radius)
        max_distance = camera_distance + radius
        near = max(0.01, min_distance * 0.005)
        far = max(near + 1.0, max_distance * 1.05 + 1.0)
        return perspective_matrix(
            self.scene.camera.fov,
            aspect_ratio,
            near,
            far,
        )
    
    def _draw_grid(self, view_matrix, proj_matrix):
        """绘制网格"""
        if not self.light_shader_program or not self.vao_grid:
            return
        
        glUseProgram(self.light_shader_program)
        
        # 单位矩阵用于模型矩阵
        model_matrix = np.identity(4, dtype=np.float32)
        
        model_loc = glGetUniformLocation(self.light_shader_program, "uModel")
        view_loc = glGetUniformLocation(self.light_shader_program, "uView")
        proj_loc = glGetUniformLocation(self.light_shader_program, "uProjection")
        
        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model_matrix)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, proj_matrix)
        
        glBindVertexArray(self.vao_grid)
        glDrawArrays(GL_LINES, 0, self.grid_vertex_count)
    
    def _draw_axes(self, view_matrix, proj_matrix):
        """绘制坐标轴"""
        if not self.light_shader_program or not self.vao_axes:
            return
        
        glUseProgram(self.light_shader_program)
        
        # 单位矩阵用于模型矩阵
        model_matrix = np.identity(4, dtype=np.float32)
        
        model_loc = glGetUniformLocation(self.light_shader_program, "uModel")
        view_loc = glGetUniformLocation(self.light_shader_program, "uView")
        proj_loc = glGetUniformLocation(self.light_shader_program, "uProjection")
        
        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model_matrix)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, proj_matrix)
        
        glBindVertexArray(self.vao_axes)
        glDrawArrays(GL_LINES, 0, self.axes_vertex_count)
    
    def _draw_model(self, model, view_matrix, proj_matrix):
        """绘制模型"""
        if model.vertices is None:
            return

        if getattr(model, "render_mode", "triangles") == "points":
            self._draw_point_model(model, view_matrix, proj_matrix)
            return
        
        normals = model.normals
        if (
            normals is None
            or normals.shape != model.vertices.shape
        ):
            normals = np.tile(
                [0.0, 0.0, 1.0],
                (len(model.vertices), 1),
            ).astype(np.float32)

        colors = model.colors
        if colors is None or colors.shape != model.vertices.shape:
            colors = np.tile(
                model.material_color,
                (len(model.vertices), 1),
            ).astype(np.float32)

        cache_signature = (
            getattr(model, "geometry_version", 0),
            model.vertices.shape,
            str(model.vertices.dtype),
            normals.shape,
            str(normals.dtype),
            colors.shape,
            str(colors.dtype),
            None if model.colors is not None else tuple(
                float(value) for value in model.material_color
            ),
            None if model.indices is None else (
                model.indices.shape,
                str(model.indices.dtype),
            ),
        )
        cache = self._model_cache.get(id(model))
        if cache is not None and cache.get("model") is not model:
            cache = None

        if cache is None or cache["signature"] != cache_signature:
            if cache is not None:
                glDeleteBuffers(1, [cache["vbo_vertices"]])
                glDeleteBuffers(1, [cache["vbo_normals"]])
                glDeleteBuffers(1, [cache["vbo_colors"]])
                if cache["vbo_indices"] is not None:
                    glDeleteBuffers(1, [cache["vbo_indices"]])
                glDeleteVertexArrays(1, [cache["vao"]])

            vao = glGenVertexArrays(1)
            glBindVertexArray(vao)

            vbo_vertices = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_vertices)
            glBufferData(
                GL_ARRAY_BUFFER,
                model.vertices.nbytes,
                model.vertices,
                GL_STATIC_DRAW,
            )
            glVertexAttribPointer(
                0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0)
            )
            glEnableVertexAttribArray(0)

            vbo_normals = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_normals)
            glBufferData(
                GL_ARRAY_BUFFER,
                normals.nbytes,
                normals,
                GL_STATIC_DRAW,
            )
            glVertexAttribPointer(
                1, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0)
            )
            glEnableVertexAttribArray(1)

            vbo_colors = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_colors)
            glBufferData(
                GL_ARRAY_BUFFER,
                colors.nbytes,
                colors,
                GL_STATIC_DRAW,
            )
            glVertexAttribPointer(
                2, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0)
            )
            glEnableVertexAttribArray(2)

            vbo_indices = None
            if model.indices is not None:
                vbo_indices = glGenBuffers(1)
                glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, vbo_indices)
                glBufferData(
                    GL_ELEMENT_ARRAY_BUFFER,
                    model.indices.nbytes,
                    model.indices,
                    GL_STATIC_DRAW,
                )

            cache = {
                "model": model,
                "signature": cache_signature,
                "vao": vao,
                "vbo_vertices": vbo_vertices,
                "vbo_normals": vbo_normals,
                "vbo_colors": vbo_colors,
                "vbo_indices": vbo_indices,
                "vertex_count": len(model.vertices),
                "index_count": (
                    len(model.indices)
                    if model.indices is not None
                    else 0
                ),
            }
            self._model_cache[id(model)] = cache

        glBindVertexArray(cache["vao"])
        
        glUseProgram(self.shader_program)
        
        # 设置矩阵uniform
        model_matrix = model.transform.get_matrix()
        model_loc = glGetUniformLocation(self.shader_program, "uModel")
        view_loc = glGetUniformLocation(self.shader_program, "uView")
        proj_loc = glGetUniformLocation(self.shader_program, "uProjection")
        
        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model_matrix)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, proj_matrix)
        
        # 设置光照信息
        lights = self.scene.get_enabled_lights()
        num_lights_loc = glGetUniformLocation(self.shader_program, "numLights")
        glUniform1i(num_lights_loc, len(lights))  # 恢复正常的光源数量

        for i, light in enumerate(lights):
            pos_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].position")
            dir_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].direction")
            color_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].color")
            intensity_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].intensity")
            ambient_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].ambient")
            diffuse_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].diffuse")
            specular_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].specular")
            type_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].type")
            inner_angle_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].innerAngle")
            outer_angle_loc = glGetUniformLocation(self.shader_program, f"lights[{i}].outerAngle")
            
            glUniform3fv(pos_loc, 1, light.position)
            glUniform3fv(dir_loc, 1, light.direction)
            glUniform3fv(color_loc, 1, light.color)
            glUniform1f(intensity_loc, light.intensity)
            glUniform3fv(ambient_loc, 1, light.ambient)
            glUniform3fv(diffuse_loc, 1, light.diffuse)
            glUniform3fv(specular_loc, 1, light.specular)
            glUniform1i(type_loc, light.light_type)
            glUniform1f(inner_angle_loc, light.inner_angle)
            glUniform1f(outer_angle_loc, light.outer_angle)
        
        # 设置视点
        view_pos_loc = glGetUniformLocation(self.shader_program, "viewPos")
        glUniform3fv(view_pos_loc, 1, self.scene.camera.position)
        # 设置材质
        material_ambient_loc = glGetUniformLocation(self.shader_program, "materialAmbient")
        material_diffuse_loc = glGetUniformLocation(self.shader_program, "materialDiffuse")
        material_specular_loc = glGetUniformLocation(self.shader_program, "materialSpecular")
        shininess_loc = glGetUniformLocation(self.shader_program, "shininess") 
        
        glUniform3fv(material_ambient_loc, 1, model.ambient)
        glUniform3fv(material_diffuse_loc, 1, model.diffuse)
        glUniform3fv(material_specular_loc, 1, model.specular)
        glUniform1f(shininess_loc, model.shininess)
        fill_strength_loc = glGetUniformLocation(
            self.shader_program,
            "modelFillStrength",
        )
        glUniform1f(
            fill_strength_loc,
            float(getattr(self.scene, "model_fill_strength", 0.0)),
        )
        
        # 绘制
        if model.wireframe:
            glPolygonMode(GL_FRONT_AND_BACK, GL_LINE)
        
        if model.indices is not None:
            glDrawElements(
                GL_TRIANGLES,
                cache["index_count"],
                GL_UNSIGNED_INT,
                None,
            )
        else:
            glDrawArrays(GL_TRIANGLES, 0, cache["vertex_count"])
        
        glPolygonMode(GL_FRONT_AND_BACK, GL_FILL)

    def _draw_point_model(self, model, view_matrix, proj_matrix):
        """Draw point-cloud models such as the imported star catalog."""
        colors = model.colors
        if colors is None or len(colors) != len(model.vertices):
            colors = np.ones((len(model.vertices), 3), dtype=np.float32)

        cache_key = id(model)
        cache_signature = (
            getattr(model, "geometry_version", 0),
            model.vertices.shape,
            str(model.vertices.dtype),
            colors.shape,
            str(colors.dtype),
        )
        cache = self._point_model_cache.get(cache_key)

        if cache is None or cache["signature"] != cache_signature:
            if cache is not None:
                glDeleteBuffers(1, [cache["vbo_vertices"]])
                glDeleteBuffers(1, [cache["vbo_colors"]])
                glDeleteVertexArrays(1, [cache["vao"]])

            vao = glGenVertexArrays(1)
            glBindVertexArray(vao)

            vbo_vertices = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_vertices)
            glBufferData(GL_ARRAY_BUFFER, model.vertices.nbytes, model.vertices, GL_STATIC_DRAW)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
            glEnableVertexAttribArray(0)

            vbo_colors = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_colors)
            glBufferData(GL_ARRAY_BUFFER, colors.nbytes, colors, GL_STATIC_DRAW)
            glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 12, ctypes.c_void_p(0))
            glEnableVertexAttribArray(1)

            cache = {
                "vao": vao,
                "vbo_vertices": vbo_vertices,
                "vbo_colors": vbo_colors,
                "signature": cache_signature,
                "vertex_count": len(model.vertices),
            }
            self._point_model_cache[cache_key] = cache
        else:
            glBindVertexArray(cache["vao"])

        glUseProgram(self.point_shader_program)

        model_matrix = model.transform.get_matrix()
        model_loc = glGetUniformLocation(self.point_shader_program, "uModel")
        view_loc = glGetUniformLocation(self.point_shader_program, "uView")
        proj_loc = glGetUniformLocation(self.point_shader_program, "uProjection")
        point_size_loc = glGetUniformLocation(self.point_shader_program, "uPointSize")

        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model_matrix)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, proj_matrix)
        glUniform1f(point_size_loc, float(getattr(model, "point_size", 6.0)))

        glBindVertexArray(cache["vao"])
        glDrawArrays(GL_POINTS, 0, cache["vertex_count"])
    
    def _draw_light_indicator(self, light, view_matrix, proj_matrix):
        """绘制光源指示器"""
        glUseProgram(self.light_shader_program)
        
        # 创建光源位置的变换矩阵
        light_transform = Transform(position=light.position)
        model_matrix = light_transform.get_matrix()
        
        model_loc = glGetUniformLocation(self.light_shader_program, "uModel")
        view_loc = glGetUniformLocation(self.light_shader_program, "uView")
        proj_loc = glGetUniformLocation(self.light_shader_program, "uProjection")
        
        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model_matrix)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, proj_matrix)
        
        glBindVertexArray(self.vao_light_indicator)
        glPointSize(5.0)
        glDrawElements(GL_TRIANGLES, self.light_indicator_index_count, GL_UNSIGNED_INT, None)

        if (
            light.light_type == light.LIGHT_TYPE_DIRECTIONAL
            and light is self.scene.selected_light
            and self.scene.show_directional_light_plane
        ):
            self._draw_directional_light_plane(light, view_matrix, proj_matrix)

    def _draw_directional_light_plane(self, light, view_matrix, proj_matrix):
        """Draw an editor-only grid plane perpendicular to a selected directional light."""
        direction = np.asarray(light.direction, dtype=np.float32)
        direction_norm = np.linalg.norm(direction)
        if direction_norm <= 1e-6:
            return
        normal = direction / direction_norm

        reference = np.array([0.0, 1.0, 0.0], dtype=np.float32)
        if abs(float(np.dot(normal, reference))) > 0.95:
            reference = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        axis_u = np.cross(normal, reference)
        axis_u /= np.linalg.norm(axis_u)
        axis_v = np.cross(normal, axis_u)

        # Keep the helper's scale stable when only the star background is hidden.
        bounds_min, bounds_max = self.scene.get_all_bounds(
            include_hidden_star_background=True
        )
        diagonal = float(np.linalg.norm(bounds_max - bounds_min))
        size = float(np.clip(
            diagonal / 12.0,
            config.DIRECTIONAL_LIGHT_PLANE_MIN_SIZE,
            config.DIRECTIONAL_LIGHT_PLANE_MAX_SIZE,
        ))
        center = np.asarray(light.position, dtype=np.float32)
        segments = []
        divisions = 4
        for index in range(divisions + 1):
            offset = size * (index / divisions - 0.5)
            segments.extend((
                center + axis_u * offset - axis_v * size / 2,
                center + axis_u * offset + axis_v * size / 2,
                center + axis_v * offset - axis_u * size / 2,
                center + axis_v * offset + axis_u * size / 2,
            ))
        arrow_length = size / 4.0
        arrow_tip = center + normal * arrow_length
        arrow_head_length = arrow_length * 0.25
        arrow_head_width = arrow_head_length * 0.45
        arrow_head_base = arrow_tip - normal * arrow_head_length
        segments.extend((
            center,
            arrow_tip,
            arrow_tip,
            arrow_head_base + axis_u * arrow_head_width,
            arrow_tip,
            arrow_head_base - axis_u * arrow_head_width,
            arrow_tip,
            arrow_head_base + axis_v * arrow_head_width,
            arrow_tip,
            arrow_head_base - axis_v * arrow_head_width,
        ))
        vertices = np.asarray(segments, dtype=np.float32)
        color = 1.0 - np.clip(
            np.asarray(self.scene.background_color[:3], dtype=np.float32), 0.0, 1.0
        )
        colors = np.tile(color, (len(vertices), 1)).astype(np.float32)

        vao = glGenVertexArrays(1)
        vbo = glGenBuffers(1)
        glBindVertexArray(vao)
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        data = np.hstack((vertices, colors)).astype(np.float32).ravel()
        glBufferData(GL_ARRAY_BUFFER, data.nbytes, data, GL_DYNAMIC_DRAW)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(0))
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 24, ctypes.c_void_p(12))
        glEnableVertexAttribArray(1)

        glUseProgram(self.light_shader_program)
        identity = np.identity(4, dtype=np.float32)
        glUniformMatrix4fv(glGetUniformLocation(self.light_shader_program, "uModel"), 1, GL_TRUE, identity)
        glUniformMatrix4fv(glGetUniformLocation(self.light_shader_program, "uView"), 1, GL_TRUE, view_matrix)
        glUniformMatrix4fv(glGetUniformLocation(self.light_shader_program, "uProjection"), 1, GL_TRUE, proj_matrix)
        # Core Profile drivers commonly expose only a 1-pixel aliased line
        # width.  Requesting 1.5 then raises GL_INVALID_VALUE on such drivers.
        glLineWidth(1.0)
        glDrawArrays(GL_LINES, 0, len(vertices))
        glDeleteBuffers(1, [vbo])
        glDeleteVertexArrays(1, [vao])
    
    def resizeGL(self, w, h):
        """窗口大小改变"""
        glViewport(0, 0, w, h)
        self._schedule_render_fbo_rebuild()
    
    def mousePressEvent(self, event: QMouseEvent):
        """鼠标按下"""
        if self.camera_controls_enabled and event.button() == Qt.LeftButton:
            self.mouse_down = True
            self.last_mouse_pos = event.pos()
    
    def mouseReleaseEvent(self, event: QMouseEvent):
        """鼠标释放"""
        if event.button() == Qt.LeftButton:
            self.mouse_down = False
    
    def mouseMoveEvent(self, event: QMouseEvent):
        """鼠标移动"""
        if self.camera_controls_enabled and self.mouse_down:
            delta = event.pos() - self.last_mouse_pos
            dx = delta.x()
            dy = delta.y()
            
            # 检查Shift键
            if event.modifiers() & Qt.ShiftModifier:
                # 平移
                self.scene.camera.pan(dx, dy)
            else:
                # 旋转
                self.scene.camera.rotate(dx, dy)
            
            self.last_mouse_pos = event.pos()
    
    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮"""
        if not self.camera_controls_enabled:
            return
        delta = event.angleDelta().y()
        if delta > 0:
            self.scene.camera.zoom(-1)
        else:
            self.scene.camera.zoom(1)
