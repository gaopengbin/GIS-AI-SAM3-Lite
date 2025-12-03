@echo off
chcp 65001 >nul
echo ========================================
echo   GIS-AI-SAM3-Lite 开发模式启动
echo ========================================

cd /d "%~dp0"

echo.
echo [1/2] 激活虚拟环境...
call venv\Scripts\activate.bat

echo.
echo [2/2] 启动后端服务...
echo.
python main.py --dev

pause
