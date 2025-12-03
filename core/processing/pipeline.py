# -*- coding: utf-8 -*-
"""
数据处理流程 Pipeline

将四个阶段串联起来:
1. 掩膜预处理 (MaskPreprocessor)
2. 矢量化 (Vectorizer)
3. 几何优化 (GeometryOptimizer)
4. 拓扑与属性完善 (TopologyProcessor)
"""

import time
from typing import Dict, Any, List, Optional, Tuple
import numpy as np

from .config import ProcessingConfig, ProcessingResult, QualityReport, QualityMetrics
from .mask_preprocessor import MaskPreprocessor
from .vectorizer import Vectorizer
from .geometry_optimizer import GeometryOptimizer
from .topology_processor import TopologyProcessor


class ProcessingPipeline:
    """
    数据标准化处理流程
    
    将 SAM 输出的掩膜转换为高质量的 GIS 矢量数据。
    
    处理流程:
    1. 掩膜预处理 - 形态学处理、降噪、填充
    2. 矢量化 - 轮廓提取、多边形构建、坐标转换
    3. 几何优化 - 简化、平滑、规则化
    4. 拓扑与属性 - 拓扑检查/修复、属性计算、质量评估
    
    使用方式:
        pipeline = ProcessingPipeline()
        result = pipeline.process(mask, config)
    """
    
    def __init__(self):
        self.mask_preprocessor = MaskPreprocessor()
        self.vectorizer = Vectorizer()
        self.geometry_optimizer = GeometryOptimizer()
        self.topology_processor = TopologyProcessor()
    
    def process(
        self,
        mask: np.ndarray,
        config: Optional[ProcessingConfig] = None,
        transform: Optional[Any] = None,
        label: str = "detected",
        score: float = 1.0
    ) -> ProcessingResult:
        """
        执行完整的处理流程
        
        Args:
            mask: 二值掩膜 (H, W)
            config: 处理配置
            transform: 地理变换矩阵
            label: 类别标签
            score: 置信度分数
            
        Returns:
            处理结果
        """
        if config is None:
            config = ProcessingConfig()
        
        result = ProcessingResult()
        stages_time = {}
        start_time = time.time()
        
        try:
            # ==================== Stage 1: 掩膜预处理 ====================
            stage_start = time.time()
            result.add_log("开始 Stage 1: 掩膜预处理")
            
            processed_mask = self.mask_preprocessor.process(
                mask,
                kernel_size=config.morphology_kernel_size,
                min_area=config.min_area_pixels,
                fill_holes=config.fill_holes,
                max_hole_area=config.max_hole_area,
                apply_opening=config.apply_opening,
                apply_closing=config.apply_closing,
                smooth_edges=config.smooth_edges,
                blur_size=config.edge_blur_size,
                iterations=config.morphology_iterations
            )
            
            stages_time["mask_preprocessing"] = time.time() - stage_start
            result.add_log(f"  掩膜预处理完成: {stages_time['mask_preprocessing']:.2f}s")
            
            # 保存中间结果
            if config.verbose:
                result.intermediate_results["preprocessed_mask"] = processed_mask
            
            # ==================== Stage 2: 矢量化 ====================
            stage_start = time.time()
            result.add_log("开始 Stage 2: 矢量化")
            
            geometries = self.vectorizer.vectorize(
                processed_mask,
                transform=transform,
                simplify=config.simplify_enabled,
                tolerance=config.simplify_tolerance if config.simplify_enabled else 0,
                min_area=0  # 面积过滤在预处理阶段已完成
            )
            
            stages_time["vectorization"] = time.time() - stage_start
            result.add_log(f"  矢量化完成: {len(geometries)} 个多边形, {stages_time['vectorization']:.2f}s")
            
            if not geometries:
                result.success = False
                result.message = "矢量化未生成任何多边形"
                return result
            
            # ==================== Stage 3: 几何优化 ====================
            stage_start = time.time()
            result.add_log("开始 Stage 3: 几何优化")
            
            optimized_geometries = []
            for geom in geometries:
                optimized = self.geometry_optimizer.optimize(
                    geom,
                    simplify_tolerance=config.simplify_tolerance if config.simplify_enabled else 0,
                    smooth_iterations=config.smooth_iterations if config.smooth_enabled else 0,
                    regularize=config.regularize_enabled,
                    fix_invalid=config.fix_invalid_geometries
                )
                optimized_geometries.append(optimized)
            
            stages_time["geometry_optimization"] = time.time() - stage_start
            result.add_log(f"  几何优化完成: {stages_time['geometry_optimization']:.2f}s")
            
            # ==================== Stage 4: 拓扑与属性 ====================
            stage_start = time.time()
            result.add_log("开始 Stage 4: 拓扑与属性完善")
            
            # 创建 Features
            features = []
            for i, geom in enumerate(optimized_geometries):
                feature = self.vectorizer.to_geojson_feature(
                    geom,
                    properties={
                        "label": label,
                        "score": score,
                        "id": i
                    },
                    feature_id=i
                )
                features.append(feature)
            
            # 拓扑处理
            processed_features, issues = self.topology_processor.process(
                features,
                check_topology=config.check_self_intersection,
                fix_topology=config.auto_fix_topology,
                compute_attributes=config.compute_area or config.compute_perimeter,
                check_overlap=config.check_overlap,
                merge_overlapping=config.merge_overlapping,
                remove_overlaps=config.remove_overlaps if hasattr(config, 'remove_overlaps') else True,
                overlap_threshold=config.overlap_threshold if hasattr(config, 'overlap_threshold') else 0.3
            )
            
            stages_time["topology_attributes"] = time.time() - stage_start
            result.add_log(f"  拓扑与属性完成: {stages_time['topology_attributes']:.2f}s")
            
            # ==================== 生成结果 ====================
            # 创建 GeoJSON
            crs = config.target_crs if config.pixel_to_geo else None
            result.geojson = self.vectorizer.to_geojson_collection(
                processed_features,
                crs=crs or "EPSG:4326"
            )
            result.feature_count = len(processed_features)
            
            # 生成质量报告
            if config.quality_check_enabled:
                result.quality_report = self._generate_quality_report(
                    processed_features, issues, stages_time
                )
            
            # 总处理时间
            total_time = time.time() - start_time
            stages_time["total"] = total_time
            result.add_log(f"处理完成: 共 {result.feature_count} 个要素, 耗时 {total_time:.2f}s")
            
            result.success = True
            result.message = f"成功处理 {result.feature_count} 个要素"
            
        except Exception as e:
            result.success = False
            result.message = f"处理失败: {str(e)}"
            result.add_log(f"错误: {str(e)}")
            import traceback
            result.add_log(traceback.format_exc())
        
        return result
    
    def process_batch(
        self,
        masks: List[np.ndarray],
        config: Optional[ProcessingConfig] = None,
        transform: Optional[Any] = None,
        labels: Optional[List[str]] = None,
        scores: Optional[List[float]] = None
    ) -> ProcessingResult:
        """
        批量处理多个掩膜
        
        Args:
            masks: 掩膜列表
            config: 处理配置
            transform: 地理变换矩阵
            labels: 标签列表
            scores: 分数列表
            
        Returns:
            合并的处理结果
        """
        if config is None:
            config = ProcessingConfig()
        
        if labels is None:
            labels = ["detected"] * len(masks)
        if scores is None:
            scores = [1.0] * len(masks)
        
        all_features = []
        all_logs = []
        total_start = time.time()
        
        for i, (mask, label, score) in enumerate(zip(masks, labels, scores)):
            result = self.process(mask, config, transform, label, score)
            
            if result.success and result.geojson:
                # 更新 feature ID
                for feature in result.geojson.get("features", []):
                    feature["id"] = len(all_features)
                    feature["properties"]["batch_index"] = i
                    all_features.append(feature)
            
            all_logs.extend([f"[Mask {i}] {log}" for log in result.processing_log])
        
        # 创建合并结果
        final_result = ProcessingResult()
        final_result.success = len(all_features) > 0
        final_result.feature_count = len(all_features)
        final_result.processing_log = all_logs
        
        if all_features:
            # ========== 关键：对所有合并后的要素做重叠消除 ==========
            if config.remove_overlaps if hasattr(config, 'remove_overlaps') else True:
                print(f"\n========== 批处理后全局重叠消除 ==========")
                overlap_threshold = config.overlap_threshold if hasattr(config, 'overlap_threshold') else 0.3
                all_features, _ = self.topology_processor.process(
                    all_features,
                    check_topology=False,  # 已经检查过
                    fix_topology=False,    # 已经修复过
                    compute_attributes=False,  # 已经计算过
                    check_overlap=True,
                    merge_overlapping=False,
                    remove_overlaps=True,
                    overlap_threshold=overlap_threshold
                )
                print(f"========== 全局重叠消除完成，剩余 {len(all_features)} 个要素 ==========\n")
            
            final_result.feature_count = len(all_features)
            final_result.geojson = self.vectorizer.to_geojson_collection(
                all_features,
                crs=config.target_crs or "EPSG:4326"
            )
            final_result.message = f"成功处理 {len(masks)} 个掩膜, 生成 {len(all_features)} 个要素"
        else:
            final_result.message = "未生成任何要素"
        
        total_time = time.time() - total_start
        final_result.add_log(f"批处理完成: 耗时 {total_time:.2f}s")
        
        return final_result
    
    def _generate_quality_report(
        self,
        features: List[Dict[str, Any]],
        issues: List,
        stages_time: Dict[str, float]
    ) -> QualityReport:
        """生成质量报告"""
        report = QualityReport()
        report.total_features = len(features)
        report.stages_time = stages_time
        
        # 统计问题
        issues_summary = {}
        for issue in issues:
            issue_type = issue.issue_type
            issues_summary[issue_type] = issues_summary.get(issue_type, 0) + 1
        report.issues_summary = issues_summary
        
        # 计算质量分数
        quality_scores = []
        total_area = 0
        
        for feature in features:
            props = feature.get("properties", {})
            
            is_valid = props.get("is_valid", True)
            if is_valid:
                report.valid_features += 1
            else:
                report.invalid_features += 1
            
            area = props.get("area", 0)
            total_area += area
            
            # 简单质量分数
            score = 1.0 if is_valid else 0.5
            quality_scores.append(score)
        
        report.total_area = total_area
        
        if quality_scores:
            report.average_quality_score = sum(quality_scores) / len(quality_scores)
            report.min_quality_score = min(quality_scores)
            report.max_quality_score = max(quality_scores)
        
        return report
