# -*- coding: utf-8 -*-
"""
GIS-AI SAM3 Lite - 核心模块

包含:
- SAM 预测器
- GeoTIFF 处理
- 任务管理
- 数据处理流程
"""

from .task_manager import TaskManager, ProgressState, task_manager, progress_state
from .sam_predictor import SAMPredictor, get_sam_predictor

__all__ = [
    'TaskManager',
    'ProgressState', 
    'task_manager',
    'progress_state',
    'SAMPredictor',
    'get_sam_predictor',
]
