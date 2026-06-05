@echo off
setlocal EnableDelayedExpansion
title NFT Collection Generator - Setup & Launch
color 0D

echo.
echo ============================================================
echo   NFT COLLECTION GENERATOR - Setup
echo   Powered by Fooocus AI (Local, Free, Unlimited)
echo ============================================================
echo.

:: Find Python (try 3.10/3.11 venv from Fooocus, then system Python)
set VENV_PYTHON=
set FOOOCUS_VENV="..\Fooocus\fooocus_env\Scripts\python.exe"

if exist %FOOOCUS_VENV% (
    set VENV_PYTHON=%FOOOCUS_VENV%
    echo [OK] Using Fooocus Python environment
    goto :use_venv_pip
)

:: Try system python
where python >nul 2>&1
if %errorlevel% == 0 (
    set VENV_PYTHON=python
    echo [OK] Using system Python
    goto :use_venv_pip
)

echo [ERROR] Python not found!
echo Please run setup_fooocus.bat in the Fooocus folder first.
pause & exit /b 1

:use_venv_pip
echo.
echo [1/2] Installing NFT Generator dependencies...

if exist %FOOOCUS_VENV% (
    :: Use Fooocus venv pip
    "..\Fooocus\fooocus_env\Scripts\pip.exe" install flask requests pillow -q
) else (
    python -m pip install flask requests pillow -q
)

echo [OK] Dependencies installed.
echo.

:: Create the launcher
(
echo @echo off
echo title NFT Collection Generator Dashboard
echo color 0D
echo echo.
echo echo ============================================================
echo echo   NFT COLLECTION GENERATOR
echo echo   Dashboard: http://localhost:5050
echo echo.
echo echo   MAKE SURE Fooocus is running at http://localhost:7865
echo echo   ^(Run Fooocus\run_fooocus.bat in another window^)
echo echo ============================================================
echo echo.
echo cd /d "%~dp0"
if exist %FOOOCUS_VENV% (
echo call "..\Fooocus\fooocus_env\Scripts\activate"
) else (
echo python -m venv nft_env ^>nul 2^>^&1
echo call nft_env\Scripts\activate
echo pip install flask requests pillow -q
)
echo python app.py
echo pause
) > run_nft_generator.bat

echo [2/2] Launcher created: run_nft_generator.bat
echo.
echo ============================================================
echo   SETUP COMPLETE!
echo ============================================================
echo.
echo IMPORTANT: 
echo   1. First start Fooocus: open Fooocus\run_fooocus.bat
echo   2. Then run: run_nft_generator.bat
echo   3. Dashboard opens at: http://localhost:5050
echo.
echo Ready to launch NFT Generator now? (Press any key)
pause >nul
call run_nft_generator.bat
