"""The start page: what the window shows while no session is open.

At its side the saved sessions (_Side): the pinned ones first, then the others,
each with a dot for its state, its name and its address or port; a click opens
it and its pin moves it up or back. While none is saved, a dashed card there
saves the first one. The side is left out while the Sessions panel is pinned
open, and for a host that hides Shell Central's sessions: the window says so
(MainWindow.start_side_offered).

Beside it, in the middle of the rest, a card: the program's name, four tiles (New
SSH session, New serial session, Local terminal, Set up SSH server) and the
shortcuts as keys, read from the window's actions (MainWindow.shortcut_hints).
The name, the Shortcuts heading and the shortcuts as one block are centred on it.
File › Start page opens the page as a tab of its own while sessions are open.

The card is as wide as there is room, up to CARD_WIDTH. Its text is never cut:
every label wraps, each tile is as tall as its text needs, and the tiles stand in
one column once their titles no longer fit in two, word by word.

The page fits the room it is given, without a scroll bar while it can shrink (an
embedding host may give it a short or narrow slot): the richest of these layouts
that fits is shown, chosen again on every resize —

* ``full``: the sessions, the card with its shortcuts;
* ``side``: the same without the shortcuts (they go first);
* ``keys``: the card with its shortcuts, no sessions (a narrow, tall page);
* ``card``: the card alone, without either;
* ``compact``: the name over the four tiles, each its icon and title (the line
  under the title becomes the tile's tooltip), four across where they fit, else
  two by two, else one column;
* ``tiles``: the tiles alone, laid out the same way.

Only a page too small even for the tiles scrolls. The list of sessions scrolls
by itself when there are more than fit.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QEvent, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout,
                               QPushButton, QScrollArea, QSizePolicy, QToolButton,
                               QVBoxLayout, QWidget)

from . import glyphs, qtutil, shapes, theme

CARD_WIDTH = 660            # the card at its widest
CARD_WIDE = 880             # the compact card at its widest (four tiles across)
SIDE_WIDTH = 250            # the sessions at the side (wider for a host's larger text)
_PAGE_MARGIN = 24           # around the card
_PAGE_MARGIN_SMALL = 12     # around a compact card
_CARD_MARGINS = (20, 18, 20, 18)
_CARD_MARGINS_SMALL = (16, 14, 16, 14)
_TILE_MARGINS = (12, 10, 10, 10)
_TILE_GAP = 10              # between a tile's icon and its words, and between tiles
_TILE_MIN_WIDTH = 170       # a tile with its line of text: narrower, the line is a column
_KEY_GAP = 28               # between the two columns of shortcuts
_TILE_MIN_HEIGHT = 70
_TILE_MIN_HEIGHT_BRIEF = 60  # a tile with its title only: the icon and its margins

# the richest first; each with what it shows: (sessions, shortcuts, name, lines)
_PARTS = {"full": (True, True, True, True), "side": (True, False, True, True),
          "keys": (False, True, True, True), "card": (False, False, True, True),
          "compact": (False, False, True, False), "tiles": (False, False, False, False)}
LAYOUTS = tuple(_PARTS)

_STATE_WORDS = {"ok": "open", "busy": "connecting", "down": "disconnected"}
_STATE_TONES = {"ok": "green", "busy": "amber", "down": "red"}


class _Pin(QToolButton):
    """The pin of a session's row: blue while the session is pinned."""

    def __init__(self, name, pinned, parent):
        super().__init__(parent)
        self.setObjectName("rowIcon")
        self.setIcon(glyphs.icon("pin", "blue" if pinned else "dim"))
        self.setIconSize(QSize(16, 16))
        self.setFixedSize(26, 26)
        self.setAutoRaise(True)
        self.setCheckable(True)
        self.setChecked(pinned)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.setAccessibleName(f"{'Unpin' if pinned else 'Pin'} {name}")
        self.setToolTip("Pinned: click to list it under Other saved" if pinned
                        else "Pin it: listed first")

    def paintEvent(self, event):  # noqa: N802 - Qt API
        c = shapes.colors(self)
        painter = QPainter(self)
        if self.underMouse() or self.hasFocus():
            shapes.box(painter, self.rect(), c["hover"],
                       c["accent_text"] if self.hasFocus() else None, radius=6, width=1.6)
        painter.setOpacity(1.0 if self.isChecked() or self.underMouse() else 0.6)
        self.icon().paint(painter, self.rect().adjusted(5, 5, -5, -5))
        painter.end()


