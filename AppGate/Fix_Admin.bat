@echo off
:: ============================================
:: AppGate - FORCE ADMIN LAUNCH
:: Use this when auto-admin doesn't work!
:: Right-click this file -> Run as Administrator
:: OR just double-click it - it will try 3 methods
:: ============================================

title AppGate - Force Admin Launch
color 0C

echo.
echo  ============================================
echo    AppGate - Force Admin Launch
echo    This fixes the administrator issue!
echo  ============================================
echo.

:: ---- Step 1: Find Python ----
echo  [1/5] Finding Python...

set "PYTHON_CMD="

python --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python"
    goto :py_found
)

py --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=py"
    goto :py_found
)

python3 --version >nul 2>&1
if %errorLevel% equ 0 (
    set "PYTHON_CMD=python3"
    goto :py_found
)

echo.
echo  [ERROR] Python is NOT installed!
echo  Please install Python from https://www.python.org/downloads/
echo  IMPORTANT: Check "Add Python to PATH" during install!
echo.
pause
exit /b 1

:py_found
for /f "tokens=2 delims= " %%v in ('%PYTHON_CMD% --version 2^>^&1') do set PYVER=%%v
echo  [OK] Python %PYVER% found (%PYTHON_CMD%)

:: ---- Step 2: Install psutil ----
echo  [2/5] Checking dependencies...

%PYTHON_CMD% -c "import psutil" >nul 2>&1
if %errorLevel% neq 0 (
    echo  Installing psutil...
    %PYTHON_CMD% -m pip install psutil --quiet --disable-pip-version-check
    if %errorLevel% neq 0 (
        %PYTHON_CMD% -m pip install psutil --user --quiet --disable-pip-version-check
    )
)
echo  [OK] Dependencies ready

:: ---- Step 3: Check if already admin ----
echo  [3/5] Checking admin status...

net session >nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] Already running as Administrator!
    goto :launch
)

echo  [!] Not admin - trying 3 methods to get admin...
echo.

:: ---- Method 1: PowerShell RunAs ----
echo  [4/5] Method 1: PowerShell RunAs...
echo  (Click YES when Windows asks for permission)
echo.

cd /d "%~dp0"
powershell -Command "Start-Process '%PYTHON_CMD%' -ArgumentList '\"%~dp0main.py\"' -Verb RunAs -WorkingDirectory '%~dp0'" 2>nul
if %errorLevel% equ 0 (
    echo  [OK] Method 1 succeeded! AppGate launching with admin...
    timeout /t 2 >nul
    exit /b 0
)
echo  [X] Method 1 failed. Trying next method...
echo.

:: ---- Method 2: VBScript elevation ----
echo  [4/5] Method 2: VBScript elevation...
echo  (Click YES when Windows asks for permission)
echo.

cd /d "%~dp0"
echo Set UAC = CreateObject("Shell.Application") > "%temp%\appgate_admin.vbs"
echo UAC.ShellExecute "%PYTHON_CMD%", """%~dp0main.py""", "", "runas", 1 >> "%temp%\appgate_admin.vbs"
cscript //nologo "%temp%\appgate_admin.vbs" 2>nul
if %errorLevel% equ 0 (
    echo  [OK] Method 2 succeeded! AppGate launching with admin...
    del "%temp%\appgate_admin.vbs" 2>nul
    timeout /t 2 >nul
    exit /b 0
)
del "%temp%\appgate_admin.vbs" 2>nul
echo  [X] Method 2 failed. Trying next method...
echo.

:: ---- Method 3: runas command (prompts for password) ----
echo  [4/5] Method 3: runas command...
echo  (This will ask for your Windows password)
echo.

cd /d "%~dp0"
runas /user:Administrator "%PYTHON_CMD% \"%~dp0main.py\""
if %errorLevel% equ 0 (
    echo  [OK] Method 3 succeeded!
    timeout /t 2 >nul
    exit /b 0
)
echo  [X] Method 3 failed.
echo.

:: ---- All methods failed ----
echo  ============================================
echo  ALL 3 METHODS FAILED!
echo  ============================================
echo.
echo  Don't worry - try these solutions:
echo.
echo  SOLUTION 1 (Easiest):
echo    Right-click START.bat
echo    Select "Run as Administrator"
echo.
echo  SOLUTION 2:
echo    Right-click this file (Fix_Admin.bat)
echo    Select "Run as Administrator"
echo.
echo  SOLUTION 3:
echo    Open AppGate normally
echo    Click the "DIAGNOSE" button in the red banner
echo    This tells you exactly what's wrong
echo.
echo  SOLUTION 4:
echo    Your Windows account may not have admin rights.
echo    Ask your IT admin to give you admin access.
echo.
echo  ============================================
echo.
pause
exit /b 1

:launch
echo  [4/5] Already admin - launching directly...
echo  [5/5] Starting AppGate...
echo.
cd /d "%~dp0"
%PYTHON_CMD% main.py
pause
exit /b 0
