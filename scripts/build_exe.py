#!/usr/bin/env python
"""
Build the Shell Central Qt (PySide6) app for Windows, with its icon, using
PyInstaller.

    pip install "shellcentral[gui]" pyinstaller
    python scripts/build_exe.py            # the bundled app, for the wheel
    python scripts/build_exe.py --onefile  # one exe, for the GitHub release page

Output:
    the bundled app: dist/shellcentral-gui/ (shellcentral-gui.exe and _internal/),
                     zipped to shellcentral/bin/shellcentral-gui.zip - the wheel ships
                     that, and shellcentral.bundled unpacks it once per version to
                     %LOCALAPPDATA%\\Shell Central\\app-<version>\\
    --onefile:       dist/shellcentral-gui.exe, for a download without Python. It
                     unpacks itself (about 70 MB) to the temporary folder on
                     every start, so its window takes seconds longer to come.

Both carry the dark-tile icon and a version resource that names them
"Shell Central" (Task Manager shows that name and icon). Run from the repo root.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON = ROOT / "shellcentral" / "assets" / "icon.ico"
SPEC = ROOT / "scripts" / "shellcentral-gui.spec"
APP_DIR = ROOT / "dist" / "shellcentral-gui"
APP_ZIP = ROOT / "shellcentral" / "bin" / "shellcentral-gui.zip"
VERSION_FILE = ROOT / "build" / "shellcentral-version-info.txt"


def version() -> str:
    text = (ROOT / "shellcentral" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__\s*=\s*"([^"]+)"', text).group(1)


def version_info_text(ver: str) -> str:
    """A Windows version resource (PyInstaller's version-file format): the
    program is "Shell Central" in Task Manager and the file's properties."""
    numbers = (tuple(int(n) for n in re.findall(r"\d+", ver)) + (0, 0, 0, 0))[:4]
    strings = [("CompanyName", "Shell Central contributors"),
               ("FileDescription", "Shell Central"),
               ("FileVersion", ver),
               ("InternalName", "shellcentral-gui"),
               ("LegalCopyright", "GPL-3.0-only"),
               ("OriginalFilename", "shellcentral-gui.exe"),
               ("ProductName", "Shell Central"),
               ("ProductVersion", ver)]
    table = ",\n          ".join(f"StringStruct({k!r}, {v!r})" for k, v in strings)
    return (f"VSVersionInfo(\n"
            f"  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f,\n"
            f"                    flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0,\n"
            f"                    date=(0, 0)),\n"
            f"  kids=[\n"
            f"    StringFileInfo([StringTable('040904B0', [\n"
            f"          {table}])]),\n"
            f"    VarFileInfo([VarStruct('Translation', [1033, 1200])])])\n")


def zip_app(folder: Path, out: Path) -> None:
    """The one-folder app as a zip: its files at the zip's top level (the
    program file and _internal/), in a fixed order; written beside *out* and
    renamed over it, so a stopped build never leaves half a zip there."""
    if not (folder / "shellcentral-gui.exe").is_file():
        raise SystemExit(f"{folder} has no shellcentral-gui.exe: build it first.")
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(p for p in folder.rglob("*") if p.is_file()):
            archive.write(path, path.relative_to(folder).as_posix())
    os.replace(tmp, out)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    onefile = "--onefile" in argv

    try:
        import PyInstaller  # noqa
    except ImportError:
        sys.exit("PyInstaller is required: pip install pyinstaller")

    VERSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    VERSION_FILE.write_text(version_info_text(version()), encoding="utf-8")
    env = dict(os.environ, SHELLCENTRAL_VERSION_FILE=str(VERSION_FILE))
    if onefile:
        # Build directly (no spec) for a single-file exe.
        datas = [
            (ROOT / "shellcentral" / "assets" / "icon.ico", "shellcentral/assets"),
            (ROOT / "shellcentral" / "assets" / "icon.png", "shellcentral/assets"),
            (ROOT / "shellcentral" / "assets" / "icon-light.ico", "shellcentral/assets"),
            (ROOT / "shellcentral" / "assets" / "icon-light.png", "shellcentral/assets"),
            (ROOT / "shellcentral" / "setup_openssh_server.ps1", "shellcentral"),
            (ROOT / "shellcentral" / "README.md", "shellcentral"),
            (ROOT / "LICENSE", "shellcentral"),          # GPL v3: the text goes with it
            (ROOT / "shellcentral" / "openssh", "shellcentral/openssh"),
        ]
        sep = ";" if os.name == "nt" else ":"
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
               "--onefile", "--windowed", "--name", "shellcentral-gui",
               "--icon", str(ICON), "--version-file", str(VERSION_FILE)]
        for src, dest in datas:
            cmd += ["--add-data", f"{src}{sep}{dest}"]
        for mod in ("winrm", "keyring.backends", "requests_ntlm", "spnego"):
            cmd += ["--hidden-import", mod]
        # pywinrm ships its own tests (winrm.tests), which import pytest — and
        # pytest pulls in numpy where it is installed: 12 MB of test tooling the
        # app never runs. Collecting winrm's submodules must not take them along.
        # Nor may another Qt binding (one per app). The one-folder build's spec
        # (shellcentral-gui.spec) excludes the same.
        for mod in ("winrm.tests", "pytest", "_pytest", "pytestqt", "numpy",
                    "PyQt5", "PyQt6", "PySide2"):
            cmd += ["--exclude-module", mod]
        cmd += ["--collect-submodules", "paramiko",
                "--collect-submodules", "serial",
                "--collect-submodules", "pyte",
                "--collect-submodules", "shellcentral",
                # WinRM (offline remote install) uses requests_ntlm + spnego,
                # imported lazily — collect them so the frozen exe has them.
                "--collect-submodules", "winrm",
                "--collect-submodules", "requests_ntlm",
                "--collect-submodules", "spnego",
                # NB: use the package entry script (absolute `import shellcentral…`),
                # NOT shellcentral/gui_app.py — running the latter as __main__ breaks
                # its relative imports ("attempted relative import with no known
                # parent package").
                str(ROOT / "scripts" / "gui_entry.py")]
    else:
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)]

    print("Running:", " ".join(str(c) for c in cmd))
    rc = subprocess.call(cmd, cwd=str(ROOT), env=env)
    if rc != 0:
        return rc
    if onefile:
        print("\nDone. Executable at: dist/shellcentral-gui.exe (for the GitHub release)")
        return 0
    started = time.monotonic()
    zip_app(APP_DIR, APP_ZIP)
    size = APP_ZIP.stat().st_size / 1e6
    print(f"\nDone. The app: {APP_DIR}\nZipped for the wheel in "
          f"{time.monotonic() - started:.0f} s: {APP_ZIP} ({size:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
