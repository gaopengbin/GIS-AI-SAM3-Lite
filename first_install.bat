@echo off
setlocal enabledelayedexpansion

echo ========================================================================
echo          GIS-AI SAM3 Lite - First Install (Portable)
echo ========================================================================
echo.

:: Set project directories
set "PROJECT_ROOT=%~dp0"
set "PYTHON_DIR=%PROJECT_ROOT%python"
set "PYTHON_EXE=%PYTHON_DIR%\python.exe"
set "PIP_EXE=%PYTHON_DIR%\Scripts\pip.exe"
set "FRONTEND_DIR=%PROJECT_ROOT%frontend"

:: Mirror sources
set "PIP_MIRROR=https://pypi.tuna.tsinghua.edu.cn/simple"
set "NPM_MIRROR=https://registry.npmmirror.com"
set "LOCAL_WHEELS=%PROJECT_ROOT%temp_wheels"

:: ============================================================
:: Step 1: Check if reinstall needed
:: ============================================================
if exist "%PIP_EXE%" (
    echo [INFO] Existing installation detected.
    echo.
    set /p "REINSTALL=Reinstall? (Y/N): "
    if /i not "!REINSTALL!"=="Y" (
        echo Cancelled.
        pause
        exit /b 0
    )
    echo.
    echo [INFO] Cleaning old packages...
    rd /s /q "%PYTHON_DIR%\Lib\site-packages" 2>nul
    rd /s /q "%PYTHON_DIR%\Scripts" 2>nul
)

:: ============================================================
:: Step 2: Download/Check Embedded Python
:: ============================================================
echo [Step 1/8] Checking Python...
echo ------------------------------------------------------------------------

if exist "%PYTHON_EXE%" (
    echo [OK] Found Python: %PYTHON_EXE%
    "%PYTHON_EXE%" --version
) else (
    echo [INFO] Python not found, downloading embedded version...
    echo.
    echo [INFO] Downloading Python 3.11.9 Embedded (about 25 MB)
    echo        Source: https://www.python.org/ftp/python/3.11.9/
    echo.
    
    set "PYTHON_URL=https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
    set "PYTHON_ZIP=%PROJECT_ROOT%python-embed.zip"
    
    echo [INFO] Downloading with PowerShell...
    powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_ZIP%' -UseBasicParsing"
    
    if not exist "%PYTHON_ZIP%" (
        echo [ERROR] Download failed!
        echo         Please download manually:
        echo         URL: %PYTHON_URL%
        echo         Extract to: %PYTHON_DIR%
        pause
        exit /b 1
    )
    
    echo [INFO] Extracting Python...
    if not exist "%PYTHON_DIR%" md "%PYTHON_DIR%"
    powershell -NoProfile -Command "Expand-Archive -Path '%PYTHON_ZIP%' -DestinationPath '%PYTHON_DIR%' -Force"
    del "%PYTHON_ZIP%" 2>nul
    
    if not exist "%PYTHON_EXE%" (
        echo [ERROR] Python extraction failed!
        pause
        exit /b 1
    )
    
    echo [OK] Python installed
)

echo.

:: ============================================================
:: Step 3: Configure Embedded Python
:: ============================================================
echo [Step 2/8] Configuring Embedded Python...
echo ------------------------------------------------------------------------

set "PTH_FILE=%PYTHON_DIR%\python311._pth"

echo [INFO] Modifying python311._pth for site-packages...
(
    echo python311.zip
    echo .
    echo Lib\site-packages
    echo import site
) > "%PTH_FILE%"

if not exist "%PYTHON_DIR%\Lib\site-packages" (
    md "%PYTHON_DIR%\Lib\site-packages"
)

echo [OK] site-packages directory ready

:: Install pip if needed
if not exist "%PIP_EXE%" (
    echo [INFO] Installing pip...
    
    powershell -NoProfile -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://bootstrap.pypa.io/get-pip.py' -OutFile '%PROJECT_ROOT%get-pip.py' -UseBasicParsing"
    
    if not exist "%PROJECT_ROOT%get-pip.py" (
        echo [ERROR] Failed to download get-pip.py
        pause
        exit /b 1
    )
    
    "%PYTHON_EXE%" "%PROJECT_ROOT%get-pip.py"
    del "%PROJECT_ROOT%get-pip.py" 2>nul
    
    if not exist "%PIP_EXE%" (
        echo [ERROR] pip installation failed!
        pause
        exit /b 1
    )
    
    echo [OK] pip installed
) else (
    echo [OK] pip already exists
)

