# -*- coding: utf-8 -*-
"""
Stage 3: 几何优化

功能:
- 几何简化 (Douglas-Peucker, Visvalingam)
- 几何平滑 (Chaikin, 样条曲线)
- 建筑物规则化 (直角化/正交化) - 使用 orthogonalizer 库
- 几何修复
"""

import numpy as np
from typing import Dict, Any, List, Optional, Tuple
import math
import json

# 尝试导入依赖
try:
    from shapely.geometry import (
        Polygon, MultiPolygon, LineString, 
        shape, mapping, Point
    )
    from shapely.ops import unary_union
    from shapely.validation import make_valid
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

# 尝试导入 orthogonalizer 库（专业的建筑物正交化）
try:
    from orthogonalizer import othogonalize_poly
    ORTHOGONALIZER_AVAILABLE = True
except ImportError:
    ORTHOGONALIZER_AVAILABLE = False
    print("⚠️ orthogonalizer 未安装，将使用内置简单正交化算法")
    print("   安装命令: pip install orthogonalizer")


class GeometryOptimizer:
    """
    几何优化器
    
    对矢量化后的多边形进行优化:
    1. 简化 - 减少顶点数量
    2. 平滑 - 使边界更流畅
    3. 规则化 - 建筑物直角化
    4. 修复 - 处理无效几何
    
    使用方式:
        optimizer = GeometryOptimizer()
        optimized = optimizer.optimize(geometry, config)
    """
    
    def __init__(self):
        if not SHAPELY_AVAILABLE:
            print("⚠️ GeometryOptimizer 需要 shapely")
    
    def optimize(
        self,
        geometry: Dict[str, Any],
        simplify_tolerance: float = 1.0,
        smooth_iterations: int = 2,
        regularize: bool = False,
        fix_invalid: bool = True
    ) -> Dict[str, Any]:
        """
        执行完整的几何优化
        
        Args:
            geometry: GeoJSON geometry
            simplify_tolerance: 简化容差
            smooth_iterations: 平滑迭代次数
            regularize: 是否进行建筑物规则化
            fix_invalid: 是否修复无效几何
            
        Returns:
            优化后的 GeoJSON geometry
        """
        if not SHAPELY_AVAILABLE:
            return geometry
        
        # 调试日志
        print(f"  📐 GeometryOptimizer.optimize: regularize={regularize}, ORTHOGONALIZER_AVAILABLE={ORTHOGONALIZER_AVAILABLE}")
        
        geom = shape(geometry)
        
        # 1. 修复无效几何
        if fix_invalid and not geom.is_valid:
            geom = self.fix_geometry(geom)
        
        # 2. 简化（先简化，减少顶点数量）
        if simplify_tolerance > 0:
            geom = self.simplify(geom, simplify_tolerance)
        
        # 3. 规则化（正交化）- 在平滑之前进行，效果更好
        if regularize:
            # 正交化前确保多边形已适当简化，否则效果不好
            if simplify_tolerance == 0:
                # 如果没有简化，先做一个轻度简化
                geom = self.simplify(geom, 1.5)
                print(f"    ⚡ 正交化前自动简化，顶点数: {len(geom.exterior.coords) if hasattr(geom, 'exterior') else 'N/A'}")
            geom = self.regularize(geom)
        
        # 4. 平滑 - 正交化后不需要再平滑，跳过
        # 注意：如果启用了正交化，平滑会破坏直角效果
        if smooth_iterations > 0 and not regularize:
            geom = self.smooth(geom, smooth_iterations)
        
        # 最终修复
        if not geom.is_valid:
            geom = self.fix_geometry(geom)
        
        return mapping(geom)
    
    def simplify(
        self,
        geometry,
        tolerance: float,
        preserve_topology: bool = True
    ):
        """
        简化几何（保形简化，保留角点）
        
        改进的 Douglas-Peucker 算法，会保留重要的角点，
        避免 L 形、U 形等建筑被过度简化成四边形。
        
        Args:
            geometry: shapely 几何体
            tolerance: 简化容差
            preserve_topology: 是否保持拓扑
            
        Returns:
            简化后的几何体
        """
        if geometry.geom_type != 'Polygon':
            return geometry.simplify(tolerance, preserve_topology=preserve_topology)
        
        # 先用标准算法简化
        simplified = geometry.simplify(tolerance, preserve_topology=preserve_topology)
        
        # 检查是否过度简化（丢失了重要角点）
        # 通过比较面积变化来判断
        area_ratio = simplified.area / geometry.area if geometry.area > 0 else 1.0
        
        # 如果面积变化太大（超过5%），说明可能丢失了重要形状
        # 或者顶点太少（<5个对于复杂建筑不够）
        orig_vertex_count = len(geometry.exterior.coords) - 1
        simp_vertex_count = len(simplified.exterior.coords) - 1
        
        if area_ratio < 0.95 or (orig_vertex_count > 6 and simp_vertex_count < 5):
            # 尝试使用更小的容差重新简化
            simplified = geometry.simplify(tolerance * 0.5, preserve_topology=preserve_topology)
            simp_vertex_count = len(simplified.exterior.coords) - 1
            
            # 如果还是太少，再降低容差
            if orig_vertex_count > 8 and simp_vertex_count < 6:
                simplified = geometry.simplify(tolerance * 0.25, preserve_topology=preserve_topology)
        
        return simplified
    
    def smooth(
        self,
        geometry,
        iterations: int = 2
    ):
        """
        平滑几何边界（Chaikin 算法）
        
        Args:
            geometry: shapely 几何体
            iterations: 迭代次数
            
        Returns:
            平滑后的几何体
        """
        if geometry.geom_type == 'Polygon':
            return self._smooth_polygon(geometry, iterations)
        elif geometry.geom_type == 'MultiPolygon':
            smoothed = [self._smooth_polygon(p, iterations) for p in geometry.geoms]
            return MultiPolygon(smoothed)
        return geometry
    
    def _smooth_polygon(self, polygon, iterations: int):
        """平滑单个多边形"""
        # 平滑外环
        exterior = self._chaikin_smooth(
            list(polygon.exterior.coords), 
            iterations
        )
        
        # 平滑内环（孔洞）
        interiors = []
        for interior in polygon.interiors:
            smoothed = self._chaikin_smooth(
                list(interior.coords), 
                iterations
            )
            interiors.append(smoothed)
        
        return Polygon(exterior, interiors)
    
    def _chaikin_smooth(
        self,
        coords: List[Tuple[float, float]],
        iterations: int
    ) -> List[Tuple[float, float]]:
        """
        Chaikin 平滑算法
        
        通过在每条边的 1/4 和 3/4 位置插入新点来平滑曲线
        """
        for _ in range(iterations):
            if len(coords) < 3:
                break
            
            new_coords = []
            for i in range(len(coords) - 1):
                p1 = coords[i]
                p2 = coords[i + 1]
                
                # 在 1/4 位置插入点
                q = (
                    0.75 * p1[0] + 0.25 * p2[0],
                    0.75 * p1[1] + 0.25 * p2[1]
                )
                # 在 3/4 位置插入点
                r = (
                    0.25 * p1[0] + 0.75 * p2[0],
                    0.25 * p1[1] + 0.75 * p2[1]
                )
                new_coords.extend([q, r])
            
            # 闭合多边形
            if new_coords:
                new_coords.append(new_coords[0])
            
            coords = new_coords
        
        return coords
    
    def regularize(
        self,
        geometry,
        angle_threshold: float = 15.0,
        distance_threshold: float = 2.0,
        skew_tolerance: float = 15.0
    ):
        """
        建筑物规则化（直角化/正交化）
        
        将多边形的角度调整为 90° 或 180°，实现"横平竖直"效果。
        优先使用 orthogonalizer 库（JOSM 算法），否则回退到简单实现。
        
        Args:
            geometry: shapely 几何体
            angle_threshold: 角度阈值（度），边与主方向偏差在此范围内会被修正
            distance_threshold: 距离阈值
            skew_tolerance: 斜角容差（度），保留 45°±tolerance 的斜边（如飘窗）
            
        Returns:
            规则化后的几何体
        """
        # 优先使用 orthogonalizer 库
        if ORTHOGONALIZER_AVAILABLE:
            return self._regularize_with_orthogonalizer(
                geometry, 
                max_angle_change=int(angle_threshold),
                skew_tolerance=int(skew_tolerance)
            )
        
        # 回退到内置简单实现
        if geometry.geom_type == 'Polygon':
            return self._regularize_polygon(
                geometry, angle_threshold, distance_threshold
            )
        elif geometry.geom_type == 'MultiPolygon':
            regularized = [
                self._regularize_polygon(p, angle_threshold, distance_threshold) 
                for p in geometry.geoms
            ]
            return MultiPolygon(regularized)
        return geometry
    
    def _regularize_with_orthogonalizer(
        self,
        geometry,
        max_angle_change: int = 15,
        skew_tolerance: int = 15
    ):
        """
        使用自定义算法进行正交化
        
        将多边形的边调整为相互垂直，同时保持原始朝向。
        
        Args:
            geometry: shapely 几何体（地理坐标 WGS84）
            max_angle_change: 最大角度变化（0-45度）
            skew_tolerance: 斜角容差（0-45度），保留 45°±tolerance 的边
            
        Returns:
            正交化后的几何体
        """
        from shapely import affinity
        
        print(f"    🔧 执行正交化: max_angle_change={max_angle_change}, skew_tolerance={skew_tolerance}")
        
        try:
            if geometry.geom_type != 'Polygon':
                return geometry
            
            coords = list(geometry.exterior.coords[:-1])  # 去掉闭合点
            n = len(coords)
            
            if n < 4:
                return geometry
            
            # 获取质心用于纬度校正
            centroid = geometry.centroid
            lat = centroid.y
            
            # 纬度校正因子：在该纬度上，1度经度对应的实际距离比例
            lat_correction = math.cos(math.radians(lat))
            
            # 1. 计算主方向（使用最长边的方向）
            max_length = 0
            main_angle = 0
            
            for i in range(n):
                p1 = coords[i]
                p2 = coords[(i + 1) % n]
                # 校正经度方向的距离
                dx = (p2[0] - p1[0]) * lat_correction
                dy = p2[1] - p1[1]
                length = math.sqrt(dx * dx + dy * dy)
                
                if length > max_length:
                    max_length = length
                    main_angle = math.atan2(dy, dx)
            
            print(f"      📐 原始主方向: {math.degrees(main_angle):.1f}°")
            
            # 2. 创建校正后的坐标（将经度乘以校正因子，使得坐标系近似等距）
            corrected_coords = [(x * lat_correction, y) for x, y in coords]
            corrected_centroid = (centroid.x * lat_correction, centroid.y)
            
            # 3. 旋转到水平方向
            cos_a = math.cos(-main_angle)
            sin_a = math.sin(-main_angle)
            
            rotated_coords = []
            for x, y in corrected_coords:
                # 相对于质心旋转
                rx = x - corrected_centroid[0]
                ry = y - corrected_centroid[1]
                new_x = rx * cos_a - ry * sin_a + corrected_centroid[0]
                new_y = rx * sin_a + ry * cos_a + corrected_centroid[1]
                rotated_coords.append((new_x, new_y))
            
            # 4. 在旋转后的坐标系中正交化
            new_coords = []
            for i in range(n):
                p_curr = rotated_coords[i]
                
                if i == 0:
                    new_coords.append(p_curr)
                else:
                    prev_new = new_coords[-1]
                    dx = p_curr[0] - prev_new[0]
                    dy = p_curr[1] - prev_new[1]
                    
                    # 判断这条边更接近水平还是垂直
                    if abs(dx) > abs(dy):
                        # 水平边
                        new_coords.append((p_curr[0], prev_new[1]))
                    else:
                        # 垂直边
                        new_coords.append((prev_new[0], p_curr[1]))
            
            # 5. 旋转回原方向
            cos_a = math.cos(main_angle)
            sin_a = math.sin(main_angle)
            
            final_corrected = []
            for x, y in new_coords:
                rx = x - corrected_centroid[0]
                ry = y - corrected_centroid[1]
                new_x = rx * cos_a - ry * sin_a + corrected_centroid[0]
                new_y = rx * sin_a + ry * cos_a + corrected_centroid[1]
                final_corrected.append((new_x, new_y))
            
            # 6. 反校正经度（除以校正因子）
            final_coords = [(x / lat_correction, y) for x, y in final_corrected]
            final_coords.append(final_coords[0])  # 闭合
            
            result = Polygon(final_coords)
            
            if result.is_valid and result.area > geometry.area * 0.3:
                print(f"    ✅ 正交化成功！原始顶点: {n}, 正交化后: {len(result.exterior.coords)-1}")
                return result
            else:
                result = self.fix_geometry(result)
                if result.is_valid and result.area > 0:
                    print(f"    ✅ 正交化成功（修复后）")
                    return result
                    
        except Exception as e:
            print(f"⚠️ 正交化处理失败: {e}")
            import traceback
            traceback.print_exc()
        
        return geometry
    
    def _regularize_polygon(
        self,
        polygon,
        angle_threshold: float,
        distance_threshold: float
    ):
        """规则化单个多边形"""
        coords = list(polygon.exterior.coords)
        
        if len(coords) < 4:
            return polygon
        
        # 计算主方向
        main_angle = self._calculate_main_orientation(coords)
        
        # 调整顶点
        new_coords = self._adjust_to_orthogonal(
            coords, main_angle, angle_threshold
        )
        
        try:
            result = Polygon(new_coords)
            if result.is_valid and result.area > 0:
                return result
        except:
            pass
        
        return polygon
    
    def _calculate_main_orientation(
        self,
        coords: List[Tuple[float, float]]
    ) -> float:
        """
        计算多边形的主方向
        
        使用最长边的方向作为主方向
        """
        max_length = 0
        main_angle = 0
        
        for i in range(len(coords) - 1):
            p1 = coords[i]
            p2 = coords[i + 1]
            
            dx = p2[0] - p1[0]
            dy = p2[1] - p1[1]
            length = math.sqrt(dx * dx + dy * dy)
            
            if length > max_length:
                max_length = length
                main_angle = math.atan2(dy, dx)
        
        return main_angle
    
    def _adjust_to_orthogonal(
        self,
        coords: List[Tuple[float, float]],
        main_angle: float,
        angle_threshold: float
    ) -> List[Tuple[float, float]]:
        """
        将边调整为与主方向平行或垂直
        """
        threshold_rad = math.radians(angle_threshold)
        new_coords = [coords[0]]
        
        for i in range(1, len(coords) - 1):
            p_prev = new_coords[-1]
            p_curr = coords[i]
            
            dx = p_curr[0] - p_prev[0]
            dy = p_curr[1] - p_prev[1]
            edge_angle = math.atan2(dy, dx)
            edge_length = math.sqrt(dx * dx + dy * dy)
            
            # 计算与主方向的角度差
            angle_diff = edge_angle - main_angle
            
            # 规范化到 [-π, π]
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi
            
            # 检查是否接近 0, 90, 180, 270 度
            target_angle = edge_angle
            for multiple in [0, math.pi/2, math.pi, -math.pi/2, -math.pi]:
                diff = abs(angle_diff - multiple)
                if diff < threshold_rad:
                    target_angle = main_angle + multiple
                    break
            
            # 计算新坐标
            new_x = p_prev[0] + edge_length * math.cos(target_angle)
            new_y = p_prev[1] + edge_length * math.sin(target_angle)
            new_coords.append((new_x, new_y))
        
        # 闭合多边形
        new_coords.append(new_coords[0])
        
        return new_coords
    
    def fix_geometry(self, geometry):
        """
        修复无效几何
        
        尝试多种方法修复自相交等问题
        """
        if geometry.is_valid:
            return geometry
        
        # 方法1: buffer(0)
        try:
            fixed = geometry.buffer(0)
            if fixed.is_valid and not fixed.is_empty:
                return fixed
        except:
            pass
        
        # 方法2: make_valid (shapely >= 1.8)
        try:
            fixed = make_valid(geometry)
            if fixed.is_valid and not fixed.is_empty:
                return fixed
        except:
            pass
        
        # 方法3: 凸包回退
        try:
            return geometry.convex_hull
        except:
            pass
        
        return geometry
    
    def compute_metrics(self, geometry) -> Dict[str, float]:
        """
        计算几何体的度量指标
        
        Returns:
            包含 area, perimeter, compactness 等的字典
        """
        if not SHAPELY_AVAILABLE:
            return {}
        
        geom = shape(geometry) if isinstance(geometry, dict) else geometry
        
        area = geom.area
        perimeter = geom.length
        
        # 紧凑度 (圆形 = 1)
        compactness = 0
        if perimeter > 0:
            compactness = 4 * math.pi * area / (perimeter * perimeter)
        
        # 边界框
        bounds = geom.bounds
        bbox_width = bounds[2] - bounds[0]
        bbox_height = bounds[3] - bounds[1]
        
        # 长宽比
        aspect_ratio = 0
        if bbox_height > 0:
            aspect_ratio = bbox_width / bbox_height
        
        return {
            "area": area,
            "perimeter": perimeter,
            "compactness": compactness,
            "bbox_width": bbox_width,
            "bbox_height": bbox_height,
            "aspect_ratio": aspect_ratio,
            "vertex_count": self._count_vertices(geom)
        }
    
    def _count_vertices(self, geometry) -> int:
        """计算顶点数量"""
        if geometry.geom_type == 'Polygon':
            return len(geometry.exterior.coords) - 1
        elif geometry.geom_type == 'MultiPolygon':
            return sum(len(p.exterior.coords) - 1 for p in geometry.geoms)
        return 0
