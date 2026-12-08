import os
import time
import shutil
import string
import tempfile
import subprocess
import requests
from config import AUTHOR_EN, get_system_paths

VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma"}
APP_EXTS = {".exe", ".msi", ".apk", ".iso"}
SKIP_SYS_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "$recycle.bin", "system volume information", "appdata", "node_modules", ".git", "__pycache__"
}


def pick_windows_folder():
    ps_script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$f = New-Object System.Windows.Forms.FolderBrowserDialog; "
        "$f.ShowNewFolderButton = $true; "
        "if ($f.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { Write-Output $f.SelectedPath }"
    )
    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    res = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps_script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=startupinfo,
    )
    return (res.stdout or "").strip()


def fast_system_storage_audit(target_category="all", max_list=35):
    drives = []
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        if os.path.exists(root):
            try:
                usage = shutil.disk_usage(root)
                drives.append({
                    "drive": root,
                    "total_gb": round(usage.total / (1024 ** 3), 2),
                    "used_gb": round(usage.used / (1024 ** 3), 2),
                    "free_gb": round(usage.free / (1024 ** 3), 2),
                })
            except Exception:
                pass

    stats = {
        "video": {"count": 0, "bytes": 0, "files": []},
        "audio": {"count": 0, "bytes": 0, "files": []},
        "software": {"count": 0, "bytes": 0, "files": []},
    }

    start_t = time.time()
    timed_out = False

    def walk_fast(current_dir):
        nonlocal timed_out
        if time.time() - start_t > 8.0:
            timed_out = True
            return
        try:
            with os.scandir(current_dir) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name.lower() in SKIP_SYS_DIRS:
                            continue
                        walk_fast(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        ext = os.path.splitext(entry.name)[1].lower()
                        cat = None
                        if ext in VIDEO_EXTS:
                            cat = "video"
                        elif ext in AUDIO_EXTS:
                            cat = "audio"
                        elif ext in APP_EXTS:
                            cat = "software"

                        if cat:
                            try:
                                sz = entry.stat(follow_symlinks=False).st_size
                            except Exception:
                                sz = 0
                            stats[cat]["count"] += 1
                            stats[cat]["bytes"] += sz
                            if len(stats[cat]["files"]) < max_list * 2:
                                stats[cat]["files"].append((sz, entry.name, entry.path))
        except Exception:
            pass

    for d in drives:
        walk_fast(d["drive"])

    lines = ["=== DRIVES SUMMARY ==="]
    for d in drives:
        lines.append(f"{d['drive']} -> Total: {d['total_gb']} GB | Used: {d['used_gb']} GB | Free: {d['free_gb']} GB")

    for cat_key, label in [("video", "VIDEOS"), ("audio", "MUSIC / AUDIO"), ("software", "SOFTWARE / INSTALLERS")]:
        if target_category != "all" and target_category != cat_key:
            continue
        c_data = stats[cat_key]
        gb = round(c_data["bytes"] / (1024 ** 3), 2)
        lines.append(f"\n=== {label}: {c_data['count']} files ({gb} GB) ===")
        top_items = sorted(c_data["files"], key=lambda x: x[0], reverse=True)[:max_list]
        for sz, fname, fpath in top_items:
            mb = round(sz / (1024 ** 2), 1)
            lines.append(f"- {fname} ({mb} MB) | {fpath}")

    if timed_out:
        lines.append("\n[Note: Deep scan capped at 8 seconds to keep system responsive.]")
    return "\n".join(lines)



def _run_ps_silent(ps_script, timeout=25):
    startupinfo = None
    if os.name == "nt":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=startupinfo,
        timeout=timeout,
    )
    out = ((res.stdout or "") + ("\n" + res.stderr if res.stderr else "")).strip()
    return f"ExitCode={res.returncode}\n{out[:9000]}"