class _SessionRow(QPushButton):
    """A saved session: its state's dot, its name, its address or port under it,
    and its pin. A click, Space or Enter opens it."""

    pin_clicked = Signal(bool)

    def __init__(self, name, where, state, pinned):
        super().__init__()
        self.setObjectName("startSession")
        self.name, self.where, self.state = name, where, state
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_Hover, True)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.setAccessibleName(name)
        self.setAccessibleDescription(self.second_line())
        self.setToolTip(f"{name}\n{self.second_line()}\nClick to open it")
        self.pin = _Pin(name, pinned, self)
        self.pin.clicked.connect(self.pin_clicked)

    def second_line(self) -> str:
        """The address or port, and the state's name while it is open (the dot's
        colour is never the only sign)."""
        word = _STATE_WORDS.get(self.state)
        return " · ".join(part for part in (self.where, word) if part)

    def sizeHint(self):  # noqa: N802 - Qt API
        self.ensurePolished()
        first = QFontMetrics(shapes.semibold(self.font())).height()
        return QSize(120, first + QFontMetrics(shapes.smaller(self.font())).height() + 16)

    minimumSizeHint = sizeHint

    def resizeEvent(self, event):  # noqa: N802 - Qt API
        super().resizeEvent(event)
        self.pin.move(self.width() - self.pin.width() - 6, (self.height() - self.pin.height()) // 2)

    def keyPressEvent(self, event):  # noqa: N802 - Qt API
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.isAutoRepeat():
            self.click()
            return
        super().keyPressEvent(event)

    def paintEvent(self, event):  # noqa: N802 - Qt API
        c = shapes.colors(self)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        fill = c["sel"] if self.isDown() else c["hover"] if self.underMouse() else c["raised"]
        shapes.box(painter, self.rect(), fill,
                   c["accent_text"] if self.hasFocus() or self.underMouse() else c["border"],
                   radius=8, width=1.8 if self.hasFocus() else 1.0)
        painter.setPen(Qt.NoPen)
        tone = _STATE_TONES.get(self.state)
        painter.setBrush(QColor(glyphs.tone_color(tone) if tone else c["frame"]))
        painter.drawEllipse(QRect(11, self.height() // 2 - 4, 9, 9))
        left, room = 30, self.pin.x() - 34
        top = 8
        for font, text, color in ((shapes.semibold(self.font()), self.name, c["text"]),
                                  (shapes.smaller(self.font()), self.second_line(), c["dim"])):
            metrics = QFontMetrics(font)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(QRect(left, top, room, metrics.height()),
                             Qt.AlignVCenter | Qt.AlignLeft,
                             metrics.elidedText(text, Qt.ElideRight, room))
            top += metrics.height()
        painter.end()


class _Empty(QFrame):
    """The dashed card while nothing is saved, with the button that changes it."""

    def __init__(self, on_save):
        super().__init__()
        self.setObjectName("startEmpty")
        column = QVBoxLayout(self)
        column.setContentsMargins(14, 14, 14, 14)
        column.setSpacing(4)
        mark = QLabel()
        mark.setObjectName("startEmptyIcon")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedHeight(22)
        self._mark = mark
        column.addWidget(mark)
        self.title = QLabel("No sessions yet")
        self.title.setObjectName("startEmptyTitle")
        font = self.title.font()
        font.setBold(True)                   # (a host's own look; else the stylesheet's)
        self.title.setFont(font)
        self.text = QLabel("Save a host or a COM port once, then open it here with one click.")
        self.text.setObjectName("startEmptyText")
        for label in (self.title, self.text):
            label.setAlignment(Qt.AlignHCenter)
            label.setWordWrap(True)
            column.addWidget(label)
        column.addSpacing(6)
        self.button = QPushButton("Save your first session")
        self.button.setProperty("role", "ok")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setToolTip("Name it and save it; nothing connects yet")
        self.button.clicked.connect(lambda: on_save())
        column.addWidget(self.button)

    def paintEvent(self, event):  # noqa: N802 - Qt API
        c = shapes.colors(self)
        painter = QPainter(self)
        shapes.box(painter, self.rect(), c["sel"], c["accent_text"], radius=10, width=2,
                   dashed=True)
        at = self._mark.geometry()
        glyphs.icon("plus", "accent").paint(
            painter, QRect(at.center().x() - 10, at.center().y() - 10, 21, 21))
        painter.end()


class _Side(QFrame):
    """The saved sessions down the page's left side (see the module's notes)."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.setObjectName("startSide")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._win = window
        self._shown = None                   # what the rows were made from
        self._covered = False                # (see set_covered)
        self._rows, self._captions = [], []
        column = QVBoxLayout(self)
        column.setContentsMargins(10, 10, 10, 10)
        column.setSpacing(4)
        self.title = QLabel("Sessions")
        self.title.setObjectName("startSideTitle")
        font = self.title.font()
        font.setBold(True)
        self.title.setFont(font)
        column.addWidget(self.title)
        self.empty = _Empty(lambda: window.new_session(connect=False))
        column.addWidget(self.empty)
        self._scroll = QScrollArea()
        self._scroll.setObjectName("startSideScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setFocusPolicy(Qt.NoFocus)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        holder = QWidget()
        holder.setObjectName("startSideList")
        self._list = QVBoxLayout(holder)
        self._list.setContentsMargins(0, 0, 0, 0)
        self._list.setSpacing(5)
        self._list.addStretch(1)
        self._scroll.setWidget(holder)
        self._scroll.viewport().setAutoFillBackground(False)
        holder.setAutoFillBackground(False)
        column.addWidget(self._scroll, 1)
        column.addStretch(0)

    def set_covered(self, covered: bool) -> None:
        """Empty while the Sessions panel floats over it, which lists the same
        (its edge would stick out from under the panel); the card stays put."""
        if covered != self._covered:
            self._covered = covered
            self._show_parts()

    def _show_parts(self):
        saved = bool(self._rows)
        self.title.setHidden(self._covered)
        self.empty.setHidden(saved or self._covered)
        self._scroll.setHidden(not saved or self._covered)

    # ---- what it lists ----
    def rows(self):
        """The sessions' rows, from the top."""
        return list(self._rows)

    def row(self, name):
        return next((row for row in self._rows if row.name == name), None)

    def captions(self):
        """The headings, from the top."""
        return [label.text() for label in self._captions]

    def captions_shown(self):
        return list(self._captions)

    def refresh(self) -> None:
        """List *window*'s saved sessions; nothing happens while they are as before."""
        sessions = self._win.start_sessions()
        if sessions == self._shown:
            return
        self._shown = sessions
        focused = next(((row.name, row.pin.hasFocus()) for row in self._rows
                        if row.hasFocus() or row.pin.hasFocus()), None)
        for old in self._captions + self._rows:
            self._list.removeWidget(old)
            old.hide()                       # (a click may still be running in it)
            old.deleteLater()
        self._rows, self._captions = [], []
        pinned = [s for s in sessions if s[3]]
        others = [s for s in sessions if not s[3]]
        for caption, group in (("Pinned", pinned),
                               ("Other saved" if pinned else "Saved", others)):
            if not group:
                continue
            label = QLabel(caption)
            label.setObjectName("startCaption")
            label.setContentsMargins(6, 4 if self._captions else 0, 0, 0)
            font = label.font()
            font.setBold(True)
            label.setFont(font)
            self._add(label)
            self._captions.append(label)
            for name, where, state, is_pinned in group:
                row = _SessionRow(name, where, state, is_pinned)
                row.clicked.connect(lambda _=False, n=name: self._win.open_session_named(n))
                row.pin_clicked.connect(
                    lambda on, n=name: self._win.set_session_pinned(n, on))
                row.installEventFilter(self)
                row.pin.installEventFilter(self)
                self._add(row)
                self._rows.append(row)
        self._show_parts()
        if focused is not None:              # the keyboard stays with its session
            row = self.row(focused[0])
            if row is not None:
                (row.pin if focused[1] else row).setFocus()

    def _add(self, widget):
        self._list.insertWidget(self._list.count() - 1, widget)

    def eventFilter(self, watched, event):  # noqa: N802 - Qt API
        if event.type() == QEvent.FocusIn:
            row = watched if isinstance(watched, _SessionRow) else watched.parentWidget()
            self._scroll.ensureWidgetVisible(row, 0, 6)
        return super().eventFilter(watched, event)

    # ---- its size ----
    def wanted_width(self) -> int:
        return max(theme.room(SIDE_WIDTH), self.empty.button.sizeHint().width() + 50
                   if not self._rows else 0)

    def needed_height(self) -> int:
        """The least height it is of use in: the whole dashed card, or the first
        heading with two rows (the others scroll)."""
        self.title.ensurePolished()
        head = 20 + self.title.sizeHint().height() + 4
        if not self._rows:
            return head + self.empty.heightForWidth(self.wanted_width() - 20)
        self._captions[0].ensurePolished()
        rows = min(2, len(self._rows))
        return (head + self._captions[0].sizeHint().height()
                + rows * (self._rows[0].sizeHint().height() + 5))

    def paintEvent(self, event):  # noqa: N802 - Qt API
        super().paintEvent(event)
        painter = QPainter(self)
        painter.fillRect(QRect(self.width() - 1, 0, 1, self.height()),
                         QColor(shapes.colors(self)["border"]))
        painter.end()


class _Key(QLabel):
    """A shortcut as a key of the keyboard: its name in a box with a firmer
    lower edge."""

    def __init__(self, keys):
        super().__init__(keys)
        self.setObjectName("startKey")
        self.setAlignment(Qt.AlignCenter)
        self.setContentsMargins(8, 2, 8, 4)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        font = self.font()
        font.setBold(True)
        self.setFont(font)

    def paintEvent(self, event):  # noqa: N802 - Qt API
        c = shapes.colors(self)
        painter = QPainter(self)
        shapes.box(painter, self.rect(), c["accent_text"], radius=5)
        shapes.box(painter, self.rect().adjusted(1, 1, -1, -2), c["sel"], radius=4)
        painter.end()
        super().paintEvent(event)


class _Tile(QPushButton):
    """A Quick start tile: an icon in a tinted square, a title, a line under it
    (in a brief tile, the title only: the line is its tooltip).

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
        self._min_height = _TILE_MIN_HEIGHT
        self.setMinimumHeight(self._min_height)
        self.setAccessibleName(title)
        self.setAccessibleDescription(text)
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
        font = head.font()
        font.setBold(True)                   # (a host's own look; else the stylesheet's)
        head.setFont(font)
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

    def set_brief(self, brief: bool) -> None:
        """The title only (the line under it is the tooltip still), or both."""
        self.text_label.setHidden(brief)
        self._min_height = _TILE_MIN_HEIGHT_BRIEF if brief else _TILE_MIN_HEIGHT
        self.setMinimumHeight(self._min_height)
        self.updateGeometry()

    def sizeHint(self):  # noqa: N802 - Qt API
        return self.layout().totalSizeHint().expandedTo(QSize(0, self._min_height))

    def minimumSizeHint(self):  # noqa: N802 - Qt API
        return self.layout().totalMinimumSize()

    def one_line_width(self) -> int:
        """How wide the tile must be for its title to fit on one line."""
        self.title_label.ensurePolished()           # the stylesheet's font
        left, _, right, _ = _TILE_MARGINS
        title = self.title_label.fontMetrics().horizontalAdvance(self.title_label.text())
        return (left + self._badge.width() + _TILE_GAP + title + right
                + 2 * self.title_label.margin() + 2)   # + the tile's border

    def wrapped_width(self) -> int:
        """How wide the tile must be for its title to wrap word by word."""
        self.title_label.ensurePolished()
        metrics = self.title_label.fontMetrics()
        left, _, right, _ = _TILE_MARGINS
        word = max(metrics.horizontalAdvance(w) for w in self.title_label.text().split())
        return (left + self._badge.width() + _TILE_GAP + word + right
                + 2 * self.title_label.margin() + 2)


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


def _part(top=0):
    """A part of the card that shows or hides as one, with the space above it."""
    widget = QWidget()
    widget.setObjectName("startPart")        # (the card's background shows through)
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, top, 0, 0)
    layout.setSpacing(0)
    return widget, layout


class StartPage(QWidget):
    """See the module's notes. *window*: the MainWindow it drives."""

    def __init__(self, window, parent=None):
        super().__init__(parent)
        self.setObjectName("startPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._win = window
        self.layout_name = ""                 # which of LAYOUTS shows (see _fit_page)
        self._fitting = False
        self._ready = False                   # built (events can come before)
        self._sizes = {}                      # (layout, page width) -> need (see _need)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.side = _Side(window)
        outer.addWidget(self.side)
        scroll = QScrollArea()
        scroll.setObjectName("startScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        # a page too small even for the tiles scrolls; it never cuts the card
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._scroll = scroll
        outer.addWidget(scroll, 1)
        page = QWidget()
        page.setObjectName("startBack")
        scroll.setWidget(page)
        # the card in the middle both ways: equal stretches above and below,
        # left and right
        centre = QVBoxLayout(page)
        centre.setContentsMargins(_PAGE_MARGIN, _PAGE_MARGIN, _PAGE_MARGIN, _PAGE_MARGIN)
        self._centre = centre
        self._page_margin = _PAGE_MARGIN
        centre.addStretch(1)
        # a scroll bar takes its width from the right of the page: as much
        # again on the left keeps the card in the middle of what shows
        scroll.verticalScrollBar().rangeChanged.connect(lambda *_: self._balance_scroll_bar())

        self.card = _Card(self._card_resized)
        self.card.setObjectName("startCard")
        self.card.setMaximumWidth(CARD_WIDTH)
        card = QVBoxLayout(self.card)
        card.setContentsMargins(*_CARD_MARGINS)
        card.setSpacing(0)

        # the name (hidden in the "tiles" layout)
        self.header, head = _part()
        name = QLabel("Shell Central")
        name.setObjectName("startName")
        name.setAlignment(Qt.AlignCenter)
        name.setWordWrap(True)
        font = name.font()
        font.setBold(True)                   # (a host's own look; else the stylesheet's)
        font.setPointSizeF(14)
        name.setFont(font)
        head.addWidget(name)
        head.addSpacing(_TILE_GAP)
        card.addWidget(self.header)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(_TILE_GAP)
        self._grid = grid
        self._columns = 0
        win = window
        self.tiles = {}
        for key, glyph, tone, title, text, slot in (
                ("ssh", "server", "green", "New SSH session", "Host, user, password or key",
                 lambda: win.new_session(prefer_type="ssh")),
                ("serial", "plug", "amber", "New serial session", "A COM port, here or over SSH",
                 lambda: win.new_session(prefer_type="serial")),
                ("local", "monitor", "blue", "Local terminal",
                 "PowerShell or CMD" if os.name == "nt" else "A shell on this computer",
                 lambda: win.open_local_terminal()),
                ("server", "server", "teal", "Set up SSH server", "On this PC or a remote one",
                 lambda: win.setup_ssh_server())):
            tile = _Tile(glyph, tone, title, text)
            tile.clicked.connect(lambda _=False, s=slot: s())
            self.tiles[key] = tile
        self._place_tiles(2)
        card.addLayout(grid)

        # the shortcuts, as keys
        self.keys, keys = _part(top=14)
        caption = QLabel("Shortcuts")
        caption.setObjectName("startCaption")
        caption.setAlignment(Qt.AlignCenter)
        font = caption.font()
        font.setBold(True)
        caption.setFont(font)
        keys.addWidget(caption)
        keys.addSpacing(6)
        # one block as wide as its words, in the middle (see _fit_keys)
        block = self._key_block = QWidget()
        block.setObjectName("startPart")
        self._key_grid = QGridLayout(block)
        self._key_grid.setContentsMargins(0, 0, 0, 0)
        self._key_grid.setHorizontalSpacing(_KEY_GAP)
        self._key_grid.setVerticalSpacing(7)
        middle = QHBoxLayout()
        middle.setContentsMargins(0, 0, 0, 0)
        middle.addStretch(1)
        middle.addWidget(block)
        middle.addStretch(1)
        keys.addLayout(middle)
        self._hints = []
        self._key_cells = []
        card.addWidget(self.keys)

        across = QHBoxLayout()
        across.addStretch(1)
        across.addWidget(self.card)          # its size hint is its widest
        across.addStretch(1)
        centre.addLayout(across)
        centre.addStretch(1)
        self._use_layout("full")
        self._ready = True
        self.refresh()

    def shown_keys(self) -> list:
        """The shortcuts listed: [(keys, what they do)]."""
        return list(self._hints)

    def _fill_keys(self):
        """The shortcuts as the window has them."""
        hints = self._win.shortcut_hints()
        if hints == self._hints:
            return
        self._hints = hints
        grid = self._key_grid
        self._key_cells = []
        while grid.count():
            old = grid.takeAt(0).widget()
            old.hide()
            old.deleteLater()
        for i, (keys, text) in enumerate(hints):
            cell = QWidget()
            cell.setObjectName("startPart")
            line = QHBoxLayout(cell)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(8)
            key = _Key(keys)
            line.addWidget(key, 0, Qt.AlignVCenter)
            words = QLabel(text)
            words.setObjectName("startKeyText")
            words.setWordWrap(True)
            line.addWidget(words, 1)
            grid.addWidget(cell, i // 2, i % 2)
            self._key_cells.append((cell, key, words))

    def _fit_keys(self, room):
        """The shortcuts' two columns as wide as their longest line; where that is
        more than *room*, their words wrap, the one with more to give first."""
        wide, least = [0, 0], [0, 0]
        for i, (_cell, key, words) in enumerate(self._key_cells):
            for label in (key, words):
                label.ensurePolished()           # the stylesheet's font
            before = key.sizeHint().width() + 8 + 1
            advance = words.fontMetrics().horizontalAdvance
            wide[i % 2] = max(wide[i % 2], before + advance(words.text()))
            least[i % 2] = max(least[i % 2], before + max(map(advance, words.text().split())))
        over = sum(wide) + _KEY_GAP - room
        for at in sorted((0, 1), key=lambda n: least[n] - wide[n]):
            less = max(0, min(over, wide[at] - least[at]))
            wide[at] -= less
            over -= less                     # (still some: too narrow for the shortcuts)
        for i, (cell, _key, _words) in enumerate(self._key_cells):
            cell.setFixedWidth(max(1, wide[i % 2]))
        self._key_block.setFixedWidth(max(1, sum(wide) + _KEY_GAP))

    # ---- which layout fits ------------------------------------------------
    def _use_layout(self, name):
        """Show the parts of layout *name* (see LAYOUTS), with its margins."""
        if name == self.layout_name:
            return
        self.layout_name = name
        side, keys, header, lines = _PARTS[name]
        self.side.setHidden(not side)
        self.header.setHidden(not header)
        self.keys.setHidden(not keys)
        for tile in self.tiles.values():
            tile.set_brief(not lines)
        self.card.setMaximumWidth(CARD_WIDTH if lines else CARD_WIDE)
        self.card.layout().setContentsMargins(*(_CARD_MARGINS if lines else _CARD_MARGINS_SMALL))
        self._page_margin = _PAGE_MARGIN if lines else _PAGE_MARGIN_SMALL
        self._balance_scroll_bar()
        self._columns = 0                    # placed again for this layout
        self.card.layout().invalidate()

    def _beside_side(self, page_width):
        """The width left for the card on a page *page_width* wide."""
        if not _PARTS[self.layout_name][0]:
            return page_width
        return page_width - self.side.width()

    def _card_width(self, page_width):
        """How wide the card is on a page *page_width* wide (no scroll bar)."""
        return max(0, min(self.card.maximumWidth(),
                          self._beside_side(page_width) - 2 * self._page_margin))

    def _needs(self, page_width):
        """The page height the card needs at *page_width*, in the current
        layout (its tiles placed for that width); None where it cannot be that
        narrow without cutting a title, or where the sessions at the side would
        leave the card less than two tiles across (or may not show at all)."""
        beside = _PARTS[self.layout_name][0]
        if beside and not self._win.start_side_offered():
            return None
        width = self._card_width(page_width)
        self._fit_tiles(width)
        if beside and self._columns < 2:
            return None
        # every layout in the card measured anew: what was hidden or shown, a
        # label's new text, a theme's new font (the tiles' own rows, the hints')
        for part in (self.header, self.keys):
            part.updateGeometry()
        for inner in self.card.findChildren(QLayout):
            inner.invalidate()
        layout = self.card.layout()
        layout.invalidate()
        if width < layout.totalMinimumSize().width():
            return None
        # (the card's frame is in its contents margins: counted in these)
        height = layout.totalHeightForWidth(width) if layout.hasHeightForWidth() \
            else layout.totalSizeHint().height()
        height += 2 * self._page_margin
        return max(height, self.side.needed_height()) if beside else height

    def _need(self, name, page_width):
        """_needs for layout *name*, remembered per width: the sizes change only
        with the text or the theme (see _forget_sizes), and measuring another
        layout shows and hides parts of the card."""
        key = (name, page_width)
        if key not in self._sizes:
            if len(self._sizes) > 512:
                self._sizes.clear()
            self._use_layout(name)
            self._sizes[key] = self._needs(page_width)
        return self._sizes[key]

    def _forget_sizes(self):
        self._sizes.clear()

    def _fit_page(self):
        """The richest layout whose card fits the page without a scroll bar;
        where none does, the tiles alone (and the page scrolls)."""
        if not getattr(self, "_ready", False) or self._fitting:
            return
        self._fitting = True
        try:
            width, height = self.width(), self.height()
            chosen = LAYOUTS[-1]
            for name in LAYOUTS:
                need = self._need(name, width)
                if need is not None and need <= height:
                    chosen = name
                    break
            self._use_layout(chosen)
            self._fit_tiles(self._card_width(width))
        finally:
            self._fitting = False

    def resizeEvent(self, event):  # noqa: N802 - Qt API
        self._fit_page()
        super().resizeEvent(event)

    def showEvent(self, event):  # noqa: N802 - Qt API
        self._forget_sizes()             # (a theme may have changed meanwhile)
        self._fit_page()
        super().showEvent(event)

    def changeEvent(self, event):  # noqa: N802 - Qt API
        super().changeEvent(event)
        if event.type() in (QEvent.StyleChange, QEvent.FontChange):
            # a theme's fonts: other sizes, once its children have them too
            # (forgotten again then: a refresh may have measured in between)
            self._forget_sizes()
            qtutil.single_shot(0, self, self._refit)

    def _refit(self):
        self._forget_sizes()
        self._fit_page()

    # ---- the tiles ----------------------------------------------------------
    def _place_tiles(self, columns):
        """The tiles in *columns* columns, in their order."""
        if columns == self._columns:
            return
        self._columns = columns
        grid = self._grid
        for tile in self.tiles.values():
            grid.removeWidget(tile)
        for i, tile in enumerate(self.tiles.values()):
            grid.addWidget(tile, i // columns, i % columns)
        for column in range(4):
            grid.setColumnStretch(column, 1 if column < columns else 0)

    def _card_resized(self, card_width):
        if not self._fitting:            # (while a layout is chosen: widths between)
            self._fit_tiles(card_width)

    def _fit_tiles(self, card_width):
        """The card with its lines of text: two columns while the titles fit in
        half the card, word by word, else one. Without them: four across or two
        by two with the titles on one line, else two by two with the titles
        wrapped, else one column. Never a title cut."""
        margins = self.card.layout().contentsMargins()
        inner = card_width - margins.left() - margins.right() - 2 * self.card.frameWidth()
        tiles = self.tiles.values()
        wrapped = max(tile.wrapped_width() for tile in tiles)
        if self.layout_name not in _PARTS or _PARTS[self.layout_name][3]:
            options = ((2, max(wrapped, _TILE_MIN_WIDTH)),)
        else:
            line = max(tile.one_line_width() for tile in tiles)
            options = ((4, line), (2, line), (2, wrapped))
        columns = next((n for n, each in options if inner >= n * each + (n - 1) * _TILE_GAP),
                       1)
        self._place_tiles(columns)
        self._fit_keys(inner)

    def _balance_scroll_bar(self):
        """Half the scroll bar's width moved from the right margin to the left
        (the page as wide as before): the card's middle is the middle of the
        page and the bar together."""
        bar = self._scroll.verticalScrollBar()
        width = bar.sizeHint().width() if bar.maximum() > bar.minimum() else 0
        m = self._page_margin
        left, right = m + (width + 1) // 2, max(0, m - width // 2)
        margins = self._centre.contentsMargins()
        if (margins.left(), margins.top(), margins.right()) != (left, m, right):
            self._centre.setContentsMargins(left, m, right, m)

    def refresh(self):
        """Bring the sessions at the side and the shortcuts up to date, and the
        layout with them."""
        self.side.refresh()
        self.side.set_covered(self._win.sessions_float())
        self.side.setFixedWidth(self.side.wanted_width())
        self._fill_keys()
        self._forget_sizes()             # (another theme: other sizes; other sessions)
        if self.isVisible():
            self._fit_page()
