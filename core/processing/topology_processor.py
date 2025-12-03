# -*- coding: utf-8 -*-
"""
Stage 4: 拓扑与属性完善

功能:
- 拓扑检查 (自相交、重叠、缝隙)
- 拓扑修复
- 属性计算 (面积、周长、紧凑度等)
- 质量评估
"""

import math
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

# 尝试导入依赖
try:
    from shapely.geometry import (
        Polygon, MultiPolygon, shape, mapping
    )
    from shapely.ops import unary_union, transform
    from shapely.validation import make_valid, explain_validity
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False
    
    # 占位符
    def explain_validity(geom):
        return "Unknown"

# 尝试导入 pyproj 用于坐标转换
try:
    import pyproj
    from functools import partial
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False


@dataclass
class TopologyIssue:
    """拓扑问题"""
    feature_id: int
    issue_type: str  # self_intersection, overlap, gap, invalid
    description: str
    location: Optional[Tuple[float, float]] = None
    severity: str = "warning"  # warning, error


class TopologyProcessor:
    """
    拓扑与属性处理器
    
    功能:
    1. 拓扑检查 - 检测各种拓扑问题
    2. 拓扑修复 - 自动修复常见问题
    3. 属性计算 - 计算几何属性
    4. 质量评估 - 生成质量报告
    
    使用方式:
        processor = TopologyProcessor()
        result = processor.process(features)
    """
    
    def __init__(self):
        if not SHAPELY_AVAILABLE:
            print("⚠️ TopologyProcessor 需要 shapely")
        
        # 初始化坐标转换器
        self._project = None
        self._project_inverse = None
        if PYPROJ_AVAILABLE:
            try:
                wgs84 = pyproj.CRS('EPSG:4326')
                web_mercator = pyproj.CRS('EPSG:3857')
                self._project = pyproj.Transformer.from_crs(wgs84, web_mercator, always_xy=True).transform
                self._project_inverse = pyproj.Transformer.from_crs(web_mercator, wgs84, always_xy=True).transform
            except Exception as e:
                print(f"⚠️ 坐标转换器初始化失败: {e}")
    
    def _to_projected(self, geom):
        """将经纬度几何转换为投影坐标（Web墨卡托）"""
        if self._project is not None:
            try:
                # 检查坐标范围判断是否已经是投影坐标
                bounds = geom.bounds
                # WGS84: 经度 -180~180, 纬度 -90~90
                # Web墨卡托: X约 -20000000~20000000, Y约 -20000000~20000000
                if bounds[0] > 180 or bounds[0] < -180 or bounds[2] > 180 or bounds[2] < -180:
                    # 已经是投影坐标，不需要转换
                    return geom
                return transform(self._project, geom)
            except Exception as e:
                print(f"    坐标转换失败: {e}")
                pass
        return geom
    
    def _to_wgs84(self, geom):
        """将投影坐标转换回经纬度"""
        if self._project_inverse is not None:
            try:
                # 检查坐标范围判断是否已经是WGS84
                bounds = geom.bounds
                if bounds[0] <= 180 and bounds[0] >= -180 and bounds[2] <= 180 and bounds[2] >= -180:
                    # 已经是WGS84，不需要转换
                    return geom
                return transform(self._project_inverse, geom)
            except Exception as e:
                print(f"    坐标转换失败: {e}")
                pass
        return geom
    
    def process(
        self,
        features: List[Dict[str, Any]],
        check_topology: bool = True,
        fix_topology: bool = True,
        compute_attributes: bool = True,
        check_overlap: bool = True,
        merge_overlapping: bool = False,
        remove_overlaps: bool = True,
        overlap_threshold: float = 0.3
    ) -> Tuple[List[Dict[str, Any]], List[TopologyIssue]]:
        """
        执行完整的拓扑与属性处理
        
        Args:
            features: GeoJSON Feature 列表
            check_topology: 是否检查拓扑
            fix_topology: 是否修复拓扑
            compute_attributes: 是否计算属性
            check_overlap: 是否检查重叠
            merge_overlapping: 是否合并重叠要素
            remove_overlaps: 是否消除重叠（保留较大要素）
            overlap_threshold: 重叠比例阈值（超过此阈值才处理）
            
        Returns:
            (处理后的要素列表, 问题列表)
        """
        issues = []
        processed_features = []
        
        for i, feature in enumerate(features):
            feature_id = feature.get("id", i)
            geometry = feature.get("geometry")
            properties = feature.get("properties", {}).copy()
            
            if geometry is None:
                continue
            
            if SHAPELY_AVAILABLE:
                geom = shape(geometry)
                
                # 1. 拓扑检查
                if check_topology:
                    feature_issues = self.check_geometry(geom, feature_id)
                    issues.extend(feature_issues)
                
                # 2. 拓扑修复
                if fix_topology and not geom.is_valid:
                    geom = self.fix_geometry(geom)
                
                # 3. 属性计算
                if compute_attributes:
                    attrs = self.compute_attributes(geom)
                    properties.update(attrs)
                
                geometry = mapping(geom)
            
            processed_feature = {
                "type": "Feature",
                "id": feature_id,
                "geometry": geometry,
                "properties": properties
            }
            processed_features.append(processed_feature)
        
        # 4. 处理要素间重叠
        if SHAPELY_AVAILABLE:
            # 检查重叠
            if check_overlap:
                overlap_issues = self.check_overlaps(processed_features, threshold=overlap_threshold)
                issues.extend(overlap_issues)
                print(f"  检测到 {len(overlap_issues)} 处重叠问题")
            
            # 消除重叠（从较小要素减去重叠区域）- 始终执行，不依赖检查结果
            if remove_overlaps:
                print(f"  正在消除重叠区域 (阈值: {overlap_threshold:.0%})...")
                processed_features = self.remove_overlap_areas(
                    processed_features,
                    threshold=overlap_threshold
                )
            # 合并重叠（合并成一个要素）
            elif merge_overlapping:
                processed_features = self.merge_overlapping_features(
                    processed_features
                )
        
        return processed_features, issues
    
    def check_geometry(
        self,
        geometry,
        feature_id: int = 0
    ) -> List[TopologyIssue]:
        """
        检查单个几何体的拓扑问题
        
        Args:
            geometry: shapely 几何体
            feature_id: 要素 ID
            
        Returns:
            问题列表
        """
        issues = []
        
        # 检查有效性
        if not geometry.is_valid:
            reason = explain_validity(geometry)
            issues.append(TopologyIssue(
                feature_id=feature_id,
                issue_type="invalid",
                description=f"无效几何: {reason}",
                severity="error"
            ))
        
        # 检查是否为空
        if geometry.is_empty:
            issues.append(TopologyIssue(
                feature_id=feature_id,
                issue_type="empty",
                description="空几何",
                severity="error"
            ))
        
        # 检查自相交（针对多边形）
        if geometry.geom_type in ['Polygon', 'MultiPolygon']:
            if not geometry.is_simple:
                issues.append(TopologyIssue(
                    feature_id=feature_id,
                    issue_type="self_intersection",
                    description="几何体存在自相交",
                    severity="warning"
                ))
        
        # 检查非常小的面积
        if hasattr(geometry, 'area') and geometry.area < 1e-10:
            issues.append(TopologyIssue(
                feature_id=feature_id,
                issue_type="tiny_area",
                description="几何体面积过小",
                severity="warning"
            ))
        
        return issues
    
    def check_overlaps(
        self,
        features: List[Dict[str, Any]],
        threshold: float = 0.1
    ) -> List[TopologyIssue]:
        """
        检查要素间的重叠（使用投影坐标计算面积）
        
        Args:
            features: 要素列表
            threshold: 重叠比例阈值
            
        Returns:
            重叠问题列表
        """
        issues = []
        
        if not SHAPELY_AVAILABLE:
            return issues
        
        geometries = []
        for f in features:
            geom_wgs84 = shape(f.get("geometry", {}))
            # 转换到投影坐标计算面积
            geom_proj = self._to_projected(geom_wgs84)
            geometries.append((f.get("id", 0), geom_proj))
        
        # 检查每对要素
        for i in range(len(geometries)):
            id1, geom1 = geometries[i]
            
            for j in range(i + 1, len(geometries)):
                id2, geom2 = geometries[j]
                
                try:
                    if geom1.intersects(geom2):
                        intersection = geom1.intersection(geom2)
                        if not intersection.is_empty:
                            overlap_area = intersection.area
                            min_area = min(geom1.area, geom2.area)
                            
                            if min_area > 0 and overlap_area > 1:  # 至少1平方米
                                overlap_ratio = overlap_area / min_area
                                
                                if overlap_ratio > threshold:
                                    issues.append(TopologyIssue(
                                        feature_id=id1,
                                        issue_type="overlap",
                                        description=f"与要素 {id2} 重叠 {overlap_ratio:.1%} ({overlap_area:.1f}m²)",
                                        severity="warning"
                                    ))
                except Exception as e:
                    pass
        
        return issues
    
    def fix_geometry(self, geometry):
        """
        修复无效几何
        
        尝试多种方法修复几何问题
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
        
        # 方法2: make_valid
        try:
            fixed = make_valid(geometry)
            if fixed.is_valid and not fixed.is_empty:
                return fixed
        except:
            pass
        
        # 方法3: 简化后修复
        try:
            simplified = geometry.simplify(0.001)
            fixed = simplified.buffer(0)
            if fixed.is_valid and not fixed.is_empty:
                return fixed
        except:
            pass
        
        return geometry
    
    def compute_attributes(
        self,
        geometry,
        include_centroid: bool = True,
        include_bbox: bool = True
    ) -> Dict[str, Any]:
        """
        计算几何体的属性
        
        Args:
            geometry: shapely 几何体
            include_centroid: 是否包含质心
            include_bbox: 是否包含边界框
            
        Returns:
            属性字典
        """
        attrs = {}
        
        # 基本属性
        attrs["area"] = round(geometry.area, 4)
        attrs["perimeter"] = round(geometry.length, 4)
        
        # 紧凑度 (圆形 = 1, 接近 0 表示细长)
        if attrs["perimeter"] > 0:
            attrs["compactness"] = round(
                4 * math.pi * attrs["area"] / (attrs["perimeter"] ** 2),
                4
            )
        else:
            attrs["compactness"] = 0
        
        # 顶点数
        attrs["vertex_count"] = self._count_vertices(geometry)
        
        # 质心
        if include_centroid:
            centroid = geometry.centroid
            attrs["centroid_x"] = round(centroid.x, 6)
            attrs["centroid_y"] = round(centroid.y, 6)
        
        # 边界框
        if include_bbox:
            bounds = geometry.bounds
            attrs["bbox_min_x"] = round(bounds[0], 6)
            attrs["bbox_min_y"] = round(bounds[1], 6)
            attrs["bbox_max_x"] = round(bounds[2], 6)
            attrs["bbox_max_y"] = round(bounds[3], 6)
            
            # 边界框尺寸
            attrs["bbox_width"] = round(bounds[2] - bounds[0], 4)
            attrs["bbox_height"] = round(bounds[3] - bounds[1], 4)
        
        # 几何类型
        attrs["geometry_type"] = geometry.geom_type
        
        # 是否有效
        attrs["is_valid"] = geometry.is_valid
        
        return attrs
    
    def _count_vertices(self, geometry) -> int:
        """计算顶点数"""
        if geometry.geom_type == 'Polygon':
            count = len(geometry.exterior.coords) - 1
            for interior in geometry.interiors:
                count += len(interior.coords) - 1
            return count
        elif geometry.geom_type == 'MultiPolygon':
            return sum(self._count_vertices(p) for p in geometry.geoms)
        return 0
    
    def merge_overlapping_features(
        self,
        features: List[Dict[str, Any]],
        buffer_distance: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        合并重叠的要素
        
        Args:
            features: 要素列表
            buffer_distance: 缓冲距离
            
        Returns:
            合并后的要素列表
        """
        if not SHAPELY_AVAILABLE:
            return features
        
        geometries = [shape(f.get("geometry", {})) for f in features]
        
        # 使用 unary_union 合并
        merged = unary_union(geometries)
        
        # 转换回 Feature 列表
        result = []
        
        if merged.geom_type == 'MultiPolygon':
            for i, geom in enumerate(merged.geoms):
                result.append({
                    "type": "Feature",
                    "id": i,
                    "geometry": mapping(geom),
                    "properties": self.compute_attributes(geom)
                })
        elif merged.geom_type == 'Polygon':
            result.append({
                "type": "Feature",
                "id": 0,
                "geometry": mapping(merged),
                "properties": self.compute_attributes(merged)
            })
        
        return result
    
    def remove_overlap_areas(
        self,
        features: List[Dict[str, Any]],
        threshold: float = 0.3,
        priority: str = "larger"
    ) -> List[Dict[str, Any]]:
        """
        消除重叠区域（优先保留较大或置信度更高的要素）
        
        策略：
        1. 将几何体转换为投影坐标（Web墨卡托）以正确计算面积
        2. 两两检查重叠
        3. 从较小/低分要素中减去重叠部分
        4. 将结果转换回经纬度
        
        Args:
            features: 要素列表
            threshold: 重叠比例阈值（重叠面积/较小要素面积 >= threshold 时才消除）
            priority: 优先策略 "larger"=保留大的, "score"=保留高分的
            
        Returns:
            处理后的要素列表
        """
        if not SHAPELY_AVAILABLE or len(features) < 2:
            return features
        
        print(f"  开始重叠消除: {len(features)} 个要素, 重叠阈值: {threshold:.0%}")
        
        # 转换为 shapely 几何体，并转换到投影坐标
        geom_data = []
        for i, f in enumerate(features):
            try:
                geom_wgs84 = shape(f.get("geometry", {}))
                if geom_wgs84.is_empty or not geom_wgs84.is_valid:
                    geom_wgs84 = self.fix_geometry(geom_wgs84)
                if geom_wgs84.is_empty:
                    continue
                
                # 打印坐标范围用于调试
                bounds = geom_wgs84.bounds
                print(f"    要素 {i} 原始坐标范围: ({bounds[0]:.2f}, {bounds[1]:.2f}) - ({bounds[2]:.2f}, {bounds[3]:.2f})")
                
                # 转换到投影坐标（用于面积计算）
                geom_proj = self._to_projected(geom_wgs84)
                bounds_proj = geom_proj.bounds
                print(f"    要素 {i} 投影坐标范围: ({bounds_proj[0]:.2f}, {bounds_proj[1]:.2f}) - ({bounds_proj[2]:.2f}, {bounds_proj[3]:.2f}), 面积: {geom_proj.area:.2f}m²")
                    
                props = f.get("properties", {})
                score = props.get("score", props.get("confidence", 1.0))
                area = geom_proj.area  # 使用投影坐标计算面积（平方米）
                
                geom_data.append({
                    "id": f.get("id", i),
                    "geom_wgs84": geom_wgs84,  # 原始经纬度
                    "geom_proj": geom_proj,     # 投影坐标
                    "original_area": area,
                    "score": score,
                    "properties": props,
                    "original_index": i
                })
            except Exception as e:
                print(f"  ⚠️ 要素 {i} 几何处理失败: {e}")
                continue
        
        n = len(geom_data)
        if n < 2:
            return features
        
        print(f"    共 {n} 个有效要素，开始两两检查重叠...")
        
        # 记录修改次数
        modified_count = 0
        
        # 两两比较，决定优先级并消除重叠（使用投影坐标）
        for i in range(n):
            for j in range(i + 1, n):
                data_i = geom_data[i]
                data_j = geom_data[j]
                
                # 使用投影坐标进行几何运算
                geom_i = data_i["geom_proj"]
                geom_j = data_j["geom_proj"]
                
                # 跳过空几何
                if geom_i.is_empty or geom_j.is_empty:
                    continue
                
                # 确保几何有效
                if not geom_i.is_valid:
                    geom_i = geom_i.buffer(0)
                    data_i["geom_proj"] = geom_i
                    
                if not geom_j.is_valid:
                    geom_j = geom_j.buffer(0)
                    data_j["geom_proj"] = geom_j
                
                # 检查是否相交
                try:
                    # 检查边界框是否重叠（快速过滤）
                    bounds_i = geom_i.bounds
                    bounds_j = geom_j.bounds
                    bbox_overlap = not (bounds_i[2] < bounds_j[0] or bounds_j[2] < bounds_i[0] or
                                       bounds_i[3] < bounds_j[1] or bounds_j[3] < bounds_i[1])
                    
                    if not bbox_overlap:
                        continue
                    
                    # 计算交集
                    intersection = geom_i.intersection(geom_j)
                    if intersection.is_empty:
                        continue
                    
                    overlap_area = intersection.area
                    if overlap_area < 1:  # 忽略小于1平方米的重叠
                        continue
                    
                    # 计算面积
                    area_i = geom_i.area
                    area_j = geom_j.area
                    smaller_area = min(area_i, area_j)
                    
                    if smaller_area <= 0:
                        continue
                    
                    overlap_ratio = overlap_area / smaller_area
                    
                    # 判断优先级：谁应该被裁剪
                    if priority == "score":
                        i_priority = (data_i["score"], area_i)
                        j_priority = (data_j["score"], area_j)
                    else:
                        i_priority = area_i
                        j_priority = area_j
                    
                    # 确定要裁剪哪个（优先级低的被裁剪）
                    if i_priority >= j_priority:
                        victim_idx = j
                        keeper_geom = geom_i
                    else:
                        victim_idx = i
                        keeper_geom = geom_j
                    
                    victim_data = geom_data[victim_idx]
                    victim_geom = victim_data["geom_proj"]
                    victim_area = victim_geom.area
                    
                    # 计算相对于被裁剪要素的重叠比例
                    if victim_area > 0:
                        victim_overlap_ratio = overlap_area / victim_area
                    else:
                        continue
                    
                    print(f"    要素 {data_i['id']} vs {data_j['id']}: 重叠 {overlap_area:.1f}m² ({overlap_ratio:.1%}), 裁剪 {victim_data['id']} ({victim_overlap_ratio:.1%})")
                    
                    # 如果重叠比例超过阈值，从被裁剪者减去重叠部分
                    if victim_overlap_ratio >= threshold:
                        new_geom_proj = victim_geom.difference(keeper_geom)
                        if not new_geom_proj.is_valid:
                            new_geom_proj = new_geom_proj.buffer(0)
                        
                        if new_geom_proj.is_empty:
                            print(f"      -> 要素 {victim_data['id']} 被完全覆盖，将被移除")
                            # 同时更新 WGS84 几何为空
                            geom_data[victim_idx]["geom_wgs84"] = Polygon()
                        else:
                            new_area = new_geom_proj.area
                            print(f"      -> 要素 {victim_data['id']} 已裁剪: {victim_area:.1f}m² -> {new_area:.1f}m²")
                            # 转换回 WGS84
                            new_geom_wgs84 = self._to_wgs84(new_geom_proj)
                            geom_data[victim_idx]["geom_wgs84"] = new_geom_wgs84
                        
                        geom_data[victim_idx]["geom_proj"] = new_geom_proj
                        modified_count += 1
                        
                except Exception as e:
                    print(f"  ⚠️ 要素 {data_i['id']} 与 {data_j['id']} 重叠检测失败: {e}")
                    continue
        
        # 构建结果列表（使用 WGS84 几何）
        processed = []
        removed_count = 0
        
        for data in geom_data:
            current_geom = data["geom_wgs84"]
            current_geom_proj = data["geom_proj"]
            
            # 检查结果是否有效
            if current_geom.is_empty or current_geom_proj.is_empty:
                removed_count += 1
                continue
            
            # 处理 GeometryCollection 情况
            if current_geom.geom_type == 'GeometryCollection':
                polygons = [g for g in current_geom.geoms 
                           if g.geom_type in ('Polygon', 'MultiPolygon') and not g.is_empty]
                if polygons:
                    current_geom = unary_union(polygons)
                else:
                    removed_count += 1
                    continue
            
            # 确保是多边形类型
            if current_geom.geom_type not in ('Polygon', 'MultiPolygon'):
                removed_count += 1
                continue
            
            # 面积过小则跳过（使用投影坐标面积判断）
            if current_geom_proj.area < 1:  # 小于1平方米
                removed_count += 1
                continue
            
            # 重新计算属性（使用投影坐标计算面积等）
            new_props = data["properties"].copy()
            proj_attrs = self.compute_attributes(current_geom_proj)
            # 但边界框和质心使用WGS84坐标
            wgs84_attrs = {
                "centroid_x": round(current_geom.centroid.x, 6),
                "centroid_y": round(current_geom.centroid.y, 6),
                "bbox_min_x": round(current_geom.bounds[0], 6),
                "bbox_min_y": round(current_geom.bounds[1], 6),
                "bbox_max_x": round(current_geom.bounds[2], 6),
                "bbox_max_y": round(current_geom.bounds[3], 6),
            }
            new_props.update(proj_attrs)
            new_props.update(wgs84_attrs)
            
            processed.append({
                "type": "Feature",
                "id": data["id"],
                "geometry": mapping(current_geom),
                "properties": new_props
            })
        
        print(f"  重叠消除完成: {len(features)} -> {len(processed)} 个要素 (修改: {modified_count}, 移除: {removed_count})")
        return processed
    
    def calculate_quality_score(
        self,
        geometry,
        issues: List[TopologyIssue] = None
    ) -> float:
        """
        计算几何质量分数 (0-1)
        
        考虑因素:
        - 几何有效性
        - 紧凑度
        - 顶点数量
        - 问题数量
        """
        score = 1.0
        
        if not SHAPELY_AVAILABLE:
            return score
        
        # 有效性
        if not geometry.is_valid:
            score -= 0.3
        
        # 紧凑度惩罚（非常细长的几何体）
        if hasattr(geometry, 'area') and hasattr(geometry, 'length'):
            if geometry.length > 0:
                compactness = 4 * math.pi * geometry.area / (geometry.length ** 2)
                if compactness < 0.1:
                    score -= 0.1
        
        # 顶点数惩罚（过多顶点可能意味着过于复杂）
        vertex_count = self._count_vertices(geometry)
        if vertex_count > 1000:
            score -= 0.1
        
        # 问题数量惩罚
        if issues:
            error_count = sum(1 for i in issues if i.severity == "error")
            warning_count = sum(1 for i in issues if i.severity == "warning")
            score -= error_count * 0.2
            score -= warning_count * 0.05
        
        return max(0, min(1, score))