def control_radio_system(kind="bluetooth", mode="off"):
    k = (kind or "bluetooth").lower().strip()
    m = (mode or "status").lower().strip()

    if k == "wifi" and m == "scan":
        return _run_ps_silent("netsh wlan show networks mode=bssid", timeout=15)

    if k == "wifi" and m == "password":
        ps = (
            "$iface = netsh wlan show interfaces | Select-String 'Profile'; "
            "if (-not $iface) { Write-Output 'No active Wi-Fi profile.'; exit 0 }; "
            "$prof = ($iface -split ':')[1].Trim(); "
            "netsh wlan show profile name=\"$prof\" key=clear | Select-String 'SSID name|Key Content|Authentication'"
        )
        return _run_ps_silent(ps, timeout=15)

    radio_kind = "WiFi" if k == "wifi" else "Bluetooth"
    target_state = "On" if m == "on" else "Off"
    ps_script = (
        "$ErrorActionPreference = 'Stop'; "
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { "
        "$_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and "
        "$_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]; "
        "Function Await($WinRtTask, $ResultType) { "
        "$asTask = $asTaskGeneric.MakeGenericMethod($ResultType); "
        "$netTask = $asTask.Invoke($null, @($WinRtTask)); "
        "$netTask.Wait(-1) | Out-Null; $netTask.Result }; "
        "[Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Devices.Radios.RadioState,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Devices.Radios.RadioKind,Windows.System.Devices,ContentType=WindowsRuntime] | Out-Null; "
        "Await ([Windows.Devices.Radios.Radio]::RequestAccessAsync()) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null; "
        "$radios = Await ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]]); "
        "$target = @($radios | Where-Object { $_.Kind -eq [Windows.Devices.Radios.RadioKind]::" + radio_kind + " }); "
        "if ($target.Count -eq 0) { Write-Output 'NO_RADIO_FOUND:" + radio_kind + "'; exit 0 }; "
        "foreach ($r in $target) { "
        "if ('" + m + "' -eq 'status') { Write-Output ('RADIO=' + $r.Name + ' STATE=' + $r.State) } "
        "else { $res = Await ($r.SetStateAsync([Windows.Devices.Radios.RadioState]::" + target_state + ")) ([Windows.Devices.Radios.RadioAccessStatus]); "
        "Write-Output ('RADIO=' + $r.Name + ' NEW_STATE=' + $target_state + ' RESULT=' + $res) } }"
    )
    return _run_ps_silent(ps_script, timeout=20)


def control_audio_and_display(target="volume", value=50, mute_state=""):
    t = (target or "volume").lower().strip()
    if t == "brightness":
        val = max(0, min(100, int(value)))
        ps = (
            f"$m = Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods -ErrorAction SilentlyContinue; "
            f"if ($m) {{ Invoke-CimMethod -InputObject $m -MethodName WmiSetBrightness -Arguments @{{Timeout=1; Brightness={val}}} | Out-Null; Write-Output 'Brightness set to {val}%' }} "
            f"else {{ Write-Output 'Brightness control not supported on this display.' }}"
        )
        return _run_ps_silent(ps, timeout=15)

    ps_audio_type = (
        "Add-Type -TypeDefinition @'\n"
        "using System.Runtime.InteropServices;\n"
        "[Guid(\"5CDF2C82-841E-4546-9722-0CF74078229A\"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]\n"
        "interface IAudioEndpointVolume {\n"
        "  int f(); int g(); int h(); int i();\n"
        "  int SetMasterVolumeLevelScalar(float fLevel, System.Guid pguidEventContext);\n"
        "  int j();\n"
        "  int GetMasterVolumeLevelScalar(out float pfLevel);\n"
        "  int k(); int l(); int m(); int n();\n"
        "  int SetMute([MarshalAs(UnmanagedType.Bool)] bool bMute, System.Guid pguidEventContext);\n"
        "  int GetMute(out bool pbMute);\n"
        "}\n"
        "[Guid(\"D666063F-1587-4E43-81F1-B948E807363F\"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]\n"
        "interface IMMDevice { int Activate(ref System.Guid id, int clsCtx, int activationParams, out IAudioEndpointVolume aev); }\n"
        "[Guid(\"A95664D2-9614-4F35-A746-DE8DB63617E6\"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]\n"
        "interface IMMDeviceEnumerator { int f(); int GetDefaultAudioEndpoint(int dataFlow, int role, out IMMDevice endpoint); }\n"
        "[ComImport, Guid(\"BCDE0395-E52F-467C-8E3D-C4579291692E\")] class MMDeviceEnumeratorComObject { }\n"
        "public class AudioCtrl {\n"
        "  static IAudioEndpointVolume Vol() {\n"
        "    var enumerator = new MMDeviceEnumeratorComObject() as IMMDeviceEnumerator;\n"
        "    IMMDevice dev = null; enumerator.GetDefaultAudioEndpoint(0, 1, out dev);\n"
        "    IAudioEndpointVolume epv = null; var epvid = typeof(IAudioEndpointVolume).GUID;\n"
        "    dev.Activate(ref epvid, 23, 0, out epv); return epv;\n"
        "  }\n"
        "  public static void SetVol(float v) { Vol().SetMasterVolumeLevelScalar(v, System.Guid.Empty); }\n"
        "  public static float GetVol() { float v; Vol().GetMasterVolumeLevelScalar(out v); return v; }\n"
        "  public static void SetMute(bool m) { Vol().SetMute(m, System.Guid.Empty); }\n"
        "  public static bool GetMute() { bool m; Vol().GetMute(out m); return m; }\n"
        "}\n"
        "'@ -ErrorAction SilentlyContinue; "
    )

    if t == "mute" or mute_state in ("mute", "unmute"):
        is_mute = "$true" if (t == "mute" and mute_state != "unmute") or mute_state == "mute" else "$false"
        ps = ps_audio_type + f"[AudioCtrl]::SetMute({is_mute}); Write-Output ('Muted=' + [AudioCtrl]::GetMute())"
        return _run_ps_silent(ps, timeout=15)

    val = max(0, min(100, int(value)))
    scalar = round(val / 100.0, 2)
    ps = ps_audio_type + f"[AudioCtrl]::SetVol({scalar}f); Write-Output ('Volume=' + [math]::Round([AudioCtrl]::GetVol()*100) + '%')"
    return _run_ps_silent(ps, timeout=15)


def get_hardware_and_devices_report(section="all"):
    s = (section or "all").lower().strip()
    if s == "devices":
        ps = (
            "Get-PnpDevice -PresentOnly | Where-Object { $_.Class -in @('USB','AudioEndpoint','Camera','Bluetooth','Media','HIDClass') } "
            "| Select-Object Class, FriendlyName, Status | Format-Table -AutoSize | Out-String -Width 200"
        )
        return _run_ps_silent(ps, timeout=15)

    ps = (
        "$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name, LoadPercentage; "
        "$os = Get-CimInstance Win32_OperatingSystem; "
        "$ramTotal = [math]::Round($os.TotalVisibleMemorySize / 1MB, 2); "
        "$ramFree = [math]::Round($os.FreePhysicalMemory / 1MB, 2); "
        "$gpu = (Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ', '; "
        "$bat = Get-CimInstance Win32_Battery | Select-Object -First 1 EstimatedChargeRemaining, BatteryStatus; "
        "Write-Output ('CPU: ' + $cpu.Name + ' (Load: ' + $cpu.LoadPercentage + '%)'); "
        "Write-Output ('RAM: Free ' + $ramFree + ' GB / Total ' + $ramTotal + ' GB'); "
        "Write-Output ('GPU: ' + $gpu); "
        "if ($bat) { Write-Output ('Battery: ' + $bat.EstimatedChargeRemaining + '% (StatusCode: ' + $bat.BatteryStatus + ')') } "
        "else { Write-Output 'Battery: Desktop / AC Power (No Battery)' }; "
        "Write-Output '--- Connected USB & Audio Devices ---'; "
        "Get-PnpDevice -PresentOnly | Where-Object { $_.Class -in @('USB','AudioEndpoint','Camera','Bluetooth') } "
        "| Select-Object Class, FriendlyName | Format-Table -AutoSize | Out-String -Width 200"
    )
    return _run_ps_silent(ps, timeout=20)


def manage_apps_and_processes(mode="top", target=""):
    m = (mode or "top").lower().strip()
    t = (target or "").strip()

    if m == "top":
        ps = (
            "Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 8 Name, Id, "
            "@{Name='RAM_MB';Expression={[math]::Round($_.WorkingSet64/1MB,1)}}, "
            "@{Name='CPU_Sec';Expression={[math]::Round($_.CPU,1)}} | Format-Table -AutoSize | Out-String -Width 160"
        )
        return _run_ps_silent(ps, timeout=15)

    if m == "launch":
        if not t:
            return "No application or target specified."
        safe_t = t.replace('"', '`"')
        return _run_ps_silent(f'Start-Process "{safe_t}"; Write-Output "Launched: {safe_t}"', timeout=15)

    if m == "kill":
        if not t:
            return "No process name specified."
        clean_name = t.replace(".exe", "").replace('"', "")
        ps = f'Stop-Process -Name "{clean_name}" -Force -ErrorAction Stop; Write-Output "Terminated process: {clean_name}"'
        return _run_ps_silent(ps, timeout=15)

    if m == "winget_search":
        safe_t = t.replace('"', "")
        return _run_ps_silent(f'winget search "{safe_t}" --accept-source-agreements | Select-Object -First 15', timeout=25)

    if m == "winget_install":
        safe_t = t.replace('"', "")
        return _run_ps_silent(
            f'winget install --id "{safe_t}" -e --silent --accept-package-agreements --accept-source-agreements',
            timeout=120,
        )

    if m == "winget_uninstall":
        safe_t = t.replace('"', "")
        return _run_ps_silent(f'winget uninstall --name "{safe_t}" --silent', timeout=90)

    return f"Unknown app mode: {m}"


def run_system_utility(action="clipboard_read", text="", delay_sec=0):
    act = (action or "").lower().strip()
    if act == "clipboard_read":
        return _run_ps_silent("Get-Clipboard -Raw", timeout=10)

    if act == "clipboard_write":
        b64 = text.encode("utf-8").hex()
        ps = (
            f"$bytes = for($i=0; $i -lt '{b64}'.Length; $i+=2) {{ [Convert]::ToByte('{b64}'.Substring($i,2),16) }}; "
            "$str = [System.Text.Encoding]::UTF8.GetString($bytes); "
            "Set-Clipboard -Value $str; Write-Output 'Copied to clipboard.'"
        )
        return _run_ps_silent(ps, timeout=10)

    if act == "clean_temp":
        temp_dir = tempfile.gettempdir()
        deleted = 0
        freed_bytes = 0
        for item in os.listdir(temp_dir):
            if "seros_gravity" in item.lower():
                continue
            full = os.path.join(temp_dir, item)
            try:
                if os.path.isfile(full) or os.path.islink(full):
                    sz = os.path.getsize(full)
                    os.unlink(full)
                    deleted += 1
                    freed_bytes += sz
                elif os.path.isdir(full):
                    sz = sum(
                        os.path.getsize(os.path.join(dp, f))
                        for dp, _, fn in os.walk(full)
                        for f in fn
                        if os.path.exists(os.path.join(dp, f))
                    )
                    shutil.rmtree(full)
                    deleted += 1
                    freed_bytes += sz
            except Exception:
                pass
        freed_mb = round(freed_bytes / (1024 ** 2), 2)
        return f"Temp cleanup finished: removed {deleted} items, freed {freed_mb} MB."

    sec = max(0, int(delay_sec))
    if act == "lock":
        return _run_ps_silent("rundll32.exe user32.dll,LockWorkStation; Write-Output 'System locked.'", timeout=10)
    if act == "sleep":
        return _run_ps_silent("Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)", timeout=10)
    if act == "restart":
        return _run_ps_silent(f"shutdown /r /t {sec}; Write-Output 'Restart scheduled in {sec}s.'", timeout=10)
    if act == "shutdown":
        return _run_ps_silent(f"shutdown /s /t {sec}; Write-Output 'Shutdown scheduled in {sec}s.'", timeout=10)

    return f"Unknown utility action: {act}"


SEARCH_SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata",
    "$recycle.bin", "system volume information", "appdata", "node_modules", ".git", "__pycache__"
}
TEXT_SEARCH_EXTS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css", ".json", ".txt", ".md", ".log", ".csv", ".yaml", ".yml", ".ini", ".cfg", ".bat", ".ps1"
}


