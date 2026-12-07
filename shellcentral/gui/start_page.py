"""The start page: what the window shows while no session is open.

A centred card: Shell Central's logo and name, four Quick start tiles (New
session, Open session, Local terminal, Set up SSH server), three Getting
started hints, and a footer that says what is saved and which version runs.
File › Start page opens it as a tab of its own while sessions are open.

The card is as wide as the page allows, up to CARD_WIDTH, in the middle of
the page both ways. Its text is never cut: every label wraps, each tile is as
tall as its text needs, and the tiles stand in one column once their titles no
longer fit on one line in two.

It fits the page it is given, without a scroll bar while it can shrink (an
embedding host may give it a short or narrow slot): the richest of three
layouts that fits is shown, chosen again on every resize —

* ``full``: everything above;
* ``compact``: the logo and name over the four tiles, each its icon and title
  (the line under the title becomes the tile's tooltip), four across where
  they fit, else two by two, else one column;
* ``tiles``: the tiles alone, laid out the same way.

Only a page too small even for the tiles scrolls.
"""

from __future__ import annotations

import os

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout,
                               QPushButton, QScrollArea, QSizePolicy, QToolButton,
                               QVBoxLayout, QWidget)

from .. import __version__
from . import glyphs, qtutil, theme

CARD_WIDTH = 600            # the full card at its widest
CARD_WIDE = 880             # the compact card at its widest (four tiles across)
_PAGE_MARGIN = 24           # around the full card
_PAGE_MARGIN_SMALL = 12     # around a compact card
_CARD_MARGINS = (32, 28, 32, 26)
_CARD_MARGINS_SMALL = (16, 14, 16, 14)
_TILE_MARGINS = (14, 10, 12, 10)
_TILE_GAP = 12              # between a tile's icon and its words, and between tiles
_TILE_MIN_HEIGHT = 70
_TILE_MIN_HEIGHT_BRIEF = 60  # a tile with its title only: the icon and its margins

LAYOUTS = ("full", "compact", "tiles")   # the richest first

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
    """See the module's notes. *window*: the MainWindow its tiles drive."""

    def __init__(self, window, store, parent=None):
        super().__init__(parent)
        self.setObjectName("startPage")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._win = window
        self._store = store
        self.layout_name = ""                 # which of LAYOUTS shows (see _fit_page)
        self._fitting = False
        self._ready = False                   # built (events can come before)
        self._sizes = {}                      # (layout, page width) -> need (see _need)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setObjectName("startScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        # a page too small even for the tiles scrolls; it never cuts the card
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

        # the logo and the name (hidden in the "tiles" layout)
        self.header = QWidget()
        self.header.setObjectName("startPart")
        head = QHBoxLayout(self.header)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(12)
        self.logo = QLabel()                 # the theme's tile (see refresh)
        self.logo.setObjectName("startLogo")
        self.logo.setFixedSize(44, 44)
        head.addWidget(self.logo)
        name = QLabel("Shell Central")
        name.setObjectName("startName")
        head.addWidget(name)
        head.addStretch(1)
        card.addWidget(self.header)

        # the tagline and Quick start's heading (the "full" layout only)
        self.intro, intro = _part(top=10)
        self.tagline = QLabel(TAGLINE)
        self.tagline.setObjectName("startTagline")
        self.tagline.setWordWrap(True)
        intro.addWidget(self.tagline)
        intro.addSpacing(22)
        intro.addWidget(self._section("QUICK START"))
        intro.addSpacing(10)
        card.addWidget(self.intro)
        # between the name and the tiles in the "compact" layout
        self._gap = QWidget()
        self._gap.setObjectName("startPart")
        self._gap.setFixedHeight(_TILE_GAP)
        card.addWidget(self._gap)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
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

        # Getting started and the footer (the "full" layout only)
        self.more, more = _part(top=24)
        more.addWidget(self._section("GETTING STARTED"))
        more.addSpacing(8)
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
            more.addLayout(line)
            more.addSpacing(8)
        more.addSpacing(10)
        self.footer = QLabel()
        self.footer.setObjectName("startFooter")
        self.footer.setWordWrap(True)
        more.addWidget(self.footer)
        card.addWidget(self.more)

        across = QHBoxLayout()
        across.addStretch(1)
        across.addWidget(self.card)          # its size hint is its widest
        across.addStretch(1)
        centre.addLayout(across)
        centre.addStretch(1)
        self._use_layout("full")
        self._ready = True
        self.refresh()

    @staticmethod
    def _section(text):
        label = QLabel(text)
        label.setObjectName("startSection")
        label.setWordWrap(True)
        return label

    # ---- which layout fits ------------------------------------------------
    def _use_layout(self, name):
        """Show the parts of layout *name* (see LAYOUTS), with its margins."""
        if name == self.layout_name:
            return
        self.layout_name = name
        full = name == "full"
        self.header.setHidden(name == "tiles")
        self.intro.setHidden(not full)
        self._gap.setHidden(name != "compact")
        self.more.setHidden(not full)
        for tile in self.tiles.values():
            tile.set_brief(not full)
        self.card.setMaximumWidth(CARD_WIDTH if full else CARD_WIDE)
        self.card.layout().setContentsMargins(*(_CARD_MARGINS if full else _CARD_MARGINS_SMALL))
        self._page_margin = _PAGE_MARGIN if full else _PAGE_MARGIN_SMALL
        self._balance_scroll_bar()
        self._columns = 0                    # placed again for this layout
        self.card.layout().invalidate()

    def _card_width(self, page_width):
        """How wide the card is on a page *page_width* wide (no scroll bar)."""
        return max(0, min(self.card.maximumWidth(), page_width - 2 * self._page_margin))

    def _needs(self, page_width):
        """The page height the card needs at *page_width*, in the current
        layout (its tiles placed for that width); None where it cannot be that
        narrow without cutting a title."""
        width = self._card_width(page_width)
        self._fit_tiles(width)
        # every layout in the card measured anew: what was hidden or shown, a
        # label's new text, a theme's new font (the tiles' own rows, the hints')
        for part in (self.header, self.intro, self._gap, self.more):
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
        return height + 2 * self._page_margin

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
        """The Quick start tiles in *columns* columns, in their order."""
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
        """The full card: two columns while every tile's title fits on one line
        in half the card, else one. The compact card: four across or two by
        two with the titles on one line, else two by two with the titles
        wrapped word by word, else one column. Never a title cut."""
        margins = self.card.layout().contentsMargins()
        inner = card_width - margins.left() - margins.right() - 2 * self.card.frameWidth()
        tiles = self.tiles.values()
        line = max(tile.one_line_width() for tile in tiles)
        if self.layout_name in ("", "full"):
            options = ((2, line),)
        else:
            options = ((4, line), (2, line), (2, max(tile.wrapped_width() for tile in tiles)))
        columns = next((n for n, each in options if inner >= n * each + (n - 1) * _TILE_GAP),
                       1)
        self._place_tiles(columns)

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
        self.footer.setText(f"{what}, {state}   ·   Shell Central {__version__}")
        self.tiles["open"].setEnabled(bool(saved))
        self._forget_sizes()             # (another theme: other sizes; a longer footer)
        if self.isVisible():
            self._fit_page()
