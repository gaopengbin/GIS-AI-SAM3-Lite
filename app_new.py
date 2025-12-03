# -*- coding: utf-8 -*-
"""
GIS-AI SAM3 Lite - 精简版 SAM 3 地物智能提取应用

重构后的主应用入口:
- 使用模块化的 API 路由
- 使用核心模块处理业务逻辑
- 保持与原有 API 的完全兼容
"""
import logging
import traceback
import os
import sys
from pathlib import Path
from datetime import datetime

# 确保当前脚本目录在 Python 路径中
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))
os.chdir(APP_DIR)

# 设置 PROJ 数据库路径，避免警告
try:
    import pyproj
    proj_data_dir = pyproj.datadir.get_data_dir()
    os.environ['PROJ_LIB'] = proj_data_dir
except Exception:
    pass

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

import config

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="GIS-AI SAM3 Lite",
    description="基于 SAM 3 的智能分割应用 - 精简版 (模块化重构)",
    version="2.0.0"
)

# 添加 CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 静态文件支持 (生产模式) ====================
FRONTEND_DIST = Path(__file__).parent / "static" / "dist"
HAS_FRONTEND = FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists()

if HAS_FRONTEND:
    print(f"✓ 检测到前端构建文件: {FRONTEND_DIST}")
    print("  模式: 生产模式 (静态文件)")
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")
else:
    print("✓ 模式: 纯后端 API 服务")
    print("  提示: 前端请单独启动或访问 /docs 查看 API 文档")


# ==================== 全局异常处理 ====================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器"""
    error_id = datetime.now().strftime("%Y%m%d%H%M%S%f")
    logger.error(f"[{error_id}] 未处理的异常: {str(exc)}")
    logger.error(f"[{error_id}] 堆栈跟踪:\n{traceback.format_exc()}")
    
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": f"服务器内部错误，错误ID: {error_id}",
            "error_id": error_id,
        }
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP 异常处理器"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.detail,
            "status_code": exc.status_code
        }
    )


# ==================== 根路由 ====================
@app.get("/", response_class=HTMLResponse)
async def serve_root():
    """根路径"""
    if HAS_FRONTEND:
        return FileResponse(str(FRONTEND_DIST / "index.html"))
    else:
        return """
        <html>
            <head>
                <title>GIS-AI SAM3 Lite</title>
                <style>
                    body { font-family: Arial, sans-serif; max-width: 800px; margin: 50px auto; padding: 20px; }
                    h1 { color: #333; }
                    .info { background: #f0f0f0; padding: 15px; border-radius: 5px; margin: 10px 0; }
                    .link { color: #0066cc; text-decoration: none; }
                    code { background: #e0e0e0; padding: 2px 5px; border-radius: 3px; }
                </style>
            </head>
            <body>
                <h1>🚀 GIS-AI SAM3 Lite v2.0 - 后端服务 (模块化版)</h1>
                <div class="info">
                    <p><strong>状态:</strong> 后端运行中 ✓</p>
                    <p><strong>API 文档:</strong> <a href="/docs" class="link">/docs</a></p>
                    <p><strong>健康检查:</strong> <a href="/health" class="link">/health</a></p>
                </div>
                <div class="info">
                    <h3>📦 前端访问选项:</h3>
                    <ol>
                        <li><strong>开发模式:</strong> 运行 <code>scripts/start_frontend.bat</code></li>
                        <li><strong>生产模式:</strong> 运行 <code>scripts/build_frontend.bat</code></li>
                    </ol>
                </div>
            </body>
        </html>
        """


# ==================== 健康检查 ====================
@app.get("/health")
async def health_check():
    """健康检查接口"""
    # 检查各模块状态
    sam_available = False
    geotiff_available = False
    regularization_available = False
    
    try:
        from modules.sam_demo import SAM2Demo
        sam_available = True
    except ImportError:
        pass
    
    try:
        from modules.geotiff_utils import GeoTiffProcessor
        geotiff_available = True
    except ImportError:
        pass
    
    try:
        from modules.regularization import load_model
        regularization_available = True
    except ImportError:
        pass
    
    return JSONResponse({
        "status": "healthy",
        "version": "2.0.0",
        "sam_available": sam_available,
        "geotiff_available": geotiff_available,
        "regularization_available": regularization_available,
        "timestamp": datetime.now().isoformat()
    })


# ==================== 注册 API 路由 (在 catch-all 之前!) ====================
# 重要: API 路由必须在 catch-all 路由之前注册，否则会被 SPA 路由截获
from api.router import register_routes
register_routes(app)
print("✓ API 路由已注册")


@app.on_event("startup")
async def startup_event():
    """应用启动时的初始化"""
    print("=" * 50)
    print("GIS-AI SAM3 Lite v2.0 (模块化版) 启动中...")
    print("=" * 50)
    
    # 检查依赖
    print("\n检查依赖包...")
    
    try:
        import torch
        print(f"✓ PyTorch {torch.__version__}")
        if torch.cuda.is_available():
            print(f"  GPU: {torch.cuda.get_device_name(0)}")
    except:
        print("✗ PyTorch (AI 功能不可用)")
    
    try:
        from modules.sam_demo import SAM2Demo
        print("✓ SAM Demo 模块")
    except ImportError:
        print("✗ SAM Demo 模块")
    
    try:
        from modules.geotiff_utils import GeoTiffProcessor
        print("✓ GeoTIFF 支持")
    except ImportError:
        print("✗ GeoTIFF 支持")
    
    try:
        from modules.regularization import load_model
        print("✓ 建筑物规整化模块")
    except ImportError:
        print("✗ 建筑物规整化模块")
    
    print("\n" + "=" * 50)
    print("✓ 应用已启动")
    print("  访问: http://localhost:8000")
    print("  API 文档: http://localhost:8000/docs")
    print("=" * 50 + "\n")


# ==================== 前端 SPA 路由 (必须在所有 API 路由之后!) ====================
@app.get("/{full_path:path}", response_class=HTMLResponse)
async def serve_frontend(full_path: str):
    """提供前端 SPA 路由 (catch-all)"""
    if HAS_FRONTEND:
        file_path = FRONTEND_DIST / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
    
    raise HTTPException(status_code=404, detail="Not Found")


if __name__ == "__main__":
    uvicorn.run(
        "app_new:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        workers=1,
        log_level="info"
    )
