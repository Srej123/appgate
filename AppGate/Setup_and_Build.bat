@echo off
:: ============================================
:: AppGate - COMPLETE Setup + Build
:: This does EVERYTHING automatically.
:: Just double-click and wait!
:: ============================================

title AppGate - Complete Setup
color 0B

echo.
echo  =============================================
echo    AppGate - Complete Setup and Build
echo    (Everything is automatic!)
echo  =============================================
echo.

:: ---- Find Python (try different commands) ----
set "PYTHON_CMD="

python --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python"
    goto :step1
)

py --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=py"
    goto :step1
)

python3 --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python3"
    goto :step1
)

:: Python not found
echo  Python is not installed. Opening download page...
echo  Please install Python 3.8+ then re-run this script.
echo  IMPORTANT: Check "Add Python to PATH" during install!
start https://www.python.org/downloads/
pause
exit /b 1

:step1
for /f "tokens=2 delims= " %%v in ('%PYTHON_CMD% --version 2^>^&1') do set PYVER=%%v
echo  [Step 1/5] Python %PYVER% found (%PYTHON_CMD%)

:: ---- Install dependencies ----
echo  [Step 2/5] Installing dependencies...
%PYTHON_CMD% -m pip install pyinstaller psutil --quiet --disable-pip-version-check
echo  [OK] Dependencies installed

:: ---- Create admin manifest ----
echo  [Step 3/5] Building AppGate.exe...
echo  (This takes about 1-2 minutes, please wait...)
echo.

cd /d "%~dp0"

:: Create manifest so EXE auto-requests admin
echo ^<?xml version="1.0" encoding="UTF-8" standalone="yes"?^> > app.manifest
echo ^<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0"^> >> app.manifest
echo   ^<assemblyIdentity version="3.0.0.0" processorArchitecture="*" name="AppGate" type="win32"/^> >> app.manifest
echo   ^<description^>AppGate - Internet Firewall Manager^</description^> >> app.manifest
echo   ^<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3"^> >> app.manifest
echo     ^<security^> >> app.manifest
echo       ^<requestedPrivileges^> >> app.manifest
echo         ^<requestedExecutionLevel level="requireAdministrator" uiAccess="false"/^> >> app.manifest
echo       ^</requestedPrivileges^> >> app.manifest
echo     ^</security^> >> app.manifest
echo   ^</trustInfo^> >> app.manifest
echo ^</assembly^> >> app.manifest

:: Delete old build files
if exist "build" rmdir /S /Q build 2>nul
if exist "dist" rmdir /S /Q dist 2>nul
if exist "AppGate.spec" del /Q AppGate.spec 2>nul

:: Build with admin manifest
%PYTHON_CMD% -m PyInstaller --onefile --windowed --name "AppGate" --hidden-import psutil --manifest app.manifest --clean --noconfirm main.py

if not exist "dist\AppGate.exe" (
    echo  [!] Build with manifest failed, trying without...
    %PYTHON_CMD% -m PyInstaller --onefile --windowed --name "AppGate" --hidden-import psutil --clean --noconfirm main.py
)

if not exist "dist\AppGate.exe" (
    echo.
    echo  [ERROR] Build failed!
    echo.
    echo  Try these fixes:
    echo  1. Right-click this file - Run as Administrator
    echo  2. Make sure main.py is in the same folder
    echo  3. Run: %PYTHON_CMD% -m pip install --upgrade pyinstaller psutil
    echo.
    pause
    exit /b 1
)

echo.
echo  [OK] AppGate.exe built successfully!

:: ---- Copy to Desktop ----
echo  [Step 4/5] Copying to Desktop...
copy /Y "dist\AppGate.exe" "%USERPROFILE%\Desktop\AppGate.exe" >nul
echo  [OK] Copied to Desktop

:: ---- Cleanup ----
echo  [Step 5/5] Cleaning up...
rmdir /S /Q build 2>nul
del /Q AppGate.spec 2>nul
echo  [OK] Cleanup done

echo.
echo  =============================================
echo    BUILD SUCCESSFUL!
echo  =============================================
echo.
echo  AppGate.exe is on your Desktop!
echo.
echo  HOW TO USE:
echo    1. Double-click AppGate.exe
echo    2. Click YES when Windows asks for permission
echo    3. Block/Unblock apps from the internet!
echo.
echo  NO right-click needed!
echo  NO Python needed on any PC you copy it to!
echo.

explorer "%USERPROFILE%\Desktop"
pause
