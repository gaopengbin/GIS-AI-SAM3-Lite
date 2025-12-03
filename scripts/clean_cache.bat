@echo off
setlocal enabledelayedexpansion

:: ========================================================================
::                  GIS-AI SAM3 Lite - Clean Cache
:: ========================================================================

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Clean Cache
echo ========================================================================
echo.

echo [1/4] Cleaning Python cache (__pycache__)...
for /d /r "%PROJECT_ROOT%" %%d in (__pycache__) do (
    if exist "%%d" (
        echo   Removing: %%d
        rd /s /q "%%d" 2>nul
    )
)

echo.
echo [2/4] Cleaning .pyc files...
del /s /q "%PROJECT_ROOT%\*.pyc" 2>nul

echo.
echo [3/4] Cleaning temp directory...
if exist "%PROJECT_ROOT%\temp" (
    for /d %%d in ("%PROJECT_ROOT%\temp\*") do (
        echo   Removing: %%d
        rd /s /q "%%d" 2>nul
    )
    del /q "%PROJECT_ROOT%\temp\*" 2>nul
)

echo.
echo [4/4] Cleaning log files...
del /s /q "%PROJECT_ROOT%\*.log" 2>nul

echo.
echo ========================================================================
echo   Cleanup complete!
echo ========================================================================
echo.

pause
exit /b 0
