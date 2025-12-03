# -*- coding: utf-8 -*-
"""
GIS-AI SAM3 Lite - 程序入口

启动方式:
    python main.py              # 默认启动
    python main.py --dev        # 开发模式 (热重载)
    python main.py --port 8080  # 指定端口
"""

import os
import sys
import argparse
from pathlib import Path

# 确保项目根目录在 Python 路径中
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
os.chdir(ROOT_DIR)


def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(description="GIS-AI SAM3 Lite")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=8000, help="监听端口")
    parser.add_argument("--dev", action="store_true", help="开发模式 (热重载)")
    parser.add_argument("--workers", type=int, default=1, help="工作进程数")
    
    args = parser.parse_args()
    
    import uvicorn
    
    print(f"""
╔══════════════════════════════════════════════════╗
║         GIS-AI SAM3 Lite v2.0                    ║
║         智能地物提取应用                          ║
╠══════════════════════════════════════════════════╣
║  地址: http://{args.host}:{args.port}                    ║
║  API:  http://{args.host}:{args.port}/docs               ║
║  模式: {"开发模式" if args.dev else "生产模式"}                               ║
╚══════════════════════════════════════════════════╝
    """)
    
    uvicorn.run(
        "app_new:app",
        host=args.host,
        port=args.port,
        reload=args.dev,
        workers=args.workers if not args.dev else 1,
        log_level="info" if args.dev else "warning"
    )


if __name__ == "__main__":
    main()
