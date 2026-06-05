@echo off
setlocal EnableDelayedExpansion
title Fooocus Setup - AI Image Generator
color 0A

echo.
echo ============================================================
echo   FOOOCUS LOCAL AI IMAGE GENERATOR - SETUP SCRIPT
echo   100%% Free - Runs on YOUR PC - No Cloud Needed
echo ============================================================
echo.

:: ─── Step 1: Check for Python 3.10 ───────────────────────────────────────────
echo [1/5] Checking for Python 3.10...

set PYTHON310=
for %%P in (
    "C:\Python310\python.exe"
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python310\python.exe"
    "C:\Program Files\Python310\python.exe"
) do (
    if exist %%P (
        set PYTHON310=%%~P
        echo     Found Python 3.10 at: !PYTHON310!
        goto :found_python
    )
)

:: Not found - download it
echo     Python 3.10 not found. Downloading installer...
echo     (This is a one-time download ~25MB)
echo.
powershell -Command "& {
    $url = 'https://www.python.org/ftp/python/3.10.11/python-3.10.11-amd64.exe'
    $out = '$env:TEMP\python310_installer.exe'
    Write-Host '    Downloading Python 3.10.11...'
    Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
    Write-Host '    Installing Python 3.10.11 (quiet install)...'
    Start-Process -FilePath $out -ArgumentList '/quiet InstallAllUsers=0 PrependPath=0 Include_pip=1 Include_launcher=0' -Wait
    Write-Host '    Done!'
}"

:: Re-check after install
for %%P in (
    "C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python310\python.exe"
    "C:\Python310\python.exe"
) do (
    if exist %%P (
        set PYTHON310=%%~P
        echo     Python 3.10 installed at: !PYTHON310!
        goto :found_python
    )
)

echo [ERROR] Could not install Python 3.10 automatically.
echo Please download it manually from: https://www.python.org/downloads/release/python-31011/
echo Then re-run this script.
pause
exit /b 1

:found_python
echo     OK - Using: !PYTHON310!
echo.

:: ─── Step 2: Create Virtual Environment ──────────────────────────────────────
echo [2/5] Creating Python 3.10 virtual environment (fooocus_env)...

if exist "fooocus_env\" (
    echo     Virtual environment already exists. Skipping creation.
) else (
    "!PYTHON310!" -m venv fooocus_env
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause & exit /b 1
    )
    echo     Created fooocus_env\
)
echo.

:: ─── Step 3: Install PyTorch (auto-detect GPU) ───────────────────────────────
echo [3/5] Detecting GPU and installing PyTorch...

:: Detect NVIDIA GPU
powershell -Command "& {
    try {
        $gpu = (Get-WmiObject Win32_VideoController | Where-Object { $_.Name -like '*NVIDIA*' } | Select-Object -First 1).Name
        if ($gpu) { Write-Host \"NVIDIA_FOUND:$gpu\" }
        else {
            $amd = (Get-WmiObject Win32_VideoController | Where-Object { $_.Name -like '*AMD*' -or $_.Name -like '*Radeon*' } | Select-Object -First 1).Name
            if ($amd) { Write-Host \"AMD_FOUND:$amd\" }
            else { Write-Host 'CPU_ONLY' }
        }
    } catch { Write-Host 'CPU_ONLY' }
}" > "%TEMP%\gpu_detect.txt" 2>&1

set /p GPU_RESULT=<"%TEMP%\gpu_detect.txt"
echo     Detected: %GPU_RESULT%

if "!GPU_RESULT:~0,12!" == "NVIDIA_FOUND" (
    echo     Installing PyTorch with CUDA 12.1 support ^(Nvidia GPU^)...
    fooocus_env\Scripts\pip install torch==2.1.0 torchvision==0.16.0 --extra-index-url https://download.pytorch.org/whl/cu121
) else if "!GPU_RESULT:~0,9!" == "AMD_FOUND" (
    echo     Installing PyTorch with DirectML ^(AMD GPU^)...
    fooocus_env\Scripts\pip install torch-directml
) else (
    echo     No dedicated GPU found. Installing CPU-only PyTorch...
    echo     NOTE: Image generation will be slow ^(~3-5 min per image^) without a GPU.
    fooocus_env\Scripts\pip install torch==2.1.0 torchvision==0.16.0
)

echo.

:: ─── Step 4: Install Fooocus dependencies ────────────────────────────────────
echo [4/5] Installing Fooocus dependencies...
fooocus_env\Scripts\pip install -r requirements_versions.txt
if errorlevel 1 (
    echo [WARNING] Some packages may have had issues. Trying to continue...
)
echo.

:: ─── Step 5: Save Python path for launcher ───────────────────────────────────
echo [5/5] Creating launch scripts...
echo !PYTHON310!> .python310_path.txt

:: Detect absolute path to venv python
set VENV_PYTHON=%~dp0fooocus_env\Scripts\python.exe

(
echo @echo off
echo title Fooocus - AI Image Generator
echo color 0B
echo echo.
echo echo ============================================================
echo echo   FOOOCUS AI IMAGE GENERATOR - Starting up...
echo echo   Web UI will open at: http://localhost:7865
echo echo   Press CTRL+C to stop
echo echo ============================================================
echo echo.
echo cd /d "%~dp0"
echo call fooocus_env\Scripts\activate
echo python entry_with_update.py --in-browser
echo pause
) > run_fooocus.bat

(
echo @echo off
echo title Fooocus - ANIME Mode
echo color 0D
echo cd /d "%~dp0"
echo call fooocus_env\Scripts\activate
echo python entry_with_update.py --preset anime --in-browser
echo pause
) > run_fooocus_anime.bat

(
echo @echo off
echo title Fooocus - REALISTIC Mode
echo color 0E
echo cd /d "%~dp0"
echo call fooocus_env\Scripts\activate
echo python entry_with_update.py --preset realistic --in-browser
echo pause
) > run_fooocus_realistic.bat

echo.
echo ============================================================
echo   SETUP COMPLETE!
echo ============================================================
echo.
echo   Three launchers created:
echo     run_fooocus.bat          - General purpose
echo     run_fooocus_anime.bat    - Anime/illustration style
echo     run_fooocus_realistic.bat - Photorealistic style
echo.
echo   FIRST LAUNCH NOTE:
echo   Fooocus will automatically download AI models (~7GB).
echo   This only happens ONCE. After that it's 100%% offline.
echo.
echo   Run 'run_fooocus.bat' now? (Press any key to launch, or close this window)
pause
call run_fooocus.bat
