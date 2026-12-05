"""The Sessions panel: the sessions that are open now and the saved ones.

One line per session: its kind's icon, its name, and its host or port in grey
on the right. Two groups, each with a header that folds it: *Open now* (a click
brings that tab to the front) and *Saved* (a double-click or Enter connects).

The panel either floats over the page (it closes again when a session is
picked, on a click outside it, or on Esc) or is pinned beside the page; the
window decides where it goes (see MainWindow.toggle_sidebar). The list is a
QListWidget, ``session_list``: a saved session's row holds its name under
Qt.UserRole, as the old sessions list's rows did.
"""

from __future__ import annotations

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPen
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QStyle, QStyledItemDelegate, QToolButton, QVBoxLayout,
                               QWidget)

from . import glyphs, theme

ROLE_KIND = Qt.UserRole + 1     # "group", "open" or "saved"
ROLE_PAGE = Qt.UserRole + 2     # an open row's page widget
ROLE_HOST = Qt.UserRole + 3     # the grey text on the right
ROLE_GROUP = Qt.UserRole + 4    # a row's group ("open" / "saved"); a header's own
ROLE_COUNT = Qt.UserRole + 5    # a header's count

STANDARD_WIDTH = 210
COMPACT_WIDTH = 190


class _RowDelegate(QStyledItemDelegate):
    """Paints the rows: group headers, and a session as icon, name and (in
    grey, on the right) its host or port."""

    def __init__(self, panel):
        super().__init__(panel)
        self._panel = panel

    def sizeHint(self, option, index):  # noqa: N802 - Qt API
        return QSize(option.rect.width(), 22 if self._panel.compact else 24)

    def paint(self, painter, option, index):
        palette = theme.THEMES.get(theme.current_name(), theme.THEMES["dark"])
        rect = option.rect
        kind = index.data(ROLE_KIND)
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        if kind == "group":
            folded = bool(index.data(Qt.CheckStateRole) == Qt.Unchecked)
            icon = glyphs.icon("chevron-right" if folded else "chevron-down", "dim")
            icon.paint(painter, QRect(rect.left() + 6, rect.top() + (rect.height() - 11) // 2,
                                      11, 11))
            font = QFont(option.font)
            font.setBold(True)
            font.setPointSizeF(max(6.0, option.font.pointSizeF() - 0.6))
            painter.setFont(font)
            painter.setPen(QColor(palette["dim"]))
            text_rect = rect.adjusted(22, 0, -8, 0)
            painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft, index.data(Qt.DisplayRole))
            painter.drawText(text_rect, Qt.AlignVCenter | Qt.AlignRight,
                             str(index.data(ROLE_COUNT) or ""))
            painter.restore()
            return
        selected = bool(option.state & QStyle.State_Selected)
        hovered = bool(option.state & QStyle.State_MouseOver)
        if selected or hovered:
            painter.fillRect(rect, QColor(palette["sel"] if selected else palette["panel"]))
        if selected:
            painter.fillRect(QRect(rect.left(), rect.top(), 3, rect.height()),
                             QColor(theme.accent_text(theme.current_name())))
        icon = index.data(Qt.DecorationRole)
        if icon is not None:
            icon.paint(painter, QRect(rect.left() + 16, rect.top() + (rect.height() - 15) // 2,
                                      15, 15))
        left = rect.left() + 38
        host = index.data(ROLE_HOST) or ""
        metrics = option.fontMetrics
        small = QFont(option.font)
        small.setPointSizeF(max(6.0, option.font.pointSizeF() - 0.6))
        from PySide6.QtGui import QFontMetrics
        small_metrics = QFontMetrics(small)
        text = index.data(Qt.DisplayRole) or ""
        room = rect.right() - 8 - left
        # the name first: the host gets what is left (at least a little)
        host_width = 0
        if host:
            host_width = min(small_metrics.horizontalAdvance(host),
                             max(36, room - metrics.horizontalAdvance(text) - 8))
        name_room = room - (host_width + 8 if host else 0)
        name = metrics.elidedText(text, Qt.ElideRight, max(10, name_room))
        painter.setPen(QPen(QColor(palette["text"])))
        painter.setFont(option.font)
        painter.drawText(QRect(left, rect.top(), max(10, name_room), rect.height()),
                         Qt.AlignVCenter | Qt.AlignLeft, name)
        if host:
            painter.setFont(small)
            painter.setPen(QColor(palette["dim"]))
            host = small_metrics.elidedText(host, Qt.ElideLeft, host_width)
            painter.drawText(QRect(rect.right() - 8 - host_width, rect.top(), host_width,
                                   rect.height()), Qt.AlignVCenter | Qt.AlignRight, host)
        painter.restore()


