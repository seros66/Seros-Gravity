import os
import sys
import subprocess

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(PROJECT_DIR, "dist")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
EXE_NAME = "SerosGravity"
ISS_PATH = os.path.join(PROJECT_DIR, "SerosGravity_Installer.iss")


def run_step(cmd, cwd=PROJECT_DIR):
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=cwd, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {res.returncode}: {' '.join(cmd)}")


def ensure_pyinstaller():
    chk = subprocess.run([sys.executable, "-m", "PyInstaller", "--version"], capture_output=True, text=True)
    if chk.returncode != 0:
        run_step([sys.executable, "-m", "pip", "install", "pyinstaller"])


def build_exe():
    ensure_pyinstaller()
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--console",
        f"--name={EXE_NAME}",
        "--paths", PROJECT_DIR,
        "--hidden-import", "config",
        "--hidden-import", "permissions",
        "--hidden-import", "tools",
        "--hidden-import", "agent",
        "--hidden-import", "ui",
        "--hidden-import", "requests",
        os.path.join(PROJECT_DIR, "seros_gravity.py"),
    ]
    run_step(cmd)
    exe_file = os.path.join(DIST_DIR, f"{EXE_NAME}.exe")
    if not os.path.isfile(exe_file):
        raise FileNotFoundError(f"Expected built EXE at {exe_file}")
    print(f"EXE built successfully: {exe_file}")
    return exe_file


def find_inno_compiler():
    candidates = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISCC.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def write_and_compile_installer(exe_file):
    dist_abs = os.path.abspath(DIST_DIR).replace("\\", "\\\\")
    exe_abs = os.path.abspath(exe_file).replace("\\", "\\\\")
    iss_content = f"""[Setup]
AppName=Seros Gravity
AppVersion=1.0.0
AppPublisher=seros shekari
DefaultDirName={{autopf}}\\Seros Gravity
DefaultGroupName=Seros Gravity
OutputDir={dist_abs}
OutputBaseFilename=SerosGravity_Setup
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest

[Files]
Source: "{exe_abs}"; DestDir: "{{app}}"; Flags: ignoreversion

[Icons]
Name: "{{group}}\\Seros Gravity"; Filename: "{{app}}\\SerosGravity.exe"
Name: "{{autodesktop}}\\Seros Gravity"; Filename: "{{app}}\\SerosGravity.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a Desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Run]
Filename: "{{app}}\\SerosGravity.exe"; Description: "Launch Seros Gravity"; Flags: nowait postinstall skipifsilent
"""
    with open(ISS_PATH, "w", encoding="utf-8") as f:
        f.write(iss_content)
    print(f"Inno Setup script written to: {ISS_PATH}")

    iscc = find_inno_compiler()
    if iscc:
        run_step([iscc, ISS_PATH])
        print(f"Installer created in: {os.path.join(DIST_DIR, 'SerosGravity_Setup.exe')}")
    else:
        print("Inno Setup (ISCC.exe) not found. Open SerosGravity_Installer.iss in Inno Setup to compile SerosGravity_Setup.exe.")


if __name__ == "__main__":
    exe_path = build_exe()
    write_and_compile_installer(exe_path)
