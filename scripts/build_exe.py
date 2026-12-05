#!/usr/bin/env python
"""
Build the sshcentral Qt (PySide6) app into a standalone Windows executable with its
icon, using PyInstaller.

    pip install "sshcentral[gui]" pyinstaller
    python scripts/build_exe.py            # one-folder build (recommended)
    python scripts/build_exe.py --onefile  # single .exe (slower startup)

Output:
    one-folder: dist/sshcentral-gui/sshcentral-gui.exe
    onefile:    dist/sshcentral-gui.exe

Run from the repo root so the spec finds sshcentral/.
"""

from __future__ import annotations

import os
import sys
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ICON = ROOT / "sshcentral" / "assets" / "icon.ico"
SPEC = ROOT / "scripts" / "sshcentral-gui.spec"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    onefile = "--onefile" in argv

    try:
        import PyInstaller  # noqa
    except ImportError:
        sys.exit("PyInstaller is required: pip install pyinstaller")

    if onefile:
        # Build directly (no spec) for a single-file exe.
        datas = [
            (ROOT / "sshcentral" / "assets" / "icon.ico", "sshcentral/assets"),
            (ROOT / "sshcentral" / "assets" / "icon.png", "sshcentral/assets"),
            (ROOT / "sshcentral" / "assets" / "icon-light.ico", "sshcentral/assets"),
            (ROOT / "sshcentral" / "assets" / "icon-light.png", "sshcentral/assets"),
            (ROOT / "sshcentral" / "setup_openssh_server.ps1", "sshcentral"),
            (ROOT / "sshcentral" / "README.md", "sshcentral"),
            (ROOT / "LICENSE", "sshcentral"),          # GPL v3: the text goes with it
            (ROOT / "sshcentral" / "openssh", "sshcentral/openssh"),
        ]
        sep = ";" if os.name == "nt" else ":"
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
               "--onefile", "--windowed", "--name", "sshcentral-gui",
               "--icon", str(ICON)]
        for src, dest in datas:
            cmd += ["--add-data", f"{src}{sep}{dest}"]
        for mod in ("winrm", "keyring.backends", "requests_ntlm", "spnego"):
            cmd += ["--hidden-import", mod]
        # pywinrm ships its own tests (winrm.tests), which import pytest — and
        # pytest pulls in numpy where it is installed: 12 MB of test tooling the
        # app never runs. Collecting winrm's submodules must not take them along.
        # Nor may another Qt binding (one per app). The one-folder build's spec
        # (sshcentral-gui.spec) excludes the same.
        for mod in ("winrm.tests", "pytest", "_pytest", "pytestqt", "numpy",
                    "PyQt5", "PyQt6", "PySide2"):
            cmd += ["--exclude-module", mod]
        cmd += ["--collect-submodules", "paramiko",
                "--collect-submodules", "serial",
                "--collect-submodules", "pyte",
                "--collect-submodules", "sshcentral",
                # WinRM (offline remote install) uses requests_ntlm + spnego,
                # imported lazily — collect them so the frozen exe has them.
                "--collect-submodules", "winrm",
                "--collect-submodules", "requests_ntlm",
                "--collect-submodules", "spnego",
                # NB: use the package entry script (absolute `import sshcentral…`),
                # NOT sshcentral/gui_app.py — running the latter as __main__ breaks
                # its relative imports ("attempted relative import with no known
                # parent package").
                str(ROOT / "scripts" / "gui_entry.py")]
    else:
        cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", str(SPEC)]

    print("Running:", " ".join(str(c) for c in cmd))
    rc = subprocess.call(cmd, cwd=str(ROOT))
    if rc == 0:
        out = ("dist/sshcentral-gui.exe" if onefile
               else "dist/sshcentral-gui/sshcentral-gui.exe")
        print(f"\nDone. Executable at: {out}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
