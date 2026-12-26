# 全局配置文件
import os

# 窗口配置
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 900
APP_VERSION = "2.1.4"
WINDOW_TITLE = f"Blaze {APP_VERSION}"

# OpenGL 配置
OPENGL_VERSION = (3, 3)
ENABLE_MSAA = True  # 多重采样抗锯齿
MSAA_SAMPLES = 8
MODEL_FILL_STRENGTH = 0.55

# 渲染配置
# Default scene background.  The live value is stored on ``Scene`` so users can
# change it without restarting the application.
VIEWPORT_CLEAR_COLOR = (0.1, 0.1, 0.1, 1.0)
GRID_SIZE = 20
GRID_STEP = 1
GRID_COLOR = (0.3, 0.3, 0.3)

# 相机默认配置
DEFAULT_CAMERA_FOV = 45.0
DEFAULT_CAMERA_FOCAL_LENGTH = 12.8
DEFAULT_CAMERA_PIXEL_SIZE = (4.5, 4.5)
DEFAULT_CAMERA_RESOLUTION = (2048, 2048)
DEFAULT_CAMERA_NEAR = 0.1
DEFAULT_CAMERA_FAR = 1000.0
DEFAULT_CAMERA_DISTANCE = 10.0
DEFAULT_CAMERA_POSITION = [10.0, 8.0, 10.0]

# 光源配置
DEFAULT_LIGHT_POSITION = [5.0, 5.0, 5.0]
DEFAULT_LIGHT_INTENSITY = 1.0
DEFAULT_LIGHT_COLOR = (1.0, 1.0, 1.0)

# 交互配置
CAMERA_ROTATION_SPEED = 0.5
CAMERA_ZOOM_SPEED = 0.1
CAMERA_PAN_SPEED = 0.001

# 文件配置
SUPPORTED_MODEL_FORMATS = ['.obj', '.stl', '.step', '.stp', '.iges', '.igs']
EXPORT_FORMAT_PNG = 'png'
EXPORT_DPI = 300

# Serial star-table input
SERIAL_DEFAULT_PORT = "COM6"
SERIAL_DEFAULT_BAUD = 115200
SERIAL_STAR_RADIUS = 200.0
SERIAL_STAR_POINT_SIZE = 7.0
SERIAL_RECEIVE_MAX_ROWS = 1000000
SERIAL_MAX_POINTS = 60000
TELEMETRY_TARGET_MODEL_KEYWORD = "AEHF"
SCENE_POSITION_LIMIT = 50_000_000.0
TELEMETRY_SCENE_REBASE_LIMIT = 200.0
TELEMETRY_CAMERA_MODEL_NAME = "遥测相机"
TELEMETRY_CAMERA_MODEL_SCALE = 0.5
TARGET_FIXED_QUATERNION = (
    0.699176968878423,
    -0.714714372490453,
    -0.0138613189964874,
    0.0119497188768694,
)
STAR_BACKGROUND_MIN_RADIUS = 200.0
STAR_BACKGROUND_RANGE_MARGIN = 1.5
STAR_MAGNITUDE_MIN = -1.6
STAR_MAGNITUDE_MAX = 6.0

# Star-catalog appearance.  Temperature colours are used as a visually
# plausible fallback when the source catalogue has no spectral/colour-index
# column.  They must not be interpreted as measured stellar temperatures.
STAR_COLOR_MODE = "temperature"
STAR_TEMPERATURE_MIN_K = 2800
STAR_TEMPERATURE_MAX_K = 10000

# Editor-only directional-light visual aid.
DIRECTIONAL_LIGHT_PLANE_ENABLED = True
# Keep the editor plane at one third of its 1.8 size.
DIRECTIONAL_LIGHT_PLANE_MIN_SIZE = 2.0 / 3.0
DIRECTIONAL_LIGHT_PLANE_MAX_SIZE = 20.0 / 3.0

# 项目路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS_PATH = os.path.join(PROJECT_ROOT, 'assets')
EXPORT_PATH = os.path.join(PROJECT_ROOT, 'exports')
PICTURE_PATH = os.path.join(PROJECT_ROOT, 'picture')

# 确保导出目录存在
os.makedirs(EXPORT_PATH, exist_ok=True)
os.makedirs(PICTURE_PATH, exist_ok=True)
