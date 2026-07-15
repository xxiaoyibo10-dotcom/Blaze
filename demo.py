import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *
import numpy as np
import math

class Camera:
    """3D 相机类"""
    def __init__(self):
        self.position = np.array([0.0, 0.0, 5.0])  # 相机位置
        self.target = np.array([0.0, 0.0, 0.0])    # 观察目标
        self.up = np.array([0.0, 1.0, 0.0])        # 上方向
        self.fov = 45.0                           # 视野角度
        self.near = 0.1                           # 近裁剪面
        self.far = 100.0                          # 远裁剪面
        self.aspect_ratio = 1.0                   # 宽高比
        self.rotation_x = 0.0                     # X轴旋转
        self.rotation_y = 0.0                     # Y轴旋转
        self.distance = 5.0                       # 与目标的距离
        
    def update(self):
        """更新相机位置基于旋转和距离"""
        # 计算球面坐标
        rad_x = math.radians(self.rotation_x)
        rad_y = math.radians(self.rotation_y)
        
        # 计算相机位置
        self.position[0] = self.distance * math.sin(rad_y) * math.cos(rad_x)
        self.position[1] = self.distance * math.sin(rad_x)
        self.position[2] = self.distance * math.cos(rad_y) * math.cos(rad_x)
        
        # 添加目标偏移
        self.position += self.target
        
    def apply(self):
        """应用相机变换"""
        gluLookAt(
            self.position[0], self.position[1], self.position[2],  # 相机位置
            self.target[0], self.target[1], self.target[2],        # 观察目标
            self.up[0], self.up[1], self.up[2]                     # 上方向
        )
    
    def rotate(self, dx, dy):
        """旋转相机"""
        self.rotation_x += dy * 0.5
        self.rotation_y += dx * 0.5
        
        # 限制X轴旋转角度
        self.rotation_x = max(-89.0, min(89.0, self.rotation_x))
        
    def zoom(self, amount):
        """缩放相机"""
        self.distance += amount * 0.1
        self.distance = max(0.1, min(50.0, self.distance))
        
    def pan(self, dx, dy):
        """平移相机"""
        # 计算相机右方向向量
        forward = self.target - self.position
        forward = forward / np.linalg.norm(forward)
        right = np.cross(forward, self.up)
        right = right / np.linalg.norm(right)
        
        # 计算实际上方向（与向前和向右方向垂直）
        actual_up = np.cross(right, forward)
        
        # 移动目标和相机位置
        move_speed = self.distance * 0.001
        self.target -= right * dx * move_speed
        self.target += actual_up * dy * move_speed


class Light:
    """简单光照类"""
    def __init__(self, index=0):
        self.index = index  # 光源索引 (GL_LIGHT0, GL_LIGHT1, ...)
        self.position = [2.0, 2.0, 2.0, 1.0]  # 位置 (x, y, z, w=1表示点光源)
        self.ambient = [0.2, 0.2, 0.2, 1.0]   # 环境光
        self.diffuse = [0.8, 0.8, 0.8, 1.0]   # 漫反射光
        self.specular = [1.0, 1.0, 1.0, 1.0]  # 镜面反射光
        
    def enable(self):
        """启用光照"""
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0 + self.index)
        
    def apply(self):
        """应用光照设置"""
        glLightfv(GL_LIGHT0 + self.index, GL_POSITION, self.position)
        glLightfv(GL_LIGHT0 + self.index, GL_AMBIENT, self.ambient)
        glLightfv(GL_LIGHT0 + self.index, GL_DIFFUSE, self.diffuse)
        glLightfv(GL_LIGHT0 + self.index, GL_SPECULAR, self.specular)
        
    def disable(self):
        """禁用光照"""
        glDisable(GL_LIGHT0 + self.index)


