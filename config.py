"""
GIS-AI SAM3 Lite - 精简版配置文件
只保留 SAM 3 所需的配置
"""
import os
from pathlib import Path


# ==================== 辅助函数 ====================
def get_env(key: str, default: str = None, cast_type: type = str):
    """从环境变量获取配置，支持类型转换"""
    value = os.environ.get(key, default)
    if value is None:
        return None
    if cast_type == bool:
        return value.lower() in ('true', '1', 'yes', 'on')
    return cast_type(value)


# ==================== 基础路径 ====================
BASE_DIR = Path(__file__).parent

# 临时文件目录
TEMP_DIR = Path(get_env('GEOAI_TEMP_DIR', str(BASE_DIR / "temp")))
RASTER_TEMP_DIR = TEMP_DIR / "raster_temp"

# 结果文件目录
RESULTS_DIR = Path(get_env('GEOAI_RESULTS_DIR', str(BASE_DIR / "results")))
GEOJSON_DIR = RESULTS_DIR / "geojson"

# ==================== 模型设置 ====================
# 设备: cuda | cpu (自动检测)
import torch
MODEL_DEVICE = get_env('GEOAI_DEVICE', 'cuda' if torch.cuda.is_available() else 'cpu')

# 每个类别的最大检测数量 (0 = 不限制, 但受模型 num_queries=200 限制)
MAX_DETECTIONS_PER_CATEGORY = int(get_env('GEOAI_MAX_DETECTIONS_PER_CATEGORY', '0'))

# ==================== 大型 GeoTIFF 处理设置 ====================
# 图像大小阈值（MB），超过此值将自动降采样
MAX_IMAGE_SIZE_MB = int(get_env('GEOAI_MAX_IMAGE_SIZE_MB', '100'))
# 最大像素数（宽x高），超过此值将自动降采样
MAX_IMAGE_PIXELS = int(get_env('GEOAI_MAX_IMAGE_PIXELS', str(4096 * 4096)))
# 显示预览的最大边长
MAX_DISPLAY_SIZE = int(get_env('GEOAI_MAX_DISPLAY_SIZE', '2048'))

# 分块处理设置（高精度模式）
TILE_SIZE = int(get_env('GEOAI_TILE_SIZE', '1024'))  # 分块大小（像素）
TILE_OVERLAP = int(get_env('GEOAI_TILE_OVERLAP', '128'))  # 分块重叠（像素）

# ==================== 建筑物规整化模型设置 ====================
# 规整化模型目录
REGULARIZATION_MODEL_DIR = BASE_DIR / "modules" / "regularization" / "saved_models_gan"
# Encoder 模型路径
REGULARIZATION_ENCODER = REGULARIZATION_MODEL_DIR / "E140000_e1"
# Generator 模型路径  
REGULARIZATION_GENERATOR = REGULARIZATION_MODEL_DIR / "E140000_net"
# 规整化批处理大小 (根据GPU显存调整: RTX 5090=48-64, RTX 4090=32, RTX 3090=24, 小显存=8-16)
REGULARIZATION_BATCH_SIZE = int(get_env('GEOAI_REGULARIZATION_BATCH_SIZE', '32'))

# ==================== 创建必要的目录 ====================
for directory in [TEMP_DIR, RASTER_TEMP_DIR, RESULTS_DIR, GEOJSON_DIR, REGULARIZATION_MODEL_DIR]:
    directory.mkdir(parents=True, exist_ok=True)