def fast_search_files_and_text(query, search_root="", search_text=False, max_results=30):
    q = (query or "").strip().lower()
    if not q:
        return "Search query is empty."

    roots = []
    if search_root and os.path.isdir(search_root):
        roots.append(os.path.abspath(search_root))
    else:
        for d in ["C:\\", "D:\\", "E:\\"]:
            if os.path.exists(d):
                roots.append(d)

    matched_files = []
    matched_lines = []
    start_ts = time.time()
    timed_out = False

    def scan_dir(cur):
        nonlocal timed_out
        if time.time() - start_ts > 7.0:
            timed_out = True
            return
        if len(matched_files) >= max_results and (not search_text or len(matched_lines) >= max_results):
            return
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        if entry.name.lower() in SEARCH_SKIP_DIRS:
                            continue
                        scan_dir(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        fname_low = entry.name.lower()
                        if q in fname_low and len(matched_files) < max_results:
                            matched_files.append(entry.path)
                        if search_text and len(matched_lines) < max_results:
                            ext = os.path.splitext(fname_low)[1]
                            if ext in TEXT_SEARCH_EXTS:
                                try:
                                    if entry.stat(follow_symlinks=False).st_size <= 2 * 1024 * 1024:
                                        with open(entry.path, "r", encoding="utf-8", errors="ignore") as fp:
                                            for idx, line in enumerate(fp, 1):
                                                if q in line.lower():
                                                    matched_lines.append(f"{entry.path}:{idx} -> {line.strip()[:160]}")
                                                    if len(matched_lines) >= max_results:
                                                        break
                                except Exception:
                                    pass
        except Exception:
            pass

    for r in roots:
        scan_dir(r)

    out = [f"=== Matching File Names ({len(matched_files)}) ==="]
    out.extend(matched_files if matched_files else ["None"])
    if search_text:
        out.append(f"\n=== Matching Text Lines ({len(matched_lines)}) ===")
        out.extend(matched_lines if matched_lines else ["None"])
    if timed_out:
        out.append("\n[Search stopped at 7s limit to keep system fast.]")
    return "\n".join(out)


def schedule_delayed_action(delay_seconds, action_kind, payload_text, work_cwd=""):
    sec = max(1, min(86400, int(delay_seconds)))
    cwd_final = work_cwd if (work_cwd and os.path.isdir(work_cwd)) else tempfile.gettempdir()

    def worker():
        time.sleep(sec)
        try:
            if action_kind == "command" and payload_text:
                startupinfo = None
                if os.name == "nt":
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                subprocess.run(
                    payload_text,
                    cwd=cwd_final,
                    shell=True,
                    capture_output=True,
                    text=True,
                    startupinfo=startupinfo,
                    timeout=120,
                )
            elif action_kind == "sleep":
                _run_ps_silent(
                    "Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Application]::SetSuspendState('Suspend', $false, $false)",
                    timeout=10,
                )
            elif action_kind == "lock":
                _run_ps_silent("rundll32.exe user32.dll,LockWorkStation", timeout=10)
            elif action_kind == "shutdown":
                _run_ps_silent("shutdown /s /t 5", timeout=10)
            elif action_kind == "restart":
                _run_ps_silent("shutdown /r /t 5", timeout=10)
        except Exception:
            pass

    threading.Thread(target=worker, daemon=True).start()
    return f"Scheduled '{action_kind}' in {sec} seconds."


def _handle_remove_readonly(func, path, exc_info):
    try:
        os.chmod(path, 0o777)
        func(path)
    except Exception:
        pass


class ProjectExecutor:
    def __init__(self, project_path, gh_token):
        self.project_path = os.path.abspath(project_path) if project_path else ""
        self.gh_token = (gh_token or "").strip()

    def _require_path(self):
        if not self.project_path or not os.path.isdir(self.project_path):
            raise RuntimeError("No active project folder selected.")

    def _safe_file(self, rel_path):
        self._require_path()
        target = os.path.abspath(os.path.join(self.project_path, rel_path))
        if not target.startswith(self.project_path):
            raise ValueError("Path traversal blocked.")
        return target

    def scan_files(self):
        self._require_path()
        items = []
        skip = {".git", "__pycache__", "node_modules", ".venv", "venv"}
        for root, dirs, files in os.walk(self.project_path):
            dirs[:] = [d for d in dirs if d not in skip]
            for fn in files:
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, self.project_path)
                kb = round(os.path.getsize(full) / 1024, 1)
                items.append(f"{rel} ({kb} KB)")
        return "\n".join(items[:250]) if items else "Empty directory."

    def read_file(self, rel_path):
        target = self._safe_file(rel_path)
        if not os.path.exists(target):
            return f"File not found: {rel_path}"
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            return f.read()[:30000]

    def write_file(self, rel_path, content):
        target = self._safe_file(rel_path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)
    def _resolve_delete_target(self, rel_path):
        raw = (rel_path or "").strip().strip('"')
        if raw in ("", ".", "./", ".\\"):
            if self.project_path and os.path.isdir(self.project_path):
                return self.project_path
            raise RuntimeError("No target path specified.")

        if os.path.isabs(raw):
            abs_target = os.path.abspath(raw)
            user_home = os.path.abspath(os.path.expanduser("~"))
            if abs_target == user_home or len(abs_target) <= 3:
                raise ValueError("Deleting root or home directory is blocked.")
            return abs_target

        if self.project_path and os.path.isdir(self.project_path):
            return self._safe_file(raw)

        _, desktop_dir = get_system_paths()
        return os.path.abspath(os.path.join(desktop_dir, raw))

    def delete_file(self, rel_path):
        target = self._resolve_delete_target(rel_path)
        if not os.path.exists(target):
            return f"Not found: {target}"

        try:
            if os.path.abspath(os.getcwd()).lower().startswith(os.path.abspath(target).lower()):
                os.chdir(tempfile.gettempdir())
        except Exception:
            pass

        if os.path.isfile(target) or os.path.islink(target):
            try:
                os.chmod(target, 0o777)
            except Exception:
                pass
            os.remove(target)
            return f"Deleted file: {target}"

        if os.path.isdir(target):
            shutil.rmtree(target, onerror=_handle_remove_readonly)
            if os.path.exists(target):
                os.rmdir(target)
            return f"Deleted folder: {target}"

        return f"Not found: {target}"

    def run_command(self, cmd):
        work_cwd = self.project_path if (self.project_path and os.path.isdir(self.project_path)) else tempfile.gettempdir()
        startupinfo = None
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        try:
            res = subprocess.run(
                cmd,
                cwd=work_cwd,
                shell=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo,
                timeout=25,
            )
            out = ((res.stdout or "") + ("\n" + res.stderr if res.stderr else "")).strip()
            return f"ExitCode={res.returncode}\n{out[:8000]}"
        except subprocess.TimeoutExpired:
            return "Command timed out after 25 seconds. Use built-in fast_storage_audit for disk/file searches."

    def publish_github(self, repo_name, description, topics, release_tag="", release_file=""):
        self._require_path()
        if not self.gh_token:
            return "GitHub token is not configured in Settings."

        headers = {
            "Authorization": f"token {self.gh_token}",
            "Accept": "application/vnd.github+json",
        }
        u_resp = requests.get("https://api.github.com/user", headers=headers, timeout=20)
        u_resp.raise_for_status()
        username = u_resp.json()["login"]

        r_create = requests.post(
            "https://api.github.com/user/repos",
            headers=headers,
            json={"name": repo_name, "description": description, "private": False},
            timeout=25,
        )
        if r_create.status_code not in (201, 422):
            r_create.raise_for_status()

        requests.patch(
            f"https://api.github.com/repos/{username}/{repo_name}",
            headers=headers,
            json={"name": repo_name, "description": description},
            timeout=20,
        )

        if topics:
            clean_topics = [t.lower().strip().replace(" ", "-") for t in topics if t.strip()][:15]
            requests.put(
                f"https://api.github.com/repos/{username}/{repo_name}/topics",
                headers=headers,
                json={"names": clean_topics},
                timeout=20,
            )

        temp_dir = tempfile.mkdtemp(prefix="seros_gravity_gh_")
        try:
            ignore_set = {".git", "__pycache__", "seros_gravity_db.json"}
            for item in os.listdir(self.project_path):
                if item in ignore_set or item.endswith(".db"):
                    continue
                src = os.path.join(self.project_path, item)
                dst = os.path.join(temp_dir, item)
                if os.path.isdir(src):
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)

            def git_exec(args):
                r = subprocess.run(args, cwd=temp_dir, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    raise RuntimeError(r.stderr.strip() or r.stdout.strip())

            git_exec(["git", "init"])
            git_exec(["git", "config", "user.name", AUTHOR_EN])
            git_exec(["git", "config", "user.email", f"{username}@users.noreply.github.com"])
            git_exec(["git", "branch", "-M", "main"])
            git_exec(["git", "remote", "add", "origin", f"https://{username}:{self.gh_token}@github.com/{username}/{repo_name}.git"])
            git_exec(["git", "add", "-A"])
            git_exec(["git", "commit", "-m", f"Publish {repo_name} via Seros Gravity"])
            git_exec(["git", "push", "-u", "origin", "main", "--force"])
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

        repo_url = f"https://github.com/{username}/{repo_name}"

        if release_tag:
            r_chk = requests.get(
                f"https://api.github.com/repos/{username}/{repo_name}/releases/tags/{release_tag}",
                headers=headers,
                timeout=20,
            )
            if r_chk.status_code == 200:
                rel_json = r_chk.json()
            else:
                r_rel = requests.post(
                    f"https://api.github.com/repos/{username}/{repo_name}/releases",
                    headers=headers,
                    json={"tag_name": release_tag, "name": f"{repo_name} {release_tag}", "body": description},
                    timeout=25,
                )
                r_rel.raise_for_status()
                rel_json = r_rel.json()

            if release_file:
                asset_path = self._safe_file(release_file)
                if os.path.exists(asset_path):
                    fname = os.path.basename(asset_path)
                    up_url = rel_json["upload_url"].split("{")[0]
                    with open(asset_path, "rb") as fp:
                        requests.post(
                            f"{up_url}?name={fname}",
                            headers={"Authorization": f"token {self.gh_token}", "Content-Type": "application/octet-stream"},
                            data=fp,
                            timeout=180,
                        ).raise_for_status()

        return f"Published: {repo_url}"
