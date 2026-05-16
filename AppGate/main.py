"""
AppGate - Per-Application Internet Firewall Manager
====================================================
Version 3.2 - Robust Admin Fix, App Discovery, Easy Setup
Controls which apps can access the internet.
Settings PERSIST after PC restart/shutdown.
JUST DOUBLE-CLICK - Admin is requested automatically!
3 methods to get admin: ShellExecute -> PowerShell -> VBScript
"""

import os
import sys
import json
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path

# ─── Auto-Install Dependencies ────────────────────────────────────────────────
try:
    import psutil
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "psutil", "--quiet"])
    import psutil


# ─── Admin Diagnostic Log ────────────────────────────────────────────────────
_admin_log = []

def _log_admin(msg):
    """Log admin-related messages for diagnostics."""
    import datetime
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    _admin_log.append(f"[{timestamp}] {msg}")
    print(f"  [Admin] {msg}")


# ─── Auto-Admin Elevation (NO MORE RIGHT-CLICK!) ──────────────────────────────
def is_admin():
    """Check if running with Administrator privileges.
    Uses multiple methods to ensure accurate detection on all Windows versions."""
    try:
        if os.environ.get("APPGATE_TEST") == "1":
            _log_admin("Admin test mode - returning True")
            return True
        if os.name == "nt":
            # Method 1: Try ctypes OpenProcessToken (most reliable)
            try:
                import ctypes
                import ctypes.wintypes
                handle = ctypes.windll.kernel32.GetCurrentProcess()
                token = ctypes.wintypes.HANDLE()
                if ctypes.windll.advapi32.OpenProcessToken(handle, 0x0008, ctypes.byref(token)):
                    # TOKEN_QUERY = 0x0008
                    admin_check = ctypes.wintypes.BOOL()
                    size = ctypes.wintypes.DWORD()
                    # TokenElevation = 20
                    if ctypes.windll.advapi32.GetTokenInformation(
                        token, 20, ctypes.byref(admin_check),
                        ctypes.sizeof(admin_check), ctypes.byref(size)
                    ):
                        ctypes.windll.kernel32.CloseHandle(token)
                        result = bool(admin_check.value)
                        _log_admin(f"ctypes token check: admin={result}")
                        return result
                    ctypes.windll.kernel32.CloseHandle(token)
            except Exception as e:
                _log_admin(f"ctypes token check failed: {e}")

            # Method 2: Fallback to net session
            try:
                result = subprocess.run(["net", "session"], capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW).returncode == 0
                _log_admin(f"net session check: admin={result}")
                return result
            except Exception as e:
                _log_admin(f"net session check failed: {e}")

            return False
        return os.getuid() == 0
    except Exception as e:
        _log_admin(f"is_admin exception: {e}")
        return False


def request_admin():
    """
    Automatically re-launch AppGate with Administrator privileges.
    Shows the standard Windows UAC prompt - user just clicks YES.
    Tries 3 methods: ShellExecuteW -> PowerShell -> VBScript
    """
    if os.name != "nt":
        return False

    # If already admin, nothing to do
    if is_admin():
        return True

    # Get the current script/executable path
    if getattr(sys, 'frozen', False):
        script_path = sys.executable
        params = ""
    else:
        script_path = sys.executable
        params = f'"{os.path.abspath(__file__)}"'

    _log_admin(f"Requesting admin. script={script_path}, params={params}")

    # ── Method 1: ShellExecuteW with "runas" verb (standard way) ──
    try:
        import ctypes
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", script_path, params, None, 1
        )
        if ret > 32:
            _log_admin("Method 1 (ShellExecuteW) succeeded")
            sys.exit(0)
        else:
            _log_admin(f"Method 1 (ShellExecuteW) failed, return code: {ret}")
    except Exception as e:
        _log_admin(f"Method 1 (ShellExecuteW) exception: {e}")

    # ── Method 2: PowerShell Start-Process -Verb RunAs ──
    try:
        work_dir = os.path.dirname(os.path.abspath(__file__)) if not getattr(sys, 'frozen', False) else os.path.dirname(sys.executable)
        if params:
            ps_cmd = f"Start-Process '{script_path}' -ArgumentList '{params}' -Verb RunAs -WorkingDirectory '{work_dir}'"
        else:
            ps_cmd = f"Start-Process '{script_path}' -Verb RunAs -WorkingDirectory '{work_dir}'"
        result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        if result.returncode == 0:
            _log_admin("Method 2 (PowerShell) succeeded")
            sys.exit(0)
        else:
            _log_admin(f"Method 2 (PowerShell) failed: {result.stderr.strip()}")
    except Exception as e:
        _log_admin(f"Method 2 (PowerShell) exception: {e}")

    # ── Method 3: VBScript elevation (works even when PowerShell is restricted) ──
    try:
        import tempfile
        vbs_content = f'''Set UAC = CreateObject("Shell.Application")
UAC.ShellExecute "{script_path}", "{params}", "", "runas", 1
'''
        vbs_path = os.path.join(tempfile.gettempdir(), "appgate_elevate.vbs")
        with open(vbs_path, 'w') as f:
            f.write(vbs_content)
        result = subprocess.run(
            ["cscript", "//nologo", vbs_path],
            capture_output=True, text=True, timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )
        # Clean up VBS file
        try:
            os.remove(vbs_path)
        except Exception:
            pass
        if result.returncode == 0:
            _log_admin("Method 3 (VBScript) succeeded")
            sys.exit(0)
        else:
            _log_admin(f"Method 3 (VBScript) failed: {result.stderr.strip()}")
    except Exception as e:
        _log_admin(f"Method 3 (VBScript) exception: {e}")

    _log_admin("ALL 3 admin elevation methods failed!")
    return False


