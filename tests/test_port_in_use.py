"""A COM port in use by another program: Shell Central finds the program and
offers to ask it to close, then connects (as a camera in use is offered). It
said only "in use by another application" (bench, 18.12.)."""
from __future__ import annotations

import os
import subprocess
import sys
import time

import pytest

from shellcentral.gui import port_holder


def wait_until(predicate, timeout=20.0):
    from PySide6.QtCore import QEventLoop, QTimer
    if predicate():
        return True
    deadline = time.monotonic() + timeout
    loop, timer = QEventLoop(), QTimer()

    def look():
        if predicate() or time.monotonic() >= deadline:
            loop.quit()
    timer.timeout.connect(look)
    timer.start(15)
    loop.exec()
    timer.stop()
    return bool(predicate())


def test_a_port_is_found_in_the_serial_port_map():
    ports = {"\\Device\\VCP0": "COM13", "\\Device\\Serial0": "COM1"}
    assert port_holder.device_of("com13", ports) == "\\Device\\VCP0"
    assert port_holder.device_of("COM1", ports) == "\\Device\\Serial0"
    assert port_holder.device_of("COM7", ports) is None


@pytest.mark.skipif(os.name != "nt", reason="Windows' handles")
def test_the_program_that_has_a_device_open_is_found():
    """A program of ours holds a character device open (NUL stands in for a COM
    port, which a test cannot rely on): it is found and named."""
    # (the interpreter itself: a venv's python.exe is a launcher that starts it as a
    # process of its own, and the device would be open in that one)
    child = subprocess.Popen(
        [getattr(sys, "_base_executable", sys.executable), "-c",
         "import sys, time; f = open('NUL', 'w'); print('ready', flush=True); time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        assert child.stdout.readline().strip() == "ready"
        assert child.pid in port_holder.holders_of("\\Device\\Null")
        holder = port_holder.describe(child.pid)
        assert holder.pid == child.pid and holder.exe.lower().startswith("python")
        assert holder.name and holder.started
        assert port_holder.is_running(child.pid)
    finally:
        child.kill()
        child.wait(10)
    assert not port_holder.is_running(child.pid)


def test_the_question_names_the_program_and_cancel_comes_first(qapp):
    from shellcentral.gui import session_widgets as sw
    holder = port_holder.Holder(pid=4412, exe="putty.exe", name="PuTTY", started="08:31")
    box, close, retry, cancel = sw._port_in_use_box(None, "COM13", holder)
    assert box.text() == "COM13 is in use by PuTTY"
    assert "putty.exe · PID 4412 · started 08:31 by you" in box.informativeText()
    assert "asked to close like a normal close" in box.informativeText()
    assert close.text() == "Close PuTTY and connect" and retry.text() == "Try again"
    assert box.defaultButton() is cancel and box.escapeButton() is cancel
    box, close, retry, cancel = sw._port_in_use_box(None, "COM13", None)
    assert close is None and "cannot see which" in box.text() + box.informativeText()
    assert box.defaultButton() is cancel


def _refused():
    """A local port open that is refused as Windows refuses a port in use."""
    from PySide6.QtCore import QObject, QTimer, Signal

    class Thread(QObject):
        ok = Signal(object)
        fail = Signal(str)

        def __init__(self, device, baud):
            super().__init__()
            self.device = device

        def start(self):
            QTimer.singleShot(0, lambda: self.fail.emit(
                f"Could not open {self.device} (in use by another program?): access is denied"))

        def isRunning(self):  # noqa: N802 - Qt API
            return False

        def wait(self, *_a):
            return True
    return Thread


def test_close_asks_that_program_to_close_and_connects(qapp, monkeypatch):
    pytest.importorskip("pyte")
    from shellcentral.gui import qtutil
    from shellcentral.gui import session_widgets as sw
    holder = port_holder.Holder(pid=4412, exe="putty.exe", name="PuTTY", started="08:31")
    asked, closed, opened = [], [], []
    monkeypatch.setattr(sw, "_SerialConnectThread", _refused())
    monkeypatch.setattr(port_holder, "find_holder", lambda port: holder)
    monkeypatch.setattr(port_holder, "ask_to_close", lambda pid: closed.append(pid) or 1)
    monkeypatch.setattr(port_holder, "is_running", lambda pid: False)
    monkeypatch.setattr(sw, "_ask_port_in_use",
                        lambda parent, dev, found: asked.append((dev, found)) or "close")
    widget = sw.SerialSessionWidget({"name": "VCPU", "type": "serial", "device": "COM13",
                                     "baud": 115200, "via_ssh": False}, "", "")
    monkeypatch.setattr(widget, "_retry_open", lambda: opened.append(1))
    try:
        assert wait_until(lambda: opened, 10)
        assert asked == [("COM13", holder)] and closed == [4412]
    finally:
        widget.close_session()
        qtutil.wait_for_teardowns(5)
        widget.deleteLater()


def test_try_again_and_cancel(qapp, monkeypatch):
    pytest.importorskip("pyte")
    from shellcentral.gui import qtutil
    from shellcentral.gui import session_widgets as sw
    answers, failed = ["retry", "cancel"], []
    monkeypatch.setattr(sw, "_SerialConnectThread", _refused())
    monkeypatch.setattr(port_holder, "find_holder", lambda port: None)
    monkeypatch.setattr(sw, "_ask_port_in_use", lambda parent, dev, found: answers.pop(0))
    widget = sw.SerialSessionWidget({"name": "VCPU", "type": "serial", "device": "COM13",
                                     "baud": 115200, "via_ssh": False}, "", "")
    widget.failed.connect(failed.append)
    try:
        assert wait_until(lambda: not answers and failed, 10)   # tried again, refused again
        assert "COM13 in use" in failed[0]
    finally:
        widget.close_session()
        qtutil.wait_for_teardowns(5)
        widget.deleteLater()


# ------------------------------------------------- a program that does not close
# (bench: a terminal program kept COM13; "Close it and connect" asked it,
# waited 10 s, tried the port again whether it had closed or not, and the same
# question came back - again and again, nothing said why. The program had no
# window of its own: it ran inside another program's window.)
CREATED = 133_000_000_000_000_000           # its start (FILETIME ticks), when found


def _holder():
    return port_holder.Holder(pid=29720, exe="TermTool.exe", name="TermTool",
                              started="18.12. 10:53", created=CREATED)


HOST = port_holder.Holder(pid=1234, exe="TermHost.exe", name="TermHost", started="10:50")


def test_the_box_when_the_program_did_not_close_says_why(qapp):
    from shellcentral.gui import session_widgets as sw
    box, end, retry, cancel = sw._could_not_close_box(None, "COM13", _holder(),
                                                      "no_window", HOST)
    info = box.informativeText()
    assert box.text() == "TermTool has no window that Shell Central can close"
    assert ("It runs inside TermHost (TermHost.exe · PID 1234): close COM13 there, "
            "then Try again.") in info
    assert ("End TermTool ends that one program at once (PID 29720), as Task Manager "
            "does: what it has open there is lost.") in info
    assert end.text() == "End TermTool (PID 29720)" and retry.text() == "Try again"
    assert box.defaultButton() is cancel and box.escapeButton() is cancel

    box, end, retry, cancel = sw._could_not_close_box(None, "COM13", _holder(),
                                                      "no_window", None)
    assert "Close it yourself, then Try again." in box.informativeText()
    assert box.defaultButton() is cancel

    box, end, retry, cancel = sw._could_not_close_box(None, "COM13", _holder(),
                                                      "running", None)
    assert box.text() == "TermTool did not close in 10 s"
    assert ("It may be asking something in its own window (brought to the front): "
            "answer it there, then Try again.") in box.informativeText()
    assert end.text() == "End TermTool (PID 29720)" and box.defaultButton() is cancel


def test_the_program_comes_to_the_front_once_the_box_is_up(qapp):
    """Brought to the front before the box, the box (and the window behind it)
    covered it again: only once the box is shown."""
    from PySide6.QtWidgets import QApplication, QMessageBox
    from shellcentral.gui import session_widgets as sw
    up = []

    def shown():
        box = QApplication.activeModalWidget()
        up.append(isinstance(box, QMessageBox) and box.isVisible())
        box.reject()
    assert sw._ask_could_not_close(None, "COM13", _holder(), "running", None,
                                   shown) == "cancel"
    assert up == [True]


def _not_closing(monkeypatch, windows, answer, end_result="", holders=None,
                 real_retry=False):
    """A serial tab whose port is held by _holder(), which has *windows* windows
    to close and does not close; the second question is answered *answer* (a
    list: one answer each time). *holders*: who holds it each time it is looked
    up. *real_retry*: Try again opens the port again (refused again)."""
    from shellcentral.gui import session_widgets as sw
    seen = {"closes": [], "second": [], "front": [], "ended": [], "opened": [],
            "failed": [], "log": [], "first": []}
    holders = list(holders or [])
    running = [True]

    def end(pid, created):
        seen["ended"].append((pid, created))
        if not end_result:
            running[0] = False
        return end_result
    monkeypatch.setattr(sw, "_SerialConnectThread", _refused())
    monkeypatch.setattr(sw, "_CLOSE_WAIT_S", 30.0 if windows == 0 else 0.3)
    monkeypatch.setattr(port_holder, "find_holder",
                        lambda port: holders.pop(0) if holders else _holder())
    monkeypatch.setattr(port_holder, "ask_to_close",
                        lambda pid: seen["closes"].append(pid) or windows)
    monkeypatch.setattr(port_holder, "is_running", lambda pid: running[0])
    monkeypatch.setattr(port_holder, "host_of", lambda pid: HOST if windows == 0 else None)
    monkeypatch.setattr(port_holder, "bring_to_front",
                        lambda pid: seen["front"].append(pid) or True)
    monkeypatch.setattr(port_holder, "end_process", end)
    monkeypatch.setattr(sw, "_ask_port_in_use",
                        lambda parent, dev, found: seen["first"].append(found.created)
                        or "close")

    def second(parent, dev, found, why, host, on_shown=None):
        seen["second"].append((dev, found.pid, why, host))
        if on_shown is not None:
            on_shown()                       # (the box is up)
        return answer.pop(0) if isinstance(answer, list) else answer
    monkeypatch.setattr(sw, "_ask_could_not_close", second)
    widget = sw.SerialSessionWidget({"name": "VCPU", "type": "serial", "device": "COM13",
                                     "baud": 115200, "via_ssh": False}, "", "")
    if not real_retry:
        monkeypatch.setattr(widget, "_retry_open", lambda: seen["opened"].append(1))
    widget.failed.connect(seen["failed"].append)
    widget.log.connect(seen["log"].append)
    return widget, seen


def _close(widget):
    from shellcentral.gui import qtutil
    widget.close_session()
    qtutil.wait_for_teardowns(5)
    widget.deleteLater()


def test_a_program_with_no_window_is_not_waited_for_and_the_reason_is_given(qapp,
                                                                            monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _not_closing(monkeypatch, 0, "cancel")
    try:
        assert wait_until(lambda: seen["failed"], 10)           # not after 30 s
        assert seen["closes"] == [29720]
        assert seen["second"] == [("COM13", 29720, "no_window", HOST)]
        assert seen["front"] == [1234]                          # the window it runs in
        assert seen["opened"] == [] and seen["ended"] == []     # no retry by itself
        assert any("TermTool (PID 29720) has no window to close" in line
                   for line in seen["log"])
    finally:
        _close(widget)


def test_a_program_that_ignores_the_close_is_ended_only_when_asked(qapp, monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _not_closing(monkeypatch, 1, "end")
    try:
        assert wait_until(lambda: seen["opened"], 10)
        assert seen["second"] == [("COM13", 29720, "running", None)]
        assert seen["front"] == [29720]                         # its question, in front
        assert seen["ended"] == [(29720, CREATED)]              # that PID, that start
        assert seen["closes"] == [29720] and seen["opened"] == [1]
        assert any("TermTool (PID 29720) did not close in 0.3 s" in line
                   for line in seen["log"])
    finally:
        _close(widget)


def test_a_program_that_cannot_be_ended_is_not_tried_again(qapp, monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _not_closing(monkeypatch, 1, "end", end_result="access is denied")
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert seen["ended"] == [(29720, CREATED)] and seen["opened"] == []
        assert any("could not end TermTool (PID 29720): access is denied" in line
                   for line in seen["log"])
    finally:
        _close(widget)


def test_try_again_on_the_same_program_gives_the_reason_again_not_close(qapp,
                                                                        monkeypatch):
    """Still held by the same program (its number and its start): asking it to
    close again would end the same way - the reason and End again."""
    pytest.importorskip("pyte")
    widget, seen = _not_closing(monkeypatch, 0, ["retry", "retry", "cancel"],
                                real_retry=True)
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert seen["first"] == [CREATED] and seen["closes"] == [29720]   # asked once
        assert [why for _dev, _pid, why, _host in seen["second"]] == ["no_window"] * 3
    finally:
        _close(widget)


def test_another_program_under_the_same_number_is_asked_to_close(qapp, monkeypatch):
    """The same number, another start: another program - asked to close as usual."""
    import dataclasses
    pytest.importorskip("pyte")
    other = dataclasses.replace(_holder(), created=CREATED + 1)
    widget, seen = _not_closing(monkeypatch, 0, ["retry", "cancel"],
                                holders=[_holder(), other], real_retry=True)
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert seen["first"] == [CREATED, CREATED + 1]
        assert seen["closes"] == [29720, 29720] and len(seen["second"]) == 2
    finally:
        _close(widget)


def test_try_again_in_the_second_question_tries_once(qapp, monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _not_closing(monkeypatch, 1, "retry")
    try:
        assert wait_until(lambda: seen["opened"], 10)
        time.sleep(0.2)
        assert seen["opened"] == [1] and seen["ended"] == []
    finally:
        _close(widget)


def _windowless_child():
    """A program of ours with no window, holding NUL open (the interpreter itself:
    a venv's python.exe is a launcher, and the child would be another process)."""
    child = subprocess.Popen(
        [getattr(sys, "_base_executable", sys.executable), "-c",
         "import sys, time; f = open('NUL', 'w'); print('ready', flush=True); time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert child.stdout.readline().strip() == "ready"
    return child


@pytest.mark.skipif(os.name != "nt", reason="Windows' processes")
def test_a_program_is_ended_only_by_its_pid_and_its_start(qapp):
    child = _windowless_child()
    try:
        holder = port_holder.describe(child.pid)
        assert holder.created > 0
        assert port_holder.ask_to_close(child.pid) == 0         # no window to ask
        assert port_holder.host_of(child.pid) is None           # (not this test itself)
        # another start under the same number: not this one, left alone
        assert "another program" in port_holder.end_process(child.pid, holder.created + 1)
        assert port_holder.is_running(child.pid)
        assert port_holder.end_process(child.pid, holder.created) == ""
        child.wait(10)
        assert not port_holder.is_running(child.pid)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(10)


@pytest.mark.skipif(os.name != "nt", reason="Windows' processes")
def test_a_real_windowless_holder_does_not_loop_and_end_connects(qapp, monkeypatch):
    """The whole way with a real program that has no window: asked, the reason
    given at once, ended on the button (that PID only), then the port tried."""
    pytest.importorskip("pyte")
    from shellcentral.gui import session_widgets as sw
    child = _windowless_child()
    seen, opened = [], []
    try:
        holder = port_holder.describe(child.pid)
        monkeypatch.setattr(sw, "_SerialConnectThread", _refused())
        monkeypatch.setattr(sw, "_CLOSE_WAIT_S", 30.0)
        monkeypatch.setattr(port_holder, "find_holder", lambda port: holder)
        monkeypatch.setattr(port_holder, "bring_to_front", lambda pid: False)
        monkeypatch.setattr(sw, "_ask_port_in_use", lambda parent, dev, found: "close")
        monkeypatch.setattr(sw, "_ask_could_not_close",
                            lambda parent, dev, found, why, host, on_shown=None:
                            seen.append((why, host)) or "end")
        widget = sw.SerialSessionWidget({"name": "VCPU", "type": "serial",
                                         "device": "COM13", "baud": 115200,
                                         "via_ssh": False}, "", "")
        monkeypatch.setattr(widget, "_retry_open", lambda: opened.append(1))
        try:
            assert wait_until(lambda: opened, 15)
            assert seen == [("no_window", None)]
            child.wait(10)
        finally:
            _close(widget)
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(10)


# --------------------------------------------- a port that is not there at all
# (a missing port - the adapter unplugged, the board off, another number - was
# asked about as "in use by another program": the tab took the words "could not
# open", which both errors have, for a port in use. The engine says which.)
def test_the_connect_thread_keeps_the_engines_answer_for_a_missing_port(qapp):
    from shellcentral.gui import session_widgets as sw
    port = "COM250" if os.name == "nt" else "/dev/ttyNOSUCHPORT250"
    thread = sw._SerialConnectThread(port, 115200)
    said = []
    thread.fail.connect(said.append)
    thread.run()                                          # (inline: no thread needed)
    assert said and "no such port" in said[0]
    assert thread.fail_kind == "missing"
    assert isinstance(thread.ports_now, list)             # the ports there are now


def _failing(kind, ports=None, text=None):
    """A local port open that fails as the engine says: *kind* "missing",
    "busy" or "error"."""
    from PySide6.QtCore import QObject, QTimer, Signal
    words = text or {
        "missing": "Could not open {dev} (no such port: unplugged, or another name?): "
                   "could not open port '{dev}': FileNotFoundError(2, 'The system cannot "
                   "find the file specified.', None, 2)",
        "busy": "Could not open {dev} (in use by another program?): could not open port "
                "'{dev}': PermissionError(13, 'Access is denied.', None, 5)",
        "error": "Could not open {dev}: [Errno 13] Permission denied: '{dev}'"}[kind]

    class Thread(QObject):
        ok = Signal(object)
        fail = Signal(str)

        def __init__(self, device, baud):
            super().__init__()
            self.device, self.fail_kind, self.ports_now = device, kind, ports

        def start(self):
            QTimer.singleShot(0, lambda: self.fail.emit(words.format(dev=self.device)))

        def isRunning(self):  # noqa: N802 - Qt API
            return False

        def wait(self, *_a):
            return True
    return Thread


def _serial_tab(monkeypatch, thread):
    from shellcentral.gui import session_widgets as sw
    seen = {"asked": [], "found": [], "failed": [], "log": []}
    monkeypatch.setattr(sw, "_SerialConnectThread", thread)
    monkeypatch.setattr(port_holder, "find_holder",
                        lambda port: seen["found"].append(port) or None)
    monkeypatch.setattr(sw, "_ask_port_in_use",
                        lambda parent, dev, found: seen["asked"].append(dev) or "cancel")
    widget = sw.SerialSessionWidget({"name": "VCPU", "type": "serial", "device": "COM13",
                                     "baud": 115200, "via_ssh": False}, "", "")
    widget.failed.connect(seen["failed"].append)
    widget.log.connect(seen["log"].append)
    return widget, seen


def test_a_missing_port_is_said_to_be_missing_with_the_ports_there_are(qapp, monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _serial_tab(monkeypatch, _failing("missing", ["COM3", "COM14"]))
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert seen["asked"] == [] and seen["found"] == []     # not "in use"
        assert "COM13 not found" in seen["failed"][0]
        line = next(text for text in seen["log"] if "COM13 is not on this PC" in text)
        assert "plug in the adapter" in line and "another number" in line
        assert "serial ports here now: COM3, COM14" in line
        assert "FileNotFoundError(2" in line                  # the OS's own words, logged
        assert widget.status.text() == "COM13 not found"
    finally:
        _close(widget)


def test_a_missing_port_with_no_ports_at_all_says_so(qapp, monkeypatch):
    pytest.importorskip("pyte")
    widget, seen = _serial_tab(monkeypatch, _failing("missing", []))
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert any("serial ports here now: none" in text for text in seen["log"])
    finally:
        _close(widget)


def test_a_port_in_use_still_asks_about_the_program(qapp, monkeypatch):
    """By the engine's answer: words that say nothing still ask."""
    pytest.importorskip("pyte")
    widget, seen = _serial_tab(monkeypatch, _failing("busy", text="x"))
    try:
        assert wait_until(lambda: seen["asked"], 10)
        assert seen["asked"] == ["COM13"] and seen["found"] == ["COM13"]
    finally:
        _close(widget)


def test_another_open_error_is_shown_as_it_is(qapp, monkeypatch):
    """Neither missing nor in use (a Linux port without the dialout group): the
    error itself, not a question about a program that holds the port."""
    pytest.importorskip("pyte")
    widget, seen = _serial_tab(monkeypatch, _failing("error"))
    try:
        assert wait_until(lambda: seen["failed"], 10)
        assert seen["asked"] == [] and seen["found"] == []
        assert any("Permission denied" in text for text in seen["log"])
    finally:
        _close(widget)
