"""A message that comes before the terminal has its size is whole."""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyte")

from PySide6.QtTest import QTest  # noqa: E402


def test_a_message_right_after_opening_is_whole(qapp):
    """A connection that failed within moments wrote its reason before the
    terminal had taken its size: the ends of the lines were lost."""
    from shellcentral.gui.vt100 import Vt100Terminal
    term = Vt100Terminal(send_fn=lambda data: None)
    term.resize(1400, 400)
    term.show()
    QTest.qWait(250)
    wide = term.cols
    term.resize(500, 400)
    words = " ".join(f"word{i:02d}" for i in range(40))
    term.notice(words.encode())                          # before the size has settled
    assert term.cols < wide
    QTest.qWait(250)
    shown = "".join(line.ljust(term.cols)[:term.cols] for line in term.screen.display)
    assert all(f"word{i:02d}" in shown for i in range(40))
    term.cleanup()
    term.deleteLater()

