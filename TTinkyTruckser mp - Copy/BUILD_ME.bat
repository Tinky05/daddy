@echo off
title ETS2 Injector - Auto Builder
color 0A
echo.
echo  ============================================
echo   ETS2 Accessory Injector - Auto Builder
echo   by TInky
echo  ============================================
echo.

REM ── Check for Python ──────────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 goto install_python
echo  [OK] Python already installed.
goto build

:install_python
echo  [!] Python not found. Downloading and installing automatically...
echo      Please wait, this may take a minute.
echo.

REM Download Python 3.11 installer using PowerShell (built into all modern Windows)
powershell -Command "& { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '%TEMP%\python_installer.exe' }"

if not exist "%TEMP%\python_installer.exe" (
    echo.
    echo  [ERROR] Download failed. Please check your internet connection.
    pause
    exit /b 1
)

echo  [OK] Download complete. Installing Python silently...
REM /quiet = no UI, PrependPath=1 = adds to PATH automatically
"%TEMP%\python_installer.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0

REM Refresh PATH in this session so python is found immediately
for /f "delims=" %%i in ('powershell -Command "[System.Environment]::GetEnvironmentVariable(\"PATH\",\"User\")"') do set "PATH=%%i;%PATH%"

REM Also check common install location directly
for /f "delims=" %%i in ('powershell -Command "$p = (Get-ChildItem $env:LOCALAPPDATA\Programs\Python -Filter python.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1).DirectoryName; if ($p) { $p }"') do set "PYPATH=%%i"
if defined PYPATH set "PATH=%PYPATH%;%PYPATH%\Scripts;%PATH%"

python --version >nul 2>&1
if errorlevel 1 (
    echo.
    echo  [ERROR] Python install failed or PATH not updated.
    echo  Please restart this .bat file after Python finishes installing.
    pause
    exit /b 1
)
echo  [OK] Python installed successfully!
echo.

:build
echo  [1/3] Installing PyInstaller...
pip install pyinstaller --quiet
if errorlevel 1 (
    echo  [ERROR] Failed to install PyInstaller.
    pause
    exit /b 1
)
echo  [OK] PyInstaller ready.
echo.

echo  [2/3] Building ETS2_Accessory_Injector.exe...
echo        (Takes about 30-60 seconds, please wait...)
echo.
pyinstaller --onefile --windowed --name "ETS2_Accessory_Injector" ets2_injector.py 2>nul
if errorlevel 1 (
    echo.
    echo  [ERROR] Build failed.
    pause
    exit /b 1
)
echo  [OK] Build complete!
echo.

echo  [3/3] Copying .exe to this folder...
copy "dist\ETS2_Accessory_Injector.exe" "ETS2_Accessory_Injector.exe" >nul
echo  [OK] Done!
echo.
echo  ============================================
echo   SUCCESS! ETS2_Accessory_Injector.exe
echo   is ready in this folder. Double-click it!
echo.
echo   Made by TInky
echo  ============================================
echo.
echo  You can delete build\ and dist\ folders now.
echo.
pause
