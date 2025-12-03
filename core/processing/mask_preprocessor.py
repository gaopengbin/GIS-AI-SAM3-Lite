# -*- coding: utf-8 -*-
"""
Stage 1: 掩膜预处理

功能:
- 形态学操作 (开闭运算)
- 连通区域分析和过滤
- 孔洞填充
- 边缘平滑
"""

import numpy as np
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass

# 尝试导入 OpenCV
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("⚠️ OpenCV 未安装，部分预处理功能不可用")

# 尝试导入 scipy
try:
    from scipy import ndimage
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False


@dataclass
class MaskStats:
    """掩膜统计信息"""
    total_pixels: int
    foreground_pixels: int
    background_pixels: int
    coverage_ratio: float
    num_components: int
    component_areas: List[int]


class MaskPreprocessor:
    """
    掩膜预处理器
    
    对 SAM 输出的二值掩膜进行预处理：
    1. 形态学操作去噪
    2. 连通区域分析
    3. 小面积过滤
    4. 孔洞填充
    5. 边缘平滑
    
    使用方式:
        preprocessor = MaskPreprocessor()
        processed_mask = preprocessor.process(mask, config)
    """
    
    def __init__(self):
        if not CV2_AVAILABLE:
            print("⚠️ MaskPreprocessor 需要 OpenCV")
    
    def process(
        self,
        mask: np.ndarray,
        kernel_size: int = 3,
        min_area: int = 100,
        fill_holes: bool = True,
        max_hole_area: int = 500,
        apply_opening: bool = True,
        apply_closing: bool = True,
        smooth_edges: bool = True,
        blur_size: int = 3,
        iterations: int = 1,
    ) -> np.ndarray:
        """
        执行完整的掩膜预处理
        
        Args:
            mask: 输入二值掩膜 (H, W)，值为 0 或 1/255
            kernel_size: 形态学操作核大小
            min_area: 最小保留面积（像素）
            fill_holes: 是否填充孔洞
            max_hole_area: 最大孔洞面积（超过保留）
            apply_opening: 是否应用开运算
            apply_closing: 是否应用闭运算
            smooth_edges: 是否平滑边缘
            blur_size: 平滑核大小
            iterations: 形态学操作迭代次数
            
        Returns:
            处理后的二值掩膜
        """
        if not CV2_AVAILABLE:
            return mask
        
        # 确保是二值掩膜
        mask = self._ensure_binary(mask)
        
        # 1. 形态学操作
        if apply_opening or apply_closing:
            mask = self.morphology_process(
                mask, kernel_size, 
                apply_opening, apply_closing, 
                iterations
            )
        
        # 2. 连通区域过滤
        if min_area > 0:
            mask = self.filter_by_area(mask, min_area)
        
        # 3. 填充孔洞
        if fill_holes:
            mask = self.fill_holes(mask, max_hole_area)
        
        # 4. 边缘平滑
        if smooth_edges:
            mask = self.smooth_edges(mask, blur_size)
        
        return mask
    
    def _ensure_binary(self, mask: np.ndarray) -> np.ndarray:
        """确保掩膜是二值的"""
        if mask.dtype == bool:
            return mask.astype(np.uint8)
        if mask.max() > 1:
            return (mask > 127).astype(np.uint8)
        return (mask > 0.5).astype(np.uint8)
    
    def morphology_process(
        self,
        mask: np.ndarray,
        kernel_size: int = 3,
        apply_opening: bool = True,
        apply_closing: bool = True,
        iterations: int = 1
    ) -> np.ndarray:
        """
        形态学处理
        
        - 开运算 (erosion + dilation): 去除小噪点
        - 闭运算 (dilation + erosion): 填充小孔洞、连接断裂
        """
        if not CV2_AVAILABLE:
            return mask
        
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, 
            (kernel_size, kernel_size)
        )
        
        result = mask.copy()
        
        # 开运算：去除小噪点
        if apply_opening:
            result = cv2.morphologyEx(
                result, cv2.MORPH_OPEN, kernel, iterations=iterations
            )
        
        # 闭运算：填充小孔洞
        if apply_closing:
            result = cv2.morphologyEx(
                result, cv2.MORPH_CLOSE, kernel, iterations=iterations
            )
        
        return result
    
    def filter_by_area(
        self,
        mask: np.ndarray,
        min_area: int,
        max_area: int = 0
    ) -> np.ndarray:
        """
        按面积过滤连通区域
        
        Args:
            mask: 二值掩膜
            min_area: 最小面积
            max_area: 最大面积（0=不限制）
            
        Returns:
            过滤后的掩膜
        """
        if not CV2_AVAILABLE:
            return mask
        
        # 找到所有连通区域
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            mask, connectivity=8
        )
        
        # 创建输出掩膜
        result = np.zeros_like(mask)
        
        # 遍历每个连通区域（跳过背景 label=0）
        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            
            # 检查面积范围
            if area >= min_area:
                if max_area == 0 or area <= max_area:
                    result[labels == i] = 1
        
        return result
    
    def fill_holes(
        self,
        mask: np.ndarray,
        max_hole_area: int = 500
    ) -> np.ndarray:
        """
        填充掩膜内部的孔洞
        
        Args:
            mask: 二值掩膜
            max_hole_area: 最大孔洞面积（超过保留）
            
        Returns:
            填充后的掩膜
        """
        if not CV2_AVAILABLE:
            return mask
        
        # 方法1: 使用 floodFill 从边界填充
        # 创建稍大的掩膜用于 floodFill
        h, w = mask.shape
        flood_mask = np.zeros((h + 2, w + 2), dtype=np.uint8)
        
        # 复制原掩膜的反转
        inverted = 1 - mask
        
        # 从左上角开始填充外部区域
        cv2.floodFill(inverted, flood_mask, (0, 0), 255)
        
        # 再次反转得到填充后的结果
        filled = 1 - (inverted > 0).astype(np.uint8)
        
        # 如果需要保留大孔洞
        if max_hole_area > 0:
            # 找到被填充的区域
            holes = filled - mask
            
            # 分析孔洞大小
            num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(holes)
            
            # 恢复大孔洞
            for i in range(1, num_labels):
                area = stats[i, cv2.CC_STAT_AREA]
                if area > max_hole_area:
                    filled[labels == i] = 0
        
        return filled
    
    def smooth_edges(
        self,
        mask: np.ndarray,
        blur_size: int = 3,
        threshold: float = 0.5
    ) -> np.ndarray:
        """
        平滑边缘
        
        使用高斯模糊 + 重新二值化来平滑边缘
        
        Args:
            mask: 二值掩膜
            blur_size: 模糊核大小
            threshold: 二值化阈值
            
        Returns:
            平滑后的掩膜
        """
        if not CV2_AVAILABLE:
            return mask
        
        # 确保 blur_size 是奇数
        if blur_size % 2 == 0:
            blur_size += 1
        
        # 转换为 float 进行模糊
        mask_float = mask.astype(np.float32)
        
        # 高斯模糊
        blurred = cv2.GaussianBlur(mask_float, (blur_size, blur_size), 0)
        
        # 重新二值化
        result = (blurred > threshold).astype(np.uint8)
        
        return result
    
    def separate_instances(
        self,
        mask: np.ndarray,
        min_area: int = 100
    ) -> List[np.ndarray]:
        """
        将掩膜分离为多个独立实例
        
        Args:
            mask: 二值掩膜（可能包含多个连通区域）
            min_area: 最小面积
            
        Returns:
            独立掩膜列表
        """
        if not CV2_AVAILABLE:
            return [mask]
        
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            mask, connectivity=8
        )
        
        instances = []
        for i in range(1, num_labels):
            area = stats[i, cv2.CC_STAT_AREA]
            if area >= min_area:
                instance_mask = (labels == i).astype(np.uint8)
                instances.append(instance_mask)
        
        return instances
    
    def get_stats(self, mask: np.ndarray) -> MaskStats:
        """
        获取掩膜统计信息
        """
        total = mask.size
        foreground = np.sum(mask > 0)
        background = total - foreground
        
        component_areas = []
        num_components = 0
        
        if CV2_AVAILABLE:
            num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(
                self._ensure_binary(mask), connectivity=8
            )
            num_components = num_labels - 1  # 减去背景
            component_areas = [
                stats[i, cv2.CC_STAT_AREA] 
                for i in range(1, num_labels)
            ]
        
        return MaskStats(
            total_pixels=total,
            foreground_pixels=int(foreground),
            background_pixels=int(background),
            coverage_ratio=float(foreground / total) if total > 0 else 0,
            num_components=num_components,
            component_areas=component_areas
        )
    
    def merge_masks(
        self,
        masks: List[np.ndarray],
        mode: str = "union"
    ) -> np.ndarray:
        """
        合并多个掩膜
        
        Args:
            masks: 掩膜列表
            mode: 合并模式
                - "union": 并集
                - "intersection": 交集
                - "weighted": 加权平均
                
        Returns:
            合并后的掩膜
        """
        if not masks:
            return np.array([])
        
        if len(masks) == 1:
            return masks[0]
        
        result = self._ensure_binary(masks[0]).astype(np.float32)
        
        for mask in masks[1:]:
            mask_binary = self._ensure_binary(mask).astype(np.float32)
            
            if mode == "union":
                result = np.maximum(result, mask_binary)
            elif mode == "intersection":
                result = np.minimum(result, mask_binary)
            elif mode == "weighted":
                result = (result + mask_binary) / 2
        
        if mode == "weighted":
            return (result > 0.5).astype(np.uint8)
        
        return result.astype(np.uint8)
