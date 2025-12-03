# -*- coding: utf-8 -*-
"""
日志工具模块

提供统一的日志配置和获取接口
"""

import logging
import sys
from pathlib import Path
from typing import Optional


# 日志格式
DEFAULT_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
SIMPLE_FORMAT = '%(levelname)s: %(message)s'

# 全局日志记录器缓存
_loggers = {}


def setup_logger(
    name: str = "gis_ai_sam3",
    level: int = logging.INFO,
    log_file: Optional[Path] = None,
    format_string: str = DEFAULT_FORMAT
) -> logging.Logger:
    """
    设置日志记录器
    
    Args:
        name: 日志记录器名称
        level: 日志级别
        log_file: 日志文件路径（可选）
        format_string: 日志格式字符串
        
    Returns:
        配置好的日志记录器
    """
    logger = logging.getLogger(name)
    
    # 避免重复配置
    if name in _loggers:
        return _loggers[name]
    
    logger.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter(format_string)
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器（如果指定了文件路径）
    if log_file:
        log_file = Path(log_file)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    _loggers[name] = logger
    return logger


def get_logger(name: str = "gis_ai_sam3") -> logging.Logger:
    """
    获取日志记录器
    
    如果记录器不存在，会创建一个默认配置的记录器。
    
    Args:
        name: 日志记录器名称
        
    Returns:
        日志记录器
    """
    if name in _loggers:
        return _loggers[name]
    
    return setup_logger(name)


# 默认日志记录器
logger = get_logger()