def diagnose_admin():
    """Run a full admin diagnostic and return a report string."""
    import platform
    lines = []
    lines.append("=" * 50)
    lines.append("  AppGate Admin Diagnostic Report")
    lines.append("=" * 50)
    lines.append("")

    # System info
    lines.append(f"OS: {platform.platform()}")
    lines.append(f"Python: {sys.version}")
    lines.append(f"AppGate: v{APP_VERSION}")
    lines.append(f"Frozen/EXE: {getattr(sys, 'frozen', False)}")
    lines.append(f"Script: {os.path.abspath(__file__)}")
    lines.append(f"Executable: {sys.executable}")
    lines.append("")

    # Current admin status
    admin_now = is_admin()
    lines.append(f"Currently Admin: {admin_now}")
    lines.append("")

    # UAC level check
    if os.name == "nt":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", 0, winreg.KEY_READ)
            try:
                consent, _ = winreg.QueryValueEx(key, "ConsentPromptBehaviorAdmin")
                uac_levels = {0: "Never notify (UAC disabled)", 1: "Notify on app changes (no dim)",
                              2: "Notify on app changes (dim desktop)", 3: "Notify on any change (dim desktop)"}
                lines.append(f"UAC Level: {uac_levels.get(consent, f'Unknown ({consent})')}")
            except FileNotFoundError:
                lines.append("UAC Level: Could not read (key not found)")
            try:
                enable_lua, _ = winreg.QueryValueEx(key, "EnableLUA")
                lines.append(f"UAC Enabled: {'Yes' if enable_lua else 'NO - UAC is disabled!'}")
                if not enable_lua:
                    lines.append("  WARNING: UAC is disabled! Admin auto-elevation may not work.")
                    lines.append("  Fix: Enable UAC in Windows Settings > Security > User Account Control")
            except FileNotFoundError:
                lines.append("UAC Enabled: Could not read")
            winreg.CloseKey(key)
        except Exception as e:
            lines.append(f"UAC Check: Error - {e}")

    # Method checks
    lines.append("")
    lines.append("Method Availability Checks:")

    # Check ShellExecuteW
    try:
        import ctypes
        ret = ctypes.windll.shell32.ShellExecuteW(None, "open", "cmd.exe", "/c exit", None, 0)
        lines.append(f"  ShellExecuteW: Available (test ret={ret})")
    except Exception as e:
        lines.append(f"  ShellExecuteW: FAILED - {e}")

    # Check PowerShell
    try:
        result = subprocess.run(["powershell", "-Command", "echo ok"],
            capture_output=True, text=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        lines.append(f"  PowerShell: {'Available' if result.returncode == 0 else 'Available but error'}")
    except Exception as e:
        lines.append(f"  PowerShell: NOT AVAILABLE - {e}")

    # Check cscript/VBScript
    try:
        result = subprocess.run(["cscript", "//?"], capture_output=True, text=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        lines.append(f"  VBScript/cscript: Available")
    except Exception as e:
        lines.append(f"  VBScript/cscript: NOT AVAILABLE - {e}")

    # Check netsh
    try:
        result = subprocess.run(["netsh", "?"], capture_output=True, text=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        lines.append(f"  netsh: {'Available' if result.returncode == 0 else 'Error'}")
    except Exception as e:
        lines.append(f"  netsh: NOT AVAILABLE - {e}")

    # Admin log
    lines.append("")
    lines.append("Admin Elevation Log:")
    if _admin_log:
        for entry in _admin_log[-20:]:  # Last 20 entries
            lines.append(f"  {entry}")
    else:
        lines.append("  No elevation attempts recorded.")

    lines.append("")
    lines.append("=" * 50)
    return "\n".join(lines)


def resolve_shortcut(path_str: str) -> str:
    """Resolve a Windows .lnk shortcut to the actual .exe path.
    Also handles pasted paths with quotes or extra spaces."""
    path_str = path_str.strip().strip('"').strip("'").strip()

    if not path_str:
        return path_str

    # If it's already a .exe, return as-is
    if path_str.lower().endswith('.exe') and os.path.isfile(path_str):
        return path_str

    # If it's a .lnk shortcut, resolve it using PowerShell
    if path_str.lower().endswith('.lnk') and os.path.isfile(path_str):
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 f"(New-Object -ComObject WScript.Shell).CreateShortcut('{path_str}').TargetPath"],
                capture_output=True, text=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            target = result.stdout.strip()
            if target and os.path.isfile(target):
                return target
        except Exception:
            pass

    # If the file doesn't exist, try adding .exe
    if not os.path.isfile(path_str):
        if os.path.isfile(path_str + '.exe'):
            return path_str + '.exe'

    return path_str

# ─── Constants ────────────────────────────────────────────────────────────────
APP_NAME = "AppGate"
APP_VERSION = "3.2.0"
FIREWALL_RULE_PREFIX = "AppGate_Block_"
CONFIG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "AppGate"
CONFIG_FILE = CONFIG_DIR / "appgate_config.json"

# ─── Light Theme Colors ──────────────────────────────────────────────────────
C_BG        = "#f0f2f5"
C_SIDEBAR   = "#ffffff"
C_CARD      = "#ffffff"
C_ACCENT    = "#4361ee"
C_GREEN     = "#2ecc71"
C_GREEN_DK  = "#27ae60"
C_RED       = "#e74c3c"
C_RED_DK    = "#c0392b"
C_YELLOW    = "#f39c12"
C_TEXT      = "#2c3e50"
C_TEXT_DIM  = "#95a5a6"
C_WHITE     = "#ffffff"
C_BORDER    = "#dfe6e9"
C_BTN       = "#4361ee"
C_BTN_HOVER = "#3a56d4"
C_INPUT_BG  = "#f8f9fa"
C_BLOCKED_BG = "#ffeaea"
C_ALLOWED_BG = "#eafff0"

# ─── AutoStart Manager ───────────────────────────────────────────────────────

class AutoStartManager:
    @staticmethod
    def is_auto_start_enabled() -> bool:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
            try:
                value, _ = winreg.QueryValueEx(key, APP_NAME)
                winreg.CloseKey(key)
                return bool(value)
            except FileNotFoundError:
                winreg.CloseKey(key)
                return False
        except Exception:
            return False

    @staticmethod
    def enable_auto_start() -> bool:
        try:
            import winreg
            if getattr(sys, 'frozen', False):
                app_path = f'"{sys.executable}"'
            else:
                app_path = f'"{sys.executable}" "{os.path.abspath(__file__)}"'
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, app_path)
            winreg.CloseKey(key)
            return True
        except Exception:
            return False

    @staticmethod
    def disable_auto_start() -> bool:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
            return True
        except Exception:
            return False


# ─── Firewall Manager ────────────────────────────────────────────────────────

class FirewallManager:
    @staticmethod
    def is_admin():
        return is_admin()

    @staticmethod
    def block_app(app_path: str, app_name: str) -> bool:
        rule_name = f"{FIREWALL_RULE_PREFIX}{app_name}"
        try:
            FirewallManager.unblock_app(app_name)
            for direction in ["Out", "In"]:
                cmd = ["netsh", "advfirewall", "firewall", "add", "rule",
                    f"name={rule_name}_{direction}", f"dir={direction.lower()}",
                    "action=block", f"program={app_path}", "enable=yes",
                    "profile=any",
                    f"description=AppGate: Blocked internet for {app_name}"]
                r = subprocess.run(cmd, capture_output=True, text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
                if r.returncode != 0:
                    return False
            return True
        except Exception:
            return False

    @staticmethod
    def unblock_app(app_name: str) -> bool:
        rule_name = f"{FIREWALL_RULE_PREFIX}{app_name}"
        try:
            for direction in ["Out", "In"]:
                subprocess.run(["netsh", "advfirewall", "firewall", "delete", "rule",
                    f"name={rule_name}_{direction}"], capture_output=True, text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            return True
        except Exception:
            return False

    @staticmethod
    def get_all_blocked_apps() -> list:
        blocked = []
        try:
            result = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule",
                "name=all"], capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            for line in result.stdout.split("\n"):
                line = line.strip()
                if line.startswith("Rule Name:") and FIREWALL_RULE_PREFIX in line:
                    name = line.split(FIREWALL_RULE_PREFIX)[-1].replace("_Out", "").replace("_In", "")
                    if name and name not in blocked:
                        blocked.append(name)
        except Exception:
            pass
        return blocked

    @staticmethod
    def block_all_internet() -> bool:
        try:
            for direction in ["Out", "In"]:
                subprocess.run(["netsh", "advfirewall", "firewall", "add", "rule",
                    f"name=AppGate_BlockAll_{direction}", f"dir={direction.lower()}",
                    "action=block", "enable=yes", "profile=any",
                    "description=AppGate: Emergency Block All Internet"],
                    capture_output=True, text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            return True
        except Exception:
            return False

    @staticmethod
    def unblock_all_internet() -> bool:
        try:
            for direction in ["Out", "In"]:
                subprocess.run(["netsh", "advfirewall", "firewall", "delete", "rule",
                    f"name=AppGate_BlockAll_{direction}"], capture_output=True, text=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            return True
        except Exception:
            return False

    @staticmethod
    def is_all_blocked() -> bool:
        try:
            result = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule",
                "name=AppGate_BlockAll_Out"], capture_output=True, text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            return "AppGate_BlockAll" in result.stdout
        except Exception:
            return False

    @staticmethod
    def sync_rules_on_startup(config: dict) -> dict:
        actual_blocked = FirewallManager.get_all_blocked_apps()
        emergency_active = FirewallManager.is_all_blocked()
        blocked_apps = {}
        for app_name in actual_blocked:
            old_exe = config.get("blocked_apps", {}).get(app_name, "")
            for ca in config.get("custom_apps", []):
                if ca.get("name") == app_name:
                    old_exe = ca.get("exe", old_exe)
                    break
            blocked_apps[app_name] = old_exe
        config["blocked_apps"] = blocked_apps
        config["emergency_block"] = emergency_active
        ConfigManager.save_config(config)
        return config


# ─── Process Scanner ──────────────────────────────────────────────────────────

class ProcessScanner:
    @staticmethod
    def get_running_processes() -> list:
        processes = []
        seen = set()
        skip_names = {
            'System', 'Registry', 'smss.exe', 'csrss.exe', 'wininit.exe',
            'services.exe', 'lsass.exe', 'svchost.exe', 'fontdrvhost.exe',
            'dwm.exe', 'RuntimeBroker.exe', 'sihost.exe', 'taskhostw.exe',
            'explorer.exe', 'ShellExperienceHost.exe', 'SearchUI.exe',
            'SearchHost.exe', 'StartMenuExperienceHost.exe', 'NisSrv.exe',
            'MpCmdRun.exe', 'MsMpEng.exe', 'conhost.exe', 'ctfmon.exe',
            'dllhost.exe', 'backgroundTaskHost.exe', 'applicationframehost.exe',
            'winlogon.exe',
        }
        for proc in psutil.process_iter(['pid', 'name', 'exe']):
            try:
                info = proc.info
                exe = info.get('exe', '')
                name = info.get('name', '')
                if not name or name in seen:
                    continue
                if not exe or not os.path.isfile(exe):
                    continue
                if name in skip_names:
                    continue
                windows_path = os.environ.get('WINDIR', r'C:\Windows').lower()
                if exe.lower().startswith(windows_path):
                    continue
                seen.add(name)
                processes.append({
                    'name': name.replace('.exe', ''),
                    'exe': exe,
                    'pid': info.get('pid', 0),
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return sorted(processes, key=lambda x: x['name'].lower())


# ─── App Discovery Scanner ──────────────────────────────────────────────────

class AppDiscovery:
    """Scans Desktop, Start Menu, and Program Files for installed applications."""

    @staticmethod
    def discover_installed_apps() -> list:
        """
        Scan common Windows locations to find installed applications.
        Returns a list of dicts: [{'name': str, 'exe': str, 'source': str}, ...]
        Scans: Desktop, Start Menu, Program Files, AppData shortcuts.
        """
        apps = []
        seen_exes = set()
        seen_names = set()

        # Locations to scan for .lnk and .exe files
        scan_dirs = []

        # 1. Desktop shortcuts (current user + public)
        desktop = Path.home() / "Desktop"
        public_desktop = Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"
        scan_dirs.extend([("Desktop", desktop), ("Desktop", public_desktop)])

        # 2. Start Menu shortcuts (current user + all users)
        appdata = Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
        programdata = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData"))
        start_menu_user = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        start_menu_all = programdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        scan_dirs.extend([("Start Menu", start_menu_user), ("Start Menu", start_menu_all)])

        # 3. Program Files directories
        prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        prog_files_x86 = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
        scan_dirs.extend([("Program Files", prog_files), ("Program Files", prog_files_x86)])

        # 4. Taskbar pins (optional)
        taskbar = appdata / "Microsoft" / "Internet Explorer" / "Quick Launch" / "User Pinned" / "TaskBar"
        scan_dirs.append(("Taskbar", taskbar))

        for source_label, scan_dir in scan_dirs:
            if not scan_dir.exists():
                continue
            try:
                AppDiscovery._scan_directory(scan_dir, source_label, apps, seen_exes, seen_names, depth=0, max_depth=2 if "Program" in source_label else 3)
            except (PermissionError, OSError):
                continue

        return sorted(apps, key=lambda x: x['name'].lower())

    @staticmethod
    def _scan_directory(directory: Path, source_label: str, apps: list,
                        seen_exes: set, seen_names: set, depth: int, max_depth: int):
        """Recursively scan a directory for .lnk and .exe files."""
        if depth > max_depth:
            return
        try:
            for item in directory.iterdir():
                try:
                    if item.is_dir():
                        # For Program Files, look for .exe in the app folder
                        if "Program" in source_label and depth == 0:
                            AppDiscovery._scan_directory(item, source_label, apps, seen_exes, seen_names, depth + 1, max_depth)
                        continue

                    if not item.is_file():
                        continue

                    exe_path = None
                    app_name = None

                    if item.suffix.lower() == '.lnk':
                        # Resolve shortcut to get the actual .exe
                        resolved = resolve_shortcut(str(item))
                        if resolved and resolved.lower().endswith('.exe') and os.path.isfile(resolved):
                            exe_path = resolved
                            app_name = item.stem  # Shortcut name is usually clean
                    elif item.suffix.lower() == '.exe':
                        exe_path = str(item)
                        app_name = item.stem

                    if not exe_path or not os.path.isfile(exe_path):
                        continue

                    # Skip Windows system files
                    windows_path = os.environ.get('WINDIR', r'C:\Windows').lower()
                    if exe_path.lower().startswith(windows_path):
                        continue

                    # Skip uninstallers, helpers, etc.
                    name_lower = (app_name or '').lower()
                    skip_keywords = ['uninstall', 'unins', 'helper', 'crash', 'updater',
                                     'update', 'install', 'setup', 'config', 'license',
                                     'readme', 'eula', 'redist', 'vcredist', 'dotnet',
                                     'runtime', 'microsoft', 'windows', 'system']
                    if any(kw in name_lower for kw in skip_keywords):
                        continue

                    # Skip duplicates (same exe path)
                    exe_key = exe_path.lower()
                    if exe_key in seen_exes:
                        continue
                    seen_exes.add(exe_key)

                    # Clean up name
                    if not app_name:
                        app_name = Path(exe_path).stem

                    # Skip if name already seen
                    name_key = app_name.lower()
                    if name_key in seen_names:
                        continue
                    seen_names.add(name_key)

                    apps.append({
                        'name': app_name,
                        'exe': exe_path,
                        'source': source_label,
                    })

                except (PermissionError, OSError):
                    continue
        except (PermissionError, OSError):
            pass


# ─── Config Manager ───────────────────────────────────────────────────────────

class ConfigManager:
    @staticmethod
    def ensure_config_dir():
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def load_config() -> dict:
        ConfigManager.ensure_config_dir()
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, 'r') as f:
                    return json.load(f)
            except Exception:
                pass
        return {"blocked_apps": {}, "custom_apps": [], "emergency_block": False, "auto_start": False}

    @staticmethod
    def save_config(config: dict):
        ConfigManager.ensure_config_dir()
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)


# ─── Main Application ────────────────────────────────────────────────────────

class AppGateApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title(f"{APP_NAME} v{APP_VERSION} - Internet Firewall Manager")
        self.root.geometry("920x700")
        self.root.minsize(820, 580)
        self.root.configure(bg=C_BG)
        self.root.resizable(True, True)

        self.config = ConfigManager.load_config()
        self.config = FirewallManager.sync_rules_on_startup(self.config)
        self.app_items = {}
        self.emergency_active = tk.BooleanVar(value=self.config.get("emergency_block", False))
        self.autostart_var = tk.BooleanVar(value=AutoStartManager.is_auto_start_enabled())

        self._build_header()
        self._build_emergency_bar()
        self._build_persistence_banner()
        self._build_search_bar()
        self._build_app_list()
        self._build_footer()

        if not FirewallManager.is_admin():
            self._show_admin_warning()

        self.refresh_apps()

    # ── Header ────────────────────────────────────────────────────────────────
    def _build_header(self):
        header = tk.Frame(self.root, bg=C_SIDEBAR, height=60, highlightbackground=C_BORDER, highlightthickness=1)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        title_frame = tk.Frame(header, bg=C_SIDEBAR)
        title_frame.pack(side=tk.LEFT, padx=20, pady=10)

        tk.Label(title_frame, text="AppGate",
            font=("Segoe UI", 18, "bold"), fg=C_ACCENT, bg=C_SIDEBAR
        ).pack(side=tk.LEFT)

        tk.Label(title_frame, text="  Internet Firewall Manager",
            font=("Segoe UI", 11), fg=C_TEXT_DIM, bg=C_SIDEBAR
        ).pack(side=tk.LEFT, padx=(5, 0), pady=(5, 0))

        btn_frame = tk.Frame(header, bg=C_SIDEBAR)
        btn_frame.pack(side=tk.RIGHT, padx=20)

        # Auto-start
        self.autostart_cb = tk.Checkbutton(btn_frame, text=" Auto-Start",
            variable=self.autostart_var, font=("Segoe UI", 9, "bold"),
            bg=C_SIDEBAR, fg=C_GREEN_DK, selectcolor=C_SIDEBAR,
            activebackground=C_SIDEBAR, activeforeground=C_GREEN_DK,
            cursor="hand2", command=self._toggle_autostart)
        self.autostart_cb.pack(side=tk.RIGHT, padx=(10, 0))

        # Emergency
        self.emergency_toggle = tk.Button(btn_frame, text=" EMERGENCY BLOCK ALL",
            font=("Segoe UI", 9, "bold"), bg=C_RED, fg=C_WHITE,
            activebackground=C_RED_DK, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=self.toggle_emergency)
        self.emergency_toggle.pack(side=tk.RIGHT, padx=(0, 5), ipadx=8, ipady=2)

        # Refresh
        self.refresh_btn = tk.Button(btn_frame, text=" Refresh",
            font=("Segoe UI", 10, "bold"), bg=C_BTN, fg=C_WHITE,
            activebackground=C_BTN_HOVER, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=self.refresh_apps)
        self.refresh_btn.pack(side=tk.RIGHT, ipadx=12, ipady=3)

        # Add App
        self.add_btn = tk.Button(btn_frame, text="+ Add App",
            font=("Segoe UI", 10, "bold"), bg=C_GREEN, fg=C_WHITE,
            activebackground=C_GREEN_DK, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=self.add_custom_app)
        self.add_btn.pack(side=tk.RIGHT, padx=(0, 8), ipadx=12, ipady=3)

    # ── Emergency Bar ────────────────────────────────────────────────────────
    def _build_emergency_bar(self):
        self.emergency_frame = tk.Frame(self.root, bg=C_RED, height=45)
        self.emergency_frame.pack(fill=tk.X, side=tk.TOP)
        self.emergency_frame.pack_propagate(False)

        tk.Label(self.emergency_frame,
            text="  EMERGENCY MODE - All Internet Blocked (PERSISTENT)",
            font=("Segoe UI", 11, "bold"), fg=C_WHITE, bg=C_RED
        ).pack(side=tk.LEFT, padx=20)

        tk.Button(self.emergency_frame, text="DISABLE EMERGENCY",
            font=("Segoe UI", 9, "bold"), bg=C_WHITE, fg=C_RED,
            activebackground=C_BORDER, activeforeground=C_RED,
            relief=tk.FLAT, cursor="hand2", command=self.toggle_emergency
        ).pack(side=tk.RIGHT, padx=20, ipadx=10, ipady=2)

        if not self.emergency_active.get():
            self.emergency_frame.pack_forget()

    # ── Persistence Banner ───────────────────────────────────────────────────
    def _build_persistence_banner(self):
        banner = tk.Frame(self.root, bg="#e8f4fd", height=28, highlightbackground="#bde0fe", highlightthickness=1)
        banner.pack(fill=tk.X, side=tk.TOP)
        banner.pack_propagate(False)

        tk.Label(banner,
            text="  Settings are PERSISTENT - they survive PC restarts and shutdowns",
            font=("Segoe UI", 9), fg="#2980b9", bg="#e8f4fd"
        ).pack(side=tk.LEFT, padx=15)

        tk.Button(banner, text="Remove All Rules",
            font=("Segoe UI", 8, "bold"), bg="#e8f4fd", fg=C_YELLOW,
            activebackground="#e8f4fd", activeforeground=C_YELLOW,
            relief=tk.FLAT, cursor="hand2", command=self._remove_all_rules
        ).pack(side=tk.RIGHT, padx=15)

    # ── Search Bar ───────────────────────────────────────────────────────────
    def _build_search_bar(self):
        search_frame = tk.Frame(self.root, bg=C_BG)
        search_frame.pack(fill=tk.X, padx=20, pady=(10, 5))

        tk.Label(search_frame, text=" Search:",
            font=("Segoe UI", 10), fg=C_TEXT_DIM, bg=C_BG
        ).pack(side=tk.LEFT, padx=(0, 5))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._filter_apps)

        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var,
            font=("Segoe UI", 11), bg=C_CARD, fg=C_TEXT,
            insertbackground=C_TEXT, relief=tk.FLAT,
            highlightbackground=C_BORDER, highlightthickness=1)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), pady=4)

        # Filter buttons
        filter_frame = tk.Frame(search_frame, bg=C_BG)
        filter_frame.pack(side=tk.RIGHT)

        self.filter_var = tk.StringVar(value="all")
        for text, value, color in [("All", "all", C_BTN), ("Blocked", "blocked", C_RED), ("Allowed", "allowed", C_GREEN_DK)]:
            btn = tk.Radiobutton(filter_frame, text=text, variable=self.filter_var,
                value=value, font=("Segoe UI", 9, "bold"),
                bg=C_BG, fg=color, selectcolor=C_BG,
                activebackground=C_BG, activeforeground=color,
                indicatoron=False, relief=tk.FLAT, cursor="hand2",
                command=self._filter_apps)
            btn.pack(side=tk.LEFT, padx=3, pady=4, ipadx=8, ipady=2)

        self.count_label = tk.Label(search_frame, text="",
            font=("Segoe UI", 9), fg=C_TEXT_DIM, bg=C_BG)
        self.count_label.pack(side=tk.RIGHT, padx=(10, 0))

    # ── App List ─────────────────────────────────────────────────────────────
    def _build_app_list(self):
        container = tk.Frame(self.root, bg=C_BORDER, highlightbackground=C_BORDER, highlightthickness=1)
        container.pack(fill=tk.BOTH, expand=True, padx=20, pady=5)

        self.canvas = tk.Canvas(container, bg=C_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=self.canvas.yview)

        self.scrollable_frame = tk.Frame(self.canvas, bg=C_BG)
        self.scrollable_frame.bind("<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.loading_label = tk.Label(self.scrollable_frame,
            text="Scanning applications...", font=("Segoe UI", 12),
            fg=C_TEXT_DIM, bg=C_BG)
        self.loading_label.pack(pady=40)

    # ── Footer ───────────────────────────────────────────────────────────────
    def _build_footer(self):
        footer = tk.Frame(self.root, bg=C_SIDEBAR, height=35, highlightbackground=C_BORDER, highlightthickness=1)
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)

        self.status_label = tk.Label(footer, text="Ready",
            font=("Segoe UI", 9), fg=C_TEXT_DIM, bg=C_SIDEBAR)
        self.status_label.pack(side=tk.LEFT, padx=15)

        tk.Label(footer, text="Rules: PERSISTENT",
            font=("Segoe UI", 9), fg=C_GREEN_DK, bg=C_SIDEBAR
        ).pack(side=tk.RIGHT, padx=15)

        tk.Label(footer, text=f"{APP_NAME} v{APP_VERSION}",
            font=("Segoe UI", 9), fg=C_TEXT_DIM, bg=C_SIDEBAR
        ).pack(side=tk.RIGHT, padx=5)

    # ── App Item Row ─────────────────────────────────────────────────────────
    def _create_app_item(self, parent, app_name, exe_path, is_blocked=False):
        bg_color = C_BLOCKED_BG if is_blocked else C_CARD
        border_color = C_RED if is_blocked else C_BORDER

        item_frame = tk.Frame(parent, bg=bg_color,
            highlightbackground=border_color, highlightthickness=1)
        item_frame.pack(fill=tk.X, padx=5, pady=2, ipadx=12, ipady=6)

        # Icon
        icon_text = "  " if is_blocked else "  "
        tk.Label(item_frame, text=icon_text, font=("Segoe UI", 14),
            bg=bg_color, fg=C_TEXT).pack(side=tk.LEFT, padx=(0, 8))

        # Info
        info_frame = tk.Frame(item_frame, bg=bg_color)
        info_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(info_frame, text=app_name, font=("Segoe UI", 11, "bold"),
            fg=C_TEXT, bg=bg_color, anchor="w").pack(fill=tk.X)

        display_path = exe_path[:65] + "..." if len(exe_path) > 65 else exe_path
        tk.Label(info_frame, text=display_path, font=("Segoe UI", 8),
            fg=C_TEXT_DIM, bg=bg_color, anchor="w").pack(fill=tk.X)

        # Status badge
        status_text = "BLOCKED" if is_blocked else "ALLOWED"
        status_fg = C_RED if is_blocked else C_GREEN_DK
        tk.Label(item_frame, text=status_text, font=("Segoe UI", 9, "bold"),
            fg=status_fg, bg=bg_color).pack(side=tk.LEFT, padx=10)

        # Buttons
        if is_blocked:
            toggle_btn = tk.Button(item_frame, text="UNBLOCK",
                font=("Segoe UI", 9, "bold"), bg=C_GREEN, fg=C_WHITE,
                activebackground=C_GREEN_DK, activeforeground=C_WHITE,
                relief=tk.FLAT, cursor="hand2",
                command=lambda n=app_name, e=exe_path: self.toggle_app(n, e))
        else:
            toggle_btn = tk.Button(item_frame, text="BLOCK",
                font=("Segoe UI", 9, "bold"), bg=C_RED, fg=C_WHITE,
                activebackground=C_RED_DK, activeforeground=C_WHITE,
                relief=tk.FLAT, cursor="hand2",
                command=lambda n=app_name, e=exe_path: self.toggle_app(n, e))
        toggle_btn.pack(side=tk.RIGHT, padx=5, ipadx=12, ipady=2)

        remove_btn = tk.Button(item_frame, text="X", font=("Segoe UI", 9),
            bg=bg_color, fg=C_TEXT_DIM, activebackground=bg_color, activeforeground=C_RED,
            relief=tk.FLAT, cursor="hand2",
            command=lambda n=app_name: self.remove_app(n))
        remove_btn.pack(side=tk.RIGHT, ipadx=4, ipady=2)

        self.app_items[app_name] = {
            'frame': item_frame,
            'status_label': None,  # We rebuild items on refresh
            'toggle_btn': toggle_btn,
            'exe': exe_path,
            'is_blocked': is_blocked,
        }

    # ── Refresh ──────────────────────────────────────────────────────────────
    def refresh_apps(self):
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
        self.app_items.clear()

        self.status_label.config(text="Scanning processes...")
        self.root.update()

        processes = ProcessScanner.get_running_processes()
        custom_apps = self.config.get("custom_apps", [])
        blocked_apps = FirewallManager.get_all_blocked_apps()

        all_apps = {}
        for proc in processes:
            all_apps[proc['name']] = proc['exe']
        for app in custom_apps:
            if app['name'] not in all_apps:
                all_apps[app['name']] = app['exe']
        for app_name in blocked_apps:
            if app_name not in all_apps:
                all_apps[app_name] = self.config.get("blocked_apps", {}).get(app_name, "Unknown")

        for name, exe in sorted(all_apps.items()):
            self._create_app_item(self.scrollable_frame, name, exe, name in blocked_apps)

        total = len(self.app_items)
        self.count_label.config(text=f"{total} apps | {len(blocked_apps)} blocked")
        self.status_label.config(text=f"Loaded {total} applications")

        if FirewallManager.is_all_blocked():
            self.emergency_active.set(True)
            self.emergency_frame.pack(fill=tk.X, side=tk.TOP, after=self.root.winfo_children()[1])

    # ── Toggle App ───────────────────────────────────────────────────────────
    def toggle_app(self, app_name, exe_path):
        if not FirewallManager.is_admin():
            messagebox.showerror("Admin Required",
                "AppGate needs Administrator privileges.\n\nThe app will now restart and ask for admin.")
            request_admin()
            return

        item = self.app_items.get(app_name)
        if not item:
            return

        if item['is_blocked']:
            if FirewallManager.unblock_app(app_name):
                self.status_label.config(text=f"{app_name} - Internet ALLOWED")
                if app_name in self.config.get("blocked_apps", {}):
                    del self.config["blocked_apps"][app_name]
                    ConfigManager.save_config(self.config)
        else:
            if FirewallManager.block_app(exe_path, app_name):
                self.status_label.config(text=f"{app_name} - Internet BLOCKED")
                self.config.setdefault("blocked_apps", {})[app_name] = exe_path
                ConfigManager.save_config(self.config)
            else:
                messagebox.showerror("Error", f"Failed to block {app_name}.\nPlease run as Administrator.")

        self.refresh_apps()

    # ── Remove App ───────────────────────────────────────────────────────────
    def remove_app(self, app_name):
        item = self.app_items.get(app_name)
        if not item:
            return
        if item['is_blocked']:
            FirewallManager.unblock_app(app_name)
        self.config["custom_apps"] = [a for a in self.config.get("custom_apps", []) if a["name"] != app_name]
        if app_name in self.config.get("blocked_apps", {}):
            del self.config["blocked_apps"][app_name]
        ConfigManager.save_config(self.config)
        self.refresh_apps()

    # ── Add Custom App (with App Discovery) ──────────────────────────────────
    def add_custom_app(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Application")
        dialog.geometry("700x650")
        dialog.configure(bg=C_BG)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(True, True)

        # Title
        tk.Label(dialog, text="Add Application to Control",
            font=("Segoe UI", 16, "bold"), fg=C_ACCENT, bg=C_BG
        ).pack(pady=(15, 5))

        # ── DISCOVERED APPS SECTION ────────────────────────────────────────
        discover_label = tk.Label(dialog,
            text="Installed Apps on Your PC:", font=("Segoe UI", 11, "bold"),
            fg=C_TEXT, bg=C_BG)
        discover_label.pack(anchor="w", padx=20, pady=(10, 3))

        # Search bar for discovered apps
        search_disc_frame = tk.Frame(dialog, bg=C_BG)
        search_disc_frame.pack(fill=tk.X, padx=20, pady=(0, 5))

        tk.Label(search_disc_frame, text="Filter:", font=("Segoe UI", 9),
            fg=C_TEXT_DIM, bg=C_BG).pack(side=tk.LEFT, padx=(0, 5))

        disc_search_var = tk.StringVar()
        disc_search_var.trace_add("write", lambda *a: filter_discovered())

        disc_search_entry = tk.Entry(search_disc_frame, textvariable=disc_search_var,
            font=("Segoe UI", 10), bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT,
            relief=tk.FLAT, highlightbackground=C_BORDER, highlightthickness=1)
        disc_search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5), pady=2)

        scan_status = tk.Label(search_disc_frame, text="", font=("Segoe UI", 9),
            fg=C_TEXT_DIM, bg=C_BG)
        scan_status.pack(side=tk.RIGHT, padx=5)

        # Scrollable list for discovered apps
        list_container = tk.Frame(dialog, bg=C_BORDER,
            highlightbackground=C_BORDER, highlightthickness=1)
        list_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        disc_canvas = tk.Canvas(list_container, bg=C_BG, highlightthickness=0)
        disc_scrollbar = ttk.Scrollbar(list_container, orient=tk.VERTICAL, command=disc_canvas.yview)
        disc_scroll_frame = tk.Frame(disc_canvas, bg=C_BG)

        disc_scroll_frame.bind("<Configure>",
            lambda e: disc_canvas.configure(scrollregion=disc_canvas.bbox("all")))
        disc_canvas.create_window((0, 0), window=disc_scroll_frame, anchor="nw")
        disc_canvas.configure(yscrollcommand=disc_scrollbar.set)
        disc_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        disc_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Bind mousewheel to discovered list only when mouse is over it
        def _on_disc_mousewheel(event):
            disc_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        disc_canvas.bind("<Enter>", lambda e: disc_canvas.bind_all("<MouseWheel>", _on_disc_mousewheel))
        disc_canvas.bind("<Leave>", lambda e: disc_canvas.unbind_all("<MouseWheel>"))

        discovered_items = []  # Store references to filter later

        def scan_for_apps():
            """Scan PC for installed apps and populate the list."""
            # Clear existing items
            for widget in disc_scroll_frame.winfo_children():
                widget.destroy()
            discovered_items.clear()
            scan_status.config(text="Scanning...")
            dialog.update()

            # Run discovery
            found_apps = AppDiscovery.discover_installed_apps()

            # Already added apps (from running processes + custom)
            already_added = set(self.app_items.keys())
            already_exes = set(item['exe'].lower() for item in self.app_items.values())

            count = 0
            for app in found_apps:
                # Skip if already in the main list
                if app['exe'].lower() in already_exes:
                    continue
                if app['name'] in already_added:
                    continue

                count += 1
                row = tk.Frame(disc_scroll_frame, bg=C_CARD,
                    highlightbackground=C_BORDER, highlightthickness=1)
                row.pack(fill=tk.X, padx=3, pady=1, ipadx=8, ipady=3)

                # App name + path
                info_frame = tk.Frame(row, bg=C_CARD)
                info_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

                tk.Label(info_frame, text=app['name'], font=("Segoe UI", 10, "bold"),
                    fg=C_TEXT, bg=C_CARD, anchor="w").pack(fill=tk.X)

                # Truncated path
                display = app['exe']
                if len(display) > 60:
                    display = "..." + display[-57:]
                tk.Label(info_frame, text=display, font=("Segoe UI", 8),
                    fg=C_TEXT_DIM, bg=C_CARD, anchor="w").pack(fill=tk.X)

                # Source badge
                source_colors = {"Desktop": "#4361ee", "Start Menu": "#2ecc71",
                                 "Program Files": "#f39c12", "Taskbar": "#e74c3c"}
                src_color = source_colors.get(app['source'], C_TEXT_DIM)
                tk.Label(row, text=f" {app['source']} ", font=("Segoe UI", 8, "bold"),
                    fg=C_WHITE, bg=src_color).pack(side=tk.LEFT, padx=5, ipady=1)

                # Add button
                add_btn = tk.Button(row, text="+ ADD", font=("Segoe UI", 9, "bold"),
                    bg=C_GREEN, fg=C_WHITE, activebackground=C_GREEN_DK,
                    activeforeground=C_WHITE, relief=tk.FLAT, cursor="hand2",
                    command=lambda a=app, r=row: add_discovered_app(a, r))
                add_btn.pack(side=tk.RIGHT, padx=5, ipadx=10, ipady=1)

                discovered_items.append({
                    'frame': row,
                    'name': app['name'].lower(),
                    'exe': app['exe'].lower(),
                })

            if count == 0:
                tk.Label(disc_scroll_frame,
                    text="No new apps found.\nAll installed apps are already in your list!",
                    font=("Segoe UI", 10), fg=C_TEXT_DIM, bg=C_BG).pack(pady=20)

            scan_status.config(text=f"{count} apps found")

        def add_discovered_app(app, row):
            """Add a discovered app to AppGate."""
            self.config.setdefault("custom_apps", []).append({"name": app['name'], "exe": app['exe']})
            ConfigManager.save_config(self.config)
            if app['name'] not in self.app_items:
                self._create_app_item(self.scrollable_frame, app['name'], app['exe'], False)
            # Change button to show it's added
            for widget in row.winfo_children():
                if isinstance(widget, tk.Button) and widget.cget('text') == "+ ADD":
                    widget.config(text="ADDED", bg=C_TEXT_DIM, state=tk.DISABLED)
            self._update_counts()
            self.status_label.config(text=f"Added: {app['name']}")

        def filter_discovered():
            """Filter discovered apps list by search text."""
            search = disc_search_var.get().lower()
            visible = 0
            for item in discovered_items:
                if search in item['name'] or search in item['exe']:
                    item['frame'].pack(fill=tk.X, padx=3, pady=1, ipadx=8, ipady=3)
                    visible += 1
                else:
                    item['frame'].pack_forget()
            scan_status.config(text=f"{visible} shown")

        # ── DIVIDER ────────────────────────────────────────────────────────
        divider = tk.Frame(dialog, bg=C_BORDER, height=2)
        divider.pack(fill=tk.X, padx=20, pady=5)

        # ── MANUAL ADD SECTION ─────────────────────────────────────────────
        manual_section = tk.Frame(dialog, bg=C_BG)
        manual_section.pack(fill=tk.X, padx=20)

        tk.Label(manual_section, text="Or add manually:", font=("Segoe UI", 10, "bold"),
            fg=C_TEXT_DIM, bg=C_BG).pack(anchor="w", pady=(5, 3))

        # Name row
        name_frame = tk.Frame(manual_section, bg=C_BG)
        name_frame.pack(fill=tk.X, pady=2)

        tk.Label(name_frame, text="App Name:", font=("Segoe UI", 10),
            fg=C_TEXT, bg=C_BG, width=10, anchor="w").pack(side=tk.LEFT)

        name_entry = tk.Entry(name_frame, font=("Segoe UI", 10),
            bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT, relief=tk.FLAT,
            highlightbackground=C_BORDER, highlightthickness=1)
        name_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=3)

        # Path row
        path_frame = tk.Frame(manual_section, bg=C_BG)
        path_frame.pack(fill=tk.X, pady=2)

        tk.Label(path_frame, text="App Path:", font=("Segoe UI", 10),
            fg=C_TEXT, bg=C_BG, width=10, anchor="w").pack(side=tk.LEFT)

        path_entry = tk.Entry(path_frame, font=("Segoe UI", 10),
            bg=C_CARD, fg=C_TEXT, insertbackground=C_TEXT, relief=tk.FLAT,
            highlightbackground=C_BORDER, highlightthickness=1)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=3)

        def browse():
            filepath = filedialog.askopenfilename(
                filetypes=[("Executable & Shortcuts", "*.exe *.lnk"), ("Executable Files", "*.exe"), ("Shortcuts", "*.lnk"), ("All Files", "*.*")])
            if filepath:
                resolved = resolve_shortcut(filepath)
                path_entry.delete(0, tk.END)
                path_entry.insert(0, resolved)
                if not name_entry.get():
                    name_entry.insert(0, Path(resolved).stem)

        tk.Button(path_frame, text="Browse", font=("Segoe UI", 9, "bold"),
            bg=C_BTN, fg=C_WHITE, relief=tk.FLAT, cursor="hand2",
            command=browse).pack(side=tk.LEFT, padx=(5, 0), ipadx=8, ipady=1)

        # Manual add button
        def add_manual():
            name = name_entry.get().strip()
            path = path_entry.get().strip()
            if not name or not path:
                messagebox.showwarning("Missing Info", "Please enter both name and path.", parent=dialog)
                return
            path = resolve_shortcut(path)
            if not os.path.isfile(path):
                messagebox.showwarning("Invalid Path",
                    f"File not found:\n{path}\n\n"
                    f"Tips:\n"
                    f"- Use Browse button to find the .exe file\n"
                    f"- Desktop shortcuts (.lnk) are auto-resolved\n"
                    f"- Example: C:\\Program Files\\App\\app.exe",
                    parent=dialog)
                return
            if not name:
                name = Path(path).stem
            self.config.setdefault("custom_apps", []).append({"name": name, "exe": path})
            ConfigManager.save_config(self.config)
            if name not in self.app_items:
                self._create_app_item(self.scrollable_frame, name, path, False)
            dialog.destroy()
            self._update_counts()
            self.status_label.config(text=f"Added: {name} -> {path}")

        tk.Button(manual_section, text="Add Application", font=("Segoe UI", 11, "bold"),
            bg=C_GREEN, fg=C_WHITE, activebackground=C_GREEN_DK, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=add_manual
        ).pack(pady=10, ipadx=20, ipady=5)

        # ── Bottom buttons ─────────────────────────────────────────────────
        bottom_frame = tk.Frame(dialog, bg=C_BG)
        bottom_frame.pack(fill=tk.X, padx=20, pady=(5, 15))

        # Re-scan button
        scan_btn = tk.Button(bottom_frame, text=" Re-Scan PC for Apps",
            font=("Segoe UI", 11, "bold"), bg=C_ACCENT, fg=C_WHITE,
            activebackground=C_BTN_HOVER, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=scan_for_apps)
        scan_btn.pack(side=tk.LEFT, ipadx=15, ipady=5)

        # Close button
        tk.Button(bottom_frame, text="Close", font=("Segoe UI", 10),
            bg=C_TEXT_DIM, fg=C_WHITE, relief=tk.FLAT, cursor="hand2",
            command=dialog.destroy).pack(side=tk.RIGHT, ipadx=15, ipady=3)

        # Auto-scan on open
        scan_for_apps()

    # ── Emergency ────────────────────────────────────────────────────────────
    def toggle_emergency(self):
        if not FirewallManager.is_admin():
            messagebox.showerror("Admin Required", "Need Administrator privileges.\nRestarting with admin...")
            request_admin()
            return

        if self.emergency_active.get():
            FirewallManager.unblock_all_internet()
            self.emergency_active.set(False)
            self.config["emergency_block"] = False
            self.emergency_frame.pack_forget()
            self.status_label.config(text="Emergency mode DISABLED - Internet restored")
        else:
            if messagebox.askyesno("Emergency Block",
                "This will BLOCK ALL internet access.\n\nPersistent across restarts.\n\nAre you sure?",
                icon='warning'):
                FirewallManager.block_all_internet()
                self.emergency_active.set(True)
                self.config["emergency_block"] = True
                self.emergency_frame.pack(fill=tk.X, side=tk.TOP, after=self.root.winfo_children()[1])
                self.status_label.config(text="Emergency mode ACTIVE - All internet blocked")

        ConfigManager.save_config(self.config)

    # ── Auto-start ───────────────────────────────────────────────────────────
    def _toggle_autostart(self):
        if self.autostart_var.get():
            if AutoStartManager.enable_auto_start():
                self.config["auto_start"] = True
                self.status_label.config(text="Auto-start ENABLED")
            else:
                self.autostart_var.set(False)
        else:
            if AutoStartManager.disable_auto_start():
                self.config["auto_start"] = False
                self.status_label.config(text="Auto-start DISABLED")
            else:
                self.autostart_var.set(True)
        ConfigManager.save_config(self.config)

    # ── Remove All Rules ─────────────────────────────────────────────────────
    def _remove_all_rules(self):
        if not FirewallManager.is_admin():
            messagebox.showerror("Admin Required", "Need Administrator privileges.\nRestarting with admin...")
            request_admin()
            return
        if messagebox.askyesno("Remove All Rules",
            "Remove ALL AppGate firewall rules and unblock all apps?", icon='warning'):
            for name in FirewallManager.get_all_blocked_apps():
                FirewallManager.unblock_app(name)
            FirewallManager.unblock_all_internet()
            self.config["blocked_apps"] = {}
            self.config["emergency_block"] = False
            ConfigManager.save_config(self.config)
            self.emergency_active.set(False)
            self.emergency_frame.pack_forget()
            self.refresh_apps()

    # ── Filter ───────────────────────────────────────────────────────────────
    def _filter_apps(self, *args):
        search_text = self.search_var.get().lower()
        filter_value = self.filter_var.get()
        visible = 0
        for name, item in self.app_items.items():
            matches_search = search_text in name.lower()
            if filter_value == "blocked":
                matches_filter = item['is_blocked']
            elif filter_value == "allowed":
                matches_filter = not item['is_blocked']
            else:
                matches_filter = True
            if matches_search and matches_filter:
                item['frame'].pack(fill=tk.X, padx=5, pady=2)
                visible += 1
            else:
                item['frame'].pack_forget()
        self.count_label.config(text=f"{visible} shown")

    def _update_counts(self):
        total = len(self.app_items)
        blocked = sum(1 for i in self.app_items.values() if i['is_blocked'])
        self.count_label.config(text=f"{total} apps | {blocked} blocked")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _show_admin_warning(self):
        """Show a prominent admin warning banner with FIX NOW and DIAGNOSE buttons."""
        self.admin_warning_frame = tk.Frame(self.root, bg="#ff6b6b", height=55,
            highlightbackground=C_RED_DK, highlightthickness=2)
        self.admin_warning_frame.pack(fill=tk.X, side=tk.TOP)
        self.admin_warning_frame.pack_propagate(False)

        # Warning text
        tk.Label(self.admin_warning_frame,
            text="  ADMIN REQUIRED - Firewall control needs Administrator privileges",
            font=("Segoe UI", 10, "bold"), fg=C_WHITE, bg="#ff6b6b"
        ).pack(side=tk.LEFT, padx=10, pady=5)

        # Diagnose button
        tk.Button(self.admin_warning_frame, text=" DIAGNOSE ",
            font=("Segoe UI", 9, "bold"), bg="#3498db", fg=C_WHITE,
            activebackground="#2980b9", activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=self._diagnose_admin_dialog
        ).pack(side=tk.RIGHT, padx=(5, 10), ipadx=8, ipady=2, pady=8)

        # Fix Now button
        tk.Button(self.admin_warning_frame, text=" FIX NOW - RESTART AS ADMIN ",
            font=("Segoe UI", 9, "bold"), bg=C_GREEN, fg=C_WHITE,
            activebackground=C_GREEN_DK, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=self._fix_admin_now
        ).pack(side=tk.RIGHT, padx=5, ipadx=10, ipady=2, pady=8)

    def _fix_admin_now(self):
        """Try to restart AppGate with admin privileges."""
        result = messagebox.askyesno("Restart as Administrator",
            "AppGate will restart and ask Windows for admin permission.\n\n"
            "Click YES on the Windows UAC prompt when it appears.\n\n"
            "Continue?")
        if result:
            self.status_label.config(text="Requesting admin privileges...")
            self.root.update()
            if not request_admin():
                # All 3 methods failed
                messagebox.showerror("Admin Request Failed",
                    "Could not get Administrator privileges automatically.\n\n"
                    "Possible reasons:\n"
                    "1. You clicked NO on the UAC prompt\n"
                    "2. UAC is disabled on this computer\n"
                    "3. Your account doesn't have admin rights\n\n"
                    "SOLUTIONS:\n"
                    "- Right-click START.bat -> Run as Administrator\n"
                    "- Or double-click Fix_Admin.bat\n"
                    "- Click DIAGNOSE for detailed info")

    def _diagnose_admin_dialog(self):
        """Show a diagnostic dialog with admin status details and save report."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Admin Diagnostic - Find the Problem")
        dialog.geometry("620x550")
        dialog.configure(bg=C_BG)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(True, True)

        # Title
        tk.Label(dialog, text="Admin Diagnostic Report",
            font=("Segoe UI", 16, "bold"), fg=C_ACCENT, bg=C_BG
        ).pack(pady=(15, 5))

        tk.Label(dialog,
            text="This shows exactly WHY admin isn't working on this computer",
            font=("Segoe UI", 9), fg=C_TEXT_DIM, bg=C_BG
        ).pack(pady=(0, 10))

        # Text area for the report
        text_frame = tk.Frame(dialog, bg=C_BORDER,
            highlightbackground=C_BORDER, highlightthickness=1)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        text_widget = tk.Text(text_frame, font=("Consolas", 9), bg="#1e1e1e",
            fg="#00ff00", insertbackground="#00ff00", wrap=tk.WORD, padx=10, pady=10)
        scrollbar = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)

        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Run diagnostic
        report = diagnose_admin()
        text_widget.insert("1.0", report)
        text_widget.config(state=tk.DISABLED)

        # Admin status badge
        admin_now = is_admin()
        badge_frame = tk.Frame(dialog, bg=C_BG)
        badge_frame.pack(fill=tk.X, padx=20, pady=5)

        if admin_now:
            tk.Label(badge_frame, text="  ADMIN: YES  ", font=("Segoe UI", 11, "bold"),
                fg=C_WHITE, bg=C_GREEN).pack(side=tk.LEFT, padx=5)
            tk.Label(badge_frame, text="All features available!",
                font=("Segoe UI", 10), fg=C_GREEN_DK, bg=C_BG).pack(side=tk.LEFT, padx=10)
        else:
            tk.Label(badge_frame, text="  ADMIN: NO  ", font=("Segoe UI", 11, "bold"),
                fg=C_WHITE, bg=C_RED).pack(side=tk.LEFT, padx=5)
            tk.Label(badge_frame, text="Firewall control won't work without admin",
                font=("Segoe UI", 10), fg=C_RED, bg=C_BG).pack(side=tk.LEFT, padx=10)

        # Buttons
        btn_frame = tk.Frame(dialog, bg=C_BG)
        btn_frame.pack(fill=tk.X, padx=20, pady=(5, 15))

        def save_report():
            filepath = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt")],
                initialfile="AppGate_Admin_Diagnostic.txt",
                initialdir=str(Path.home() / "Desktop"))
            if filepath:
                with open(filepath, 'w') as f:
                    f.write(report)
                messagebox.showinfo("Saved", f"Report saved to:\n{filepath}")

        tk.Button(btn_frame, text="Save Report",
            font=("Segoe UI", 9, "bold"), bg=C_BTN, fg=C_WHITE,
            activebackground=C_BTN_HOVER, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=save_report
        ).pack(side=tk.LEFT, ipadx=12, ipady=3)

        if not admin_now:
            tk.Button(btn_frame, text=" FIX NOW - Restart as Admin ",
                font=("Segoe UI", 9, "bold"), bg=C_GREEN, fg=C_WHITE,
                activebackground=C_GREEN_DK, activeforeground=C_WHITE,
                relief=tk.FLAT, cursor="hand2",
                command=lambda: [dialog.destroy(), self._fix_admin_now()]
            ).pack(side=tk.RIGHT, ipadx=10, ipady=3)

        tk.Button(btn_frame, text="Close",
            font=("Segoe UI", 9, "bold"), bg=C_TEXT_DIM, fg=C_WHITE,
            activebackground=C_TEXT, activeforeground=C_WHITE,
            relief=tk.FLAT, cursor="hand2", command=dialog.destroy
        ).pack(side=tk.RIGHT, padx=5, ipadx=12, ipady=3)

    def run(self):
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"+{x}+{y}")
        self.root.mainloop()


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"\n  AppGate v{APP_VERSION} - Internet Firewall Manager")
    print(f"  Settings PERSIST across PC restarts\n")

    # AUTO-ADMIN: If not admin, automatically re-launch with UAC prompt
    # Tries 3 methods: ShellExecuteW -> PowerShell -> VBScript
    _log_admin("AppGate starting...")

    if not is_admin():
        print("  Not running as Administrator - requesting admin privileges...")
        print("  (Click YES on the Windows UAC prompt)")
        print("  Trying 3 methods: ShellExecute -> PowerShell -> VBScript\n")
        request_admin()
        # If request_admin failed (user clicked No on all), continue with warning

    if not is_admin():
        print("\n  ============================================")
        print("  WARNING: Admin request was cancelled or failed.")
        print("  Firewall control won't work without admin.")
        print("  --------------------------------------------")
        print("  SOLUTIONS:")
        print("  1. Click 'FIX NOW' button in the app")
        print("  2. Click 'DIAGNOSE' to find the problem")
        print("  3. Right-click START.bat -> Run as Administrator")
        print("  4. Double-click Fix_Admin.bat")
        print("  ============================================\n")
    else:
        print("  Running as Administrator - all features available!\n")

    app = AppGateApp()
    app.run()
