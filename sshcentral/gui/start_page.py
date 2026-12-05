"""The start page: what the window shows while no session is open.

A centred card: SSH Central's logo and name, four Quick start tiles (New
session, Open session, Local terminal, Set up SSH server), three Getting
started hints, and a footer that says what is saved and which version runs.
File › Start page opens it as a tab of its own while sessions are open.

The card is as wide as the page allows, up to CARD_WIDTH, in the middle of
the page both ways. Its text is never cut: every label wraps, each tile is as
tall as its text needs, the tiles stand in one column once their titles no
longer fit on one line in two, and a page too small for the card scrolls.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton,
                               QScrollArea, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from .. import __version__
from . import glyphs, theme

CARD_WIDTH = 600            # the card at its widest
_PAGE_MARGIN = 24           # around the card
_CARD_MARGINS = (32, 28, 32, 26)
_TILE_MARGINS = (14, 10, 12, 10)
_TILE_GAP = 12              # between a tile's icon and its words, and between tiles
_TILE_MIN_HEIGHT = 70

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
    """A Quick start tile: an icon in a tinted square, a title, a line under it.

    Its size is its layout's, height for width included: a QPushButton's own
    size hint knows nothing of the labels on it, and its fixed height cut off
    a description that wrapped to a second or third line."""

    def __init__(self, glyph, tone, title, text, parent=None):
        super().__init__(parent)
        self.setObjectName("startTile")
        self.setProperty("tone", tone)
        self.setCursor(Qt.PointingHandCursor)
        policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMinimumHeight(_TILE_MIN_HEIGHT)
        self.setAccessibleName(title)
        self.setToolTip(text)
        row = QHBoxLayout(self)
        row.setContentsMargins(*_TILE_MARGINS)
        row.setSpacing(_TILE_GAP)
        badge = QToolButton()
        badge.setObjectName("startTileIcon")
        badge.setProperty("tone", tone)
        badge.setIcon(glyphs.icon(glyph, tone))
        badge.setIconSize(QSize(20, 20))
        badge.setFixedSize(40, 40)
        badge.setFocusPolicy(Qt.NoFocus)
        badge.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._badge = badge
        row.addWidget(badge, 0, Qt.AlignVCenter)
        words = QVBoxLayout()
        words.setSpacing(1)
        head = QLabel(title)
        head.setObjectName("startTileTitle")
        line = QLabel(text)
        line.setObjectName("startTileText")
        for label in (head, line):
            label.setWordWrap(True)          # wraps rather than being cut
            label.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.title_label, self.text_label = head, line
        # together in the middle of a tile its row made taller
        words.addStretch(1)
        words.addWidget(head)
        words.addWidget(line)
        words.addStretch(1)
        row.addLayout(words, 1)

    def sizeHint(self):  # noqa: N802 - Qt API
        return self.layout().totalSizeHint().expandedTo(QSize(0, _TILE_MIN_HEIGHT))

    def minimumSizeHint(self):  # noqa: N802 - Qt API
        return self.layout().totalMinimumSize()

    def one_line_width(self) -> int:
        """How wide the tile must be for its title to fit on one line."""
        self.title_label.ensurePolished()           # the stylesheet's font
        left, _, right, _ = _TILE_MARGINS
        title = self.title_label.fontMetrics().horizontalAdvance(self.title_label.text())
        return (left + self._badge.width() + _TILE_GAP + title + right
                + 2 * self.title_label.margin() + 2)   # + the tile's border


class _Card(QFrame):
    """The card: as wide as the page lets it be, up to its maximum width (a
    stretch on either side of it centres it), and tells the page its width."""

    def __init__(self, on_width):
        super().__init__()
        self._on_width = on_width

    def sizeHint(self):  # noqa: N802 - Qt API
        hint = super().sizeHint()
        return QSize(max(hint.width(), self.maximumWidth()), hint.height())

    def resizeEvent(self, event):  # noqa: N802 - Qt API
        super().resizeEvent(event)
        self._on_width(event.size().width())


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
        # a page narrower than the card can be scrolls; it never cuts the card
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._scroll = scroll
        outer.addWidget(scroll)
        page = QWidget()
        page.setObjectName("startBack")
        scroll.setWidget(page)
        # the card in the middle both ways: equal stretches above and below,
        # left and right
        centre = QVBoxLayout(page)
        centre.setContentsMargins(_PAGE_MARGIN, _PAGE_MARGIN, _PAGE_MARGIN, _PAGE_MARGIN)
        self._centre = centre
        centre.addStretch(1)
        # a scroll bar takes its width from the right of the page: as much
        # again on the left keeps the card in the middle of what shows
        scroll.verticalScrollBar().rangeChanged.connect(lambda *_: self._balance_scroll_bar())

        self.card = _Card(self._fit_tiles)
        self.card.setObjectName("startCard")
        self.card.setMaximumWidth(CARD_WIDTH)
        card = QVBoxLayout(self.card)
        card.setContentsMargins(*_CARD_MARGINS)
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
        grid.setSpacing(_TILE_GAP)
        self._grid = grid
        self._columns = 0
        win = window
        self.tiles = {}
        for key, glyph, tone, title, text, slot in (
                ("new", "plus", "green", "New session",
                 "An SSH machine, or a serial port here or over SSH", win.new_session),
                ("open", "bookmark", "blue", "Open session",
                 "Connect the selected saved session, or the first one", self._open_session),
                ("local", "terminal", "teal", "Local terminal",
                 "PowerShell or cmd on this PC", win.open_local_terminal),
                ("server", "server", "amber", "Set up SSH server",
                 "Install OpenSSH on this PC, offline", win.setup_ssh_server)):
            tile = _Tile(glyph, tone, title, text)
            tile.clicked.connect(lambda _=False, s=slot: s())
            self.tiles[key] = tile
        self._place_tiles(2)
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
        across.addWidget(self.card)          # its size hint is its widest
        across.addStretch(1)
        centre.addLayout(across)
        centre.addStretch(1)
        self.refresh()

    @staticmethod
    def _section(text):
        label = QLabel(text)
        label.setObjectName("startSection")
        label.setWordWrap(True)
        return label

    def _place_tiles(self, columns):
        """The Quick start tiles in *columns* columns, in their order."""
        if columns == self._columns:
            return
        self._columns = columns
        grid = self._grid
        for tile in self.tiles.values():
            grid.removeWidget(tile)
        for i, tile in enumerate(self.tiles.values()):
            grid.addWidget(tile, i // columns, i % columns)
        for column in range(2):
            grid.setColumnStretch(column, 1 if column < columns else 0)

    def _fit_tiles(self, card_width):
        """Two columns while every tile's title fits on one line in half the
        card, else one: a narrow card stacks its tiles instead of cutting them."""
        left, _, right, _ = _CARD_MARGINS
        inner = card_width - left - right - 2 * self.card.frameWidth()
        need = max(tile.one_line_width() for tile in self.tiles.values())
        self._place_tiles(2 if inner >= 2 * need + _TILE_GAP else 1)

    def _balance_scroll_bar(self):
        """Half the scroll bar's width moved from the right margin to the left
        (the page as wide as before): the card's middle is the middle of the
        page and the bar together."""
        bar = self._scroll.verticalScrollBar()
        width = bar.sizeHint().width() if bar.maximum() > bar.minimum() else 0
        m = _PAGE_MARGIN
        left, right = m + (width + 1) // 2, max(0, m - width // 2)
        margins = self._centre.contentsMargins()
        if (margins.left(), margins.right()) != (left, right):
            self._centre.setContentsMargins(left, m, right, m)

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
