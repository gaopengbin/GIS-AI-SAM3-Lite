# -*- coding: utf-8 -*-
"""
建筑物轮廓规整化模块

基于 projectRegularization 项目的深度学习规整化算法
将不规则的建筑物分割掩膜转换为几何规则的多边形（横平竖直）

使用方法:
    from modules.regularization import load_model, regularization
    
    # 加载模型
    model, device = load_model()
    
    # 规整化
    result = regularization(rgb, mask, model, device)
"""

from .regularize import (
    load_model,
    regularization,
    predict_building,
    predict_building_batch,
)

from .models import (
    Encoder,
    GeneratorResNet,
)

__all__ = [
    'load_model',
    'regularization',
    'predict_building',
    'predict_building_batch',
    'Encoder',
    'GeneratorResNet',
]
