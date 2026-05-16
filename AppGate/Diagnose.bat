@echo off
:: ============================================
:: AppGate - Diagnostics Tool (v3.2)
:: Checks admin, Python, dependencies, and
:: all 3 admin elevation methods
:: ============================================

title AppGate Diagnostics
color 0B

echo.
echo  =============================================
echo    AppGate - Diagnostics Tool
echo    Checks admin + 3 elevation methods
echo  =============================================
echo.

:: Find Python
set "PYTHON_CMD="
python --version >nul 2>&1 && set "PYTHON_CMD=python"
if not defined PYTHON_CMD py --version >nul 2>&1 && set "PYTHON_CMD=py"
if not defined PYTHON_CMD python3 --version >nul  2>&1 && set "PYTHON_CMD=python3"

:: 1. Python
echo  [1] Checking Python...
if defined PYTHON_CMD (
    %PYTHON_CMD% --version 2>&1
    echo  [OK] Python found (%PYTHON_CMD%)
) else (
    echo  [FAIL] Python not found! Install from https://python.org
    goto :end
)
echo.

:: 2. pip
echo  [2] Checking pip...
%PYTHON_CMD% -m pip --version 2>&1
if %errorLevel% neq 0 (
    echo  [FAIL] pip not found! Reinstall Python with pip.
    goto :end
)
echo.

:: 3. PyInstaller
echo  [3] Checking PyInstaller...
%PYTHON_CMD% -m PyInstaller --version 2>&1
if %errorLevel% neq 0 (
    echo  [FAIL] PyInstaller not found! Installing now...
    %PYTHON_CMD% -m pip install pyinstaller
)
echo.

:: 4. psutil
echo  [4] Checking psutil...
%PYTHON_CMD% -c "import psutil; print('psutil version:', psutil.__version__)" 2>&1
if %errorLevel% neq 0 (
    echo  [FAIL] psutil not found! Installing now...
    %PYTHON_CMD% -m pip install psutil
)
echo.

:: 5. main.py exists?
echo  [5] Checking main.py...
if not exist "%~dp0main.py" (
    echo  [FAIL] main.py not found in: %~dp0
    goto :end
)
echo  [OK] main.py found
echo.

:: 6. Check Python syntax
echo  [6] Checking main.py syntax...
%PYTHON_CMD% -c "import ast; ast.parse(open(r'%~dp0main.py').read()); print('Syntax OK')" 2>&1
if %errorLevel% neq 0 (
    echo  [FAIL] main.py has syntax errors!
    goto :end
)
echo.

:: 7. Check admin manifest
echo  [7] Checking admin manifest...
if exist "%~dp0app.manifest" (
    echo  [OK] app.manifest found - EXE will auto-request admin
) else (
    echo  [INFO] app.manifest not found - EXE will need manual admin
    echo  Run Build_EXE.bat to create it
)
echo.

:: 8. Admin check
echo  [8] Checking admin privileges...
net session >nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] Running as Administrator
) else (
    echo  [INFO] Not running as admin
)
echo.

:: 9. Check elevation methods
echo  [9] Checking admin elevation methods...

:: Check PowerShell
echo  [9a] PowerShell...
powershell -Command "echo ok" >nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] PowerShell is available
) else (
    echo  [FAIL] PowerShell NOT available - Method 2 won't work
)

:: Check cscript/VBScript
echo  [9b] VBScript/cscript...
cscript //? >nul 2>&1
if %errorLevel% equ 0 (
    echo  [OK] VBScript/cscript is available
) else (
    echo  [FAIL] VBScript/cscript NOT available - Method 3 won't work
)

:: Check ShellExecute (always available on Windows)
echo  [9c] ShellExecuteW...
echo  [OK] ShellExecuteW is always available on Windows

echo.

:: 10. Run Python admin diagnostic
echo  [10] Running AppGate admin diagnostic...
echo  =============================================
echo.
cd /d "%~dp0"
%PYTHON_CMD% -c "import main; print(main.diagnose_admin())" 2>&1

echo.

:: 11. Build
echo  [11] Attempting build...
echo  =============================================
echo.

cd /d "%~dp0"
if exist "build" rmdir /S /Q build 2>nul
if exist "dist" rmdir /S /Q dist 2>nul
if exist "AppGate.spec" del /Q AppGate.spec 2>nul

%PYTHON_CMD% -m PyInstaller --onefile --windowed --name "AppGate" --hidden-import psutil --manifest app.manifest --clean --noconfirm main.py

echo.
echo  =============================================
echo.

if exist "dist\AppGate.exe" (
    echo  [OK] BUILD SUCCESSFUL!
    copy /Y "dist\AppGate.exe" "%USERPROFILE%\Desktop\AppGate.exe" >nul
    echo  [OK] Copied to Desktop!
    rmdir /S /Q build 2>nul
    del /Q AppGate.spec 2>nul
    explorer "%USERPROFILE%\Desktop"
) else (
    echo  [FAIL] Build did not produce AppGate.exe
    echo.
    echo  Try: Right-click this file - Run as Administrator
)

:end
echo.
pause
