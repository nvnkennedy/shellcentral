"""The bundled Windows app (shellcentral/bundled.py): unpacked once per version to
%LOCALAPPDATA%\\Shell Central\\app-<version>\\, never run half-unpacked, a broken
one replaced; started on its own where the GUI cannot run from source. And the
dependency that makes the GUI run from source on Windows."""

from __future__ import annotations

import importlib.util
import json
import os
import time
import re
import sys
import zipfile
from pathlib import Path

import pytest

from shellcentral import bundled, cli, update

ROOT = Path(__file__).resolve().parent.parent
_BUILD = importlib.util.spec_from_file_location("build_exe", ROOT / "scripts" / "build_exe.py")
build_exe = importlib.util.module_from_spec(_BUILD)
_BUILD.loader.exec_module(build_exe)

windows_only = pytest.mark.skipif(os.name != "nt", reason="the bundled app is Windows-only")


def make_app(folder: Path, marker: bytes = b"MZ app") -> Path:
    """A one-folder app as PyInstaller lays it out (its contents stand in)."""
    (folder / "_internal" / "PySide6").mkdir(parents=True)
    (folder / "shellcentral-gui.exe").write_bytes(marker)
    (folder / "_internal" / "python311.dll").write_bytes(b"dll" * 1000)
    (folder / "_internal" / "PySide6" / "Qt6Core.dll").write_bytes(b"qt" * 1000)
    return folder


@pytest.fixture()
def local_app_data(tmp_path, monkeypatch):
    base = tmp_path / "LocalAppData"
    base.mkdir()
    monkeypatch.setenv("LOCALAPPDATA", str(base))
    return base / "Shell Central"


@pytest.fixture()
def app_zip(tmp_path):
    out = tmp_path / "wheel" / "shellcentral-gui.zip"
    build_exe.zip_app(make_app(tmp_path / "build" / "shellcentral-gui"), out)
    return out


@pytest.fixture()
def unpacks(monkeypatch):
    """How many times a zip was unpacked."""
    count = []
    real = zipfile.ZipFile.extractall

    def extractall(self, *args, **kwargs):
        count.append(1)
        return real(self, *args, **kwargs)
    monkeypatch.setattr(zipfile.ZipFile, "extractall", extractall)
    return count


# ------------------------------------------------------------------ unpacking
def test_the_build_zips_the_app_folder_with_its_program_at_the_top(app_zip):
    with zipfile.ZipFile(app_zip) as archive:
        names = archive.namelist()
    assert "shellcentral-gui.exe" in names
    assert "_internal/PySide6/Qt6Core.dll" in names
    assert names == sorted(names)                    # the same build, the same zip
    assert not [n for n in names if n.startswith(("/", "shellcentral-gui/"))]


@windows_only
def test_the_app_is_unpacked_once_and_later_starts_run_it_straight_away(
        app_zip, local_app_data, unpacks):
    """The single-file exe unpacked itself (about 70 MB) on every start."""
    exe = bundled.ensure_app(str(app_zip), version="9.9.9")
    assert exe == str(local_app_data / "app-9.9.9" / "shellcentral-gui.exe")
    assert Path(exe).read_bytes() == b"MZ app" and len(unpacks) == 1
    dll = local_app_data / "app-9.9.9" / "_internal" / "python311.dll"
    before = dll.stat().st_mtime_ns
    for _ in range(3):
        assert bundled.ensure_app(str(app_zip), version="9.9.9") == exe
    assert len(unpacks) == 1 and dll.stat().st_mtime_ns == before
    # nothing left beside it
    assert sorted(p.name for p in local_app_data.iterdir()) == ["app-9.9.9"]
    source = json.loads((local_app_data / "app-9.9.9" / bundled.SOURCE).read_text())
    assert source["package"] == os.path.dirname(os.path.abspath(bundled.__file__))
    assert os.path.isfile(source["python"]) and os.path.isfile(source["pythonw"])
    # pip runs in python.exe: PowerShell does not wait for the windowed pythonw.exe
    assert os.path.basename(source["python"]).lower() == "python.exe"


