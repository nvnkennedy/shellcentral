"""The start page: what the window shows while no session is open.

A centred card: SSH Central's logo and name, four Quick start tiles (New
session, Open session, Local terminal, Set up SSH server), three Getting
started hints, and a footer that says what is saved and which version runs.
File › Start page opens it as a tab of its own while sessions are open.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QToolButton, QVBoxLayout, QWidget)

from .. import __version__
from . import glyphs, theme

TAGLINE = "SSH, serial and SFTP toolkit — automotive / embedded Linux and QNX targets"

HINTS = (
    ("bookmark", "green",
     "Saved sessions sit in the Sessions panel (Ctrl+B) — double-click one to connect. "
     "Quick connect, top right, takes user@host[:port], a saved session's name or a COM port."),
    ("plus", "blue",
     "New › New SSH session or New serial session adds one; Save a session (Ctrl+N) keeps "
     "it without connecting."),
    ("terminal", "purple",
     "Each session opens as a tab with Terminal, File transfer and Logs pages (a serial tab: "
     "Terminal) — the buttons above the page act on that tab."),
)


class _Tile(QPushButton):
    """A Quick start tile: an icon in a tinted square, a title, a line under it."""

    def __init__(self, glyph, tone, title, text, parent=None):
        super().__init__(parent)
        self.setObjectName("startTile")
        self.setProperty("tone", tone)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(70)
        self.setAccessibleName(title)
        self.setToolTip(text)
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 12, 10)
        row.setSpacing(12)
        badge = QToolButton()
        badge.setObjectName("startTileIcon")
        badge.setProperty("tone", tone)
        badge.setIcon(glyphs.icon(glyph, tone))
        badge.setIconSize(QSize(20, 20))
        badge.setFixedSize(40, 40)
        badge.setFocusPolicy(Qt.NoFocus)
        badge.setAttribute(Qt.WA_TransparentForMouseEvents)
        row.addWidget(badge, 0, Qt.AlignVCenter)
        words = QVBoxLayout()
        words.setSpacing(1)
        head = QLabel(title)
        head.setObjectName("startTileTitle")
        line = QLabel(text)
        line.setObjectName("startTileText")
        line.setWordWrap(True)
        for label in (head, line):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
        words.addWidget(head)
        words.addWidget(line)
        row.addLayout(words, 1)


class StartPage(QWidget):
    """See the module's notes. *window*: the MainWindow its tiles drive."""

    def __init__(self, window, store, parent=None):
        super().__init__(parent)
        self.setObjectName("startPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._win = window
        self._store = store
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setObjectName("startScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll)
        page = QWidget()
        page.setObjectName("startBack")
        scroll.setWidget(page)
        centre = QVBoxLayout(page)
        centre.setContentsMargins(24, 24, 24, 24)
        centre.addStretch(2)

        self.card = QFrame()
        self.card.setObjectName("startCard")
        self.card.setMaximumWidth(600)
        self.card.setMinimumWidth(420)
        card = QVBoxLayout(self.card)
        card.setContentsMargins(32, 28, 32, 26)
        card.setSpacing(0)

        head = QHBoxLayout()
        head.setSpacing(12)
        self.logo = QLabel()                 # the theme's tile (see refresh)
        self.logo.setObjectName("startLogo")
        self.logo.setFixedSize(44, 44)
        head.addWidget(self.logo)
        name = QLabel("SSH Central")
        name.setObjectName("startName")
        head.addWidget(name)
        head.addStretch(1)
        card.addLayout(head)
        card.addSpacing(10)
        tagline = QLabel(TAGLINE)
        tagline.setObjectName("startTagline")
        tagline.setWordWrap(True)
        card.addWidget(tagline)
        card.addSpacing(22)

        card.addWidget(self._section("QUICK START"))
        card.addSpacing(10)
        grid = QGridLayout()
        grid.setSpacing(12)
        win = window
        self.tiles = {}
        for i, (key, glyph, tone, title, text, slot) in enumerate((
                ("new", "plus", "green", "New session",
                 "An SSH machine, or a serial port here or over SSH", win.new_session),
                ("open", "bookmark", "blue", "Open session",
                 "Connect the selected saved session, or the first one", self._open_session),
                ("local", "terminal", "teal", "Local terminal",
                 "PowerShell or cmd on this PC", win.open_local_terminal),
                ("server", "server", "amber", "Set up SSH server",
                 "Install OpenSSH on this PC, offline", win.setup_ssh_server))):
            tile = _Tile(glyph, tone, title, text)
            tile.clicked.connect(lambda _=False, s=slot: s())
            grid.addWidget(tile, i // 2, i % 2)
            self.tiles[key] = tile
        card.addLayout(grid)
        card.addSpacing(24)

        card.addWidget(self._section("GETTING STARTED"))
        card.addSpacing(8)
        for glyph, tone, text in HINTS:
            line = QHBoxLayout()
            line.setSpacing(10)
            mark = QToolButton()
            mark.setObjectName("startHintIcon")
            mark.setIcon(glyphs.icon(glyph, tone))
            mark.setIconSize(QSize(15, 15))
            mark.setFocusPolicy(Qt.NoFocus)
            mark.setAutoRaise(True)
            mark.setFixedSize(18, 20)
            line.addWidget(mark, 0, Qt.AlignTop)
            hint = QLabel(text)
            hint.setObjectName("startHint")
            hint.setWordWrap(True)
            line.addWidget(hint, 1)
            card.addLayout(line)
            card.addSpacing(8)
        card.addSpacing(10)
        self.footer = QLabel()
        self.footer.setObjectName("startFooter")
        self.footer.setWordWrap(True)
        card.addWidget(self.footer)

        across = QHBoxLayout()
        across.addStretch(1)
        across.addWidget(self.card, 3)
        across.addStretch(1)
        centre.addLayout(across)
        centre.addStretch(3)
        self.refresh()

    @staticmethod
    def _section(text):
        label = QLabel(text)
        label.setObjectName("startSection")
        return label

    def _open_session(self):
        """The saved session selected in the Sessions panel, else the first one;
        with none saved, New session."""
        win = self._win
        name = win._selected_name()
        if not name and self._store.sessions:
            name = self._store.sessions[0].get("name")
        if name:
            win.open_session_named(name)
        else:
            win.new_session()

    def refresh(self):
        """Bring the logo (the theme's tile) and the footer (what is saved,
        what is open) up to date."""
        path = theme.icon_path(theme.current_name())
        if os.path.exists(path):
            ratio = self.devicePixelRatioF() or 1.0
            pix = QPixmap(path).scaled(int(44 * ratio), int(44 * ratio), Qt.KeepAspectRatio,
                                       Qt.SmoothTransformation)
            pix.setDevicePixelRatio(ratio)
            self.logo.setPixmap(pix)
        saved = len(self._store.sessions)
        try:
            open_now = len(self._win._all_sessions())
        except Exception:
            open_now = 0
        what = (f"{saved} saved session{'s' if saved != 1 else ''}" if saved
                else "No saved sessions yet")
        state = ("none open — double-click one in Sessions to connect." if saved and not open_now
                 else f"{open_now} open." if open_now else "New session adds one.")
        self.footer.setText(f"{what}, {state}   ·   SSH Central {__version__}")
        self.tiles["open"].setEnabled(bool(saved))
