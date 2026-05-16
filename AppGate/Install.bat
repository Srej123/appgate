@echo off
:: ============================================
:: AppGate - Quick Installer
:: ============================================

title AppGate Installer
color 0B

echo.
echo  ============================================
echo    AppGate - Internet Firewall Manager
echo    Quick Installer
echo  ============================================
echo.

:: Find Python
set "PYTHON_CMD="
python --version >nul 2>&1 && set "PYTHON_CMD=python"
if not defined PYTHON_CMD py --version >nul 2>&1 && set "PYTHON_CMD=py"
if not defined PYTHON_CMD python3 --version >nul 2>&1 && set "PYTHON_CMD=python3"

if not defined PYTHON_CMD (
    echo  [!] Python is not installed!
    echo  [!] Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo  [1/3] Python found - installing dependencies...
%PYTHON_CMD% -m pip install psutil --quiet

echo  [2/3] Creating desktop shortcut...

set SHORTCUT=%USERPROFILE%\Desktop\AppGate.lnk
set TARGET=%~dp0START.bat

echo Set oWS = WScript.CreateObject("WScript.Shell") > CreateShortcut.vbs
echo sLinkFile = "%SHORTCUT%" >> CreateShortcut.vbs
echo Set oLink = oWS.CreateShortcut(sLinkFile) >> CreateShortcut.vbs
echo oLink.TargetPath = "%TARGET%" >> CreateShortcut.vbs
echo oLink.WorkingDirectory = "%~dp0" >> CreateShortcut.vbs
echo oLink.Description = "AppGate - Internet Firewall Manager" >> CreateShortcut.vbs
echo oLink.IconLocation = "shell32.dll,14" >> CreateShortcut.vbs
echo oLink.Save >> CreateShortcut.vbs

cscript CreateShortcut.vbs >nul 2>&1
del CreateShortcut.vbs

echo  [3/3] Setup complete!
echo.
echo  Shortcut created on Desktop!
echo  Just double-click it - admin is requested automatically!
echo.
echo  If you still see admin issues:
echo    1. Click "FIX NOW" in the red banner inside AppGate
echo    2. Click "DIAGNOSE" to find the exact problem
echo    3. Or double-click Fix_Admin.bat
echo.
pause
