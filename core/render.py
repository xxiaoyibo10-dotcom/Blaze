"""渲染引擎模块"""
import json
import os
import numpy as np
from pathlib import Path
from datetime import datetime
from PyQt5.QtCore import QObject, pyqtSignal
from OpenGL.GL import *
from PIL import Image

import config


class AnimationController:
    """动画控制器 - 处理关键帧插值"""
    
    def __init__(self):
        self.keyframes_data = {}
        self.total_frames = 0
    
    def load_from_json(self, filepath):
        """从JSON文件加载动画数据"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.total_frames = data.get('total_frames', 1000)
            self.keyframes_data = data.get('animations', {})
            
            return True, "动画配置加载成功"
        except Exception as e:
            return False, f"加载失败: {str(e)}"
    
    def apply_animation(self, scene, frame_number):
        """应用动画到场景中的模型"""
        for model_name, animation_data in self.keyframes_data.items():
            # 查找场景中的模型
            model = self._find_model_by_name(scene, model_name)
            if model is None:
                continue
            
            keyframes = animation_data.get('keyframes', [])
            if not keyframes:
                continue
            
            interpolation = animation_data.get('interpolation', 'linear')
            
            # 插值计算
            transform = self._interpolate_keyframes(keyframes, frame_number, interpolation)
            
            # 应用到模型
            if 'position' in transform:
                model.transform.set_position(*transform['position'])
            if 'rotation' in transform:
                model.transform.set_rotation(*transform['rotation'])
            if 'scale' in transform:
                model.transform.set_scale(*transform['scale'])
    
    def _find_model_by_name(self, scene, name):
        """根据名称查找模型"""
        for model in scene.models:
            if model.name == name:
                return model
        return None
    
    def _interpolate_keyframes(self, keyframes, frame, interpolation='linear'):
        """关键帧插值计算"""
        # 排序关键帧
        keyframes = sorted(keyframes, key=lambda k: k['frame'])
        
        # 找到当前帧所在的区间
        if frame <= keyframes[0]['frame']:
            return keyframes[0]
        if frame >= keyframes[-1]['frame']:
            return keyframes[-1]
        
        # 找到前后两个关键帧
        prev_kf = keyframes[0]
        next_kf = keyframes[-1]
        
        for i in range(len(keyframes) - 1):
            if keyframes[i]['frame'] <= frame <= keyframes[i + 1]['frame']:
                prev_kf = keyframes[i]
                next_kf = keyframes[i + 1]
                break
        
        # 计算插值因子
        frame_range = next_kf['frame'] - prev_kf['frame']
        if frame_range == 0:
            t = 0
        else:
            t = (frame - prev_kf['frame']) / frame_range
        
        # 应用插值方法
        if interpolation == 'ease-in-out':
            t = self._ease_in_out(t)
        elif interpolation == 'ease-in':
            t = t * t
        elif interpolation == 'ease-out':
            t = 1 - (1 - t) * (1 - t)
        # linear 不需要处理
        
        # 插值各个属性
        result = {}
        for key in ['position', 'rotation', 'scale']:
            if key in prev_kf and key in next_kf:
                prev_val = np.array(prev_kf[key])
                next_val = np.array(next_kf[key])
                result[key] = list(prev_val + (next_val - prev_val) * t)
        
        return result
    
    def _ease_in_out(self, t):
        """缓入缓出插值，三次贝塞尔曲线"""
        return 3 * t * t - 2 * t * t * t


class FrameRenderer:
    """单帧渲染器 - 使用FBO离屏渲染"""
    
    def __init__(self, gl_widget):
        self.gl_widget = gl_widget
        self.fbo = None
        self.render_texture = None
        self.depth_buffer = None
        self.width = 1920
        self.height = 1080
    
    def initialize(self, width, height):
        """初始化FBO"""
        self.width = width
        self.height = height
        
        # 确保OpenGL上下文
        self.gl_widget.makeCurrent()
        
        # 创建帧缓冲对象
        self.fbo = glGenFramebuffers(1)
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        
        # 创建纹理附件（颜色缓冲）
        self.render_texture = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.render_texture)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, width, height, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, self.render_texture, 0)
        
        # 创建深度缓冲
        self.depth_buffer = glGenRenderbuffers(1)
        glBindRenderbuffer(GL_RENDERBUFFER, self.depth_buffer)
        glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT, width, height)
        glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, self.depth_buffer)
        
        # 检查FBO完整性
        status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
        if status != GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"帧缓冲不完整: {status}")
        
        # 恢复默认帧缓冲
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        
        self.gl_widget.doneCurrent()
    
    def render_frame(self, scene):
        """渲染单帧并返回图像数据"""
        self.gl_widget.makeCurrent()
        
        # 绑定FBO
        glBindFramebuffer(GL_FRAMEBUFFER, self.fbo)
        glViewport(0, 0, self.width, self.height)
        
        # 清除缓冲
        glClearColor(*scene.background_color)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        
        # 调用GLWidget的渲染逻辑（但使用FBO）
        # 需要获取投影和视图矩阵
        from utils.math_utils import perspective_matrix
        
        aspect_ratio = self.width / self.height
        scene.camera.aspect_ratio = aspect_ratio
        
        proj_matrix = perspective_matrix(
            scene.camera.fov,
            aspect_ratio,
            scene.camera.near,
            scene.camera.far
        )
        view_matrix = scene.camera.get_view_matrix()
        
        # 绘制网格
        if scene.show_grid and self.gl_widget.vao_grid:
            self.gl_widget._draw_grid(view_matrix, proj_matrix)
        
        # 绘制坐标轴
        if scene.show_axes and self.gl_widget.vao_axes:
            self.gl_widget._draw_axes(view_matrix, proj_matrix)
        
        # 绘制模型
        for model in scene.models:
            if model.visible:
                self.gl_widget._draw_model(model, view_matrix, proj_matrix)
        
        # 绘制光源指示器
        if scene.show_light_indicators:
            for light in scene.light_manager.lights:
                if light.visible:
                    self.gl_widget._draw_light_indicator(light, view_matrix, proj_matrix)
        
        # 读取像素数据
        glReadBuffer(GL_COLOR_ATTACHMENT0)
        pixels = glReadPixels(0, 0, self.width, self.height, GL_RGBA, GL_UNSIGNED_BYTE)
        
        # 恢复默认帧缓冲
        glBindFramebuffer(GL_FRAMEBUFFER, 0)
        
        self.gl_widget.doneCurrent()
        
        # 转换为numpy数组并翻转（OpenGL坐标系Y轴向上）
        image = np.frombuffer(pixels, dtype=np.uint8).reshape(self.height, self.width, 4)
        image = np.flipud(image)
        
        return image
    
    def cleanup(self):
        """清理FBO资源"""
        if self.fbo:
            self.gl_widget.makeCurrent()
            glDeleteFramebuffers(1, [self.fbo])
            if self.render_texture:
                glDeleteTextures(1, [self.render_texture])
            if self.depth_buffer:
                glDeleteRenderbuffers(1, [self.depth_buffer])
            self.gl_widget.doneCurrent()


class ImageExporter:
    """图像导出器"""
    
    @staticmethod
    def export_frame(image_data, filepath, format='png', quality=95):
        """导出单帧图像"""
        try:
            # 转换为PIL Image
            if image_data.shape[2] == 4:  # RGBA
                img = Image.fromarray(image_data, 'RGBA')
                if format.lower() in ['jpg', 'jpeg']:
                    # JPEG不支持透明度，转换为RGB
                    img = img.convert('RGB')
            else:  # RGB
                img = Image.fromarray(image_data, 'RGB')
            
            # 保存图像
            if format.lower() in ['jpg', 'jpeg']:
                img.save(filepath, format='JPEG', quality=quality)
            elif format.lower() == 'png':
                img.save(filepath, format='PNG')
            elif format.lower() == 'bmp':
                img.save(filepath, format='BMP')
            else:
                raise ValueError(f"不支持的格式: {format}")
            
            return True, "保存成功"
        except Exception as e:
            return False, f"保存失败: {str(e)}"
    
    @staticmethod
    def generate_filename(pattern, frame_number, format='png'):
        """生成文件名"""
        try:
            filename = pattern.format(frame_number)
            if not filename.endswith(f'.{format}'):
                filename += f'.{format}'
            return filename
        except Exception as e:
            # 如果格式化失败，使用默认模式
            return f"frame_{frame_number:05d}.{format}"


class RenderEngine(QObject):
    """渲染引擎 - 管理整个渲染流程"""
    
    # 信号定义
    progress_updated = pyqtSignal(int, int)  # 当前帧, 总帧数
    render_complete = pyqtSignal(bool, str)  # 成功, 消息
    frame_rendered = pyqtSignal(int, str)     # 帧号, 文件路径
    log_message = pyqtSignal(str)             # 日志消息
    
    def __init__(self, gl_widget, scene):
        super().__init__()
        self.gl_widget = gl_widget
        self.scene = scene
        
        self.animation_controller = AnimationController()
        self.frame_renderer = None
        self.image_exporter = ImageExporter()
        
        # 渲染配置
        self.config = {
            'total_frames': 1000,
            'start_frame': 0,
            'end_frame': 1000,
            'resolution': [1920, 1080],
            'format': 'png',
            'quality': 95,
            'output_path': config.EXPORT_PATH,
            'filename_pattern': 'frame_{:05d}',
            'use_gpu': True,
            'batch_size': 1
        }
        
        # 渲染状态
        self.is_rendering = False
        self.is_paused = False
        self.should_cancel = False
    
    def load_animation(self, filepath):
        """加载动画配置"""
        success, message = self.animation_controller.load_from_json(filepath)
        if success:
            # 更新总帧数
            self.config['total_frames'] = self.animation_controller.total_frames
            self.config['end_frame'] = self.animation_controller.total_frames
        return success, message
    
    def update_config(self, config_dict):
        """更新渲染配置"""
        self.config.update(config_dict)
    
    def start_render(self):
        """开始渲染"""
        if self.is_rendering:
            return False, "渲染正在进行中"
        
        self.is_rendering = True
        self.is_paused = False
        self.should_cancel = False
        
        try:
            self._render_sequence()
            return True, "渲染完成"
        except Exception as e:
            return False, f"渲染失败: {str(e)}"
        finally:
            self.is_rendering = False
    
    def pause_render(self):
        """暂停渲染"""
        self.is_paused = True
        self.log_message.emit("渲染已暂停")
    
    def resume_render(self):
        """继续渲染"""
        self.is_paused = False
        self.log_message.emit("渲染继续")
    
    def cancel_render(self):
        """取消渲染"""
        self.should_cancel = True
        self.log_message.emit("正在取消渲染...")
    
    def _render_sequence(self):
        """渲染序列帧"""
        # 创建输出目录
        output_dir = Path(self.config['output_path'])
        if not output_dir.exists():
            output_dir.mkdir(parents=True)
        
        # 初始化帧渲染器
        width, height = self.config['resolution']
        self.frame_renderer = FrameRenderer(self.gl_widget)
        
        try:
            self.frame_renderer.initialize(width, height)
            self.log_message.emit(f"FBO初始化完成: {width}x{height}")
        except Exception as e:
            self.render_complete.emit(False, f"FBO初始化失败: {str(e)}")
            return
        
        start_frame = self.config['start_frame']
        end_frame = self.config['end_frame']
        total_frames = end_frame - start_frame
        
        self.log_message.emit(f"开始渲染 {total_frames} 帧...")
        
        rendered_count = 0
        
        try:
            for frame in range(start_frame, end_frame):
                # 检查暂停
                while self.is_paused and not self.should_cancel:
                    from PyQt5.QtCore import QThread
                    QThread.msleep(100)
                
                # 检查取消
                if self.should_cancel:
                    self.log_message.emit("渲染已取消")
                    self.render_complete.emit(False, "渲染已取消")
                    return
                
                # 应用动画
                self.animation_controller.apply_animation(self.scene, frame)
                
                # 渲染帧
                image_data = self.frame_renderer.render_frame(self.scene)
                
                # 生成文件名
                filename = self.image_exporter.generate_filename(
                    self.config['filename_pattern'],
                    frame,
                    self.config['format']
                )
                filepath = output_dir / filename
                
                # 导出图像
                success, message = self.image_exporter.export_frame(
                    image_data,
                    str(filepath),
                    self.config['format'],
                    self.config['quality']
                )
                
                if success:
                    rendered_count += 1
                    self.frame_rendered.emit(frame, str(filepath))
                    self.progress_updated.emit(rendered_count, total_frames)
                else:
                    self.log_message.emit(f"帧 {frame} 导出失败: {message}")
            
            self.log_message.emit(f"渲染完成! 共渲染 {rendered_count} 帧")
            self.render_complete.emit(True, f"成功渲染 {rendered_count} 帧")
            
        except Exception as e:
            self.log_message.emit(f"渲染错误: {str(e)}")
            self.render_complete.emit(False, f"渲染错误: {str(e)}")
        finally:
            # 清理资源
            self.frame_renderer.cleanup()
    
    def preview_frame(self, frame_number):
        """预览指定帧"""
        if self.is_rendering:
            return None, "渲染进行中无法预览"
        
        try:
            # 临时初始化帧渲染器
            width, height = self.config['resolution']
            temp_renderer = FrameRenderer(self.gl_widget)
            temp_renderer.initialize(width, height)
            
            # 应用动画
            self.animation_controller.apply_animation(self.scene, frame_number)
            
            # 渲染帧
            image_data = temp_renderer.render_frame(self.scene)
            
            # 清理
            temp_renderer.cleanup()
            
            return image_data, "预览成功"
        except Exception as e:
            return None, f"预览失败: {str(e)}"
