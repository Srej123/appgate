@echo off
:: ============================================
:: AppGate - One-Click Build to .EXE
:: Auto-requests admin when EXE is run!
:: ============================================

title AppGate - Build EXE
color 0E

echo.
echo  =============================================
echo    AppGate - Building Standalone EXE
echo    (Auto-Admin included!)
echo  =============================================
echo.

:: Find Python (try different commands)
set "PYTHON_CMD="

python --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python"
    goto :found_py
)

py --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=py"
    goto :found_py
)

python3 --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python3"
    goto :found_py
)

echo  [ERROR] Python is NOT installed!
echo  Download from: https://www.python.org/downloads/
echo  IMPORTANT: Check "Add Python to PATH" during install!
pause
exit /b 1

:found_py
echo  [1/5] Python found (%PYTHON_CMD%)
echo  [2/5] Installing dependencies...
%PYTHON_CMD% -m pip install pyinstaller psutil --quiet --disable-pip-version-check

echo  [3/5] Creating admin manifest...

cd /d "%~dp0"

:: Create the manifest file that auto-requests admin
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

echo  [4/5] Building AppGate.exe...
echo  (This takes 1-2 minutes, please wait...)
echo.

:: Clean old builds
if exist "build" rmdir /S /Q build 2>nul
if exist "dist" rmdir /S /Q dist 2>nul
if exist "AppGate.spec" del /Q AppGate.spec 2>nul

:: Build with admin manifest - EXE will auto-ask for admin!
%PYTHON_CMD% -m PyInstaller --onefile --windowed --name "AppGate" --hidden-import psutil --manifest app.manifest --clean --noconfirm main.py

if not exist "dist\AppGate.exe" (
    echo.
    echo  [ERROR] Build failed! Trying without manifest...
    %PYTHON_CMD% -m PyInstaller --onefile --windowed --name "AppGate" --hidden-import psutil --clean --noconfirm main.py
)

if not exist "dist\AppGate.exe" (
    echo.
    echo  [ERROR] Build failed! See errors above.
    echo.
    echo  Common fixes:
    echo  1. Run this file as Administrator
    echo  2. Make sure main.py is in the same folder
    echo  3. Try: %PYTHON_CMD% -m pip install --upgrade pyinstaller psutil
    echo.
    pause
    exit /b 1
)

echo.
echo  [5/5] Build complete!
echo.
echo  SUCCESS! AppGate.exe is at: %~dp0dist\AppGate.exe
echo.
echo  HOW TO USE:
echo    1. Double-click AppGate.exe (NO right-click needed!)
echo    2. Click YES when Windows asks for permission
echo    3. That's it! AppGate opens with admin powers
echo.
echo  The EXE auto-requests admin. No Python needed on any PC!
echo.

explorer "%~dp0dist"
pause