echo [INFO] Configuring pip mirror (Tsinghua)...
"%PYTHON_EXE%" -m pip config set global.index-url %PIP_MIRROR% >nul 2>&1

echo [INFO] Upgrading pip...
"%PYTHON_EXE%" -m pip install --upgrade pip -q

echo.

:: ============================================================
:: Step 4: Detect GPU
:: ============================================================
echo [Step 3/8] Detecting GPU...
echo ------------------------------------------------------------------------

set "GPU_TYPE=CPU"
set "HAS_NVIDIA=0"
set "IS_RTX50=0"

nvidia-smi --query-gpu=name --format=csv,noheader >nul 2>&1
if %errorlevel% equ 0 (
    echo [INFO] NVIDIA GPU detected:
    nvidia-smi --query-gpu=name --format=csv,noheader
    
    set "HAS_NVIDIA=1"
    
    for /f "delims=" %%i in ('nvidia-smi --query-gpu=name --format=csv,noheader') do (
        set "GPU_NAME=%%i"
        echo !GPU_NAME! | findstr /i "5090 5080 5070 5060 5050 Blackwell" >nul
        if !errorlevel! equ 0 (
            set "IS_RTX50=1"
            set "GPU_TYPE=RTX50"
            echo [INFO] RTX 50 series detected
        ) else (
            set "GPU_TYPE=CUDA"
            echo [INFO] NVIDIA GPU detected (RTX 20/30/40 or older)
        )
    )
) else (
    echo [INFO] No NVIDIA GPU detected, using CPU mode
)

echo.

:: ============================================================
:: Step 5: Install PyTorch
:: ============================================================
echo [Step 4/8] Installing PyTorch...
echo ------------------------------------------------------------------------

set "LOCAL_TORCH_FOUND=0"

