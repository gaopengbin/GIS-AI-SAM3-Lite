# -*- coding: utf-8 -*-
"""
GeoTIFF 工具模块

支持:
- 读取 GeoTIFF 文件及其地理坐标信息
- 将 TIF 转换为 RGB 图像用于 SAM 分割
- 将分割掩膜转换为带坐标的 GeoJSON
- 坐标系转换为 WGS84 用于 Web 地图显示
- 导出为 Shapefile
- 大型 GeoTIFF 处理: 降采样（快速预览）或分块处理（高精度）
"""

import numpy as np
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple, Generator
import json
import os

# 尝试从 config 导入配置，否则使用默认值
try:
    import config
    MAX_IMAGE_SIZE_MB = getattr(config, 'MAX_IMAGE_SIZE_MB', 100)
    MAX_IMAGE_PIXELS = getattr(config, 'MAX_IMAGE_PIXELS', 4096 * 4096)
    MAX_DISPLAY_SIZE = getattr(config, 'MAX_DISPLAY_SIZE', 2048)
    TILE_SIZE = getattr(config, 'TILE_SIZE', 1024)  # 分块大小
    TILE_OVERLAP = getattr(config, 'TILE_OVERLAP', 128)  # 分块重叠
except ImportError:
    # 大型 GeoTIFF 处理阈值配置 (默认值)
    MAX_IMAGE_SIZE_MB = 100  # 图像大小阈值（MB），超过此值将自动降采样
    MAX_IMAGE_PIXELS = 4096 * 4096  # 最大像素数，超过此值将自动降采样
    MAX_DISPLAY_SIZE = 2048  # 显示预览的最大边长
    TILE_SIZE = 1024  # 分块大小（像素）
    TILE_OVERLAP = 128  # 分块重叠（像素），用于边界融合


# 大文件处理模式
class ProcessingMode:
    """大文件处理模式枚举"""
    DOWNSAMPLE = "downsample"  # 降采样：快速但精度低
    TILING = "tiling"          # 分块处理：慢但精度高
    AUTO = "auto"              # 自动选择


def check_gdal_available():
    """检查 GDAL 是否可用"""
    try:
        from osgeo import gdal, osr
        return True
    except ImportError:
        return False


def check_rasterio_available():
    """检查 rasterio 是否可用"""
    try:
        import rasterio
        return True
    except ImportError:
        return False


def check_pyproj_available():
    """检查 pyproj 是否可用"""
    try:
        import pyproj
        return True
    except ImportError:
        return False


