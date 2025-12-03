# -*- coding: utf-8 -*-
"""
GIS-AI SAM3 Lite - 数据处理流程模块

数据标准化处理流程:
1. 掩膜预处理 (MaskPreprocessor)
2. 矢量化 (Vectorizer)
3. 几何优化 (GeometryOptimizer)
4. 拓扑与属性完善 (TopologyProcessor)
"""

from .config import ProcessingConfig, ProcessingResult, QualityReport
from .mask_preprocessor import MaskPreprocessor
from .vectorizer import Vectorizer
from .geometry_optimizer import GeometryOptimizer
from .topology_processor import TopologyProcessor
from .pipeline import ProcessingPipeline

__all__ = [
    'ProcessingPipeline',
    'ProcessingConfig',
    'ProcessingResult',
    'QualityReport',
    'MaskPreprocessor',
    'Vectorizer',
    'GeometryOptimizer',
    'TopologyProcessor',
]
