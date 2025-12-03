# -*- coding: utf-8 -*-
"""
SAM 预测器封装

提供统一的 SAM 模型接口:
- SAM 2.1 / SAM 3 支持
- 点提示、框提示、文本提示分割
- 自动分割模式
"""

from typing import Dict, Any, List, Optional, Tuple
import numpy as np

# 延迟导入，避免循环依赖
_sam_demo_instance = None
_SAM_AVAILABLE = None


def _check_sam_available() -> bool:
    """检查 SAM 模块是否可用"""
    global _SAM_AVAILABLE
    if _SAM_AVAILABLE is None:
        try:
            from modules.sam_demo import SAM2Demo, create_sam_demo
            _SAM_AVAILABLE = True
        except ImportError as e:
            print(f"⚠️ SAM Demo 模块不可用: {e}")
            _SAM_AVAILABLE = False
    return _SAM_AVAILABLE


def _get_sam_demo():
    """获取 SAM Demo 实例"""
    global _sam_demo_instance
    return _sam_demo_instance


def _set_sam_demo(instance):
    """设置 SAM Demo 实例"""
    global _sam_demo_instance
    _sam_demo_instance = instance


class SAMPredictor:
    """
    SAM 预测器封装类
    
    提供统一的接口来访问 SAM 2.1 或 SAM 3 模型。
    支持多种分割模式：点提示、框提示、文本提示、自动分割。
    
    使用方式:
        predictor = SAMPredictor()
        predictor.load_model(device="cuda", version="sam3")
        predictor.set_image(image_array)
        
        # 点击分割
        result = predictor.predict_point([(100, 200)], [1])
        
        # 框选分割
        result = predictor.predict_box((10, 20, 200, 300))
        
        # 文本分割 (SAM3)
        result = predictor.predict_text("building")
    """
    
    def __init__(self):
        self._demo = None
        self._model_loaded = False
        self._current_image = None
        self._model_version = None
    
    @property
    def is_available(self) -> bool:
        """检查 SAM 是否可用"""
        return _check_sam_available()
    
    @property
    def is_loaded(self) -> bool:
        """检查模型是否已加载"""
        return self._model_loaded and self._demo is not None
    
    @property
    def model_version(self) -> Optional[str]:
        """获取当前模型版本"""
        return self._model_version
    
    @property
    def has_image(self) -> bool:
        """检查是否已设置图像"""
        return self._current_image is not None
    
    @property
    def text_model_loaded(self) -> bool:
        """检查文本模型是否已加载"""
        if self._demo is None:
            return False
        return getattr(self._demo, 'text_model_loaded', False)
    
    def load_model(self, device: str = "cuda", version: str = "sam3") -> bool:
        """
        加载 SAM 模型
        
        Args:
            device: 计算设备 ("cuda" 或 "cpu")
            version: 模型版本 ("sam2" 或 "sam3")
            
        Returns:
            是否加载成功
        """
        if not self.is_available:
            print("❌ SAM 模块不可用")
            return False
        
        try:
            from modules.sam_demo import create_sam_demo
            
            print(f"🚀 正在加载 {version.upper()} 模型...")
            self._demo = create_sam_demo(device=device, model_version=version)
            
            if self._demo.load_model():
                self._model_loaded = True
                self._model_version = version
                _set_sam_demo(self._demo)
                print(f"✓ {version.upper()} 模型加载成功")
                return True
            else:
                print(f"❌ {version.upper()} 模型加载失败")
                return False
                
        except Exception as e:
            print(f"❌ 模型加载异常: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def switch_model(self, version: str, device: str = None) -> bool:
        """
        切换模型版本
        
        Args:
            version: 新的模型版本
            device: 计算设备 (可选，默认使用当前设备)
            
        Returns:
            是否切换成功
        """
        if device is None:
            device = self._demo.device if self._demo else "cuda"
        
        # 清理当前图像
        self._current_image = None
        
        return self.load_model(device=device, version=version)
    
    def set_image(self, image: np.ndarray) -> bool:
        """
        设置要分割的图像
        
        Args:
            image: RGB 图像数组 (H, W, 3)，值范围 0-255
            
        Returns:
            是否设置成功
        """
        if not self.is_loaded:
            raise RuntimeError("模型未加载，请先调用 load_model()")
        
        try:
            result = self._demo.set_image(image)
            if result:
                self._current_image = image
            return result
        except Exception as e:
            print(f"❌ 设置图像失败: {e}")
            return False
    
    def predict_point(
        self,
        points: List[Tuple[int, int]],
        labels: List[int],
        multimask: bool = True
    ) -> Dict[str, Any]:
        """
        使用点提示进行分割
        
        Args:
            points: 点坐标列表 [(x1, y1), (x2, y2), ...]
            labels: 每个点的标签 (1=前景, 0=背景)
            multimask: 是否返回多个掩膜候选
            
        Returns:
            包含 masks, scores, best_mask, best_score 的字典
        """
        self._check_ready()
        return self._demo.predict_point(points, labels, multimask)
    
    def predict_box(
        self,
        box: Tuple[int, int, int, int],
        multimask: bool = False
    ) -> Dict[str, Any]:
        """
        使用框提示进行分割
        
        Args:
            box: 边界框 (x1, y1, x2, y2)
            multimask: 是否返回多个掩膜候选
            
        Returns:
            包含 masks, scores, best_mask, best_score 的字典
        """
        self._check_ready()
        return self._demo.predict_box(box, multimask)
    
    def predict_combined(
        self,
        points: Optional[List[Tuple[int, int]]] = None,
        labels: Optional[List[int]] = None,
        box: Optional[Tuple[int, int, int, int]] = None,
        multimask: bool = True
    ) -> Dict[str, Any]:
        """
        使用组合提示进行分割（点 + 框）
        
        Args:
            points: 点坐标列表
            labels: 点标签列表
            box: 边界框
            multimask: 是否返回多个掩膜候选
            
        Returns:
            包含 masks, scores, best_mask, best_score 的字典
        """
        self._check_ready()
        return self._demo.predict_combined(points, labels, box, multimask)
    
    def predict_text(
        self,
        text_prompt: str,
        box_threshold: float = 0.25,
        text_threshold: float = 0.25
    ) -> Dict[str, Any]:
        """
        使用文本提示进行分割
        
        支持输入格式:
        - 单个类别: "building"
        - 多个类别: "building, road, car"
        - 中文: "建筑物, 道路"
        
        Args:
            text_prompt: 文本描述
            box_threshold: 检测框置信度阈值
            text_threshold: 文本匹配置信度阈值
            
        Returns:
            包含 masks, scores, boxes, labels, count 等的字典
        """
        self._check_ready()
        return self._demo.predict_text(text_prompt, box_threshold, text_threshold)
    
    def predict_everything(
        self,
        points_per_side: int = 32,
        pred_iou_thresh: float = 0.86,
        stability_score_thresh: float = 0.92,
        min_mask_region_area: int = 100
    ) -> Dict[str, Any]:
        """
        自动分割模式（检测图像中所有目标）
        
        Args:
            points_per_side: 采样点密度
            pred_iou_thresh: IoU 阈值
            stability_score_thresh: 稳定性阈值
            min_mask_region_area: 最小区域面积
            
        Returns:
            包含所有检测到的掩膜信息的字典
        """
        self._check_ready()
        return self._demo.predict_everything(
            points_per_side,
            pred_iou_thresh,
            stability_score_thresh,
            min_mask_region_area
        )
    
    def mask_to_base64(
        self,
        mask: np.ndarray,
        color: Tuple[int, int, int, int] = (0, 120, 255, 128)
    ) -> str:
        """
        将掩膜转换为 Base64 编码的 PNG 图像
        
        Args:
            mask: 布尔掩膜数组
            color: RGBA 颜色
            
        Returns:
            Base64 编码字符串
        """
        if self._demo is None:
            raise RuntimeError("模型未加载")
        return self._demo.mask_to_base64(mask, color)
    
    def get_status(self) -> Dict[str, Any]:
        """获取预测器状态"""
        return {
            "available": self.is_available,
            "model_loaded": self.is_loaded,
            "model_version": self.model_version,
            "text_model_loaded": self.text_model_loaded,
            "has_image": self.has_image,
        }
    
    def _check_ready(self):
        """检查是否准备就绪"""
        if not self.is_loaded:
            raise RuntimeError("模型未加载，请先调用 load_model()")
        if not self.has_image:
            raise RuntimeError("请先调用 set_image() 设置图像")


# 全局预测器实例
_predictor_instance: Optional[SAMPredictor] = None


def get_sam_predictor() -> SAMPredictor:
    """获取全局 SAM 预测器实例（单例模式）"""
    global _predictor_instance
    if _predictor_instance is None:
        _predictor_instance = SAMPredictor()
    return _predictor_instance


def create_sam_predictor() -> SAMPredictor:
    """创建新的 SAM 预测器实例"""
    return SAMPredictor()