if "%GPU_TYPE%"=="RTX50" (
    if exist "%LOCAL_WHEELS%\torch*cu128*.whl" (
        echo [INFO] Found local PyTorch wheels (RTX 50)
        echo [INFO] Installing from local files...
        for %%f in ("%LOCAL_WHEELS%\torch-*cu128*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        for %%f in ("%LOCAL_WHEELS%\torchvision*cu128*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        set "LOCAL_TORCH_FOUND=1"
    )
    
    if "!LOCAL_TORCH_FOUND!"=="0" (
        echo [INFO] Installing PyTorch Nightly + CUDA 12.8 (RTX 50)
        echo [NOTE] RTX 50 series requires PyTorch Nightly
        echo [NOTE] If slow, download whl files to temp_wheels folder
        echo.
        "%PYTHON_EXE%" -m pip install --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
    )
) else if "%GPU_TYPE%"=="CUDA" (
    if exist "%LOCAL_WHEELS%\torch*cu121*.whl" (
        echo [INFO] Found local PyTorch wheels (CUDA 12.1)
        echo [INFO] Installing from local files...
        for %%f in ("%LOCAL_WHEELS%\torch-*cu121*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        for %%f in ("%LOCAL_WHEELS%\torchvision*cu121*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        set "LOCAL_TORCH_FOUND=1"
    )
    
    if "!LOCAL_TORCH_FOUND!"=="0" (
        echo [INFO] Installing PyTorch + CUDA 12.1
        echo.
        "%PYTHON_EXE%" -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
    )
) else (
    if exist "%LOCAL_WHEELS%\torch*cpu*.whl" (
        echo [INFO] Found local PyTorch wheels (CPU)
        echo [INFO] Installing from local files...
        for %%f in ("%LOCAL_WHEELS%\torch-*cpu*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        for %%f in ("%LOCAL_WHEELS%\torchvision*cpu*.whl") do (
            "%PYTHON_EXE%" -m pip install "%%f"
        )
        set "LOCAL_TORCH_FOUND=1"
    )
    
    if "!LOCAL_TORCH_FOUND!"=="0" (
        echo [INFO] Installing PyTorch CPU version
        echo.
        "%PYTHON_EXE%" -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
    )
)

if %errorlevel% neq 0 (
    echo [ERROR] PyTorch installation failed!
    pause
    exit /b 1
)

echo [OK] PyTorch installed
echo.

:: ============================================================
:: Step 6: Verify PyTorch
:: ============================================================
echo [INFO] Verifying PyTorch...
"%PYTHON_EXE%" -c "import torch; print('PyTorch:', torch.__version__); print('CUDA:', torch.cuda.is_available()); print('GPU Count:', torch.cuda.device_count() if torch.cuda.is_available() else 0)"

if %errorlevel% neq 0 (
    echo [WARNING] PyTorch verification failed, but continuing...
)

echo.

:: ============================================================
:: Step 7: Install Other Dependencies
:: ============================================================
echo [Step 5/8] Installing dependencies...
echo ------------------------------------------------------------------------

echo [INFO] Installing from requirements.txt (Tsinghua mirror)...
"%PYTHON_EXE%" -m pip install -r "%PROJECT_ROOT%requirements.txt" -i %PIP_MIRROR%

if %errorlevel% neq 0 (
    echo [ERROR] Dependencies installation failed!
    pause
    exit /b 1
)

echo [OK] Dependencies installed
echo.

:: ============================================================
:: Step 8: Install SAM3
:: ============================================================
echo [Step 6/8] Installing SAM3...
echo ------------------------------------------------------------------------

if exist "%PROJECT_ROOT%sam3\pyproject.toml" (
    echo [INFO] Installing SAM3 in development mode...
    "%PYTHON_EXE%" -m pip install -e "%PROJECT_ROOT%sam3" -i %PIP_MIRROR%
    
    if %errorlevel% neq 0 (
        echo [WARNING] SAM3 installation had issues
    ) else (
        echo [OK] SAM3 installed
    )
) else (
    echo [WARNING] sam3/pyproject.toml not found, skipping
)

echo.

:: ============================================================
:: Step 9: Setup Frontend
:: ============================================================
echo [Step 7/8] Setting up frontend...
echo ------------------------------------------------------------------------

set "FRONTEND_OK=0"

where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Node.js not found
    echo          For frontend dev, install Node.js 18+ from https://nodejs.org/
    echo.
    set /p "SKIP_FRONTEND=Skip frontend setup? (Y/N): "
    if /i not "!SKIP_FRONTEND!"=="Y" (
        pause
        exit /b 1
    )
    echo [INFO] Frontend skipped. Run scripts\build_frontend.bat later.
) else (
    echo [INFO] Node.js version:
    node --version
    
    cd /d "%FRONTEND_DIR%"
    
    echo [INFO] Setting npm mirror...
    call npm config set registry %NPM_MIRROR%
    
    echo.
    echo [INFO] Installing npm packages...
    call npm install
    
    if !errorlevel! neq 0 (
        echo [WARNING] npm install had issues
        cd /d "%PROJECT_ROOT%"
    ) else (
        echo.
        echo [INFO] Building frontend...
        call npm run build
        
        if !errorlevel! neq 0 (
            echo [WARNING] Frontend build had issues
        ) else (
            echo [OK] Frontend built: static/dist/
            set "FRONTEND_OK=1"
        )
        
        cd /d "%PROJECT_ROOT%"
    )
)

echo.

:: ============================================================
:: Step 10: Create Directories
:: ============================================================
echo [Step 8/8] Creating directories...
echo ------------------------------------------------------------------------

if not exist "%PROJECT_ROOT%models_cache" md "%PROJECT_ROOT%models_cache"
if not exist "%PROJECT_ROOT%temp\raster_temp" md "%PROJECT_ROOT%temp\raster_temp"
if not exist "%PROJECT_ROOT%results\geojson" md "%PROJECT_ROOT%results\geojson"

echo [OK] Directory structure ready

if exist "%PROJECT_ROOT%static\dist\index.html" (
    echo [OK] Frontend ready: static/dist/
    set "FRONTEND_OK=1"
) else (
    echo [INFO] Frontend not built
)

echo.

:: ============================================================
:: Done
:: ============================================================
echo ========================================================================
echo                    Installation Complete!
echo ========================================================================
echo.
echo [Configuration]
echo   Python:      %PYTHON_EXE%
echo   Packages:    %PYTHON_DIR%\Lib\site-packages
echo   GPU Mode:    %GPU_TYPE%

if "!FRONTEND_OK!"=="1" (
    echo   Frontend:    Built (Production mode)
) else (
    echo   Frontend:    Not built
)

echo.
echo [Next Steps]

if "!FRONTEND_OK!"=="1" (
    echo   Run "start_backend.bat" to start
    echo   Open: http://localhost:8000
) else (
    echo   1. Run scripts\build_frontend.bat to build frontend
    echo   2. Run start_backend.bat to start
    echo   Open: http://localhost:8000
)

echo.
echo [Endpoints]
echo   Web App:   http://localhost:8000
echo   API Doc:   http://localhost:8000/docs
echo.
echo [Note]
echo   First run will download SAM3 model (2-4 GB)
echo   Model cached in models_cache/
echo.

pause
