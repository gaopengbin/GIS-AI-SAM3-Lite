@echo off
setlocal

:: Get project root
cd /d "%~dp0.."
set "PROJECT_ROOT=%CD%"
set "TEMP_DIR=%PROJECT_ROOT%\temp\pack_temp"
set "OUTPUT_FILE=%PROJECT_ROOT%\GIS-AI-SAM3-Lite_Dev.zip"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Package Tool
echo ========================================================================
echo.
echo   Project: %PROJECT_ROOT%
echo.
echo ========================================================================
echo.
echo   [1] Developer Package (50-100 MB)
echo   [2] Full Portable Package (5-10 GB)
echo   [3] Source Code Only (10-20 MB)
echo   [0] Cancel
echo.
echo ========================================================================

set /p "MODE=Select mode (0-3): "

if "%MODE%"=="0" goto CANCELLED
if "%MODE%"=="1" goto DO_PACK_DEV
if "%MODE%"=="2" goto DO_PACK_FULL
if "%MODE%"=="3" goto DO_PACK_SOURCE
goto CANCELLED

:DO_PACK_DEV
set "OUTPUT_FILE=%PROJECT_ROOT%\GIS-AI-SAM3-Lite_Dev.zip"
echo.
echo Mode 1: Developer Package
echo.
set /p "CONFIRM=Confirm? (Y/N): "
if /i not "%CONFIRM%"=="Y" goto CANCELLED

echo.
echo [1/5] Preparing temp directory...

if exist "%TEMP_DIR%" rd /s /q "%TEMP_DIR%" >nul 2>&1
md "%TEMP_DIR%\GIS-AI-SAM3-Lite" >nul 2>&1

echo [2/5] Copying files...

:: Copy core files
echo     Copying core files...
copy /y "%PROJECT_ROOT%\main.py" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1
copy /y "%PROJECT_ROOT%\app_new.py" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1
copy /y "%PROJECT_ROOT%\config.py" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1
copy /y "%PROJECT_ROOT%\requirements.txt" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1
copy /y "%PROJECT_ROOT%\README.md" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1
copy /y "%PROJECT_ROOT%\*.bat" "%TEMP_DIR%\GIS-AI-SAM3-Lite\" >nul 2>&1

:: Copy directories
echo     Copying api...
xcopy /e /i /q /y "%PROJECT_ROOT%\api" "%TEMP_DIR%\GIS-AI-SAM3-Lite\api" >nul 2>&1

echo     Copying core...
xcopy /e /i /q /y "%PROJECT_ROOT%\core" "%TEMP_DIR%\GIS-AI-SAM3-Lite\core" >nul 2>&1

echo     Copying utils...
xcopy /e /i /q /y "%PROJECT_ROOT%\utils" "%TEMP_DIR%\GIS-AI-SAM3-Lite\utils" >nul 2>&1

echo     Copying docs...
xcopy /e /i /q /y "%PROJECT_ROOT%\docs" "%TEMP_DIR%\GIS-AI-SAM3-Lite\docs" >nul 2>&1

echo     Copying modules...
xcopy /e /i /q /y "%PROJECT_ROOT%\modules" "%TEMP_DIR%\GIS-AI-SAM3-Lite\modules" >nul 2>&1

echo     Copying scripts...
xcopy /e /i /q /y "%PROJECT_ROOT%\scripts" "%TEMP_DIR%\GIS-AI-SAM3-Lite\scripts" >nul 2>&1

echo     Copying sam3 (please wait)...
xcopy /e /i /q /y "%PROJECT_ROOT%\sam3" "%TEMP_DIR%\GIS-AI-SAM3-Lite\sam3" >nul 2>&1
:: Remove .git from sam3
rd /s /q "%TEMP_DIR%\GIS-AI-SAM3-Lite\sam3\.git" >nul 2>&1
:: Remove large assets
rd /s /q "%TEMP_DIR%\GIS-AI-SAM3-Lite\sam3\assets\videos" >nul 2>&1
rd /s /q "%TEMP_DIR%\GIS-AI-SAM3-Lite\sam3\assets\veval" >nul 2>&1

echo     Copying frontend...
xcopy /e /i /q /y "%PROJECT_ROOT%\frontend" "%TEMP_DIR%\GIS-AI-SAM3-Lite\frontend" >nul 2>&1
rd /s /q "%TEMP_DIR%\GIS-AI-SAM3-Lite\frontend\node_modules" >nul 2>&1

echo     Copying static (frontend build)...
if exist "%PROJECT_ROOT%\static\dist" (
    xcopy /e /i /q /y "%PROJECT_ROOT%\static" "%TEMP_DIR%\GIS-AI-SAM3-Lite\static" >nul 2>&1
)

echo     Copying temp_wheels...
xcopy /e /i /q /y "%PROJECT_ROOT%\temp_wheels" "%TEMP_DIR%\GIS-AI-SAM3-Lite\temp_wheels" >nul 2>&1

:: Create empty dirs
md "%TEMP_DIR%\GIS-AI-SAM3-Lite\temp" >nul 2>&1
md "%TEMP_DIR%\GIS-AI-SAM3-Lite\results" >nul 2>&1
md "%TEMP_DIR%\GIS-AI-SAM3-Lite\models_cache" >nul 2>&1

:: Remove pycache
echo     Cleaning cache files...
for /d /r "%TEMP_DIR%" %%d in (__pycache__) do rd /s /q "%%d" >nul 2>&1

echo [3/5] Creating README...
echo GIS-AI SAM3 Lite > "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"
echo. >> "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"
echo Quick Start: >> "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"
echo 1. Extract to any folder >> "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"
echo 2. Run first_install.bat >> "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"
echo 3. Run start_backend.bat >> "%TEMP_DIR%\GIS-AI-SAM3-Lite\README_INSTALL.txt"

echo [4/5] Creating ZIP...
if exist "%OUTPUT_FILE%" del /f "%OUTPUT_FILE%" >nul 2>&1

:: Try using PowerShell with .NET (supports larger files)
echo     Compressing files (this may take a while)...
powershell -NoProfile -Command "$src = '%TEMP_DIR%\GIS-AI-SAM3-Lite'; $dst = '%OUTPUT_FILE%'; Add-Type -A 'System.IO.Compression.FileSystem'; [IO.Compression.ZipFile]::CreateFromDirectory($src, $dst)"

if not exist "%OUTPUT_FILE%" (
    echo     Trying alternative method...
    powershell -NoProfile -Command "Compress-Archive -Path '%TEMP_DIR%\GIS-AI-SAM3-Lite\*' -DestinationPath '%OUTPUT_FILE%' -Force -CompressionLevel Fastest"
)

echo [5/5] Cleaning up...
rd /s /q "%TEMP_DIR%" >nul 2>&1

if exist "%OUTPUT_FILE%" (
    echo.
    echo ========================================================================
    echo   SUCCESS!
    echo ========================================================================
    echo.
    echo   File: %OUTPUT_FILE%
    echo.
    set /p "OPEN=Open folder? (Y/N): "
    if /i "%OPEN%"=="Y" explorer /select,"%OUTPUT_FILE%"
) else (
    echo.
    echo [ERROR] Failed to create ZIP file!
)

goto DONE

:DO_PACK_FULL
echo.
echo Mode 2: Full Package - Not implemented yet
echo Please use Mode 1 for now.
goto DONE

:DO_PACK_SOURCE
echo.
echo Mode 3: Source Package - Not implemented yet  
echo Please use Mode 1 for now.
goto DONE

:CANCELLED
echo.
echo Cancelled.

:DONE
echo.
echo Press any key to exit...
pause >nul
