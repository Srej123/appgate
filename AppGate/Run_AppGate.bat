@echo off
:: ============================================
:: AppGate - Internet Firewall Manager
:: Run this file as Administrator!
:: ============================================

title AppGate - Internet Firewall Manager
color 0A

echo.
echo  ========================================
echo    AppGate - Internet Firewall Manager
echo  ========================================
echo.

:: Check for admin rights
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo  [!] NOT running as Administrator!
    echo  [!] Requesting admin privileges...
    echo.
    
    :: Try PowerShell elevation first
    cd /d "%~dp0"
    powershell -Command "Start-Process cmd -ArgumentList '/c %~f0' -Verb RunAs" 2>nul
    if %errorLevel% equ 0 exit /b
    
    :: Fallback: VBScript elevation
    echo Set UAC = CreateObject("Shell.Application") > "%temp%\appgate_run.vbs"
    echo UAC.ShellExecute "cmd", "/c %~f0", "", "runas", 1 >> "%temp%\appgate_run.vbs"
    cscript //nologo "%temp%\appgate_run.vbs" 2>nul
    del "%temp%\appgate_run.vbs" 2>nul
    exit /b
)

echo  [OK] Running as Administrator
echo.

:: Find Python
set "PYTHON_CMD="
python --version >nul 2>&1 && set "PYTHON_CMD=python"
if not defined PYTHON_CMD py --version >nul 2>&1 && set "PYTHON_CMD=py"
if not defined PYTHON_CMD python3 --version >nul 2>&1 && set "PYTHON_CMD=python3"

if not defined PYTHON_CMD (
    echo  [!] Python is not installed or not in PATH
    echo  [!] Please install Python 3.8+ from https://python.org
    echo.
    pause
    exit /b 1
)

echo  [OK] Python found (%PYTHON_CMD%)
echo  [.] Starting AppGate...
echo.

:: Run AppGate
cd /d "%~dp0"
%PYTHON_CMD% main.py

pause
