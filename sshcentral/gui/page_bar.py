"""A session's pages, down the left edge of its tab.

Each session tab shows its pages (an SSH session's Terminal, SFTP, Logs and any
more File transfer pages; a serial or local terminal's Terminal) in this bar
instead of a row of tabs across the top: the session's icon and name at the
head, one button per page, and Split and More at the foot.

For a session with several pages it mirrors the session's QTabWidget, which
stays the pages' container and the source of truth (the current page, their
order, names and icons); that widget's own tab bar is hidden. A session with
one page gives the page's name, glyph and tone instead.

Standard layout: an icon with the page's name under it. Compact (View ›
Layout): icons only, names in tooltips, a narrower bar. When the bar is taller
than the room it has, its page list scrolls, so it never sets the window's
minimum height.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QFrame, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QTabWidget, QToolButton, QVBoxLayout, QWidget)

from . import glyphs
from .flowlayout import ToolbarFlowLayout

STANDARD_WIDTH = 68
COMPACT_WIDTH = 40
ROW_HEIGHT = 40             # a page's own row of buttons, over the page (one line of them)
COMPACT_ROW_HEIGHT = 32


# ---- a page's own row of buttons ----
def _row_margins(compact: bool):
    button = 24 if compact else 28
    pad = ((COMPACT_ROW_HEIGHT if compact else ROW_HEIGHT) - button) // 2
    return 8, pad, 8, pad


def page_row():
    """(row, layout): the row of buttons over a page.

    When the row does not fit (a split view's pane) its buttons show their
    icons alone, the label in the tooltip; only if those do not fit either do
    whole groups (between separators) wrap onto more lines, as even as they
    can be (flowlayout.ToolbarFlowLayout). Items after ``addStretch()`` (the
    page's status) stay at the right end of their line."""
    row = QWidget()
    row.setObjectName("pageRow")
    row.setAttribute(Qt.WA_StyledBackground, True)
    # it wraps rather than set the window's minimum width (an explicit minimum
    # wins over the layout's, which is its widest item: a long status)
    row.setMinimumWidth(80)
    layout = ToolbarFlowLayout(row, hspacing=5, vspacing=4)
    layout.setContentsMargins(*_row_margins(False))
    return row, layout


def row_button(text, glyph=None, tone="dim", tip=None, role=None, keep_text=False):
    """A button for a page's row: its icon and text in the Standard layout,
    the icon alone in Compact (unless *keep_text*)."""
    button = QPushButton(text)
    button.setObjectName("rowButton")
    button.setProperty("label", text)
    button.setProperty("keepText", bool(keep_text or not glyph))
    if role:
        button.setProperty("role", role)
    if glyph:
        button.setIcon(glyphs.icon(glyph, tone))
    button.setToolTip(tip or text)
    button.setFocusPolicy(Qt.NoFocus)
    button.setCursor(Qt.PointingHandCursor)
    button.setFixedHeight(28)
    return button


def quick_button(text, tip):
    """A Quick command's button (it always shows its text)."""
    button = QPushButton(text)
    button.setObjectName("quickCmd")
    button.setProperty("keepText", True)
    button.setToolTip(tip)
    button.setFocusPolicy(Qt.NoFocus)
    button.setCursor(Qt.PointingHandCursor)
    button.setFixedHeight(28)
    return button


def row_label(text):
    label = QLabel(text)
    label.setObjectName("rowLabel")
    return label


def row_separator():
    """A line between two groups of a row's buttons (a group wraps whole)."""
    line = QFrame()
    line.setObjectName("rowSep")
    line.setProperty("toolbarBreak", True)
    line.setFixedSize(1, 18)
    return line


def set_row_compact(row, compact: bool) -> None:
    """Compact: a slimmer row, its buttons' icons alone (text in the tooltip)."""
    layout = row.layout()
    if isinstance(layout, ToolbarFlowLayout):
        layout.show_labels()      # the labels it took away first: they are set here
        layout.setContentsMargins(*_row_margins(compact))
    for button in row.findChildren(QPushButton):
        if button.objectName() in ("rowButton", "quickCmd"):
            button.setFixedHeight(24 if compact else 28)
        if button.property("keepText") or button.property("label") is None:
            continue
        button.setText("" if compact else button.property("label"))
    row.setProperty("compact", "true" if compact else "false")
    row.style().unpolish(row)
    row.style().polish(row)

# A session's file page (local | remote, push and pull). It was called
# "SFTP" (the protocol): that name, and "SFTP 2" for another one, still find it.
FILES_PAGE = "File transfer"
_OLD_FILES_PAGE = "SFTP"


def page_name(name: str) -> str:
    """*name* as the pages are called now: "SFTP" is "File transfer", "SFTP 2"
    is "File transfer 2"; any other name as it is."""
    if name == _OLD_FILES_PAGE or (name or "").startswith(_OLD_FILES_PAGE + " "):
        return FILES_PAGE + name[len(_OLD_FILES_PAGE):]
    return name


# a page's glyph and colour tone, by its name ("File transfer 2" is one too)
PAGE_LOOKS = {"Terminal": ("terminal", "teal"), FILES_PAGE: ("folder", "blue"),
              "Logs": ("logs", "amber")}


def _two_lines(label: str, metrics, width: int) -> str:
    """*label* as a page button shows it under its icon: on one line, or, when
    that is wider than *width*, its words on two lines as even as can be."""
    words = label.split()
    if len(words) < 2 or metrics.horizontalAdvance(label) <= width:
        return label
    cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    top, bottom = min(cuts, key=lambda pair: max(metrics.horizontalAdvance(pair[0]),
                                                metrics.horizontalAdvance(pair[1])))
    return top + "\n" + bottom


def page_look(name: str):
    """(glyph, tone) of the page called *name*."""
    name = page_name(name)
    for key, look in PAGE_LOOKS.items():
        if name == key or name.startswith(key + " "):
            return look
    return ("file", "dim")


class PageTabs(QTabWidget):
    """A session's pages: a QTabWidget whose own tab bar is hidden (its page
    bar shows the pages), and which says when a page comes or goes."""

    pages_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sessionPages")
        self.setDocumentMode(True)
        self.tabBar().hide()

    def tabInserted(self, index):  # noqa: N802 - Qt API
        super().tabInserted(index)
        self.pages_changed.emit()

    def tabRemoved(self, index):  # noqa: N802 - Qt API
        super().tabRemoved(index)
        self.pages_changed.emit()


class PageButton(QToolButton):
    """One page in the bar: checkable, with a stripe in the page's colour on
    its left edge while it is the open one."""

    context_menu = Signal(object)        # global QPoint

    def __init__(self, index: int, tone: str = "accent", parent=None):
        super().__init__(parent)
        self.setObjectName("pageButton")
        self.index = index
        self.tone = tone
        self.setCheckable(True)
        self.setAutoExclusive(False)
        self.setFocusPolicy(Qt.TabFocus)
        self.setCursor(Qt.PointingHandCursor)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: self.context_menu.emit(self.mapToGlobal(pos)))
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def paintEvent(self, event):  # noqa: N802 - Qt API
        super().paintEvent(event)
        if not self.isChecked():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(glyphs.tone_color(self.tone)))
        margin = 8 if self.height() > 36 else 7
        painter.drawRoundedRect(QRectF(0, margin, 3, self.height() - 2 * margin), 1.5, 1.5)
        painter.end()


