# AppGate - Internet Firewall Manager
## Version 3.2 - Robust Admin Fix

---

### What is AppGate?

AppGate is a **free, open-source Windows application** that lets you control which applications on your computer can access the internet. It uses the built-in Windows Firewall to block or allow internet access on a per-application basis.

### What's New in Version 3.2?

- **3 Admin Elevation Methods** - ShellExecuteW + PowerShell + VBScript fallback
- **"FIX NOW" Button** - Click it in the red banner to restart as admin
- **"DIAGNOSE" Button** - Shows exactly WHY admin isn't working on your PC
- **Fix_Admin.bat** - New dedicated file to force admin launch
- **Better Admin Detection** - Uses ctypes token check + net session fallback
- **Save Diagnostic Report** - Export admin problems to a text file
- **App Discovery** - Scans Desktop, Start Menu, Program Files for apps

### Features

- **Per-App Internet Control** - Block or allow internet access for individual apps
- **3-Method Auto-Admin** - Automatically requests admin via ShellExecute -> PowerShell -> VBScript
- **Admin Diagnostics** - Click DIAGNOSE to find out why admin isn't working
- **Auto-Detect Running Apps** - Scans and lists all running processes
- **Add Custom Apps** - Scan installed apps or manually browse for .exe
- **Emergency Mode** - Instantly block ALL internet access
- **Search & Filter** - Find apps by name or filter by blocked/allowed status
- **Persistent Settings** - Rules survive app restarts and PC reboots
- **Modern UI** - Clean, professional interface

### Requirements

- **Windows 10/11** (64-bit recommended)
- **Python 3.8+** (only needed for Python mode, NOT for EXE mode)

---

### How to Use (3 Options)

---

#### Option 1: Run with Python (Easiest)

1. **Double-click `START.bat`**
2. Click **YES** when Windows asks for permission
3. That's it! AppGate opens ready to use

> If you still see a red "ADMIN REQUIRED" banner:
> - Click **"FIX NOW - RESTART AS ADMIN"** button
> - Or click **"DIAGNOSE"** to find out exactly why
> - Or double-click **Fix_Admin.bat**

---

#### Option 2: Force Admin Launch

1. **Double-click `Fix_Admin.bat`**
2. It tries 3 different methods to get admin
3. Click YES on any Windows prompt that appears

---

#### Option 3: Build Standalone EXE (No Python Needed!)

1. **Double-click `Setup_and_Build.bat`**
2. Wait 1-2 minutes for the build
3. `AppGate.exe` appears on your Desktop
4. **Double-click `AppGate.exe`** anytime - just click YES for admin

---

### How to Use AppGate

| Action | How |
|--------|-----|
| **Block an app** | Find it in the list → Click **BLOCK** |
| **Unblock an app** | Find the blocked app → Click **UNBLOCK** |
| **Add a custom app** | Click **+ Add App** → Scan or browse → Add |
| **Fix admin issue** | Click **FIX NOW** in the red banner |
| **Diagnose admin** | Click **DIAGNOSE** in the red banner |
| **Emergency block all** | Click **EMERGENCY BLOCK ALL** |
| **Restore internet** | Click **DISABLE EMERGENCY** |
| **Remove all rules** | Click **Remove All Rules** in the banner |
| **Auto-start on boot** | Check **Auto-Start** in the header |
| **Search apps** | Type in the search bar |

---

### Files

| File | Purpose |
|------|---------|
| **START.bat** | One-click launch (handles everything) |
| **Fix_Admin.bat** | Force admin launch (3 methods) |
| **Setup_and_Build.bat** | Build standalone EXE + copy to Desktop |
| **Build_EXE.bat** | Build EXE only |
| **Diagnose.bat** | Full diagnostic including admin checks |
| **Run_AppGate.bat** | Alternative launch with admin request |
| **Install.bat** | Create desktop shortcut |
| **main.py** | The application source code |
| **app.manifest** | Admin manifest for EXE |

---

### Troubleshooting

| Issue | Solution |
|-------|----------|
| "Admin Required" red banner | Click **FIX NOW** button in the banner |
| Admin still not working | Click **DIAGNOSE** to find the exact problem |
| UAC prompt doesn't appear | Double-click **Fix_Admin.bat** instead |
| "Python not found" | Install Python from python.org (check "Add to PATH") |
| App still connects | Some apps use multiple .exe files - block all of them |
| Can't see an app | Click "+ Add App" to scan or browse for it |
| EXE won't build | Run `Diagnose.bat` to find the problem |

### License

Free and open-source. Use at your own risk.
