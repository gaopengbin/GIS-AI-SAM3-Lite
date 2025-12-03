@echo off
setlocal enabledelayedexpansion

:: ========================================================================
::                  GIS-AI SAM3 Lite - Start Frontend Dev Server
:: ========================================================================

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%\frontend"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Frontend Dev Server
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

echo Starting frontend dev server...
echo.
echo Frontend will be available at: http://localhost:5173
echo Press Ctrl+C to stop
echo.

npm run dev

pause
exit /b 0