class PageBar(QFrame):
    """The page bar of one session tab (see the module's notes).

    *tabs*: the session's QTabWidget, mirrored (:meth:`refresh` re-reads it;
    the bar follows its current page by itself). Or *page*: ``(name, glyph,
    tone)`` of a session's only page."""

    page_context_menu = Signal(int, object)  # tab index, global QPoint
    page_middle_clicked = Signal(int)
    split_clicked = Signal()
    more_clicked = Signal(object)             # global QPoint under the button

    def __init__(self, tabs=None, page=None, parent=None):
        super().__init__(parent)
        self.setObjectName("pageBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Expanding)
        self._tabs = tabs
        self._page = page
        self._compact = False
        self._buttons = []
        self._pending = False
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 6, 0, 6)
        column.setSpacing(2)

        # the head: the session's icon (with its state dot) and its name
        self.head_icon = QToolButton()
        self.head_icon.setObjectName("pageBarIcon")
        self.head_icon.setFocusPolicy(Qt.NoFocus)
        self.head_icon.setAutoRaise(True)
        self.head_icon.setIconSize(QSize(20, 20))
        column.addWidget(self.head_icon, 0, Qt.AlignHCenter)
        self.head_name = QLabel()
        self.head_name.setObjectName("pageBarName")
        self.head_name.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.head_name.setWordWrap(True)
        column.addWidget(self.head_name)
        rule = QFrame()
        rule.setObjectName("pageBarRule")
        rule.setFixedHeight(1)
        column.addSpacing(3)
        column.addWidget(rule)
        column.addSpacing(3)

        self._scroll = QScrollArea()
        self._scroll.setObjectName("pageBarScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self._scroll.setMinimumHeight(40)
        holder = QWidget()
        holder.setObjectName("pageBarList")
        self._list = QVBoxLayout(holder)
        self._list.setContentsMargins(0, 0, 0, 0)
        self._list.setSpacing(2)
        self._list.addStretch(1)
        self._scroll.setWidget(holder)
        column.addWidget(self._scroll, 1)

        self.split_button = self._foot_button("Split", "split", "blue",
                                              "Split / unsplit: every open session side by side")
        self.split_button.clicked.connect(self.split_clicked)
        self.more_button = self._foot_button("More", "more", "dim", "More for this tab")
        self.more_button.clicked.connect(
            lambda: self.more_clicked.emit(self.more_button.mapToGlobal(
                QPoint(self.more_button.width(), 0))))
        column.addWidget(self.split_button, 0, Qt.AlignHCenter)
        column.addWidget(self.more_button, 0, Qt.AlignHCenter)

        self._name = ""
        if tabs is not None:
            tabs.currentChanged.connect(self._sync_current)
            changed = getattr(tabs, "pages_changed", None)
            if changed is not None:
                changed.connect(self.refresh)
        self.set_compact(False)
        self.refresh()

    # ---- what it shows ----
    def set_session(self, icon, name: str) -> None:
        """The session's icon (a QIcon) and name at the head of the bar."""
        self._name = name or ""
        self.head_icon.setIcon(icon)
        self.head_icon.setToolTip(self._name)
        self.head_name.setText(self._name)
        self.head_name.setToolTip(self._name)

    def set_compact(self, compact: bool) -> None:
        self._compact = bool(compact)
        self.setProperty("compact", "true" if self._compact else "false")
        self.setFixedWidth(COMPACT_WIDTH if self._compact else STANDARD_WIDTH)
        self.head_name.setVisible(not self._compact)
        for button in self._buttons + [self.split_button, self.more_button]:
            self._style_button(button)
        self.style().unpolish(self)
        self.style().polish(self)

    def is_compact(self) -> bool:
        return self._compact

    def buttons(self):
        """The page buttons, in the pages' order."""
        return list(self._buttons)

    def button_for(self, index: int):
        for button in self._buttons:
            if button.index == index:
                return button
        return None

    # ---- keeping up with the pages ----
    def schedule_refresh(self) -> None:
        if not self._pending:
            self._pending = True
            from . import qtutil
            qtutil.single_shot(0, self, self.refresh)    # (not once it is deleted)

    def refresh(self) -> None:
        self._pending = False
        for button in self._buttons:
            self._list.removeWidget(button)
            button.hide()                # (gone now, deleted when the loop runs)
            button.deleteLater()
        self._buttons = []
        if self._tabs is not None:
            pages = [(i, self._tabs.tabText(i)) for i in range(self._tabs.count())
                     if self._tabs.isTabVisible(i)]
        elif self._page is not None:
            pages = [(0, self._page[0])]
        else:
            pages = []
        for at, (index, text) in enumerate(pages):
            if self._tabs is None:
                glyph, tone = self._page[1], self._page[2]
            else:
                glyph, tone = page_look(text)
            button = PageButton(index, tone)
            button.setIcon(glyphs.icon(glyph, tone))
            button.setProperty("label", text)
            button.setToolTip(text)
            button.setAccessibleName(text)
            self._style_button(button)
            button.clicked.connect(lambda _=False, i=index: self._open(i))
            button.context_menu.connect(lambda pos, i=index: self.page_context_menu.emit(i, pos))
            button.installEventFilter(self)
            self._list.insertWidget(at, button, 0, Qt.AlignHCenter)
            self._buttons.append(button)
        self._sync_current(self._tabs.currentIndex() if self._tabs is not None else 0)

    def _open(self, index: int) -> None:
        if self._tabs is not None and self._tabs.currentIndex() != index:
            self._tabs.setCurrentIndex(index)
        else:
            self._sync_current(index)

    def _sync_current(self, index: int) -> None:
        for button in self._buttons:
            on = button.index == index
            if button.isChecked() != on:
                button.setChecked(on)
        current = self.button_for(index)
        if current is not None:
            self._scroll.ensureWidgetVisible(current, 0, 4)

    def eventFilter(self, watched, event):  # noqa: N802 - Qt API
        if (isinstance(watched, PageButton) and event.type() == QEvent.MouseButtonRelease
                and event.button() == Qt.MiddleButton):
            self.page_middle_clicked.emit(watched.index)
            return True
        return super().eventFilter(watched, event)

    # ---- look ----
    def _foot_button(self, label, glyph, tone, tip):
        button = QToolButton()
        button.setObjectName("pageButton")
        button.setProperty("foot", "true")
        button.setProperty("label", label)
        button.setIcon(glyphs.icon(glyph, tone))
        button.setToolTip(tip)
        button.setFocusPolicy(Qt.TabFocus)
        button.setCursor(Qt.PointingHandCursor)
        return button

    def _style_button(self, button: QToolButton) -> None:
        label = button.property("label") or ""
        button.setText(label)
        if self._compact:
            button.setToolButtonStyle(Qt.ToolButtonIconOnly)
            button.setIconSize(QSize(19, 19))
            button.setFixedSize(COMPACT_WIDTH - 8, 34)
        else:
            button.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            button.setIconSize(QSize(20, 20))
            # a name wider than the bar ("File transfer") on two lines, not cut
            button.ensurePolished()
            metrics = button.fontMetrics()
            shown = _two_lines(label, metrics, STANDARD_WIDTH - 20)
            button.setText(shown)
            button.setFixedSize(STANDARD_WIDTH - 12,
                                48 + (metrics.lineSpacing() if "\n" in shown else 0))
