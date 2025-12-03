# -*- coding: utf-8 -*-
"""
GeoTIFF 处理模块

重导出 modules.geotiff_utils 中的类和函数，
为未来迁移做准备。
"""

# 从原有模块导入
try:
    from modules.geotiff_utils import (
        GeoTiffProcessor,
        geotiff_processor,
        process_geotiff_for_sam,
        convert_results_to_geojson,
        ProcessingMode,
        check_gdal_available,
        check_rasterio_available,
        check_pyproj_available,
    )
    GEOTIFF_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ GeoTIFF 工具不可用: {e}")
    GEOTIFF_AVAILABLE = False
    
    # 提供占位符
    class GeoTiffProcessor:
        pass
    
    geotiff_processor = None
    process_geotiff_for_sam = None
    convert_results_to_geojson = None
    
    class ProcessingMode:
        DOWNSAMPLE = "downsample"
        TILING = "tiling"
        AUTO = "auto"

__all__ = [
    'GeoTiffProcessor',
    'geotiff_processor',
    'process_geotiff_for_sam',
    'convert_results_to_geojson',
    'ProcessingMode',
    'GEOTIFF_AVAILABLE',
]
