# -*- coding: utf-8 -*-
"""
GIS-AI SAM3 Lite - API 路由模块

包含:
- SAM Demo API
- GeoTIFF 处理 API
- 任务管理 API
- 系统状态 API
"""

from .router import register_routes
from .sam_routes import sam_router
from .geotiff_routes import geotiff_router
from .task_routes import task_router

__all__ = [
    'register_routes',
    'sam_router',
    'geotiff_router', 
    'task_router',
]
