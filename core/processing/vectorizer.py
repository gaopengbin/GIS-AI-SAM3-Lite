# -*- coding: utf-8 -*-
"""
Stage 2: 矢量化

功能:
- 轮廓提取
- 多边形构建
- 像素坐标到地理坐标转换
- MultiPolygon 支持
"""

import numpy as np
from typing import List, Dict, Any, Optional, Tuple, Union

# 尝试导入依赖
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    from shapely.geometry import Polygon, MultiPolygon, shape, mapping
    from shapely.ops import unary_union
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

try:
    from rasterio.features import shapes
    from rasterio.transform import Affine
    RASTERIO_AVAILABLE = True
except ImportError:
    RASTERIO_AVAILABLE = False


class Vectorizer:
    """
    矢量化处理器
    
    将二值掩膜转换为矢量多边形:
    1. 轮廓提取
    2. 多边形构建（包含孔洞）
    3. 坐标转换
    
    使用方式:
        vectorizer = Vectorizer()
        polygons = vectorizer.vectorize(mask, transform)
    """
    
    def __init__(self):
        if not CV2_AVAILABLE and not RASTERIO_AVAILABLE:
            print("⚠️ Vectorizer 需要 OpenCV 或 rasterio")
    
    def vectorize(
        self,
        mask: np.ndarray,
        transform: Optional[Any] = None,
        simplify: bool = False,
        tolerance: float = 0.0,
        min_area: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        将掩膜矢量化为多边形
        
        Args:
            mask: 二值掩膜 (H, W)
            transform: 地理变换矩阵 (Affine)
            simplify: 是否简化轮廓
            tolerance: 简化容差
            min_area: 最小面积过滤
            
        Returns:
            多边形列表，每个元素为 GeoJSON geometry 格式
        """
        # 优先使用 rasterio（更适合地理数据）
        if RASTERIO_AVAILABLE and transform is not None:
            return self._vectorize_rasterio(mask, transform, simplify, tolerance, min_area)
        
        # 回退到 OpenCV
        if CV2_AVAILABLE:
            return self._vectorize_opencv(mask, transform, simplify, tolerance, min_area)
        
        raise RuntimeError("需要 OpenCV 或 rasterio 进行矢量化")
    
    def _vectorize_rasterio(
        self,
        mask: np.ndarray,
        transform: Any,
        simplify: bool,
        tolerance: float,
        min_area: float
    ) -> List[Dict[str, Any]]:
        """使用 rasterio 进行矢量化"""
        # 确保是正确的数据类型
        mask_binary = (mask > 0).astype(np.uint8)
        
        polygons = []
        
        # 使用 rasterio.features.shapes
        for geom, value in shapes(mask_binary, transform=transform):
            if value == 1:  # 前景
                poly = shape(geom)
                
                # 面积过滤
                if min_area > 0 and poly.area < min_area:
                    continue
                
                # 简化
                if simplify and tolerance > 0:
                    poly = poly.simplify(tolerance, preserve_topology=True)
                
                # 验证几何有效性
                if poly.is_valid and not poly.is_empty:
                    polygons.append(mapping(poly))
        
        return polygons
    
    def _vectorize_opencv(
        self,
        mask: np.ndarray,
        transform: Optional[Any],
        simplify: bool,
        tolerance: float,
        min_area: float
    ) -> List[Dict[str, Any]]:
        """使用 OpenCV 进行矢量化"""
        mask_binary = (mask > 0).astype(np.uint8)
        
        # 找到轮廓（包含层级关系以支持孔洞）
        contours, hierarchy = cv2.findContours(
            mask_binary,
            cv2.RETR_CCOMP,  # 两级层次结构
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        if hierarchy is None or len(contours) == 0:
            return []
        
        hierarchy = hierarchy[0]
        polygons = []
        
        # 处理外轮廓
        for i, contour in enumerate(contours):
            # 只处理外轮廓（parent == -1 表示没有父轮廓）
            if hierarchy[i][3] != -1:
                continue
            
            # 转换为坐标列表
            exterior = self._contour_to_coords(contour, transform)
            
            if len(exterior) < 4:  # 至少需要 4 个点形成多边形
                continue
            
            # 收集孔洞（子轮廓）
            holes = []
            child_idx = hierarchy[i][2]  # 第一个子轮廓
            while child_idx != -1:
                hole = self._contour_to_coords(contours[child_idx], transform)
                if len(hole) >= 4:
                    holes.append(hole)
                child_idx = hierarchy[child_idx][0]  # 下一个兄弟
            
            # 创建 GeoJSON geometry
            if holes:
                coords = [exterior] + holes
            else:
                coords = [exterior]
            
            geometry = {
                "type": "Polygon",
                "coordinates": coords
            }
            
            # 面积过滤
            if min_area > 0 and SHAPELY_AVAILABLE:
                poly = shape(geometry)
                if poly.area < min_area:
                    continue
            
            # 简化
            if simplify and tolerance > 0 and SHAPELY_AVAILABLE:
                poly = shape(geometry)
                poly = poly.simplify(tolerance, preserve_topology=True)
                geometry = mapping(poly)
            
            polygons.append(geometry)
        
        return polygons
    
    def _contour_to_coords(
        self,
        contour: np.ndarray,
        transform: Optional[Any]
    ) -> List[List[float]]:
        """
        将 OpenCV 轮廓转换为坐标列表
        
        Args:
            contour: OpenCV 轮廓 (N, 1, 2)
            transform: 地理变换矩阵
            
        Returns:
            坐标列表 [[x, y], ...]
        """
        # 展平轮廓
        points = contour.reshape(-1, 2)
        
        coords = []
        for x, y in points:
            if transform is not None:
                # 像素坐标 -> 地理坐标
                geo_x, geo_y = self._pixel_to_geo(x, y, transform)
            else:
                geo_x, geo_y = float(x), float(y)
            coords.append([geo_x, geo_y])
        
        # 闭合多边形
        if coords and coords[0] != coords[-1]:
            coords.append(coords[0])
        
        return coords
    
    def _pixel_to_geo(
        self,
        x: float,
        y: float,
        transform: Any
    ) -> Tuple[float, float]:
        """像素坐标转地理坐标"""
        if hasattr(transform, 'a'):
            # rasterio Affine
            geo_x = transform.c + x * transform.a + y * transform.b
            geo_y = transform.f + x * transform.d + y * transform.e
        else:
            # GDAL geotransform tuple
            geo_x = transform[0] + x * transform[1] + y * transform[2]
            geo_y = transform[3] + x * transform[4] + y * transform[5]
        
        return geo_x, geo_y
    
    def extract_contours(
        self,
        mask: np.ndarray,
        epsilon: float = 0.0
    ) -> List[np.ndarray]:
        """
        提取轮廓（不进行坐标转换）
        
        Args:
            mask: 二值掩膜
            epsilon: 轮廓近似精度 (0=不近似)
            
        Returns:
            轮廓列表
        """
        if not CV2_AVAILABLE:
            return []
        
        mask_binary = (mask > 0).astype(np.uint8)
        
        contours, _ = cv2.findContours(
            mask_binary,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )
        
        if epsilon > 0:
            simplified = []
            for contour in contours:
                arc_length = cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon * arc_length, True)
                simplified.append(approx)
            return simplified
        
        return list(contours)
    
    def merge_polygons(
        self,
        geometries: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        合并多个多边形为 MultiPolygon 或单个 Polygon
        
        Args:
            geometries: GeoJSON geometry 列表
            
        Returns:
            合并后的 GeoJSON geometry
        """
        if not SHAPELY_AVAILABLE:
            if len(geometries) == 1:
                return geometries[0]
            return {
                "type": "MultiPolygon",
                "coordinates": [g["coordinates"] for g in geometries]
            }
        
        if not geometries:
            return {"type": "Polygon", "coordinates": []}
        
        # 转换为 shapely 几何体
        shapes_list = [shape(g) for g in geometries]
        
        # 合并
        merged = unary_union(shapes_list)
        
        return mapping(merged)
    
    def to_geojson_feature(
        self,
        geometry: Dict[str, Any],
        properties: Optional[Dict[str, Any]] = None,
        feature_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        创建 GeoJSON Feature
        
        Args:
            geometry: GeoJSON geometry
            properties: 属性字典
            feature_id: Feature ID
            
        Returns:
            GeoJSON Feature
        """
        feature = {
            "type": "Feature",
            "geometry": geometry,
            "properties": properties or {}
        }
        
        if feature_id is not None:
            feature["id"] = feature_id
        
        return feature
    
    def to_geojson_collection(
        self,
        features: List[Dict[str, Any]],
        crs: str = "EPSG:4326"
    ) -> Dict[str, Any]:
        """
        创建 GeoJSON FeatureCollection
        
        Args:
            features: Feature 列表
            crs: 坐标参考系
            
        Returns:
            GeoJSON FeatureCollection
        """
        return {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": crs}
            },
            "features": features
        }
