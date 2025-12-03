@echo off
setlocal enabledelayedexpansion

:: ========================================================================
::                  GIS-AI SAM3 Lite - Update Dependencies
:: ========================================================================

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%"

set "PYTHON_DIR=%PROJECT_ROOT%\python"
set "PYTHON_EXE=%PYTHON_DIR%\python.exe"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Update Dependencies
echo ========================================================================
echo.

:: Check python
if not exist "%PYTHON_EXE%" (
    echo [ERROR] Embedded Python not found!
    echo Please run first_install.bat first.
    pause
    exit /b 1
)

echo [INFO] Upgrading pip...
"%PYTHON_EXE%" -m pip install --upgrade pip

echo.
echo [INFO] Updating dependencies from requirements.txt...
"%PYTHON_EXE%" -m pip install -r requirements.txt --upgrade

echo.
echo ========================================================================
echo   Update complete!
echo ========================================================================
echo.

pause
exit /b 0