@windows_only
def test_a_running_app_is_never_pulled_from_under_it(app_zip, local_app_data, tmp_path):
    """Windows renames the folder of a running program; removing its files then
    took modules and Qt plugins the app had yet to load."""
    import shutil
    import subprocess
    folder = local_app_data / "app-9.9.9"
    folder.mkdir(parents=True)                       # not whole: no stamp
    running = folder / "shellcentral-gui.exe"
    shutil.copy2(os.path.join(os.environ["WINDIR"], "System32", "PING.EXE"), running)
    (folder / "_internal").mkdir()
    (folder / "_internal" / "later.dll").write_bytes(b"loaded later")
    proc = subprocess.Popen([str(running), "-n", "30", "127.0.0.1"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        assert bundled._in_use(str(running))
        assert bundled.ensure_app(str(app_zip), version="9.9.9") is None
        assert (folder / "_internal" / "later.dll").read_bytes() == b"loaded later"
        assert sorted(p.name for p in local_app_data.iterdir()) == ["app-9.9.9"]
    finally:
        proc.kill()
        proc.wait()
    assert bundled.ensure_app(str(app_zip), version="9.9.9")       # once it has ended


@windows_only
def test_an_antivirus_holding_a_file_only_delays_the_rename(app_zip, local_app_data,
                                                            monkeypatch):
    real, refused = os.rename, []

    def busy_at_first(src, dst):
        if ".part-" in os.path.basename(src) and len(refused) < 3:
            refused.append(src)
            raise PermissionError(5, "Access is denied", src)
        real(src, dst)
    monkeypatch.setattr(bundled, "_RENAME_RETRIES", (0, 0, 0, 0, None))
    monkeypatch.setattr(os, "rename", busy_at_first)
    assert bundled.ensure_app(str(app_zip), version="9.9.9")
    assert len(refused) == 3


@windows_only
def test_a_frozen_program_that_ships_shellcentral_can_start_the_app(app_zip, local_app_data,
                                                                 tmp_path, monkeypatch):
    """Only the bundled app itself has no app to start."""
    host = tmp_path / "host" / "host.exe"
    host.parent.mkdir()
    host.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(host))
    assert bundled.ensure_app(str(app_zip), version="9.9.9")
    # it is no Python: the app's update would run it as one
    assert not (local_app_data / "app-9.9.9" / bundled.SOURCE).exists()
    monkeypatch.setattr(sys, "executable", str(local_app_data / "app-9.9.9" / "shellcentral-gui.exe"))
    assert bundled.ensure_app(str(app_zip), version="9.9.9") is None


@windows_only
def test_a_half_unpacked_app_never_runs(app_zip, local_app_data, monkeypatch):
    """Unpacking stopped half-way (the disk full, the process ended): the
    folder the app runs from is never there half-filled."""
    real = zipfile.ZipFile.extractall

    def stopped(self, path, members=None, pwd=None):
        real(self, path, members[:1], pwd)           # one file, then it stops
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(zipfile.ZipFile, "extractall", stopped)
    assert bundled.ensure_app(str(app_zip), version="9.9.9") is None
    assert not (local_app_data / "app-9.9.9").exists()
    assert not [p for p in local_app_data.iterdir() if ".part-" in p.name]
    monkeypatch.setattr(zipfile.ZipFile, "extractall", real)
    assert bundled.ensure_app(str(app_zip), version="9.9.9")


@windows_only
@pytest.mark.parametrize("damage", ["no stamp", "a file gone", "another build"])
def test_a_broken_or_other_app_folder_is_replaced(app_zip, local_app_data, tmp_path,
                                                  unpacks, damage):
    exe = bundled.ensure_app(str(app_zip), version="9.9.9")
    folder = Path(exe).parent
    zip_file = app_zip
    if damage == "no stamp":                         # a copy stopped half-way
        (folder / bundled.STAMP).unlink()
    elif damage == "a file gone":                    # a clean-up, an antivirus
        (folder / "_internal" / "PySide6" / "Qt6Core.dll").unlink()
    else:                                            # a new build of this version
        zip_file = tmp_path / "other" / "shellcentral-gui.zip"
        build_exe.zip_app(make_app(tmp_path / "other-build", b"MZ new"), zip_file)
    assert bundled.ensure_app(str(zip_file), version="9.9.9") == exe
    assert len(unpacks) == 2
    assert (folder / "_internal" / "PySide6" / "Qt6Core.dll").is_file()
    assert Path(exe).read_bytes() == (b"MZ new" if damage == "another build" else b"MZ app")
    assert sorted(p.name for p in local_app_data.iterdir()) == ["app-9.9.9"]


@windows_only
def test_a_zip_with_a_path_out_of_its_folder_is_refused(local_app_data, tmp_path):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as archive:
        archive.writestr("shellcentral-gui.exe", b"MZ")
        archive.writestr("../escaped.txt", b"x")
    assert bundled.ensure_app(str(bad), version="9.9.9") is None
    assert not (local_app_data / "escaped.txt").exists()
    assert not (local_app_data / "app-9.9.9").exists()


@windows_only
def test_older_apps_not_running_are_removed(app_zip, local_app_data, monkeypatch):
    for name in ("app-1.0.0", "app-1.0.1", "app-9.9.9rc1", "app-9.9.10", "app-99.0.0",
                 "app-9.9.9.post1"):
        make_app(local_app_data / name)
    running = {str(local_app_data / "app-1.0.1" / "shellcentral-gui.exe")}
    monkeypatch.setattr(bundled, "_in_use", lambda exe: exe in running)
    bundled.ensure_app(str(app_zip), version="9.9.9")
    left = sorted(p.name for p in local_app_data.iterdir())
    # 1.0.1 still runs; the others are newer (another Python's, perhaps)
    assert left == ["app-1.0.1", "app-9.9.10", "app-9.9.9", "app-9.9.9.post1", "app-99.0.0"]
    # once it has ended, an unpack removes it; a start that unpacks nothing
    # leaves the folders alone (two installs of two versions must not take
    # turns removing each other's app)
    running.clear()
    assert bundled.ensure_app(str(app_zip), version="9.9.9")
    assert "app-1.0.1" in os.listdir(local_app_data)
    bundled._sweep(str(local_app_data), str(local_app_data / "app-9.9.9"))
    assert "app-1.0.1" not in os.listdir(local_app_data)


def test_asking_whether_a_program_runs_never_makes_one(tmp_path):
    missing = tmp_path / "shellcentral-gui.exe"
    assert not bundled._in_use(str(missing)) and not missing.exists()


@windows_only
def test_an_empty_program_file_is_not_an_app(app_zip, local_app_data, unpacks):
    exe = bundled.ensure_app(str(app_zip), version="9.9.9")
    open(exe, "wb").close()                          # an antivirus emptied it
    assert bundled.ensure_app(str(app_zip), version="9.9.9") == exe
    assert Path(exe).read_bytes() == b"MZ app" and len(unpacks) == 2


def test_runs_for_another_program_are_known_by_their_options():
    for hosted in (["--embed", "12"], ["--control=stdio"], ["--emb", "1"], ["--contr", "stdio"],
                   ["--hide", "home", "--c", "stdio"]):
        assert bundled.is_hosted(hosted), hosted
    for desktop in ([], ["--hide", "home"], ["-platform", "windows"], ["--"], ["--x"]):
        assert not bundled.is_hosted(desktop), desktop


def test_without_the_zip_there_is_no_bundled_app(tmp_path):
    assert bundled.ensure_app(str(tmp_path / "missing.zip")) is None


# ------------------------------------------------------------------ starting it
@pytest.fixture()
def no_pyside6(monkeypatch):
    monkeypatch.setitem(sys.modules, "PySide6", None)      # import PySide6 -> ImportError


@pytest.fixture()
def started(monkeypatch):
    calls = {"detached": [], "waited": []}
    monkeypatch.setattr(bundled, "start_detached",
                        lambda cmd, cwd=None: calls["detached"].append(cmd) or True)
    monkeypatch.setattr(bundled.subprocess, "call",
                        lambda cmd, **kw: calls["waited"].append(cmd) or 7)
    return calls


@pytest.mark.skipif(os.name != "nt", reason="the bundled app is Windows-only")
def test_without_pyside6_shellcentral_gui_runs_the_unpacked_app_on_its_own(
        no_pyside6, started, monkeypatch):
    """It ran the single-file exe in bin/, which unpacked itself on every start;
    now the app unpacked once, started on its own (Task Manager shows its icon,
    not the launcher's)."""
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: r"C:\apps\app-1\shellcentral-gui.exe")
    assert cli.launch_gui(["--some", "option"]) == 0
    assert started["detached"] == [[r"C:\apps\app-1\shellcentral-gui.exe", "--some", "option"]]
    # a run for another program talks over our stdio: waited for, its exit code
    assert cli.launch_gui(["--embed", "123", "--control", "stdio"]) == 7
    assert started["waited"] == [[r"C:\apps\app-1\shellcentral-gui.exe", "--embed", "123",
                                  "--control", "stdio"]]


