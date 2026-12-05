"""ls colours on targets whose shell does not colour a listing by itself: one
line, set quietly after the first prompt, only where it can work."""

from __future__ import annotations

import threading
import time

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyte")

from PySide6.QtTest import QTest  # noqa: E402


def wait_until(predicate, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        QTest.qWait(25)
    return predicate()


def screen(term):
    s = term.screen
    return "".join(s.row_text(i) for i in range(s.total_rows))


@pytest.fixture()
def target(ssh_server, monkeypatch):
    """The loopback server as a busybox target: its exec answers the probe, its
    shell shows a banner and a prompt, records what is typed, and runs the ls
    line (printing the mark) unless told not to."""
    from sshcentral.gui import session_widgets
    monkeypatch.setattr(session_widgets, "_LS_SEND_MS", 100)
    server = ssh_server.server
    state = {"shell": "/bin/sh", "windows": False, "mark": True, "typed": []}
    real_run = server._run

    def run(channel, cmd):
        time.sleep(0.2)                  # (the exec request's reply goes out first)
        if cmd == session_widgets._LS_PROBE:
            channel.sendall(f"{state['shell']}\nls-colour-ok\n".encode())
            server._finish(channel, 0)
        elif state["windows"] and cmd == "uname -s":
            server._finish(channel, 1)
        elif state["windows"] and cmd == "cmd /c ver":
            channel.sendall(b"Microsoft Windows [Version 10.0.19045]\n")
            server._finish(channel, 0)
        else:
            real_run(channel, cmd)

    def shell_request(channel):
        def serve():
            try:
                channel.sendall(b"BusyBox v1.36 built-in shell (ash)\r\n$ ")
                while True:
                    data = channel.recv(4096)
                    if not data:
                        break
                    state["typed"].append(data)
                    channel.sendall(data.replace(b"\r", b"\r\n"))       # the echo
                    if b"alias ls" in data and state["mark"]:
                        channel.sendall(session_widgets._LS_MARK + b"$ ")
            except Exception:
                pass
        threading.Thread(target=serve, daemon=True).start()
        return True
    monkeypatch.setattr(server, "_run", run)
    monkeypatch.setattr(server, "check_channel_shell_request", shell_request)
    return ssh_server, state


@pytest.fixture()
def open_tab(qapp):
    from sshcentral.gui import qtutil
    made = []

    def make(port):
        from sshcentral.gui.session_widgets import SshSessionWidget
        widget = SshSessionWidget({"name": "t", "type": "ssh", "host": "127.0.0.1",
                                   "port": port, "user": "u", "ignore_hostkey": True},
                                  "good", "")
        made.append(widget)
        assert wait_until(lambda: widget.handler is not None and widget.reader is not None)
        return widget
    yield make
    for widget in made:
        widget.close_session()
        widget.deleteLater()
    assert qtutil.wait_for_teardowns(10)


def typed_lines(state):
    return [chunk for chunk in state["typed"] if b"alias ls" in chunk]


def test_the_line_is_sent_once_and_not_shown(target, open_tab):
    (server, state) = target
    tab = open_tab(server.port)
    assert wait_until(lambda: typed_lines(state))
    QTest.qWait(400)
    assert len(typed_lines(state)) == 1
    text = screen(tab.term)
    assert "BusyBox v1.36 built-in shell" in text and "$" in text
    assert "alias" not in text and "7719" not in text
    assert tab._ls_hold is None


def test_not_when_the_setting_is_off(target, open_tab, monkeypatch):
    from sshcentral.gui import session_widgets, settings
    monkeypatch.setattr(settings, "get", lambda key, _real=settings.get:
                        False if key == "ls_colors" else _real(key))
    (server, state) = target
    open_tab(server.port)
    QTest.qWait(600)
    assert typed_lines(state) == []
    assert session_widgets._LS_PROBE not in server.server.execs


def test_not_on_a_windows_target(target, open_tab):
    from sshcentral.gui import session_widgets
    (server, state) = target
    state["windows"] = True
    open_tab(server.port)
    QTest.qWait(600)
    assert typed_lines(state) == []
    assert session_widgets._LS_PROBE not in server.server.execs


def test_not_with_a_shell_that_is_not_posix(target, open_tab):
    (server, state) = target
    state["shell"] = "/bin/csh"
    open_tab(server.port)
    QTest.qWait(600)
    assert typed_lines(state) == []


def test_with_no_mark_in_time_the_output_is_shown_as_it_came(target, open_tab,
                                                              monkeypatch):
    from sshcentral.gui import session_widgets
    monkeypatch.setattr(session_widgets, "_LS_HOLD_MS", 300)
    (server, state) = target
    state["mark"] = False
    tab = open_tab(server.port)
    assert wait_until(lambda: typed_lines(state))
    assert wait_until(lambda: "alias ls" in screen(tab.term), 5)
    assert tab._ls_hold is None


def test_the_setting_is_in_settings_and_the_schema():
    from sshcentral.gui import settings, settings_api
    assert settings.DEFAULTS["ls_colors"] is True
    fields = {f["key"]: f for s in settings_api.schema()["sections"] for f in s["fields"]}
    assert fields["ls_colors"]["type"] == "bool"
