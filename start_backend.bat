@echo off
setlocal enabledelayedexpansion

echo ===========================================================
echo          GIS-AI SAM3 Lite - Start Backend
echo ===========================================================
echo.

set "PROJECT_ROOT=%~dp0"
set "PYTHON_DIR=%PROJECT_ROOT%python"
set "PYTHON_EXE=%PYTHON_DIR%\python.exe"

:: Check embedded python
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Embedded Python not found!
    echo.
    echo Please run first_install.bat first.
    pause
    exit /b 1
)

if not exist "%PYTHON_DIR%\Scripts\pip.exe" (
    echo [ERROR] Packages not installed!
    echo.
    echo Please run first_install.bat first.
    pause
    exit /b 1
)

echo [OK] Environment ready
echo.

echo [INFO] GPU Status:
echo -----------------------------------------------------------
"%PYTHON_EXE%" -c "import torch; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available())"
echo.

echo [INFO] Starting FastAPI server...
echo -----------------------------------------------------------
echo   Port:    8000
echo   URL:     http://localhost:8000
echo   API Doc: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop
echo -----------------------------------------------------------
echo.

cd /d "%PROJECT_ROOT%"
"%PYTHON_EXE%" app.py

pause
