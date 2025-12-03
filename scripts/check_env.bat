@echo off
setlocal enabledelayedexpansion

:: ========================================================================
::                  GIS-AI SAM3 Lite - Environment Check
:: ========================================================================

set "PROJECT_ROOT=%~dp0.."
cd /d "%PROJECT_ROOT%"

echo ========================================================================
echo          GIS-AI SAM3 Lite - Environment Check
echo ========================================================================
echo.
echo   Project: %PROJECT_ROOT%
echo.
echo ========================================================================
echo.

set "ERRORS=0"
set "WARNINGS=0"

:: ========================================================================
:: Check Core Files
:: ========================================================================
echo [Core Files]
echo.

call :CHECK_FILE "app.py" "Core" "Main App"
call :CHECK_FILE "config.py" "Core" "Config"
call :CHECK_FILE "requirements.txt" "Core" "Dependencies"
call :CHECK_FILE "README.md" "Doc" "Readme"

echo.

:: ========================================================================
:: Check Scripts
:: ========================================================================
echo [Scripts]
echo.

for %%F in ("%PROJECT_ROOT%\*.bat") do (
    echo   [OK] %%~nxF
)

echo.

:: ========================================================================
:: Check Directories
:: ========================================================================
echo [Directories]
echo.

call :CHECK_DIR "docs" "Required" "Documents"
call :CHECK_DIR "modules" "Required" "Modules"
call :CHECK_DIR "sam3" "Required" "SAM3 Source"
call :CHECK_DIR "frontend" "Required" "Frontend"
call :CHECK_DIR "frontend\src" "Required" "Frontend Source"
call :CHECK_DIR "scripts" "Required" "Scripts"

echo.

:: ========================================================================
:: Check Optional Directories
:: ========================================================================
echo [Optional Directories]
echo.

call :CHECK_DIR_OPT "python" "Embedded Python"
call :CHECK_DIR_OPT "models_cache" "Model Cache"
call :CHECK_DIR_OPT "static\dist" "Frontend Build"
call :CHECK_DIR_OPT "temp_wheels" "Offline Wheels"

echo.

:: ========================================================================
:: Check Key Modules
:: ========================================================================
echo [Key Modules]
echo.

call :CHECK_FILE "modules\__init__.py" "Module" "Init"
call :CHECK_FILE "modules\sam_demo.py" "Module" "SAM Demo"
call :CHECK_FILE "modules\geotiff_utils.py" "Module" "GeoTIFF Utils"
call :CHECK_FILE "sam3\sam3\__init__.py" "SAM3" "Init"
call :CHECK_FILE "sam3\sam3\model_builder.py" "SAM3" "Model Builder"

echo.

:: ========================================================================
:: Check Frontend
:: ========================================================================
echo [Frontend Files]
echo.

call :CHECK_FILE "frontend\package.json" "Frontend" "Package"
call :CHECK_FILE "frontend\vite.config.js" "Frontend" "Vite Config"
call :CHECK_FILE "frontend\index.html" "Frontend" "HTML Entry"
call :CHECK_FILE "frontend\src\App.vue" "Frontend" "Vue App"
call :CHECK_FILE "frontend\src\main.js" "Frontend" "JS Entry"

echo.

:: ========================================================================
:: Summary
:: ========================================================================
echo ========================================================================
echo   Summary
echo ========================================================================
echo.

if %ERRORS%==0 (
    if %WARNINGS%==0 (
        echo   [SUCCESS] All checks passed! Ready to package.
    ) else (
        echo   [WARNING] Found %WARNINGS% warnings, but core files are complete.
        echo   You can proceed with packaging.
    )
) else (
    echo   [ERROR] Found %ERRORS% errors, %WARNINGS% warnings
    echo   Please fix errors before packaging!
)

echo.
echo ========================================================================
echo.
echo   Errors: %ERRORS%
echo   Warnings: %WARNINGS%
echo.

if %ERRORS%==0 (
    echo   Next: Run "scripts\pack.bat" to create package
)

echo.
pause
exit /b %ERRORS%

:: ========================================================================
:: Subroutine: Check File
:: ========================================================================
:CHECK_FILE
set "FILE=%~1"
set "TYPE=%~2"
set "DESC=%~3"

if exist "%PROJECT_ROOT%\%FILE%" (
    echo   [OK] [%TYPE%] %DESC%
) else (
    echo   [X]  [%TYPE%] %DESC% - Missing: %FILE%
    set /a ERRORS+=1
)
goto :eof

:: ========================================================================
:: Subroutine: Check Directory
:: ========================================================================
:CHECK_DIR
set "DIR=%~1"
set "TYPE=%~2"
set "DESC=%~3"

if exist "%PROJECT_ROOT%\%DIR%\" (
    echo   [OK] [%TYPE%] %DESC%
) else (
    echo   [X]  [%TYPE%] %DESC% - Missing: %DIR%/
    set /a ERRORS+=1
)
goto :eof

:: ========================================================================
:: Subroutine: Check Optional Directory
:: ========================================================================
:CHECK_DIR_OPT
set "DIR=%~1"
set "DESC=%~2"

if exist "%PROJECT_ROOT%\%DIR%\" (
    echo   [OK] %DIR%/ - Exists
) else (
    echo   [--] %DIR%/ - Not found (%DESC%)
    set /a WARNINGS+=1
)
goto :eof
