# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for the one-FOLDER Shell Central GUI build: the bundled app the
wheel ships, zipped (shellcentral/bin/shellcentral-gui.zip, see shellcentral/bundled.py).

    python scripts/build_exe.py            # uses this spec, then zips the app
    python scripts/build_exe.py --onefile  # single .exe (no spec; slower startup)

Run from the repo root so the relative paths below resolve. Output:
    dist/shellcentral-gui/shellcentral-gui.exe and dist/shellcentral-gui/_internal/
"""

import os
from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.getcwd())
PKG = os.path.join(ROOT, "shellcentral")
ICON = os.path.join(PKG, "assets", "icon.ico")
# the version resource build_exe.py writes ("Shell Central" in Task Manager)
VERSION = os.environ.get("SHELLCENTRAL_VERSION_FILE") or None

datas = [
    (os.path.join(PKG, "assets", "icon.ico"), "shellcentral/assets"),
    (os.path.join(PKG, "assets", "icon.png"), "shellcentral/assets"),
    (os.path.join(PKG, "assets", "icon-light.ico"), "shellcentral/assets"),
    (os.path.join(PKG, "assets", "icon-light.png"), "shellcentral/assets"),
    (os.path.join(PKG, "setup_openssh_server.ps1"), "shellcentral"),
    (os.path.join(PKG, "README.md"), "shellcentral"),
    (os.path.join(ROOT, "LICENSE"), "shellcentral"),      # GPL v3: the text goes with it
    (os.path.join(PKG, "openssh"), "shellcentral/openssh"),
]

# WinRM (offline remote install) pulls in requests_ntlm + spnego lazily; collect
# them (and the rest) so the frozen app has everything it imports at runtime.
hiddenimports = ["winrm", "keyring.backends", "requests_ntlm", "spnego"]
for mod in ("paramiko", "serial", "pyte", "shellcentral", "winrm",
            "requests_ntlm", "spnego"):
    hiddenimports += collect_submodules(mod)
# pywinrm ships its own tests (winrm.tests), which import pytest — and pytest
# pulls in numpy where it is installed: test tooling the app never runs. The
# other Qt bindings must never come along either (one binding per app).
hiddenimports = [name for name in hiddenimports
                 if name != "winrm.tests" and not name.startswith("winrm.tests.")]
EXCLUDES = ["winrm.tests", "pytest", "_pytest", "pytestqt", "numpy",
            "PyQt5", "PyQt6", "PySide2"]

block_cipher = None

a = Analysis(
    # NB: the package entry script (absolute `import shellcentral…`), NOT a module run
    # as __main__ — the latter breaks relative imports.
    [os.path.join(ROOT, "scripts", "gui_entry.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="shellcentral-gui",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    icon=ICON,
    version=VERSION,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="shellcentral-gui",
)
