@echo off
setlocal enabledelayedexpansion

:: ========================================================================
::                  GIS-AI SAM3 Lite - Build Frontend
:: ========================================================================

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%\frontend"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Build Frontend
echo ========================================================================
echo.

:: Check Node.js
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js not found!
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

:: Check node_modules
if not exist "node_modules" (
    echo Installing dependencies...
    npm install
)

echo Building frontend for production...
echo.

npm run build

if exist "dist" (
    echo.
    echo ========================================================================
    echo   Build complete!
    echo ========================================================================
    echo.
    echo   Output: frontend/dist/
    echo.
) else (
    echo.
    echo [ERROR] Build failed!
)

pause
exit /b 0