class GeoTiffProcessor:
    """
    GeoTIFF 处理器
    
    用于读取遥感影像、提取坐标信息、转换分割结果为矢量
    支持大型 GeoTIFF 的分块处理和降采样
    """
    
    def __init__(self):
        self.has_gdal = check_gdal_available()
        self.has_rasterio = check_rasterio_available()
        self.has_pyproj = check_pyproj_available()
        
        if not self.has_gdal and not self.has_rasterio:
            print("⚠️ 警告: GDAL 和 rasterio 都未安装，GeoTIFF 功能受限")
        
        if not self.has_pyproj:
            print("⚠️ 警告: pyproj 未安装，坐标转换功能受限")
        
        # 当前加载的图像信息
        self.current_file = None
        self.geotransform = None  # (x_origin, pixel_width, 0, y_origin, 0, pixel_height)
        self.projection = None    # WKT 格式的投影信息
        self.crs = None           # CRS 字符串 (如 "EPSG:4326")
        self.image_shape = None   # (height, width, bands)
        self.bounds = None        # (min_x, min_y, max_x, max_y)
        self.bounds_wgs84 = None  # WGS84 坐标边界
        self.transformer = None   # 坐标转换器
        
        # 大型文件处理相关
        self.original_shape = None  # 原始尺寸
        self.scale_factor = 1.0     # 降采样比例
        self.is_downsampled = False # 是否已降采样
        
        # 分辨率信息
        self.pixel_size = None      # 像素分辨率 (米)
        self.recommended_tile_size = None  # 推荐分块尺寸
    
    def _calculate_resolution_info(self, transform) -> Dict[str, Any]:
        """
        根据 geotransform 计算分辨率信息和推荐分块尺寸
        
        Args:
            transform: rasterio Affine 或 GDAL geotransform
            
        Returns:
            包含分辨率和分块建议的字典
        """
        # 获取像素大小
        if hasattr(transform, 'a'):
            # rasterio Affine
            pixel_width = abs(transform.a)
            pixel_height = abs(transform.e)
        else:
            # GDAL tuple
            pixel_width = abs(transform[1])
            pixel_height = abs(transform[5])
        
        # 取平均值作为分辨率
        pixel_size = (pixel_width + pixel_height) / 2
        self.pixel_size = pixel_size
        
        # 判断单位（简单启发式：如果值很小可能是度，否则是米）
        is_degree = pixel_size < 0.01
        
        if is_degree:
            # 经纬度坐标，转换为近似米（在赤道附近 1度≈111km）
            pixel_size_m = pixel_size * 111000
            unit = "度"
            display_size = f"{pixel_size:.8f}"
        else:
            pixel_size_m = pixel_size
            unit = "米"
            display_size = f"{pixel_size:.4f}"
        
        # 根据分辨率计算推荐分块尺寸
        # 目标：每个分块覆盖约 200m x 200m 的地面范围（适合建筑物检测）
        target_ground_size = 200  # 米
        
        # 计算需要的像素数
        ideal_tile_pixels = int(target_ground_size / pixel_size_m)
        
        # 限制在合理范围内 (512 ~ 2048)
        min_tile = 512
        max_tile = 2048
        
        if ideal_tile_pixels < min_tile:
            recommended_tile = min_tile
            note = f"分辨率较低，使用最小分块 {min_tile}"
        elif ideal_tile_pixels > max_tile:
            recommended_tile = max_tile
            note = f"分辨率较高，使用最大分块 {max_tile}"
        else:
            # 取最接近的 2 的幂次方
            import math
            power = round(math.log2(ideal_tile_pixels))
            recommended_tile = 2 ** power
            recommended_tile = max(min_tile, min(max_tile, recommended_tile))
            note = f"根据分辨率自动计算"
        
        self.recommended_tile_size = recommended_tile
        
        # 计算分块覆盖的实际地面范围
        ground_coverage = recommended_tile * pixel_size_m
        
        # 推荐重叠（50%）
        recommended_overlap = recommended_tile // 2
        
        return {
            "pixel_size": pixel_size,
            "pixel_size_display": display_size,
            "pixel_size_m": round(pixel_size_m, 4),
            "unit": unit,
            "is_geographic": is_degree,
            "recommended_tile_size": recommended_tile,
            "recommended_tile_overlap": recommended_overlap,
            "ground_coverage_m": round(ground_coverage, 2),
            "note": note
        }
    
    def _get_file_info(self, file_path: Path) -> Dict[str, Any]:
        """获取 GeoTIFF 文件基本信息（不加载数据）"""
        info = {
            "file_size_mb": file_path.stat().st_size / (1024 * 1024),
            "width": 0,
            "height": 0,
            "bands": 0,
            "dtype": None,
            "estimated_memory_mb": 0
        }
        
        if self.has_rasterio:
            import rasterio
            with rasterio.open(file_path) as src:
                info["width"] = src.width
                info["height"] = src.height
                info["bands"] = src.count
                info["dtype"] = str(src.dtypes[0])
                # 估算内存占用 (假设转换为 float32 RGB)
                info["estimated_memory_mb"] = (src.width * src.height * 3 * 4) / (1024 * 1024)
        elif self.has_gdal:
            from osgeo import gdal
            ds = gdal.Open(str(file_path))
            if ds:
                info["width"] = ds.RasterXSize
                info["height"] = ds.RasterYSize
                info["bands"] = ds.RasterCount
                band = ds.GetRasterBand(1)
                info["dtype"] = gdal.GetDataTypeName(band.DataType)
                info["estimated_memory_mb"] = (ds.RasterXSize * ds.RasterYSize * 3 * 4) / (1024 * 1024)
                ds = None
        
        return info
    
    def _calculate_downsample_factor(self, width: int, height: int) -> float:
        """计算降采样因子"""
        total_pixels = width * height
        
        if total_pixels <= MAX_IMAGE_PIXELS:
            return 1.0
        
        # 计算需要的降采样因子
        factor = np.sqrt(total_pixels / MAX_IMAGE_PIXELS)
        
        # 确保最大边不超过限制
        max_side = max(width, height)
        if max_side > MAX_DISPLAY_SIZE:
            side_factor = max_side / MAX_DISPLAY_SIZE
            factor = max(factor, side_factor)
        
        return factor
    
    def read_geotiff(self, file_path: str, max_size: int = None, force_downsample: bool = False) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        读取 GeoTIFF 文件，自动处理大型文件
        
        Args:
            file_path: TIF 文件路径
            max_size: 最大边长限制（可选，默认使用全局配置）
            force_downsample: 是否强制降采样
            
        Returns:
            (rgb_image, geo_info) - RGB 图像数组和地理信息字典
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 获取文件信息
        file_info = self._get_file_info(file_path)
        file_size_mb = file_info["file_size_mb"]
        width = file_info["width"]
        height = file_info["height"]
        
        print(f"📂 文件信息: {file_path.name}")
        print(f"   文件大小: {file_size_mb:.1f} MB")
        print(f"   原始尺寸: {width}x{height} ({file_info['bands']} 波段)")
        
        # 判断是否需要降采样
        need_downsample = (
            force_downsample or 
            file_size_mb > MAX_IMAGE_SIZE_MB or 
            (width * height) > MAX_IMAGE_PIXELS
        )
        
        if need_downsample:
            # 计算降采样因子
            target_max_size = max_size or MAX_DISPLAY_SIZE
            self.scale_factor = self._calculate_downsample_factor(width, height)
            self.original_shape = (height, width)
            self.is_downsampled = True
            
            print(f"   ⚠️ 大型文件，启用降采样 (缩放因子: {self.scale_factor:.2f})")
            
            if self.has_rasterio:
                return self._read_with_rasterio_downsampled(file_path, self.scale_factor)
            elif self.has_gdal:
                return self._read_with_gdal_downsampled(file_path, self.scale_factor)
            else:
                return self._read_with_pil(file_path)
        else:
            self.scale_factor = 1.0
            self.is_downsampled = False
            self.original_shape = None
            
            if self.has_rasterio:
                return self._read_with_rasterio(file_path)
            elif self.has_gdal:
                return self._read_with_gdal(file_path)
            else:
                return self._read_with_pil(file_path)
    
    def _read_with_rasterio_downsampled(self, file_path: Path, scale_factor: float) -> Tuple[np.ndarray, Dict[str, Any]]:
        """使用 rasterio 读取并降采样（内存高效）"""
        import rasterio
        from rasterio.enums import Resampling
        
        print(f"📂 使用 rasterio 降采样读取: {file_path.name}")
        
        with rasterio.open(file_path) as src:
            # 计算目标尺寸
            new_height = int(src.height / scale_factor)
            new_width = int(src.width / scale_factor)
            
            # 使用 out_shape 参数进行降采样读取（不会加载全部数据到内存）
            bands = src.read(
                out_shape=(src.count, new_height, new_width),
                resampling=Resampling.bilinear
            )
            
            # 更新 geotransform 以反映降采样
            original_transform = src.transform
            # 调整像素大小
            new_transform = rasterio.Affine(
                original_transform.a * scale_factor,  # pixel width
                original_transform.b,
                original_transform.c,  # x origin
                original_transform.d,
                original_transform.e * scale_factor,  # pixel height (negative)
                original_transform.f   # y origin
            )
            
            self.geotransform = new_transform
            self.projection = src.crs.to_wkt() if src.crs else None
            self.crs = str(src.crs) if src.crs else None
            self.image_shape = (new_height, new_width, src.count)
            self.bounds = src.bounds
            self.current_file = str(file_path)
            
            # 保存原始 transform 用于坐标转换
            self._original_transform = original_transform
            
            rgb_image = self._bands_to_rgb(bands)
            
            self._setup_transformer()
            bounds_wgs84 = self._get_bounds_wgs84()
            
            # 计算分辨率信息（基于原始transform）
            resolution_info = self._calculate_resolution_info(original_transform)
            
            geo_info = {
                "file": str(file_path),
                "crs": self.crs,
                "bounds": {
                    "min_x": self.bounds.left,
                    "min_y": self.bounds.bottom,
                    "max_x": self.bounds.right,
                    "max_y": self.bounds.top
                },
                "bounds_wgs84": bounds_wgs84,
                "size": {
                    "width": new_width,
                    "height": new_height,
                    "bands": src.count
                },
                "original_size": {
                    "width": src.width,
                    "height": src.height
                },
                "scale_factor": scale_factor,
                "is_downsampled": True,
                "transform": list(self.geotransform)[:6] if self.geotransform else None,
                "resolution": resolution_info
            }
            
            print(f"   ✓ 降采样尺寸: {new_width}x{new_height}")
            print(f"   ✓ CRS: {self.crs}")
            print(f"   ✓ 分辨率: {resolution_info['pixel_size_display']} {resolution_info['unit']}")
            print(f"   ✓ 推荐分块: {resolution_info['recommended_tile_size']}px ({resolution_info['ground_coverage_m']}m)")
            
            return rgb_image, geo_info
    
    def _read_with_gdal_downsampled(self, file_path: Path, scale_factor: float) -> Tuple[np.ndarray, Dict[str, Any]]:
        """使用 GDAL 读取并降采样"""
        from osgeo import gdal, osr
        
        print(f"📂 使用 GDAL 降采样读取: {file_path.name}")
        
        ds = gdal.Open(str(file_path))
        if ds is None:
            raise RuntimeError(f"GDAL 无法打开文件: {file_path}")
        
        # 计算目标尺寸
        new_width = int(ds.RasterXSize / scale_factor)
        new_height = int(ds.RasterYSize / scale_factor)
        
        # 获取原始地理信息
        original_transform = ds.GetGeoTransform()
        self.projection = ds.GetProjection()
        
        # 调整 geotransform
        self.geotransform = (
            original_transform[0],  # x origin
            original_transform[1] * scale_factor,  # pixel width
            original_transform[2],
            original_transform[3],  # y origin
            original_transform[4],
            original_transform[5] * scale_factor   # pixel height
        )
        
        self._original_transform = original_transform
        
        # 读取并降采样
        bands = []
        for i in range(1, ds.RasterCount + 1):
            band = ds.GetRasterBand(i)
            # 使用 ReadAsArray 的 buf_xsize/buf_ysize 进行降采样
            data = band.ReadAsArray(buf_xsize=new_width, buf_ysize=new_height)
            bands.append(data)
        
        bands = np.array(bands)
        
        # 更新元数据
        self.image_shape = (new_height, new_width, ds.RasterCount)
        x_origin, pixel_width, _, y_origin, _, pixel_height = self.geotransform
        self.bounds = (
            x_origin,
            y_origin + ds.RasterYSize * original_transform[5],
            x_origin + ds.RasterXSize * original_transform[1],
            y_origin
        )
        self.current_file = str(file_path)
        
        # 获取 CRS
        if self.projection:
            srs = osr.SpatialReference(wkt=self.projection)
            auth = srs.GetAttrValue("AUTHORITY", 1)
            self.crs = f"{srs.GetAttrValue('AUTHORITY', 0)}:{auth}" if auth else None
        
        rgb_image = self._bands_to_rgb(bands)
        
        geo_info = {
            "file": str(file_path),
            "crs": self.crs,
            "bounds": {
                "min_x": self.bounds[0],
                "min_y": self.bounds[1],
                "max_x": self.bounds[2],
                "max_y": self.bounds[3]
            },
            "size": {
                "width": new_width,
                "height": new_height,
                "bands": ds.RasterCount
            },
            "original_size": {
                "width": ds.RasterXSize,
                "height": ds.RasterYSize
            },
            "scale_factor": scale_factor,
            "is_downsampled": True,
            "transform": list(self.geotransform)
        }
        
        # 计算分辨率信息
        resolution_info = self._calculate_resolution_info(original_transform)
        geo_info["resolution"] = resolution_info
        
        ds = None
        
        print(f"   ✓ 降采样尺寸: {new_width}x{new_height}")
        print(f"   ✓ CRS: {self.crs}")
        print(f"   ✓ 分辨率: {resolution_info['pixel_size_display']} {resolution_info['unit']}")
        print(f"   ✓ 推荐分块: {resolution_info['recommended_tile_size']}px ({resolution_info['ground_coverage_m']}m)")
        
        return rgb_image, geo_info
    
    def _read_with_rasterio(self, file_path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        """使用 rasterio 读取"""
        import rasterio
        from rasterio.crs import CRS
        
        print(f"📂 使用 rasterio 读取: {file_path.name}")
        
        with rasterio.open(file_path) as src:
            # 读取波段数据
            bands = src.read()  # (bands, height, width)
            
            # 获取地理信息
            self.geotransform = src.transform
            self.projection = src.crs.to_wkt() if src.crs else None
            self.crs = str(src.crs) if src.crs else None
            self.image_shape = (src.height, src.width, src.count)
            self.bounds = src.bounds  # BoundingBox(left, bottom, right, top)
            self.current_file = str(file_path)
            
            # 转换为 RGB
            rgb_image = self._bands_to_rgb(bands)
            
            # 创建坐标转换器并计算 WGS84 边界
            self._setup_transformer()
            bounds_wgs84 = self._get_bounds_wgs84()
            
            # 计算分辨率信息
            resolution_info = self._calculate_resolution_info(src.transform)
            
            geo_info = {
                "file": str(file_path),
                "crs": self.crs,
                "bounds": {
                    "min_x": self.bounds.left,
                    "min_y": self.bounds.bottom,
                    "max_x": self.bounds.right,
                    "max_y": self.bounds.top
                },
                "bounds_wgs84": bounds_wgs84,
                "size": {
                    "width": src.width,
                    "height": src.height,
                    "bands": src.count
                },
                "transform": list(self.geotransform)[:6] if self.geotransform else None,
                "resolution": resolution_info
            }
            
            print(f"   ✓ 尺寸: {src.width}x{src.height}, 波段: {src.count}")
            print(f"   ✓ CRS: {self.crs}")
            print(f"   ✓ 分辨率: {resolution_info['pixel_size_display']} {resolution_info['unit']}")
            print(f"   ✓ 推荐分块: {resolution_info['recommended_tile_size']}px ({resolution_info['ground_coverage_m']}m)")
            
            return rgb_image, geo_info
    
    def _read_with_gdal(self, file_path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        """使用 GDAL 读取"""
        from osgeo import gdal, osr
        
        print(f"📂 使用 GDAL 读取: {file_path.name}")
        
        ds = gdal.Open(str(file_path))
        if ds is None:
            raise RuntimeError(f"GDAL 无法打开文件: {file_path}")
        
        # 获取地理信息
        self.geotransform = ds.GetGeoTransform()
        self.projection = ds.GetProjection()
        self.image_shape = (ds.RasterYSize, ds.RasterXSize, ds.RasterCount)
        self.current_file = str(file_path)
        
        # 计算边界
        x_origin, pixel_width, _, y_origin, _, pixel_height = self.geotransform
        width, height = ds.RasterXSize, ds.RasterYSize
        self.bounds = (
            x_origin,  # min_x
            y_origin + height * pixel_height,  # min_y (pixel_height 通常为负)
            x_origin + width * pixel_width,    # max_x
            y_origin   # max_y
        )
        
        # 获取 CRS
        if self.projection:
            srs = osr.SpatialReference(wkt=self.projection)
            self.crs = srs.GetAttrValue("AUTHORITY", 0) + ":" + srs.GetAttrValue("AUTHORITY", 1) if srs.GetAttrValue("AUTHORITY", 1) else None
        
        # 读取所有波段
        bands = []
        for i in range(1, ds.RasterCount + 1):
            band = ds.GetRasterBand(i)
            bands.append(band.ReadAsArray())
        
        bands = np.array(bands)
        rgb_image = self._bands_to_rgb(bands)
        
        geo_info = {
            "file": str(file_path),
            "crs": self.crs,
            "bounds": {
                "min_x": self.bounds[0],
                "min_y": self.bounds[1],
                "max_x": self.bounds[2],
                "max_y": self.bounds[3]
            },
            "size": {
                "width": ds.RasterXSize,
                "height": ds.RasterYSize,
                "bands": ds.RasterCount
            },
            "transform": list(self.geotransform)
        }
        
        ds = None  # 关闭文件
        
        print(f"   ✓ 尺寸: {geo_info['size']['width']}x{geo_info['size']['height']}")
        print(f"   ✓ CRS: {self.crs}")
        
        return rgb_image, geo_info
    
    def _read_with_pil(self, file_path: Path) -> Tuple[np.ndarray, Dict[str, Any]]:
        """使用 PIL 读取（无地理信息）"""
        from PIL import Image
        
        print(f"📂 使用 PIL 读取: {file_path.name}")
        print("   ⚠️ 无法获取地理坐标信息")
        
        img = Image.open(file_path)
        rgb_image = np.array(img.convert('RGB'))
        
        self.image_shape = rgb_image.shape
        self.current_file = str(file_path)
        
        geo_info = {
            "file": str(file_path),
            "crs": None,
            "bounds": None,
            "size": {
                "width": rgb_image.shape[1],
                "height": rgb_image.shape[0],
                "bands": rgb_image.shape[2] if len(rgb_image.shape) > 2 else 1
            },
            "transform": None
        }
        
        return rgb_image, geo_info
    
    def _bands_to_rgb(self, bands: np.ndarray) -> np.ndarray:
        """
        将多波段数据转换为 RGB 图像
        
        支持:
        - 单波段: 灰度图转 RGB
        - 3 波段: 假设为 RGB
        - 4 波段: 假设为 RGBΑ 或 RGBA，取前3个
        - 多波段: 取 3,2,1 波段作为 RGB（遥感常见）
        """
        if bands.ndim == 2:
            # 单波段灰度图
            bands = np.stack([bands, bands, bands], axis=0)
        
        num_bands = bands.shape[0]
        
        if num_bands == 1:
            # 单波段
            rgb = np.stack([bands[0], bands[0], bands[0]], axis=-1)
        elif num_bands == 3:
            # RGB
            rgb = np.transpose(bands, (1, 2, 0))
        elif num_bands == 4:
            # RGBA，取前3个
            rgb = np.transpose(bands[:3], (1, 2, 0))
        elif num_bands >= 4:
            # 多光谱，尝试 4,3,2 (NIR, Red, Green) 或 3,2,1 (RGB)
            # 这里使用 3,2,1 作为默认
            rgb = np.transpose(bands[[2, 1, 0]], (1, 2, 0))
        else:
            # 其他情况，取前3个或补充
            if num_bands < 3:
                padded = np.zeros((3, bands.shape[1], bands.shape[2]), dtype=bands.dtype)
                padded[:num_bands] = bands
                rgb = np.transpose(padded, (1, 2, 0))
            else:
                rgb = np.transpose(bands[:3], (1, 2, 0))
        
        # 归一化到 0-255
        rgb = self._normalize_to_uint8(rgb)
        
        return rgb
    
    def _normalize_to_uint8(self, image: np.ndarray) -> np.ndarray:
        """将图像归一化到 0-255 uint8"""
        if image.dtype == np.uint8:
            return image
        
        # 处理可能的 NoData 值
        valid_mask = ~np.isnan(image) & (image != -9999) & (image != 0)
        
        if valid_mask.sum() == 0:
            return np.zeros(image.shape, dtype=np.uint8)
        
        # 使用百分位数进行拉伸（避免异常值影响）
        valid_values = image[valid_mask]
        p2, p98 = np.percentile(valid_values, [2, 98])
        
        # 线性拉伸
        image = np.clip((image - p2) / (p98 - p2 + 1e-8) * 255, 0, 255)
        
        return image.astype(np.uint8)
    
    def _setup_transformer(self):
        """设置坐标转换器 (原始CRS -> WGS84)"""
        if not self.has_pyproj or not self.crs:
            self.transformer = None
            return
        
        try:
            import pyproj
            
            # 检查是否已经是 WGS84
            if 'EPSG:4326' in self.crs.upper() or 'WGS 84' in self.crs.upper():
                self.transformer = None  # 不需要转换
                return
            
            # 创建转换器
            self.transformer = pyproj.Transformer.from_crs(
                self.crs,
                "EPSG:4326",
                always_xy=True
            )
            print(f"   ✓ 已创建坐标转换器: {self.crs} -> WGS84")
        except Exception as e:
            print(f"   ⚠️ 创建坐标转换器失败: {e}")
            self.transformer = None
    
    def _get_bounds_wgs84(self) -> Optional[Dict[str, float]]:
        """获取 WGS84 坐标系的边界"""
        if self.bounds is None:
            return None
        
        # 获取原始边界
        if self.has_rasterio:
            min_x, min_y = self.bounds.left, self.bounds.bottom
            max_x, max_y = self.bounds.right, self.bounds.top
        else:
            min_x, min_y, max_x, max_y = self.bounds
        
        # 如果有转换器，转换坐标
        if self.transformer:
            try:
                # 转换四个角点
                corners = [
                    (min_x, min_y),
                    (min_x, max_y),
                    (max_x, min_y),
                    (max_x, max_y)
                ]
                transformed = [self.transformer.transform(x, y) for x, y in corners]
                
                lons = [p[0] for p in transformed]
                lats = [p[1] for p in transformed]
                
                self.bounds_wgs84 = {
                    "min_lon": min(lons),
                    "min_lat": min(lats),
                    "max_lon": max(lons),
                    "max_lat": max(lats)
                }
            except Exception as e:
                print(f"   ⚠️ 坐标转换失败: {e}")
                self.bounds_wgs84 = None
        else:
            # 假设已经是 WGS84
            self.bounds_wgs84 = {
                "min_lon": min_x,
                "min_lat": min_y,
                "max_lon": max_x,
                "max_lat": max_y
            }
        
        return self.bounds_wgs84
    
    def transform_geometry_to_wgs84(self, geometry: Dict) -> Dict:
        """将 GeoJSON geometry 转换为 WGS84"""
        if not self.transformer:
            return geometry
        
        geom_type = geometry.get("type", "")
        coords = geometry.get("coordinates", [])
        
        def transform_point(point):
            if len(point) >= 2:
                lon, lat = self.transformer.transform(point[0], point[1])
                return [lon, lat] + list(point[2:]) if len(point) > 2 else [lon, lat]
            return point
        
        def transform_ring(ring):
            return [transform_point(p) for p in ring]
        
        def transform_polygon(polygon):
            return [transform_ring(ring) for ring in polygon]
        
        try:
            if geom_type == "Point":
                new_coords = transform_point(coords)
            elif geom_type == "LineString":
                new_coords = transform_ring(coords)
            elif geom_type == "Polygon":
                new_coords = transform_polygon(coords)
            elif geom_type == "MultiPoint":
                new_coords = [transform_point(p) for p in coords]
            elif geom_type == "MultiLineString":
                new_coords = [transform_ring(ring) for ring in coords]
            elif geom_type == "MultiPolygon":
                new_coords = [transform_polygon(poly) for poly in coords]
            else:
                new_coords = coords
            
            return {"type": geom_type, "coordinates": new_coords}
        except Exception as e:
            print(f"   ⚠️ 几何转换失败: {e}")
            return geometry
    
    def pixel_to_geo(self, x: int, y: int) -> Tuple[float, float]:
        """
        将像素坐标转换为地理坐标
        
        Args:
            x: 像素列号
            y: 像素行号
            
        Returns:
            (geo_x, geo_y) 地理坐标
        """
        if self.geotransform is None:
            return (x, y)
        
        # 如果是降采样的图像，需要使用原始 transform
        transform = getattr(self, '_original_transform', self.geotransform)
        
        # 如果有降采样，将像素坐标映射回原始坐标
        if self.is_downsampled and self.scale_factor != 1.0:
            x = x * self.scale_factor
            y = y * self.scale_factor
        
        if self.has_rasterio:
            # rasterio 的 transform
            import rasterio
            geo_x, geo_y = rasterio.transform.xy(transform, y, x)
        else:
            # GDAL 的 geotransform
            x_origin, pixel_width, x_rot, y_origin, y_rot, pixel_height = transform[:6]
            geo_x = x_origin + x * pixel_width + y * x_rot
            geo_y = y_origin + x * y_rot + y * pixel_height
        
        return (geo_x, geo_y)
    
    def mask_to_geojson(
        self, 
        mask: np.ndarray, 
        label: str = "detected",
        score: float = 1.0,
        simplify_tolerance: float = None
    ) -> Dict[str, Any]:
        """
        将分割掩膜转换为 GeoJSON Feature
        
        对于降采样的图像，会自动将坐标映射回原始地理坐标。
        
        Args:
            mask: 二值掩膜数组
            label: 类别标签
            score: 置信度分数
            simplify_tolerance: 简化容差（地理单位），None 表示自动计算合适的值，0 表示不简化
            
        Returns:
            GeoJSON Feature 字典
        """
        try:
            from rasterio.features import shapes
            from shapely.geometry import shape, mapping
            from shapely.ops import unary_union
        except ImportError:
            print("⚠️ 需要安装 rasterio 和 shapely: pip install rasterio shapely")
            return None
        
        # 确保是二值掩膜
        mask_binary = (mask > 0).astype(np.uint8)
        
        # 使用正确的 transform（考虑降采样）
        if self.is_downsampled and hasattr(self, '_original_transform'):
            transform = self._original_transform
            import rasterio
            # 调整 transform 以匹配降采样后的 mask 尺寸
            adjusted_transform = rasterio.Affine(
                transform.a * self.scale_factor,
                transform.b,
                transform.c,
                transform.d,
                transform.e * self.scale_factor,
                transform.f
            )
            pixel_size = abs(transform.a * self.scale_factor)
        else:
            adjusted_transform = self.geotransform
            if hasattr(self.geotransform, 'a'):
                pixel_size = abs(self.geotransform.a)
            elif self.geotransform:
                pixel_size = abs(self.geotransform[1])
            else:
                pixel_size = 1.0
        
        # 提取多边形
        polygons = []
        for geom, value in shapes(mask_binary, transform=adjusted_transform):
            if value == 1:
                poly = shape(geom)
                if poly.is_valid and poly.area > 0:
                    polygons.append(poly)
        
        if not polygons:
            return None
        
        # 合并多边形
        merged = unary_union(polygons)
        
        # 计算合适的简化容差
        # simplify_tolerance: None = 不简化（保持原始精度），> 0 = 使用指定容差
        if simplify_tolerance is None or simplify_tolerance == 0:
            # 不简化，保持原始精度
            actual_tolerance = 0
        else:
            actual_tolerance = simplify_tolerance
        
        if actual_tolerance > 0:
            merged = merged.simplify(actual_tolerance, preserve_topology=True)
        
        # 创建 GeoJSON Feature
        feature = {
            "type": "Feature",
            "properties": {
                "label": label,
                "score": round(score, 4),
                "area_sqm": round(merged.area, 2) if hasattr(merged, 'area') else 0
            },
            "geometry": mapping(merged)
        }
        
        return feature
    
    def masks_to_geojson(
        self,
        masks: List[np.ndarray],
        labels: List[str] = None,
        scores: List[float] = None,
        simplify_tolerance: float = None,
        to_wgs84: bool = True
    ) -> Dict[str, Any]:
        """
        将多个掩膜转换为 GeoJSON FeatureCollection
        
        Args:
            masks: 掩膜数组列表
            labels: 类别标签列表
            scores: 置信度列表
            simplify_tolerance: 简化容差（地理单位），None=自动，0=不简化
            to_wgs84: 是否转换为 WGS84 坐标系
            
        Returns:
            GeoJSON FeatureCollection 字典
        """
        if labels is None:
            labels = ["detected"] * len(masks)
        if scores is None:
            scores = [1.0] * len(masks)
        
        features = []
        for i, (mask, label, score) in enumerate(zip(masks, labels, scores)):
            feature = self.mask_to_geojson(mask, label, score, simplify_tolerance)
            if feature:
                feature["properties"]["id"] = i
                # 转换为 WGS84
                if to_wgs84 and self.transformer and feature.get("geometry"):
                    feature["geometry"] = self.transform_geometry_to_wgs84(feature["geometry"])
                features.append(feature)
        
        # 确定输出 CRS
        output_crs = "EPSG:4326" if (to_wgs84 and self.transformer) or not self.crs else self.crs
        
        geojson = {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {
                    "name": output_crs or "urn:ogc:def:crs:OGC:1.3:CRS84"
                }
            },
            "features": features
        }
        
        return geojson
    
    def save_geojson(self, geojson: Dict, output_path: str) -> str:
        """保存 GeoJSON 到文件"""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(geojson, f, ensure_ascii=False, indent=2)
        
        print(f"✓ GeoJSON 已保存: {output_path}")
        return str(output_path)
    
    def get_map_bounds(self) -> Optional[List[List[float]]]:
        """
        获取地图显示范围 (用于 Leaflet)
        
        Returns:
            [[south, west], [north, east]] 格式的边界
        """
        if self.bounds is None:
            return None
        
        if self.has_rasterio:
            # rasterio BoundingBox
            return [
                [self.bounds.bottom, self.bounds.left],
                [self.bounds.top, self.bounds.right]
            ]
        else:
            # GDAL 格式 (min_x, min_y, max_x, max_y)
            return [
                [self.bounds[1], self.bounds[0]],
                [self.bounds[3], self.bounds[2]]
            ]
    
    # ==================== 分块处理方法 ====================
    
    def get_tile_grid(self, width: int, height: int, 
                      tile_size: int = None, overlap: int = None) -> List[Dict[str, int]]:
        """
        计算分块网格
        
        Args:
            width: 图像宽度
            height: 图像高度
            tile_size: 分块大小（默认使用配置）
            overlap: 重叠大小（默认使用配置）
            
        Returns:
            分块列表，每个元素包含 {x, y, width, height, col, row}
        """
        tile_size = tile_size or TILE_SIZE
        overlap = overlap or TILE_OVERLAP
        step = tile_size - overlap
        
        tiles = []
        row = 0
        y = 0
        while y < height:
            col = 0
            x = 0
            tile_h = min(tile_size, height - y)
            
            while x < width:
                tile_w = min(tile_size, width - x)
                tiles.append({
                    "x": x,
                    "y": y,
                    "width": tile_w,
                    "height": tile_h,
                    "col": col,
                    "row": row
                })
                x += step
                col += 1
                if x + overlap >= width:
                    break
            
            y += step
            row += 1
            if y + overlap >= height:
                break
        
        return tiles
    
    def read_tile(self, file_path: str, x: int, y: int, 
                  width: int, height: int) -> np.ndarray:
        """
        读取图像的一个分块（窗口读取，内存高效）
        
        Args:
            file_path: GeoTIFF 文件路径
            x, y: 分块左上角坐标
            width, height: 分块尺寸
            
        Returns:
            RGB 图像数组
        """
        if not self.has_rasterio:
            raise RuntimeError("分块读取需要 rasterio 库")
        
        import rasterio
        from rasterio.windows import Window
        
        with rasterio.open(file_path) as src:
            window = Window(x, y, width, height)
            bands = src.read(window=window)
            rgb = self._bands_to_rgb(bands)
            return rgb
    
    def iter_tiles(self, file_path: str, tile_size: int = None, 
                   overlap: int = None) -> Generator[Tuple[np.ndarray, Dict], None, None]:
        """
        迭代读取图像分块（生成器，内存高效）
        
        Args:
            file_path: GeoTIFF 文件路径
            tile_size: 分块大小
            overlap: 重叠大小
            
        Yields:
            (tile_image, tile_info) 元组
        """
        if not self.has_rasterio:
            raise RuntimeError("分块读取需要 rasterio 库")
        
        import rasterio
        from rasterio.windows import Window
        
        file_path = Path(file_path)
        
        with rasterio.open(file_path) as src:
            width, height = src.width, src.height
            tiles = self.get_tile_grid(width, height, tile_size, overlap)
            
            print(f"📦 分块处理: {len(tiles)} 个分块 ({tile_size or TILE_SIZE}x{tile_size or TILE_SIZE})")
            
            for i, tile in enumerate(tiles):
                window = Window(tile["x"], tile["y"], tile["width"], tile["height"])
                bands = src.read(window=window)
                rgb = self._bands_to_rgb(bands)
                
                # 计算分块的地理范围
                tile_transform = src.window_transform(window)
                
                tile_info = {
                    **tile,
                    "index": i,
                    "total": len(tiles),
                    "transform": tile_transform,
                    "progress": (i + 1) / len(tiles)
                }
                
                yield rgb, tile_info
    
    def merge_tile_masks(self, tile_masks: List[Tuple[np.ndarray, Dict]], 
                         output_shape: Tuple[int, int]) -> np.ndarray:
        """
        合并分块的掩膜结果
        
        Args:
            tile_masks: [(mask, tile_info), ...] 列表
            output_shape: 输出掩膜的形状 (height, width)
            
        Returns:
            合并后的完整掩膜
        """
        height, width = output_shape
        merged = np.zeros((height, width), dtype=np.float32)
        weight = np.zeros((height, width), dtype=np.float32)
        
        for mask, tile_info in tile_masks:
            x, y = tile_info["x"], tile_info["y"]
            h, w = mask.shape[:2]
            
            # 创建权重矩阵（边缘渐变，避免拼接痕迹）
            tile_weight = self._create_blend_weight(w, h, TILE_OVERLAP)
            
            # 累加掩膜和权重
            merged[y:y+h, x:x+w] += mask.astype(np.float32) * tile_weight
            weight[y:y+h, x:x+w] += tile_weight
        
        # 加权平均
        weight = np.maximum(weight, 1e-8)  # 避免除零
        merged = merged / weight
        
        # 二值化
        return (merged > 0.5).astype(np.uint8)
    
    def _create_blend_weight(self, width: int, height: int, overlap: int) -> np.ndarray:
        """创建边缘渐变的混合权重"""
        weight = np.ones((height, width), dtype=np.float32)
        
        if overlap <= 0:
            return weight
        
        # 创建渐变
        ramp = np.linspace(0, 1, overlap)
        
        # 左边缘
        if width > overlap:
            weight[:, :overlap] *= ramp
        # 右边缘
        if width > overlap:
            weight[:, -overlap:] *= ramp[::-1]
        # 上边缘
        if height > overlap:
            weight[:overlap, :] *= ramp.reshape(-1, 1)
        # 下边缘
        if height > overlap:
            weight[-overlap:, :] *= ramp[::-1].reshape(-1, 1)
        
        return weight
    
    def process_large_geotiff(self, file_path: str, 
                              mode: str = "auto",
                              tile_size: int = None,
                              overlap: int = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        处理大型 GeoTIFF 文件（统一入口）
        
        Args:
            file_path: GeoTIFF 文件路径
            mode: 处理模式
                - "auto": 自动选择（小文件直接加载，大文件降采样）
                - "downsample": 降采样（快速，精度低）
                - "tiling": 分块处理（慢，精度高，返回生成器）
            tile_size: 分块大小（仅 tiling 模式）
            overlap: 分块重叠（仅 tiling 模式）
            
        Returns:
            - auto/downsample 模式: (rgb_image, geo_info)
            - tiling 模式: (None, geo_info)，需要使用 iter_tiles() 获取分块
        """
        file_path = Path(file_path)
        file_info = self._get_file_info(file_path)
        
        is_large = (
            file_info["file_size_mb"] > MAX_IMAGE_SIZE_MB or
            file_info["width"] * file_info["height"] > MAX_IMAGE_PIXELS
        )
        
        # 自动选择模式
        if mode == ProcessingMode.AUTO:
            mode = ProcessingMode.DOWNSAMPLE if is_large else "direct"
        
        print(f"📂 处理模式: {mode}")
        
        if mode == ProcessingMode.TILING:
            # 分块模式：只加载元数据，返回分块信息
            if self.has_rasterio:
                import rasterio
                with rasterio.open(file_path) as src:
                    self.geotransform = src.transform
                    self.projection = src.crs.to_wkt() if src.crs else None
                    self.crs = str(src.crs) if src.crs else None
                    self.image_shape = (src.height, src.width, src.count)
                    self.bounds = src.bounds
                    self.current_file = str(file_path)
                    self._original_transform = src.transform
                    self.original_shape = (src.height, src.width)
                    
                    self._setup_transformer()
                    
                    # 获取 WGS84 边界（用于地图显示）
                    bounds_wgs84 = self._get_bounds_wgs84()
                    
                    tiles = self.get_tile_grid(src.width, src.height, tile_size, overlap)
                    
                    # 生成降采样预览图（用于显示和 SAM 分割）
                    preview_scale = self._calculate_downsample_factor(src.width, src.height)
                    preview_h = int(src.height / preview_scale)
                    preview_w = int(src.width / preview_scale)
                    
                    # 设置降采样标志（因为 SAM 使用的是预览图）
                    self.scale_factor = preview_scale
                    self.is_downsampled = True
                    
                    geo_info = {
                        "file": str(file_path),
                        "crs": self.crs,
                        "bounds": {
                            "min_x": self.bounds.left,
                            "min_y": self.bounds.bottom,
                            "max_x": self.bounds.right,
                            "max_y": self.bounds.top
                        },
                        "bounds_wgs84": bounds_wgs84,
                        "size": {
                            "width": src.width,
                            "height": src.height,
                            "bands": src.count
                        },
                        "original_size": {
                            "width": src.width,
                            "height": src.height
                        },
                        "display_size": {
                            "width": preview_w,
                            "height": preview_h
                        },
                        "scale_factor": preview_scale,
                        "is_downsampled": True,
                        "processing_mode": "tiling",
                        "tile_count": len(tiles),
                        "tile_size": tile_size or TILE_SIZE,
                        "tile_overlap": overlap or TILE_OVERLAP,
                        "tiles": tiles
                    }
                    
                    from rasterio.enums import Resampling
                    preview_bands = src.read(
                        out_shape=(src.count, preview_h, preview_w),
                        resampling=Resampling.bilinear
                    )
                    preview_image = self._bands_to_rgb(preview_bands)
                    geo_info["preview_scale"] = preview_scale
                    
                    print(f"   ✓ 分块模式预览: {preview_w}x{preview_h} (缩放因子: {preview_scale:.2f})")
                    print(f"   ✓ CRS: {self.crs}")
                    if bounds_wgs84:
                        print(f"   ✓ WGS84 边界: {bounds_wgs84}")
                    
                    return preview_image, geo_info
            else:
                raise RuntimeError("分块处理需要 rasterio 库")
        
        elif mode == ProcessingMode.DOWNSAMPLE:
            # 降采样模式
            return self.read_geotiff(file_path, force_downsample=True)
        
        else:
            # 直接读取
            return self.read_geotiff(file_path)


# 全局实例
geotiff_processor = GeoTiffProcessor()


def process_geotiff_for_sam(file_path: str) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    处理 GeoTIFF 文件用于 SAM 分割
    
    Args:
        file_path: TIF 文件路径
        
    Returns:
        (rgb_image, geo_info)
    """
    return geotiff_processor.read_geotiff(file_path)


def convert_results_to_geojson(
    masks: List[np.ndarray],
    labels: List[str] = None,
    scores: List[float] = None
) -> Dict[str, Any]:
    """
    将分割结果转换为 GeoJSON
    
    Args:
        masks: 掩膜列表
        labels: 标签列表
        scores: 分数列表
        
    Returns:
        GeoJSON FeatureCollection
    """
    return geotiff_processor.masks_to_geojson(masks, labels, scores)