class SessionsPanel(QFrame):
    """See the module's notes. Signals: ``pin_toggled(bool)`` (its pin),
    ``close_requested`` (its «), ``open_page(page)`` (an open session's row
    was clicked), ``escape``."""

    pin_toggled = Signal(bool)
    close_requested = Signal()
    open_page = Signal(object)
    escape = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sessionsPanel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.compact = False
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)

        self.head = QWidget()
        self.head.setObjectName("sessionsHead")
        self.head.setAttribute(Qt.WA_StyledBackground, True)
        head = QHBoxLayout(self.head)
        head.setContentsMargins(6, 0, 4, 0)
        head.setSpacing(4)
        mark = QToolButton()
        mark.setObjectName("sessionsMark")
        mark.setIcon(glyphs.icon("bookmark", "blue"))
        mark.setIconSize(QSize(15, 15))
        mark.setAutoRaise(True)
        mark.setFocusPolicy(Qt.NoFocus)
        title = QLabel("Sessions")
        title.setObjectName("sessionsTitle")
        self.pin_button = QToolButton()
        self.pin_button.setObjectName("rowIcon")
        self.pin_button.setIcon(glyphs.icon("pin", "blue"))
        self.pin_button.setIconSize(QSize(14, 14))
        self.pin_button.setCheckable(True)
        self.pin_button.setAutoRaise(True)
        self.pin_button.setToolTip("Pin: keep the panel beside the page")
        self.pin_button.toggled.connect(self.pin_toggled)
        self.close_button = QToolButton()
        self.close_button.setObjectName("rowIcon")
        self.close_button.setIcon(glyphs.icon("chevrons-left", "dim"))
        self.close_button.setIconSize(QSize(14, 14))
        self.close_button.setAutoRaise(True)
        self.close_button.setToolTip("Close the panel (Esc, Ctrl+B)")
        self.close_button.clicked.connect(self.close_requested)
        head.addWidget(mark)
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(self.pin_button)
        head.addWidget(self.close_button)
        column.addWidget(self.head)

        self.session_list = QListWidget()
        self.session_list.setObjectName("sessionTree")
        self.session_list.setItemDelegate(_RowDelegate(self))
        self.session_list.setMouseTracking(True)
        self.session_list.setUniformItemSizes(True)
        self.session_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.session_list.itemClicked.connect(self._on_clicked)
        column.addWidget(self.session_list, 1)
        self._groups = {}
        self.set_compact(False)

    # ---- the rows ----
    def fill(self, open_rows, saved_rows, keep=None):
        """Rebuild the list. *open_rows*: [(page, name, icon, host)]; *saved_rows*:
        [(name, icon, host)]. *keep*: the saved session to select again."""
        folded = {key: item.data(Qt.CheckStateRole) == Qt.Unchecked
                  for key, item in self._groups.items()}
        lst = self.session_list
        lst.clear()
        self._groups = {}
        if open_rows:
            self._add_group("open", "Open now", len(open_rows), folded.get("open", False))
            for page, name, icon, host in open_rows:
                item = QListWidgetItem(icon, name)
                item.setData(ROLE_KIND, "open")
                item.setData(ROLE_GROUP, "open")
                item.setData(ROLE_PAGE, page)
                item.setData(ROLE_HOST, host)
                item.setToolTip(f"{name} — open now: click to bring its tab to the front")
                lst.addItem(item)
        self._add_group("saved", "Saved", len(saved_rows), folded.get("saved", False))
        for name, icon, host in saved_rows:
            item = QListWidgetItem(icon, name)
            item.setData(Qt.UserRole, name)
            item.setData(ROLE_KIND, "saved")
            item.setData(ROLE_GROUP, "saved")
            item.setData(ROLE_HOST, host)
            item.setToolTip(f"{name}  ({host}) — double-click or Enter to connect"
                            if host else f"{name} — double-click or Enter to connect")
            lst.addItem(item)
            if keep is not None and name == keep:
                lst.setCurrentItem(item)
        self.apply_filter(self._filter)

    def _add_group(self, key, text, count, folded):
        item = QListWidgetItem(text)
        item.setData(ROLE_KIND, "group")
        item.setData(ROLE_GROUP, key)
        item.setData(ROLE_COUNT, count)
        item.setData(Qt.CheckStateRole, Qt.Unchecked if folded else Qt.Checked)
        item.setFlags(Qt.ItemIsEnabled)
        item.setToolTip("Click to fold or unfold")
        self.session_list.addItem(item)
        self._groups[key] = item

    _filter = ""

    def apply_filter(self, text):
        """Show the rows whose name or host contains *text* (and whose group is
        not folded)."""
        self._filter = (text or "").lower()
        needle = self._filter
        lst = self.session_list
        for i in range(lst.count()):
            item = lst.item(i)
            kind = item.data(ROLE_KIND)
            if kind == "group":
                item.setHidden(False)
                continue
            group = self._groups.get(item.data(ROLE_GROUP))
            folded = group is not None and group.data(Qt.CheckStateRole) == Qt.Unchecked
            haystack = f"{item.text()} {item.data(ROLE_HOST) or ''}".lower()
            item.setHidden(folded or (bool(needle) and needle not in haystack))

    def saved_items(self):
        """The saved sessions' rows, in order."""
        lst = self.session_list
        return [lst.item(i) for i in range(lst.count())
                if lst.item(i).data(ROLE_KIND) == "saved"]

    def _on_clicked(self, item):
        kind = item.data(ROLE_KIND)
        if kind == "group":
            folded = item.data(Qt.CheckStateRole) == Qt.Unchecked
            item.setData(Qt.CheckStateRole, Qt.Checked if folded else Qt.Unchecked)
            self.apply_filter(self._filter)
        elif kind == "open":
            self.open_page.emit(item.data(ROLE_PAGE))

    # ---- look ----
    def set_compact(self, compact: bool) -> None:
        self.compact = bool(compact)
        self.setFixedWidth(COMPACT_WIDTH if compact else STANDARD_WIDTH)
        self.head.setFixedHeight(28 if compact else 32)
        for button in (self.pin_button, self.close_button):
            button.setFixedSize(24 if compact else 28, 22 if compact else 26)
        self.session_list.doItemsLayout()

    def keyPressEvent(self, event):  # noqa: N802 - Qt API
        if event.key() == Qt.Key_Escape:
            self.escape.emit()
            event.accept()
            return
        super().keyPressEvent(event)