class Simple3DViewer:
    """简单的3D查看器"""
    def __init__(self, width=800, height=600):
        pygame.init()
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height), DOUBLEBUF|OPENGL)
        pygame.display.set_caption("简易3D查看器 - 类似Blender的相机与光照")
        
        # 初始化OpenGL
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        
        # 设置投影矩阵
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, width/height, 0.1, 100.0)
        
        # 创建相机和光照
        self.camera = Camera()
        self.light = Light(0)
        
        # 鼠标状态
        self.mouse_down = False
        self.last_mouse_pos = (0, 0)
        
        # 显示模式
        self.show_axes = True
        self.show_grid = True
        self.light_enabled = True
        
    def draw_axes(self):
        """绘制坐标轴"""
        glLineWidth(2.0)
        
        # X轴 (红色)
        glColor3f(1.0, 0.0, 0.0)
        glBegin(GL_LINES)
        glVertex3f(0.0, 0.0, 0.0)
        glVertex3f(2.0, 0.0, 0.0)
        glEnd()
        
        # Y轴 (绿色)
        glColor3f(0.0, 1.0, 0.0)
        glBegin(GL_LINES)
        glVertex3f(0.0, 0.0, 0.0)
        glVertex3f(0.0, 2.0, 0.0)
        glEnd()
        
        # Z轴 (蓝色)
        glColor3f(0.0, 0.0, 1.0)
        glBegin(GL_LINES)
        glVertex3f(0.0, 0.0, 0.0)
        glVertex3f(0.0, 0.0, 2.0)
        glEnd()
        
        glLineWidth(1.0)
        
    def draw_grid(self, size=10, step=1):
        """绘制网格"""
        glColor3f(0.5, 0.5, 0.5)
        glBegin(GL_LINES)
        
        # 绘制XZ平面网格
        for i in range(-size, size+1, step):
            # X方向线
            glVertex3f(i, 0, -size)
            glVertex3f(i, 0, size)
            # Z方向线
            glVertex3f(-size, 0, i)
            glVertex3f(size, 0, i)
            
        glEnd()
        
    def draw_cube(self):
        """绘制一个立方体"""
        vertices = [
            [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
            [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]
        ]
        
        faces = [
            [0, 1, 2, 3],  # 后面
            [4, 5, 6, 7],  # 前面
            [0, 1, 5, 4],  # 底面
            [2, 3, 7, 6],  # 顶面
            [0, 3, 7, 4],  # 左面
            [1, 2, 6, 5]   # 右面
        ]
        
        colors = [
            [1, 0, 0],  # 红
            [0, 1, 0],  # 绿
            [0, 0, 1],  # 蓝
            [1, 1, 0],  # 黄
            [1, 0, 1],  # 紫
            [0, 1, 1]   # 青
        ]
        
        for i, face in enumerate(faces):
            glColor3fv(colors[i])
            glBegin(GL_QUADS)
            for vertex in face:
                glVertex3fv(vertices[vertex])
            glEnd()
            
    def draw_sphere(self, radius=0.5, slices=16, stacks=16):
        """绘制一个球体"""
        glColor3f(0.8, 0.2, 0.8)
        quadric = gluNewQuadric()
        gluSphere(quadric, radius, slices, stacks)
        
    def draw_light_indicator(self):
        """绘制光源位置指示器"""
        glPushMatrix()
        glTranslatef(self.light.position[0], self.light.position[1], self.light.position[2])
        glColor3f(1.0, 1.0, 0.0)  # 黄色表示光源
        quadric = gluNewQuadric()
        gluSphere(quadric, 0.1, 8, 8)
        glPopMatrix()
        
    def handle_events(self):
        """处理事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                elif event.key == pygame.K_a:
                    self.show_axes = not self.show_axes
                elif event.key == pygame.K_g:
                    self.show_grid = not self.show_grid
                elif event.key == pygame.K_l:
                    self.light_enabled = not self.light_enabled
                    
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # 左键
                    self.mouse_down = True
                    self.last_mouse_pos = pygame.mouse.get_pos()
                elif event.button == 4:  # 滚轮上
                    self.camera.zoom(-1)
                elif event.button == 5:  # 滚轮下
                    self.camera.zoom(1)
                    
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # 左键
                    self.mouse_down = False
                    
            elif event.type == pygame.MOUSEMOTION:
                if self.mouse_down:
                    current_pos = pygame.mouse.get_pos()
                    dx = current_pos[0] - self.last_mouse_pos[0]
                    dy = current_pos[1] - self.last_mouse_pos[1]
                    
                    # 检查是否按下了Shift键（平移）
                    keys = pygame.key.get_pressed()
                    if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
                        self.camera.pan(dx, dy)
                    else:
                        self.camera.rotate(dx, dy)
                        
                    self.last_mouse_pos = current_pos
                    
        return True
    
    def draw_text(self, text, x, y):
        """在屏幕上绘制文本（简单实现）"""
        font = pygame.font.SysFont(None, 24)
        text_surface = font.render(text, True, (255, 255, 255))
        text_data = pygame.image.tostring(text_surface, "RGBA", True)
        
        glWindowPos2d(x, y)
        glDrawPixels(text_surface.get_width(), text_surface.get_height(), 
                     GL_RGBA, GL_UNSIGNED_BYTE, text_data)
    
    def render(self):
        """渲染场景"""
        # 清除缓冲
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # 设置模型视图矩阵
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        
        # 更新并应用相机
        self.camera.update()
        self.camera.apply()
        
        # 应用光照
        if self.light_enabled:
            self.light.enable()
            self.light.apply()
        else:
            glDisable(GL_LIGHTING)
        
        # 绘制场景
        if self.show_grid:
            self.draw_grid()
            
        if self.show_axes:
            self.draw_axes()
            
        # 绘制物体
        glPushMatrix()
        glTranslatef(-1.5, 0, 0)
        self.draw_cube()
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(1.5, 0, 0)
        self.draw_sphere()
        glPopMatrix()
        
        # 绘制光源指示器
        self.draw_light_indicator()
        
        # 绘制UI文本
        glDisable(GL_LIGHTING)
        self.draw_text("A: 显示/隐藏坐标轴 | G: 显示/隐藏网格 | L: 启用/禁用光照", 10, 30)
        self.draw_text("鼠标左键拖动: 旋转相机 | Shift+鼠标左键拖动: 平移相机 | 滚轮: 缩放", 10, 60)
        self.draw_text(f"相机位置: ({self.camera.position[0]:.2f}, {self.camera.position[1]:.2f}, {self.camera.position[2]:.2f})", 10, 90)
        self.draw_text(f"光照: {'开启' if self.light_enabled else '关闭'}", 10, 120)
        
        pygame.display.flip()
        
    def run(self):
        """运行主循环"""
        clock = pygame.time.Clock()
        running = True
        
        while running:
            running = self.handle_events()
            self.render()
            clock.tick(60)
            
        pygame.quit()


if __name__ == "__main__":
    # 确保安装了必要的库
    try:
        viewer = Simple3DViewer()
        viewer.run()
    except Exception as e:
        print(f"错误: {e}")
        print("\n请确保已安装以下库:")
        print("pip install pygame PyOpenGL numpy")
