"""场景管理模块"""
import numpy as np
import config
from core.camera import Camera
from core.light import Light, LightManager
from core.model import Model
from utils.math_utils import quaternion_to_euler_zyx


class Scene:
    """3D场景管理"""
    
    def __init__(self):
        """初始化场景"""
        self.name = "默认场景"
        
        # 世界坐标系原点
        self.world_origin = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        
        # 相机
        self.camera = Camera()
        
        # 光源
        self.light_manager = LightManager() # 创建光源管理器
        
        # 模型列表
        self.models = []
        self.selected_model = None
        
        # 场景参数
        self.background_color = np.array(config.VIEWPORT_CLEAR_COLOR, dtype=np.float32)
        self.ambient_light = np.array([0.3, 0.3, 0.3], dtype=np.float32)
        
        # 显示选项
        self.show_grid = False
        self.show_axes = False
        self.show_light_indicators = False
        self.show_directional_light_plane = config.DIRECTIONAL_LIGHT_PLANE_ENABLED
        self.show_star_background = True
        self.selected_light = None
        self.telemetry_camera_view_active = False
        self.model_fill_strength = config.MODEL_FILL_STRENGTH
        self._telemetry_target_model = None
        self._telemetry_scene_origin = None
        self._telemetry_chaser_eci = None
        self._telemetry_target_eci = None
        self._telemetry_distance = None
        self._telemetry_light_offset = None
        self._telemetry_light = None
        self._star_background_base_radii = {}
        self._star_background_radius = None
    
    # ============= 模型管理 =============
    
    def add_model(self, model):
        """添加模型到场景"""
        self.models.append(model)
        return model
    
    def create_model(self, name="Model", model_type="cube"):
        """创建并添加模型到场景"""
        model = Model(name, model_type)
        return self.add_model(model)
    
    def remove_model(self, model):
        """移除模型"""
        if model in self.models:
            self.models.remove(model)
            if self.selected_model == model:
                self.selected_model = None
    
    def get_model(self, index):
        """获取指定模型"""
        if 0 <= index < len(self.models):
            return self.models[index]
        return None
    
    def select_model(self, model):
        """选择模型"""
        self.selected_model = model

    def get_telemetry_target_model(self):
        keyword = config.TELEMETRY_TARGET_MODEL_KEYWORD.casefold()
        return next(
            (model for model in self.models if keyword in model.name.casefold()),
            None,
        )

    def get_telemetry_camera_model(self):
        return next(
            (
                model
                for model in self.models
                if model.name == config.TELEMETRY_CAMERA_MODEL_NAME
            ),
            None,
        )

    def get_telemetry_camera_position(self):
        camera_model = self.get_telemetry_camera_model()
        if camera_model is None:
            return None
        return camera_model.transform.position.copy()

    def get_telemetry_distance(self):
        return self._telemetry_distance

    def get_telemetry_origin_eci(self):
        if self._telemetry_scene_origin is None:
            return None
        return self._telemetry_scene_origin.copy()

    def get_telemetry_chaser_eci(self):
        if self._telemetry_chaser_eci is None:
            return None
        return self._telemetry_chaser_eci.copy()

    def get_telemetry_target_eci(self):
        if self._telemetry_target_eci is None:
            return None
        return self._telemetry_target_eci.copy()

    def get_telemetry_light(self):
        return self._telemetry_light

    def fit_star_background_to_positions(self, positions):
        """Scale the star background so both telemetry objects stay inside it."""
        max_distance = max(
            float(np.linalg.norm(np.asarray(position, dtype=np.float64)))
            for position in positions
        )
        required_radius = max(
            config.STAR_BACKGROUND_MIN_RADIUS,
            max_distance * config.STAR_BACKGROUND_RANGE_MARGIN,
        )

        has_star_background = False
        for model in self.models:
            if not getattr(model, "is_star_background", False) or model.vertices is None:
                continue
            if len(model.vertices) == 0:
                continue

            has_star_background = True
            cache_key = (id(model), int(getattr(model, "geometry_version", 0)))
            base_radius = self._star_background_base_radii.get(cache_key)
            if base_radius is None or base_radius <= 0.0:
                base_radius = float(
                    np.linalg.norm(model.vertices, axis=1).max()
                )
                self._star_background_base_radii[cache_key] = base_radius

            scale_factor = required_radius / base_radius
            if scale_factor < 1e-6:
                scale_factor = 1e-6
            model.transform.set_scale(scale_factor, scale_factor, scale_factor)

        self._star_background_radius = required_radius if has_star_background else None
        return self._star_background_radius

    def ensure_camera_far_for_star_background(self):
        if self.telemetry_camera_view_active:
            self.configure_telemetry_camera_clipping()
            return
        if self._star_background_radius is None:
            return
        camera_distance = float(np.linalg.norm(self.camera.position))
        self.camera.far = max(
            config.DEFAULT_CAMERA_FAR,
            camera_distance + self._star_background_radius * 1.25,
        )

    def configure_telemetry_camera_clipping(self):
        """Use a compact clip range to maximize close-view depth precision."""
        target_model = self.get_telemetry_target_model()
        if target_model is None or target_model.vertices is None:
            return

        bounds_min, bounds_max = target_model.get_world_bounding_box()
        model_radius = 0.5 * float(np.linalg.norm(bounds_max - bounds_min))
        distance = float(
            np.linalg.norm(
                self.camera.position - target_model.transform.position
            )
        )
        # A close-range camera can sit inside the solar-array envelope even
        # while its target origin is several metres away.  Keep the near plane
        # tiny so local geometry is not sliced open; the explicit 24-bit FBO
        # depth buffer provides the precision instead.
        self.camera.near = float(np.clip(distance * 0.002, 0.01, 0.05))
        self.camera.far = max(
            self.camera.near + 10.0,
            distance + model_radius * 1.25 + 5.0,
        )

    def _get_or_create_telemetry_camera_model(self):
        camera_model = self.get_telemetry_camera_model()
        if camera_model is not None:
            return camera_model

        camera_model = self.create_model(config.TELEMETRY_CAMERA_MODEL_NAME, "sphere")
        scale = config.TELEMETRY_CAMERA_MODEL_SCALE
        camera_model.transform.set_scale(scale, scale, scale)
        camera_model.colors = np.tile(
            np.array([0.2, 0.6, 1.0], dtype=np.float32),
            (len(camera_model.vertices), 1),
        )
        camera_model.geometry_version += 1
        return camera_model

    def update_telemetry_target(
        self,
        chaser_position,
        target_position,
        reset_reference=False,
    ):
        """Update AEHF and the main-camera position using real metre offsets."""
        target_model = self.get_telemetry_target_model()
        if target_model is None:
            self._reset_telemetry_target_state()
            return None

        camera_model = self._get_or_create_telemetry_camera_model()
        chaser_eci = np.asarray(chaser_position, dtype=np.float64)
        target_eci = np.asarray(target_position, dtype=np.float64)
        new_reference = (
            reset_reference
            or target_model is not self._telemetry_target_model
            or self._telemetry_scene_origin is None
        )
        default_light = next(
            (
                light
                for light in self.light_manager.lights
                if light.name == "默认光源"
                and light.light_type == Light.LIGHT_TYPE_POINT
            ),
            None,
        )
        if default_light is None:
            default_light = next(
                (
                    light
                    for light in self.light_manager.lights
                    if light.light_type == Light.LIGHT_TYPE_POINT
                ),
                None,
            )

        if new_reference:
            if default_light is not None:
                self._telemetry_light_offset = (
                    np.asarray(default_light.position, dtype=np.float64)
                    - np.asarray(target_model.transform.position, dtype=np.float64)
                )
            self._telemetry_target_model = target_model
            self._telemetry_scene_origin = chaser_eci.copy()
            target_model.transform.set_rotation(
                *quaternion_to_euler_zyx(*config.TARGET_FIXED_QUATERNION)
            )
        else:
            camera_scene_position = chaser_eci - self._telemetry_scene_origin
            target_scene_position = target_eci - self._telemetry_scene_origin
            coordinate_limit = max(
                float(np.max(np.abs(camera_scene_position))),
                float(np.max(np.abs(target_scene_position))),
            )
            if coordinate_limit > config.TELEMETRY_SCENE_REBASE_LIMIT:
                # Rebase periodically during long simulations.  Keeping the
                # track and target near the scene origin preserves float32
                # vertex/transform precision without changing their ECI
                # values or relative geometry.
                self._telemetry_scene_origin = chaser_eci.copy()

        camera_scene_position = chaser_eci - self._telemetry_scene_origin
        target_scene_position = target_eci - self._telemetry_scene_origin
        self._telemetry_chaser_eci = chaser_eci.copy()
        self._telemetry_target_eci = target_eci.copy()
        target_model.transform.set_position(*target_scene_position)
        camera_model.transform.set_position(*camera_scene_position)
        if default_light is not None:
            if self._telemetry_light_offset is None:
                self._telemetry_light_offset = np.array(
                    [5.0, 5.0, 5.0],
                    dtype=np.float64,
                )
            default_light.position = target_scene_position + self._telemetry_light_offset
            self._telemetry_light = default_light
        else:
            self._telemetry_light = None
        self._telemetry_distance = float(
            np.linalg.norm(target_eci - chaser_eci)
        )
        self.fit_star_background_to_positions(
            (camera_scene_position, target_scene_position)
        )
        return target_model

    def _reset_telemetry_target_state(self):
        self._telemetry_target_model = None
        self._telemetry_scene_origin = None
        self._telemetry_chaser_eci = None
        self._telemetry_target_eci = None
        self._telemetry_distance = None
        self._telemetry_light_offset = None
        self._telemetry_light = None
    
    def deselect_model(self):
        """取消选择"""
        self.selected_model = None
    
    @property
    def model_count(self):
        """模型数量"""
        return len(self.models)
    
    # ============= 光源管理 =============
    
    def add_light(self, light):
        """添加光源"""
        return self.light_manager.add_light(light)
    
    def create_light(self, light_type=Light.LIGHT_TYPE_POINT, name="Light"):
        """创建并添加光源"""
        light = Light(light_type, name)
        self.light_manager.add_light(light)
        return light
    
    def remove_light(self, index):
        """移除光源"""
        light = self.get_light(index)
        removed = self.light_manager.remove_light(index)
        if removed and self.selected_light is light:
            self.selected_light = None
        return removed
    
    def get_light(self, index):
        """获取光源"""
        return self.light_manager.get_light(index)
    
    @property
    def light_count(self):
        """光源数量"""
        return self.light_manager.count
    
    def get_enabled_lights(self):
        """获取所有启用的光源"""
        return self.light_manager.get_enabled_lights()

    def select_light(self, light):
        """Select a light for editor-only visual aids."""
        self.selected_light = light if light in self.light_manager.lights else None

    def set_background_color(self, color):
        """Set the RGBA background colour, accepting RGB or RGBA values."""
        values = np.asarray(color, dtype=np.float32).reshape(-1)
        if len(values) not in (3, 4):
            raise ValueError("Background colour must contain three or four values.")
        if len(values) == 3:
            values = np.append(values, 1.0)
        self.background_color = np.clip(values, 0.0, 1.0).astype(np.float32)

    def set_star_background_visible(self, visible):
        """Show or hide star-catalog models designated as the scene background."""
        self.show_star_background = bool(visible)

    def is_model_renderable(self, model):
        """Return whether a model should be included in the viewport and bounds."""
        return model.visible and (
            self.show_star_background or not getattr(model, "is_star_background", False)
        )
    
    # ============= 场景操作 =============
    
    def get_all_bounds(
        self,
        include_hidden_star_background=False,
        exclude_star_background=False,
    ):
        """Get scene bounds, optionally retaining a hidden star background."""
        if not self.models:
            return np.array([-1, -1, -1], dtype=np.float32), np.array([1, 1, 1], dtype=np.float32)
        
        all_min = None
        all_max = None
        
        for model in self.models:
            if exclude_star_background and getattr(model, "is_star_background", False):
                continue
            if model.visible and (
                include_hidden_star_background or self.is_model_renderable(model)
            ):
                bounds_min, bounds_max = model.get_world_bounding_box()
                
                if all_min is None:
                    all_min = bounds_min.copy()
                    all_max = bounds_max.copy()
                else:
                    all_min = np.minimum(all_min, bounds_min)
                    all_max = np.maximum(all_max, bounds_max)
        
        if all_min is None:
            return np.array([-1, -1, -1], dtype=np.float32), np.array([1, 1, 1], dtype=np.float32)
        
        return all_min, all_max
    
    def frame_all(self):
        """框选所有对象"""
        bounds_min, bounds_max = self.get_all_bounds(exclude_star_background=True)
        self.camera.frame_all(bounds_min, bounds_max)
    
    def reset(self):
        """重置场景"""
        self.camera.reset()
        self.models.clear()
        self.light_manager.clear()
        self.light_manager = LightManager()
        self.selected_model = None
        self.selected_light = None
        self._reset_telemetry_target_state()
        self._star_background_base_radii.clear()
        self._star_background_radius = None
    
    def clear(self):
        """清空场景内容"""
        self.models.clear()
        self.light_manager.clear()
        self.selected_model = None
        self.selected_light = None
        self._reset_telemetry_target_state()
        self._star_background_base_radii.clear()
        self._star_background_radius = None

    def load_material(self, filepath):
        """加载材质到当前选中的模型"""
        if self.selected_model is None:
            return False, "没有选中的模型"

        return self.selected_model.load_material(filepath)