def test_without_pyside6_or_the_app_shellcentral_gui_says_what_is_missing(
        no_pyside6, started, monkeypatch, capsys):
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: None)
    assert cli.launch_gui([]) == 1
    assert "PySide6" in capsys.readouterr().err
    assert started == {"detached": [], "waited": []}


def test_the_shortcuts_launcher_starts_the_app_or_the_gui_from_source(started, monkeypatch):
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: r"C:\a\shellcentral-gui.exe")
    assert bundled.main([]) == 0
    assert started["detached"] == [[r"C:\a\shellcentral-gui.exe"]]
    seen = []
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: None)
    monkeypatch.setattr(cli, "launch_gui", lambda argv=None: seen.append(argv) or 3)
    assert bundled.main(["--x"]) == 3 and seen == [["--x"]]


def test_an_embedding_program_without_pyside6_starts_the_unpacked_app(monkeypatch):
    from shellcentral import embed_client
    monkeypatch.setattr(embed_client.importlib.util, "find_spec", lambda name: None)
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: r"C:\a\shellcentral-gui.exe")
    assert embed_client.gui_command() == [r"C:\a\shellcentral-gui.exe"]
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: None)
    with pytest.raises(embed_client.ShellCentralError, match="PySide6"):
        embed_client.gui_command()


