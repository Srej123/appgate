@echo off
:: ============================================
:: AppGate - ONE-CLICK START
:: Just double-click this file!
:: It handles EVERYTHING automatically.
:: Now with 3 admin elevation methods!
:: ============================================

title AppGate - Starting...
color 0A

echo.
echo  ========================================
echo    AppGate - Internet Firewall Manager
echo    One-Click Start (3 admin methods)
echo  ========================================
echo.

:: ---- Step 1: Check Python ----
echo  [1/4] Checking Python...

:: Try different Python commands (some PCs have "python", some have "py", some have "python3")
set "PYTHON_CMD="

python --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python"
    goto :python_found
)

py --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=py"
    goto :python_found
)

python3 --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python3"
    goto :python_found
)

:: Python not found - help user install it
echo.
echo  [!] Python is NOT installed on this computer.
echo.
echo  AppGate needs Python to run. Let me help you:
echo.
echo  Opening Python download page...
echo  IMPORTANT: Check "Add Python to PATH" during install!
echo  Then run this file again.
echo.
start https://www.python.org/downloads/
echo.
pause
exit /b 1

:python_found
for /f "tokens=2 delims= " %%v in ('%PYTHON_CMD% --version 2^>^&1') do set PYVER=%%v
echo  [OK] Python %PYVER% found (%PYTHON_CMD%)

:: ---- Step 2: Install psutil (if missing) ----
echo  [2/4] Checking dependencies...

%PYTHON_CMD% -c "import psutil" >nul 2>&1
if %errorLevel% neq 0 (
    echo  Installing required package...
    %PYTHON_CMD% -m pip install psutil --quiet --disable-pip-version-check
    if %errorLevel% neq 0 (
        echo  [!] pip install failed. Trying with --user...
        %PYTHON_CMD% -m pip install psutil --user --quiet --disable-pip-version-check
    )
)
echo  [OK] Dependencies ready

:: ---- Step 3: Request Admin & Launch ----
echo  [3/4] Requesting Administrator privileges...
echo  (Click YES when Windows asks for permission)
echo.

:: Check if already admin
net session >nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] Already running as Administrator
    goto :launch
)

:: Not admin - try Method 1: PowerShell elevation
cd /d "%~dp0"
echo  Trying Method 1: PowerShell...
powershell -Command "Start-Process '%PYTHON_CMD%' -ArgumentList '\"%~dp0main.py\"' -Verb RunAs -WorkingDirectory '%~dp0'" 2>nul
if %errorLevel% equ 0 (
    echo  [OK] Launched with admin via PowerShell!
    exit /b 0
)

:: Method 1 failed - try Method 2: VBScript elevation
echo  Method 1 failed. Trying Method 2: VBScript...
echo Set UAC = CreateObject("Shell.Application") > "%temp%\appgate_start.vbs"
echo UAC.ShellExecute "%PYTHON_CMD%", """%~dp0main.py""", "", "runas", 1 >> "%temp%\appgate_start.vbs"
cscript //nologo "%temp%\appgate_start.vbs" 2>nul
if %errorLevel% equ 0 (
    echo  [OK] Launched with admin via VBScript!
    del "%temp%\appgate_start.vbs" 2>nul
    exit /b 0
)
del "%temp%\appgate_start.vbs" 2>nul

:: Method 2 failed - try Method 3: Python's own elevation
echo  Method 2 failed. Trying Method 3: Python auto-elevation...
echo  (The Python app itself will try to get admin)
echo.
goto :launch_no_admin

:launch
echo  [4/4] Starting AppGate...
echo.
cd /d "%~dp0"
%PYTHON_CMD% main.py
pause
exit /b 0

:launch_no_admin
echo.
echo  [!] Could not auto-elevate to admin.
echo  [!] AppGate will start and try again from inside.
echo  [!] Click "FIX NOW" or "DIAGNOSE" if you see the red banner.
echo.
cd /d "%~dp0"
%PYTHON_CMD% main.py
echo.
echo  Tip: Right-click START.bat -> Run as Administrator
echo  Or double-click Fix_Admin.bat
echo.
pause
exit /b 0
