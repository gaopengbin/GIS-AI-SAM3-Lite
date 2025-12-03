# -*- coding: utf-8 -*-
"""
地理坐标工具模块

提供:
- 坐标转换
- 面积计算
- 距离计算
"""

import math
from typing import Tuple, List, Optional, Dict, Any


def transform_coordinates(
    x: float,
    y: float,
    from_crs: str = "EPSG:3857",
    to_crs: str = "EPSG:4326"
) -> Tuple[float, float]:
    """
    坐标转换
    
    Args:
        x: X 坐标
        y: Y 坐标
        from_crs: 源坐标系
        to_crs: 目标坐标系
        
    Returns:
        转换后的 (x, y) 坐标
    """
    try:
        import pyproj
        transformer = pyproj.Transformer.from_crs(
            from_crs, to_crs, always_xy=True
        )
        return transformer.transform(x, y)
    except ImportError:
        print("⚠️ pyproj 未安装，无法进行坐标转换")
        return x, y
    except Exception as e:
        print(f"⚠️ 坐标转换失败: {e}")
        return x, y


def calculate_area(
    geometry: Dict[str, Any],
    unit: str = "sqm"
) -> float:
    """
    计算几何体面积
    
    Args:
        geometry: GeoJSON geometry
        unit: 单位 (sqm=平方米, ha=公顷, sqkm=平方公里)
        
    Returns:
        面积值
    """
    try:
        from shapely.geometry import shape
        geom = shape(geometry)
        area = geom.area
        
        # 单位转换
        if unit == "ha":
            area = area / 10000
        elif unit == "sqkm":
            area = area / 1000000
        
        return area
    except ImportError:
        print("⚠️ shapely 未安装，无法计算面积")
        return 0.0
    except Exception as e:
        print(f"⚠️ 面积计算失败: {e}")
        return 0.0


def calculate_distance(
    point1: Tuple[float, float],
    point2: Tuple[float, float],
    is_geographic: bool = True
) -> float:
    """
    计算两点之间的距离
    
    Args:
        point1: 第一个点 (x, y) 或 (lon, lat)
        point2: 第二个点 (x, y) 或 (lon, lat)
        is_geographic: 是否是地理坐标（经纬度）
        
    Returns:
        距离（米）
    """
    if is_geographic:
        # Haversine 公式
        lon1, lat1 = math.radians(point1[0]), math.radians(point1[1])
        lon2, lat2 = math.radians(point2[0]), math.radians(point2[1])
        
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # 地球平均半径（米）
        r = 6371000
        return c * r
    else:
        # 欧几里得距离
        dx = point2[0] - point1[0]
        dy = point2[1] - point1[1]
        return math.sqrt(dx*dx + dy*dy)


def pixel_to_geo(
    x: int,
    y: int,
    transform
) -> Tuple[float, float]:
    """
    像素坐标转地理坐标
    
    Args:
        x: 像素列号
        y: 像素行号
        transform: 地理变换矩阵 (Affine 或 tuple)
        
    Returns:
        地理坐标 (geo_x, geo_y)
    """
    if hasattr(transform, 'c'):
        # rasterio Affine
        geo_x = transform.c + x * transform.a + y * transform.b
        geo_y = transform.f + x * transform.d + y * transform.e
    else:
        # GDAL geotransform tuple
        geo_x = transform[0] + x * transform[1] + y * transform[2]
        geo_y = transform[3] + x * transform[4] + y * transform[5]
    
    return geo_x, geo_y


def geo_to_pixel(
    geo_x: float,
    geo_y: float,
    transform
) -> Tuple[int, int]:
    """
    地理坐标转像素坐标
    
    Args:
        geo_x: 地理 X 坐标
        geo_y: 地理 Y 坐标
        transform: 地理变换矩阵
        
    Returns:
        像素坐标 (x, y)
    """
    if hasattr(transform, 'c'):
        # rasterio Affine - 使用逆变换
        inv = ~transform
        x, y = inv * (geo_x, geo_y)
    else:
        # GDAL geotransform tuple
        # 简化计算（假设 transform[2] 和 transform[4] 为 0）
        x = (geo_x - transform[0]) / transform[1]
        y = (geo_y - transform[3]) / transform[5]
    
    return int(round(x)), int(round(y))


def calculate_bounds(
    geometries: List[Dict[str, Any]]
) -> Optional[Tuple[float, float, float, float]]:
    """
    计算几何体集合的边界框
    
    Args:
        geometries: GeoJSON geometry 列表
        
    Returns:
        边界框 (min_x, min_y, max_x, max_y) 或 None
    """
    try:
        from shapely.geometry import shape
        from shapely.ops import unary_union
        
        shapes = [shape(g) for g in geometries]
        merged = unary_union(shapes)
        return merged.bounds
    except ImportError:
        # 手动计算
        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')
        
        for geom in geometries:
            coords = _extract_coords(geom)
            for x, y in coords:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
        
        if min_x == float('inf'):
            return None
        
        return (min_x, min_y, max_x, max_y)
    except Exception:
        return None


def _extract_coords(geometry: Dict[str, Any]) -> List[Tuple[float, float]]:
    """从 GeoJSON geometry 中提取所有坐标点"""
    coords = []
    geom_type = geometry.get("type", "")
    coordinates = geometry.get("coordinates", [])
    
    if geom_type == "Point":
        coords.append(tuple(coordinates[:2]))
    elif geom_type == "LineString":
        coords.extend([tuple(c[:2]) for c in coordinates])
    elif geom_type == "Polygon":
        for ring in coordinates:
            coords.extend([tuple(c[:2]) for c in ring])
    elif geom_type == "MultiPolygon":
        for polygon in coordinates:
            for ring in polygon:
                coords.extend([tuple(c[:2]) for c in ring])
    
    return coords