# ------------------------------------------------------------------ updating it
def test_the_unpacked_app_updates_with_the_python_that_unpacked_it(tmp_path):
    app = tmp_path / "Shell Central" / "app-1.0.1"
    app.mkdir(parents=True)
    exe = app / "shellcentral-gui.exe"
    exe.write_bytes(b"MZ")
    python = tmp_path / "Python311" / "python.exe"
    python.parent.mkdir()
    python.write_bytes(b"MZ")
    assert update.owning_python(str(exe)) is None
    (app / bundled.SOURCE).write_text(json.dumps({"python": str(python)}))
    assert update.owning_python(str(exe)) == str(python)
    # recorded as pythonw.exe: pip goes to python.exe all the same (PowerShell
    # does not wait for a windowed program, and read the version back too soon)
    windowed = python.parent / "pythonw.exe"
    windowed.write_bytes(b"MZ")
    (app / bundled.SOURCE).write_text(json.dumps({"python": str(windowed)}))
    assert update.owning_python(str(exe)) == str(python)


def test_after_an_update_the_bundled_app_of_the_new_version_starts():
    script = update.build_update_script(r"C:\Py\python.exe", "1.0.2", r"C:\Py\pythonw.exe",
                                        42, "-m shellcentral.bundled")
    assert ("Start-Process -FilePath 'C:\\Py\\pythonw.exe' -ArgumentList "
            "'-m shellcentral.bundled'") in script
    assert "-ArgumentList" not in update.build_update_script("p", "1", "r", 1)


# ------------------------------------------------------------------ the version resource
def test_the_program_file_is_named_shell_central(tmp_path):
    """Task Manager names a program by its version resource (else its file name)."""
    text = build_exe.version_info_text("1.0.1")
    assert "StringStruct('FileDescription', 'Shell Central')" in text
    assert "StringStruct('CompanyName', 'Naveen Daniel Kennedy')" in text
    assert "filevers=(1, 0, 1, 0)" in text
    try:
        from PyInstaller.utils.win32 import versioninfo
    except ImportError:
        return                                       # CI's library jobs: no PyInstaller
    path = tmp_path / "version-info.txt"
    path.write_text(text, encoding="utf-8")
    assert "Shell Central" in str(versioninfo.load_version_info_from_text_file(str(path)))


