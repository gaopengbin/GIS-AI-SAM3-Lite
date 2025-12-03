# -*- coding: utf-8 -*-
"""
API 路由注册器

将所有 API 路由注册到 FastAPI 应用
"""

from fastapi import FastAPI

from .task_routes import task_router
from .sam_routes import sam_router
from .geotiff_routes import geotiff_router
from .regularization_routes import regularization_router


def register_routes(app: FastAPI):
    """
    注册所有 API 路由
    
    Args:
        app: FastAPI 应用实例
    """
    # 任务管理路由
    app.include_router(task_router)
    
    # SAM Demo 路由
    app.include_router(sam_router)
    
    # GeoTIFF 处理路由
    app.include_router(geotiff_router)
    
    # 规整化路由
    app.include_router(regularization_router)
    
    print("✓ API 路由已注册")
