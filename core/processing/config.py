# -*- coding: utf-8 -*-
"""
数据处理流程配置和结果定义

定义:
- ProcessingConfig: 处理流程配置
- ProcessingResult: 处理结果
- QualityReport: 质量报告
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class SimplifyMethod(Enum):
    """简化算法"""
    DOUGLAS_PEUCKER = "douglas_peucker"
    VISVALINGAM = "visvalingam"
    TOPOLOGICAL = "topological"


class SmoothMethod(Enum):
    """平滑算法"""
    CHAIKIN = "chaikin"
    SPLINE = "spline"
    GAUSSIAN = "gaussian"


class RegularizeMethod(Enum):
    """规则化算法"""
    ORTHOGONAL = "orthogonal"  # 直角化
    RECTANGULAR = "rectangular"  # 矩形化
    NONE = "none"


@dataclass
class ProcessingConfig:
    """
    数据处理流程配置
    
    包含四个阶段的参数:
    1. 掩膜预处理
    2. 矢量化
    3. 几何优化
    4. 拓扑与属性完善
    """
    
    # ==================== Stage 1: 掩膜预处理 ====================
    # 形态学操作
    morphology_kernel_size: int = 3
    morphology_iterations: int = 1
    apply_opening: bool = True  # 开运算（去除小噪点）
    apply_closing: bool = True  # 闭运算（填充小孔洞）
    
    # 连通区域过滤
    min_area_pixels: int = 100  # 最小面积（像素）
    max_area_pixels: int = 0   # 最大面积（0=不限制）
    fill_holes: bool = True     # 填充内部孔洞
    max_hole_area: int = 500    # 最大孔洞面积（超过保留）
    
    # 边缘处理
    smooth_edges: bool = True   # 边缘平滑
    edge_blur_size: int = 3     # 高斯模糊核大小
    
    # ==================== Stage 2: 矢量化 ====================
    # 轮廓提取
    contour_approx_epsilon: float = 0.0  # 轮廓近似精度（0=不近似）
    min_contour_points: int = 4   # 最小轮廓点数
    
    # 坐标转换
    pixel_to_geo: bool = True     # 转换为地理坐标
    target_crs: str = "EPSG:4326"  # 目标坐标系
    
    # ==================== Stage 3: 几何优化 ====================
    # 简化
    simplify_enabled: bool = True
    simplify_method: SimplifyMethod = SimplifyMethod.DOUGLAS_PEUCKER
    simplify_tolerance: float = 1.0  # 简化容差（地理单位或像素）
    simplify_preserve_topology: bool = True
    
    # 平滑
    smooth_enabled: bool = True
    smooth_method: SmoothMethod = SmoothMethod.CHAIKIN
    smooth_iterations: int = 2
    
    # 规则化（建筑物专用）- 实现横平竖直
    regularize_enabled: bool = True
    regularize_method: RegularizeMethod = RegularizeMethod.ORTHOGONAL  # 启用正交化
    regularize_angle_threshold: float = 15.0  # 角度阈值（度）
    regularize_distance_threshold: float = 2.0  # 距离阈值
    
    # 几何修复
    fix_invalid_geometries: bool = True
    buffer_zero_fix: bool = True  # buffer(0) 修复自相交
    
    # ==================== Stage 4: 拓扑与属性 ====================
    # 拓扑检查
    check_self_intersection: bool = True
    check_overlap: bool = True
    check_gaps: bool = False
    gap_tolerance: float = 0.1
    
    # 拓扑修复
    auto_fix_topology: bool = True
    merge_overlapping: bool = False  # 合并重叠要素（变成一个）
    remove_overlaps: bool = True     # 消除重叠区域（从小的减去）
    overlap_threshold: float = 0.3   # 重叠比例阈值（超过才处理）
    snap_tolerance: float = 0.01
    
    # 属性计算
    compute_area: bool = True
    compute_perimeter: bool = True
    compute_centroid: bool = True
    compute_compactness: bool = True  # 紧凑度
    compute_orientation: bool = False  # 主方向
    
    # 质量评估
    quality_check_enabled: bool = True
    min_quality_score: float = 0.5
    
    # ==================== 通用设置 ====================
    verbose: bool = False  # 详细日志
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        result = {}
        for key, value in self.__dict__.items():
            if isinstance(value, Enum):
                result[key] = value.value
            else:
                result[key] = value
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProcessingConfig':
        """从字典创建"""
        # 处理枚举类型
        if 'simplify_method' in data and isinstance(data['simplify_method'], str):
            data['simplify_method'] = SimplifyMethod(data['simplify_method'])
        if 'smooth_method' in data and isinstance(data['smooth_method'], str):
            data['smooth_method'] = SmoothMethod(data['smooth_method'])
        if 'regularize_method' in data and isinstance(data['regularize_method'], str):
            data['regularize_method'] = RegularizeMethod(data['regularize_method'])
        return cls(**data)
    
    @classmethod
    def for_buildings(cls) -> 'ProcessingConfig':
        """建筑物提取的推荐配置"""
        return cls(
            min_area_pixels=200,
            fill_holes=True,
            simplify_tolerance=0.5,
            regularize_enabled=True,
            regularize_method=RegularizeMethod.ORTHOGONAL,
            compute_orientation=True,
        )
    
    @classmethod
    def for_roads(cls) -> 'ProcessingConfig':
        """道路提取的推荐配置"""
        return cls(
            min_area_pixels=50,
            fill_holes=False,
            simplify_tolerance=2.0,
            smooth_iterations=3,
            regularize_enabled=False,
        )
    
    @classmethod
    def for_water(cls) -> 'ProcessingConfig':
        """水体提取的推荐配置"""
        return cls(
            min_area_pixels=500,
            fill_holes=True,
            max_hole_area=1000,
            simplify_tolerance=3.0,
            smooth_iterations=4,
        )


@dataclass
class QualityMetrics:
    """单个几何体的质量指标"""
    geometry_id: int
    is_valid: bool = True
    is_simple: bool = True
    has_self_intersection: bool = False
    area: float = 0.0
    perimeter: float = 0.0
    compactness: float = 0.0  # 4π * area / perimeter²
    vertex_count: int = 0
    quality_score: float = 1.0
    issues: List[str] = field(default_factory=list)


@dataclass
class QualityReport:
    """处理质量报告"""
    total_features: int = 0
    valid_features: int = 0
    invalid_features: int = 0
    fixed_features: int = 0
    removed_features: int = 0
    
    total_area: float = 0.0
    average_quality_score: float = 0.0
    min_quality_score: float = 0.0
    max_quality_score: float = 0.0
    
    issues_summary: Dict[str, int] = field(default_factory=dict)
    metrics: List[QualityMetrics] = field(default_factory=list)
    
    processing_time_ms: float = 0.0
    stages_time: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "total_features": self.total_features,
            "valid_features": self.valid_features,
            "invalid_features": self.invalid_features,
            "fixed_features": self.fixed_features,
            "removed_features": self.removed_features,
            "total_area": self.total_area,
            "average_quality_score": self.average_quality_score,
            "min_quality_score": self.min_quality_score,
            "max_quality_score": self.max_quality_score,
            "issues_summary": self.issues_summary,
            "processing_time_ms": self.processing_time_ms,
            "stages_time": self.stages_time,
        }


@dataclass
class ProcessingResult:
    """
    数据处理结果
    
    包含处理后的几何体、属性和质量报告。
    """
    success: bool = True
    message: str = ""
    
    # 几何数据 (GeoJSON 格式)
    geojson: Optional[Dict[str, Any]] = None
    feature_count: int = 0
    
    # 质量报告
    quality_report: Optional[QualityReport] = None
    
    # 处理日志
    processing_log: List[str] = field(default_factory=list)
    
    # 中间结果（可选）
    intermediate_results: Dict[str, Any] = field(default_factory=dict)
    
    def add_log(self, message: str):
        """添加日志"""
        self.processing_log.append(message)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "success": self.success,
            "message": self.message,
            "feature_count": self.feature_count,
            "geojson": self.geojson,
            "quality_report": self.quality_report.to_dict() if self.quality_report else None,
            "processing_log": self.processing_log,
        }