# ------------------------------------------------------------------ PySide6 on Windows
def _windows_marker(text: str) -> str:
    line = next(line for line in text.splitlines()
                if re.match(r"""\s*["']?PySide6-Essentials>=6\.5\s*;""", line))
    return line.split(";", 1)[1].strip().rstrip('",').strip()


@pytest.mark.parametrize("source", ["pyproject.toml", "requirements.txt"])
def test_pip_brings_pyside6_on_windows_where_it_has_wheels(source):
    """On Windows the GUI ran a single-file exe that unpacked itself on every
    start (7 s and more); with PySide6 installed it runs from source (3 s)."""
    markers = pytest.importorskip("packaging.markers")
    marker = markers.Marker(_windows_marker((ROOT / source).read_text(encoding="utf-8")))

    def on(machine, python, system="win32", implementation="CPython"):
        return marker.evaluate({"sys_platform": system, "platform_machine": machine,
                                "python_version": python,
                                "platform_python_implementation": implementation})
    assert on("AMD64", "3.8") and on("AMD64", "3.11") and on("AMD64", "3.15")
    assert on("ARM64", "3.9") and on("ARM64", "3.13")
    # no wheels: the bundled app runs there
    assert not on("ARM64", "3.8")
    assert not on("AMD64", "3.16")
    assert not on("AMD64", "3.11", implementation="PyPy")
    assert not on("x86_64", "3.11", system="linux")
    assert not on("arm64", "3.12", system="darwin")


def test_a_program_windows_will_not_start_falls_back_to_the_gui_from_source(
        tmp_path, monkeypatch):
    """A policy that allows no programs under %LOCALAPPDATA% (or an antivirus):
    the shortcuts' launcher died without a window or a word. Now the GUI runs
    from source, and crash.log says why."""
    from shellcentral import paths
    monkeypatch.setattr(paths, "state_dir", lambda: str(tmp_path / "state"))
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: r"C:\a\shellcentral-gui.exe")
    monkeypatch.setattr(bundled, "start_detached", lambda cmd, cwd=None: False)

    def blocked(cmd, **kwargs):
        raise OSError(1260, "This program is blocked by group policy")
    monkeypatch.setattr(bundled.subprocess, "call", blocked)
    seen = []
    monkeypatch.setattr(cli, "launch_gui",
                        lambda argv=None, bundled_app=True: seen.append((argv, bundled_app)) or 0)
    assert bundled.main(["--x"]) == 0
    assert seen == [(["--x"], False)]                 # not the same app again
    log = (tmp_path / "state" / "crash.log").read_text(encoding="utf-8")
    assert "could not be started" in log and "blocked by group policy" in log


@windows_only
def test_without_pyside6_a_blocked_app_is_said_not_raised(no_pyside6, tmp_path, monkeypatch,
                                                          capsys):
    from shellcentral import paths
    monkeypatch.setattr(paths, "state_dir", lambda: str(tmp_path / "state"))
    monkeypatch.setattr(bundled, "ensure_app", lambda *a, **k: r"C:\a\shellcentral-gui.exe")
    monkeypatch.setattr(cli, "_gui_exe_path", lambda: r"C:\a\shellcentral-gui.exe")

    def blocked(*args, **kwargs):
        raise OSError(1260, "blocked")
    monkeypatch.setattr(bundled, "run_app", blocked)
    assert cli.launch_gui([]) == 1
    assert "could not be started" in capsys.readouterr().err
    assert cli.launch_gui([], bundled_app=False) == 1     # (said what is missing)


@windows_only
def test_a_stale_half_unpacked_copy_goes_on_any_start(app_zip, local_app_data):
    assert bundled.ensure_app(str(app_zip), version="9.9.9")
    part = local_app_data / "app-9.9.9.part-abc"
    make_app(part)
    fresh = local_app_data / "app-9.9.9.part-new"
    make_app(fresh)
    old = time.time() - 2 * bundled._STALE_PART_S
    os.utime(part, (old, old))
    assert bundled.ensure_app(str(app_zip), version="9.9.9")     # the fast path
    assert not part.exists() and fresh.exists()        # (another start may be unpacking)
