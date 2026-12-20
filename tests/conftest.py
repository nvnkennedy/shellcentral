"""Shared fixtures. Everything here runs before any ``shellcentral`` import, so the
suite can never read or write the developer's real ``~/.shellcentral`` and never
needs a display, a device, or the network."""

from __future__ import annotations

import atexit
import logging
import os
import shutil
import sys
import tempfile

_TEST_HOME = tempfile.mkdtemp(prefix="shellcentral-tests-")
# gone with the run (every run used to leave one in the temporary folder)
atexit.register(shutil.rmtree, _TEST_HOME, ignore_errors=True)
os.environ["SHELLCENTRAL_HOME"] = os.path.join(_TEST_HOME, ".shellcentral")
# copies of remote files the Files tab opens (and tidies): never the user's
os.environ["SHELLCENTRAL_OPENED_DIR"] = os.path.join(_TEST_HOME, "opened")
os.environ["HOME"] = _TEST_HOME
os.environ["USERPROFILE"] = _TEST_HOME
# Windows finds a user's AppData folders as %USERPROFILE%\AppData\...: in a home
# without them the lookup came back empty, and PowerShell started by a test wrote
# its module cache to Microsoft\Windows\PowerShell under its working folder (the
# checkout)
for _name, _sub in (("APPDATA", "Roaming"), ("LOCALAPPDATA", "Local")):
    os.environ[_name] = os.path.join(_TEST_HOME, "AppData", _sub)
    os.makedirs(os.environ[_name], exist_ok=True)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# test the working tree, not whatever shellcentral is installed in site-packages
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest  # noqa: E402

logging.getLogger("paramiko").setLevel(logging.CRITICAL)


@pytest.fixture
def console_ctrl_c():
    """Windows: Ctrl+C typed into a pseudo console reaches the programs in it.
    Some runners start the test process in a new process group, which makes it
    ignore Ctrl+C — and everything it starts inherits that, a shell's programs
    in a pseudo console too. (Shell Central's windowed exe clears the setting itself:
    it has no console. This process has one, so the test does it.)"""
    if os.name == "nt":
        import ctypes
        ctypes.WinDLL("kernel32").SetConsoleCtrlHandler(None, False)
    yield


@pytest.fixture(autouse=True, scope="session")
def _memory_keyring():
    """Route keyring to an in-memory backend for the whole run, so no test can
    read or write the developer's real credential vault."""
    try:
        import keyring
        from keyring.backend import KeyringBackend
    except Exception:
        yield None
        return

    class Memory(KeyringBackend):
        priority = 1

        def __init__(self):
            super().__init__()
            self.store = {}

        def get_password(self, service, username):
            return self.store.get((service, username))

        def set_password(self, service, username, password):
            self.store[(service, username)] = password

        def delete_password(self, service, username):
            if (service, username) not in self.store:
                from keyring.errors import PasswordDeleteError
                raise PasswordDeleteError("not found")
            del self.store[(service, username)]

    previous = keyring.get_keyring()
    backend = Memory()
    keyring.set_keyring(backend)
    yield backend
    keyring.set_keyring(previous)


@pytest.fixture()
def ssh_server(tmp_path):
    """A loopback SSH server (see sshserver.py); ``.server`` scripts it."""
    from sshserver import LoopbackSSH
    root = tmp_path / "remote"
    root.mkdir()
    srv = LoopbackSSH(root)
    srv.root = root
    yield srv
    srv.close()


@pytest.fixture()
def make_config(ssh_server):
    """Build an SSHConfig for the loopback server (fast-failing by default)."""
    from shellcentral import SSHConfig

    def _make(**overrides):
        opts = dict(host="127.0.0.1", port=ssh_server.port, username="u",
                    password="good", host_key_policy="ignore", max_retries=1,
                    diagnose_on_failure=False, allow_agent=False,
                    look_for_keys=False)
        opts.update(overrides)
        return SSHConfig(**opts)
    return _make


@pytest.fixture()
def ssh(make_config):
    """A connected, quiet SSHHandler on the loopback server."""
    from shellcentral import SSHHandler
    handler = SSHHandler(make_config(), quiet=True)
    handler.connect()
    yield handler
    handler.disconnect()


@pytest.fixture(scope="session")
def qapp():
    """One QApplication for the whole run (GUI tests skip without PySide6)."""
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    # As Shell Central's own processes do (app.main, run_hosted): Python's
    # collector on the GUI thread only. Without it a cycle holding a Qt object
    # was freed on whichever thread allocated (an SSH thread of the test server)
    # with its timer still running, and the next event loop crashed.
    from shellcentral.gui import gc_guard
    gc_guard.install()
    yield app
    # As the program does on its way out: a connect still stopping when Python
    # ends makes Qt abort the process (0xC0000409), and a real crash at the end
    # of a run would look the same.
    qtutil = sys.modules.get("shellcentral.gui.qtutil")
    if qtutil is not None:
        qtutil.wait_for_teardowns(20)
        qtutil.wait_parked(20)
    _name_the_threads_still_running()


def _name_the_threads_still_running(wait=30.0):
    """A QThread still running now ends the process with 0xC0000409 when Python
    destroys it (CI: every test passed, the job failed). Each is named on
    stderr, with what it was doing, and given *wait* seconds more."""
    import gc
    import time as _time
    try:
        from PySide6.QtCore import QThread
    except ImportError:
        return
    running = [o for o in gc.get_objects() if isinstance(o, QThread) and _alive(o)]
    if not running:
        return
    for thread in running:
        what = {k: type(v).__name__ for k, v in vars(thread).items()}
        sys.__stderr__.write(f"\nSTILL RUNNING at the end: {type(thread).__module__}."
                         f"{type(thread).__qualname__} {what}\n")
    end = _time.monotonic() + wait
    while _time.monotonic() < end and any(_alive(t) for t in running):
        _time.sleep(0.1)
    left = [type(t).__qualname__ for t in running if _alive(t)]
    sys.__stderr__.write(f"STILL RUNNING after {wait:g} s more: {left}\n" if left else
                     "(they ended in the extra wait)\n")


def _alive(thread):
    try:
        return thread.isRunning()
    except RuntimeError:                 # (its C++ object is gone)
        return False
