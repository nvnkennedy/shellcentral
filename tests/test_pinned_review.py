"""Pinned sessions beside what else goes on: a session that reconnects in the
background leaves the keyboard where it is.

Headless (Qt offscreen); the SSH sessions connect to the loopback server."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyte")

from PySide6.QtWidgets import QApplication  # noqa: E402

from test_pinned_grid import locals_, two, wait_until, window  # noqa: E402,F401


# --------------------------------------------------------------------------- #
# the keyboard
# --------------------------------------------------------------------------- #
def _reconnect(session):
    old = session.handler
    session._manual_reconnect()
    assert wait_until(lambda: session.handler is not None and session.handler is not old
                      and not session._reconnecting)
    QApplication.processEvents()


@pytest.mark.parametrize("where", ["pinned", "split"])
@pytest.mark.parametrize("page", [0, 2])
def test_a_reconnect_in_the_background_leaves_the_keyboard(two, where, page):  # noqa: F811
    """What is typed goes on to the session it was typed in, not to the one
    beside it that has just reconnected."""
    win, pi, router = two
    win.activateWindow()
    assert wait_until(lambda: QApplication.activeWindow() is win, 3)
    if where == "pinned":
        win.toggle_pin(pi)
        win.toggle_pin(router)
        pi.inner.setCurrentIndex(page)
    else:
        win.add_to_split(pi, "Terminal")
        win.add_to_split(router, "Terminal")
    win.activate_session_widget(router)
    assert router.term.hasFocus()
    _reconnect(pi)
    assert router.term.hasFocus() and win._current_session_widget() is router
    # the one worked in has it again after its own reconnect
    _reconnect(router)
    assert router.term.hasFocus()
    # giving up leaves it too
    pi._reconnecting, pi._reconnect_until = True, 0
    pi._on_reconnect_fail("no route")
    assert router.term.hasFocus() and win._current_session_widget() is router


def test_opening_a_local_terminal_shows_no_window_of_its_own(window, qapp):  # noqa: F811
    """The choice of shells was shown before it was in its row: for a moment a
    window of its own, which took the keyboard from the window."""
    from PySide6.QtCore import QEvent, QObject
    from PySide6.QtWidgets import QWidget
    shown = []

    class Watch(QObject):
        def eventFilter(self, what, event):
            if event.type() == QEvent.Show and isinstance(what, QWidget) and what.isWindow():
                shown.append(what.objectName() or type(what).__name__)
            return False

    watch = Watch()
    qapp.installEventFilter(watch)
    try:
        window.open_local_terminal()
        qapp.processEvents()
    finally:
        qapp.removeEventFilter(watch)
    assert shown == []
