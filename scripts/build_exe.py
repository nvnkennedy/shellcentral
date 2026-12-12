#!/usr/bin/env python
"""
Build the Shell Central Qt (PySide6) app for Windows, with its icon, using
PyInstaller.

    pip install "shellcentral[gui]" pyinstaller
    python scripts/build_exe.py

Output: dist/shellcentral-gui/ (shellcentral-gui.exe and _internal/), zipped to
shellcentral/bin/shellcentral-gui.zip. The wheel ships that, and
shellcentral.bundled unpacks it once per version to
%LOCALAPPDATA%\\Shell Central\\app-<version>\\; the GitHub release carries the
same zip, for a PC without Python (scripts/release.py puts it in dist/).

Always one folder, and no UPX: antivirus programs take a packed file, and an exe
that unpacks Python and Qt to the temporary folder on every start, for malware.

The exe carries the dark-tile icon and a version resource that names it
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


def main() -> int:
    try:
        import PyInstaller  # noqa
    except ImportError:
        sys.exit("PyInstaller is required: pip install pyinstaller")

    VERSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    VERSION_FILE.write_text(version_info_text(version()), encoding="utf-8")
    env = dict(os.environ, SHELLCENTRAL_VERSION_FILE=str(VERSION_FILE))
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)]

    print("Running:", " ".join(str(c) for c in cmd))
    rc = subprocess.call(cmd, cwd=str(ROOT), env=env)
    if rc != 0:
        return rc
    started = time.monotonic()
    zip_app(APP_DIR, APP_ZIP)
    size = APP_ZIP.stat().st_size / 1e6
    print(f"\nDone. The app: {APP_DIR}\nZipped for the wheel in "
          f"{time.monotonic() - started:.0f} s: {APP_ZIP} ({size:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
