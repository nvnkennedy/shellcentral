"""A session tab's strip (its pages and its actions, told apart) and the start
page: the saved sessions at its side, pinned ones first, the dashed card while
none is saved, and the shortcuts shown as keys, read from the window's actions."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyte")

from PySide6.QtCore import QPoint, Qt  # noqa: E402
from PySide6.QtGui import QColor, QKeySequence  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402


def settle():
    for _ in range(6):
        QApplication.processEvents()


# ------------------------------------------------------------------ the strip
@pytest.fixture()
def strip(qapp):
    from shellcentral.gui import theme
    from shellcentral.gui.page_bar import PageBar, PageTabs
    holder = QWidget()
    holder.setStyleSheet(theme.stylesheet("dark"))
    tabs = PageTabs(holder)
    bar = PageBar(tabs, parent=holder)
    for name in ("Terminal", "File transfer", "Logs"):
        tabs.addTab(QWidget(), name)
    holder.resize(400, 600)
    bar.setGeometry(0, 0, bar.width(), 600)
    holder.show()
    settle()
    yield bar, tabs
    holder.hide()
    holder.deleteLater()
    settle()


def place(bar, height):
    bar.setGeometry(0, 0, bar.width(), height)
    settle()


def shown_actions(bar):
    return [b.property("label") for b in bar.action_buttons() if b.isVisible()]


def test_pages_and_actions_stand_under_their_own_headings(strip):
    bar, _tabs = strip
    assert bar.pages_caption.text() == "Pages" and bar.actions_caption.text() == "Actions"
    assert bar.pages_caption.isVisible() and bar.actions_caption.isVisible()
    assert [b.text() for b in bar.buttons()] == ["Terminal", "Files", "Logs"]
    # the name hosts and the pages use stays, also for a screen reader
    assert [b.property("label") for b in bar.buttons()] == ["Terminal", "File transfer", "Logs"]
    assert bar.buttons()[1].accessibleName() == "File transfer"
    assert "File transfer" in bar.buttons()[1].toolTip()
    assert shown_actions(bar) == ["Split", "More"]
    top = {w: w.mapTo(bar, QPoint(0, 0)).y() for w in
           [bar.pages_caption, *bar.buttons(), bar.rule, bar.actions_caption, bar.split_button]}
    assert list(top.values()) == sorted(top.values())
    for button in bar.buttons() + bar.action_buttons():
        assert button.toolTip() and button.accessibleName()
        assert button.focusPolicy() & Qt.TabFocus


def test_a_second_files_page_is_files_2(strip):
    bar, tabs = strip
    tabs.insertTab(2, QWidget(), "File transfer 2")
    assert bar.buttons()[2].text() == "Files 2"
    assert bar.buttons()[2].property("label") == "File transfer 2"


@pytest.mark.parametrize("name", ["dark", "light"])
@pytest.mark.parametrize("compact", [False, True])
def test_a_page_is_flat_and_an_action_is_a_round_outlined_button(strip, name, compact):
    """Users could not tell options from tabs: a page that is not open has no
    shape of its own, the open one is filled with a blue bar at its left, an
    action has an outline; also in Compact, and in both themes."""
    from shellcentral.gui import glyphs, theme
    bar, _tabs = strip
    theme.set_active(name)
    try:
        bar.parentWidget().setStyleSheet(theme.stylesheet(name))
        bar.set_compact(compact)
        place(bar, 600)
        image = bar.grab().toImage()
        ratio = image.devicePixelRatio()

        def colour(widget, x, y):
            at = widget.mapTo(bar, QPoint(x, y))
            return image.pixelColor(int(at.x() * ratio), int(at.y() * ratio))
        panel = QColor(theme.THEMES[name]["panel"])
        open_page, other = bar.buttons()[0], bar.buttons()[2]
        middle = open_page.height() // 2
        assert colour(other, 1, middle) == panel                         # flat
        assert colour(other, other.width() // 2, 2) == panel
        assert colour(open_page, open_page.width() // 2, 2) == QColor(theme.THEMES[name]["sel"])
        assert colour(open_page, 1, middle) == QColor(glyphs.tone_color("blue", name))
        split = bar.split_button
        assert colour(split, 0, 0) == panel                              # round
        edge = colour(split, split.width() // 2, 0)
        assert theme.contrast(edge.name(), panel.name()) >= 1.8          # an outline
        assert colour(split, split.width() // 2, 3) != panel             # and a fill
        assert bar.pages_caption.isVisible() != compact
        assert bar.actions_caption.isVisible() != compact
        assert bar.rule.isVisible()
    finally:
        theme.set_active(None)


def test_pin_is_one_hook_hidden_until_something_offers_it(strip):
    bar, _tabs = strip
    asked = []
    bar.pin_clicked.connect(lambda: asked.append(True))
    assert not bar.pin_button.isVisible()
    bar.set_pin_state(True, False)
    settle()
    assert shown_actions(bar) == ["Split", "Pin", "More"] and not bar.pin_button.isChecked()
    bar.pin_button.click()
    assert asked == [True] and not bar.pin_button.isChecked()    # who pins says so
    bar.set_pin_state(True, True)
    assert bar.pin_button.isChecked() and bar.pin_button.text() == "Unpin"
    bar.set_pin_state(False, False)
    assert not bar.pin_button.isVisible()


def test_reconnect_shows_where_there_is_one_and_works_when_it_can(strip):
    bar, _tabs = strip
    asked = []
    bar.reconnect_clicked.connect(lambda: asked.append(True))
    assert not bar.reconnect_button.isVisible()
    bar.set_reconnect_state(True, False)
    assert bar.reconnect_button.isVisible() and not bar.reconnect_button.isEnabled()
    bar.set_reconnect_state(True, True)
    bar.reconnect_button.click()
    assert asked == [True]


def test_the_keyboard_opens_pages_and_runs_actions(strip):
    bar, tabs = strip
    asked = []
    bar.more_clicked.connect(lambda pos: asked.append(pos))
    QTest.keyClick(bar.buttons()[2], Qt.Key_Space)
    assert tabs.currentIndex() == 2
    QTest.keyClick(bar.buttons()[1], Qt.Key_Return)
    assert tabs.currentIndex() == 1
    QTest.keyClick(bar.more_button, Qt.Key_Return)
    assert len(asked) == 1


@pytest.mark.parametrize("compact", [False, True])
def test_every_button_stays_inside_the_strip_in_little_height(strip, compact):
    """A host's low slot: the headings go first, then the actions stand side by
    side as icons; Split and More are there at every height."""
    bar, _tabs = strip
    bar.set_pin_state(True, False)
    bar.set_reconnect_state(True, True)
    bar.set_compact(compact)
    for height in (600, 360, 320, 290, 260, 220, 190, 170, 150):
        place(bar, height)
        assert bar.height() == height, "the strip sets no height of its own"
        shown = [b for b in bar.action_buttons() if b.isVisible()]
        assert {bar.split_button, bar.more_button} <= set(shown), height
        boxes = [b.rect().translated(b.mapTo(bar, QPoint(0, 0))) for b in shown]
        for box in boxes:
            assert bar.rect().contains(box), (height, box)
        assert not any(a.intersects(b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
        assert bar.buttons()[0].isVisible()


def test_the_strip_grows_for_a_larger_host_font(strip):
    from shellcentral.gui.page_bar import STANDARD_WIDTH
    bar, _tabs = strip
    bar.set_reconnect_state(True, True)
    bar.parentWidget().setStyleSheet("QToolButton#pageButton, QToolButton#pageAction "
                                     "{ font-size: 16pt; }")
    settle()
    bar.set_compact(False)
    assert bar.width() > STANDARD_WIDTH
    for button in bar.buttons() + bar.action_buttons():
        assert button.needed_width() <= button.width()


def test_a_narrow_tab_gives_its_pages_the_room(qapp, monkeypatch):
    """The names need more width than the icons: where the pages would be cut,
    the strip shows its icons alone, and the tab is no wider at least than that."""
    from shellcentral.gui import qtutil
    from shellcentral.gui.page_bar import COMPACT_WIDTH, STANDARD_WIDTH
    from shellcentral.gui.session_widgets import SshSessionWidget
    monkeypatch.setattr(SshSessionWidget, "_connect", lambda self: None)
    holder = QWidget()                       # (a window of its own grows to its layout)
    page = SshSessionWidget({"name": "fake", "host": "box", "user": "u"}, "", "", holder)
    try:
        page.resize(1600, 600)
        holder.show()
        settle()
        bar = page.page_bar
        assert bar.width() >= STANDARD_WIDTH and bar.buttons()[0].width() > 80
        least = page.minimumSizeHint().width()
        page.resize(least, 600)
        settle()
        assert bar.width() == COMPACT_WIDTH and bar.icons_only() and not bar.is_compact()
        assert page.inner.width() >= page.inner.minimumSizeHint().width()
        assert page.minimumSizeHint().width() == least
        page.resize(1600, 600)
        settle()
        assert bar.width() >= STANDARD_WIDTH and bar.pages_caption.isVisible()
    finally:
        page.close_session()
        qtutil.wait_for_teardowns(5)
        holder.deleteLater()


def test_an_ssh_tab_reconnects_from_its_strip(qapp, monkeypatch):
    from shellcentral.gui import qtutil
    from shellcentral.gui.session_widgets import SshSessionWidget
    connects = []
    monkeypatch.setattr(SshSessionWidget, "_connect", lambda self: connects.append(self))
    page = SshSessionWidget({"name": "fake", "host": "box", "user": "u"}, "", "")
    try:
        button = page.page_bar.reconnect_button
        assert not button.isHidden() and not button.isEnabled()      # connecting now
        page._on_fail("no route")
        assert button.isEnabled()
        button.click()
        assert len(connects) == 2 and not button.isEnabled()         # under way
        page._reconnect_until = 0.0
        page._on_reconnect_fail("no route")
        assert button.isEnabled()                                    # can be tried again
    finally:
        page.close_session()
        qtutil.wait_for_teardowns(5)
        page.deleteLater()


def test_a_serial_tab_shows_only_what_it_has(qapp, monkeypatch):
    from shellcentral.gui import qtutil, session_widgets as sw

    class NoOpen(sw._SerialConnectThread):
        def start(self):
            pass
    monkeypatch.setattr(sw, "_SerialConnectThread", NoOpen)
    page = sw.SerialSessionWidget({"name": "s", "device": "COM9", "baud": 9600})
    try:
        bar = page.page_bar
        assert [b.text() for b in bar.buttons()] == ["Terminal"]
        assert [b.property("label") for b in bar.action_buttons() if not b.isHidden()] == [
            "Split", "More"]
    finally:
        page.close_session()
        qtutil.wait_for_teardowns(5)
        page.deleteLater()


# ------------------------------------------------------------- the saved pins
@pytest.fixture()
def window(qapp):
    from shellcentral.gui import settings, theme
    from shellcentral.gui.main_window import MainWindow
    settings.save({"sessions_pinned": False, "compact_ribbon": False, "theme": "dark"})

    class Window(MainWindow):
        def closeEvent(self, event):
            event.accept()
    win = Window()
    before = list(win.store.sessions)
    win.store.sessions = []
    win.store._commit = keep_in_memory(win.store)
    win.resize(1200, 760)
    win.show()
    QTest.qWait(20)
    win.refresh_sessions()
    yield win
    win.toggle_sidebar(False)
    win.hide()
    win.store.sessions = before
    win.deleteLater()
    QTest.qWait(30)
    theme.set_active(None)
    settings.save({"sessions_pinned": False})


def keep_in_memory(store):
    def commit(change):
        change(store.sessions)
    return commit


SAVED = [
    {"name": "Bench target", "type": "ssh", "host": "192.168.1.40", "user": "root"},
    {"name": "Build server", "type": "ssh", "host": "192.168.1.10", "user": "dev", "port": 2222},
    {"name": "Serial console", "type": "serial", "device": "COM5", "baud": 115200},
    {"name": "Far console", "type": "serial", "device": "/dev/ttyUSB0", "baud": 9600,
     "via_ssh": True, "host": "box", "user": "u"},
]


def fill(win, pinned=()):
    for session in SAVED:
        win.store.save(dict(session))
    for name in pinned:
        win.store.set_pinned(name, True)
    win.refresh_sessions()
    settle()


def test_the_pin_is_kept_in_the_saved_session(tmp_path, monkeypatch):
    from shellcentral.gui import sessions
    path = tmp_path / "sessions.json"
    path.write_text(json.dumps([{"name": "old", "type": "ssh", "host": "h"}]), encoding="utf-8")
    monkeypatch.setattr(sessions, "_FILE", str(path))
    store = sessions.SessionStore()
    assert not store.is_pinned("old")                      # a file without pins is fine
    store.set_pinned("old", True)
    assert json.loads(path.read_text(encoding="utf-8"))[0]["pinned"] is True
    assert sessions.SessionStore().is_pinned("old")
    # edited in the dialog, which knows nothing of the pin; saved again by a host; renamed
    store.save({"name": "old", "type": "ssh", "host": "other"})
    assert store.is_pinned("old") and store.get("old")["host"] == "other"
    store.save_without_secrets({"name": "old", "type": "ssh", "host": "third"}, overwrite=True)
    assert store.is_pinned("old")
    store.rename("old", "fresh")
    assert store.is_pinned("fresh")
    store.set_pinned("fresh", False)
    assert "pinned" not in json.loads(path.read_text(encoding="utf-8"))[0]


def test_a_copy_of_a_pinned_session_is_not_pinned(window):
    fill(window, pinned=["Bench target"])
    for item in window._sessions_panel.saved_items():
        if item.text() == "Bench target":
            window.session_list.setCurrentItem(item)
    window._duplicate_session()
    assert window.store.exists("Bench target (copy)")
    assert not window.store.is_pinned("Bench target (copy)")


# ------------------------------------------------------------------ the side
def test_pinned_sessions_first_then_the_others(window):
    side = window._home.side
    fill(window, pinned=["Serial console"])
    assert side.isVisible()
    assert side.captions() == ["Pinned", "Other saved"]
    assert [(r.name, r.pin.isChecked()) for r in side.rows()] == [
        ("Serial console", True), ("Bench target", False), ("Build server", False),
        ("Far console", False)]
    where = {r.name: r.where for r in side.rows()}
    assert where == {"Serial console": "COM5 · 115200", "Bench target": "root@192.168.1.40",
                     "Build server": "dev@192.168.1.10:2222",
                     "Far console": "ttyUSB0 · 9600 via box"}


def test_one_click_opens_and_the_pin_toggles(window, monkeypatch):
    opened = []
    monkeypatch.setattr(window, "open_session_named", opened.append)
    fill(window)
    side = window._home.side
    row = side.row("Build server")
    QTest.mouseClick(row, Qt.LeftButton, Qt.NoModifier, QPoint(60, row.height() // 2))
    assert opened == ["Build server"]
    QTest.mouseClick(row.pin, Qt.LeftButton)
    settle()
    assert opened == ["Build server"]                      # the pin opens nothing
    assert window.store.is_pinned("Build server")
    assert side.captions() == ["Pinned", "Other saved"]
    assert side.rows()[0].name == "Build server"
    side.rows()[0].pin.click()
    settle()
    assert not window.store.is_pinned("Build server")
    # keyboard: the row and its pin are both reached
    assert row.focusPolicy() & Qt.TabFocus and row.pin.focusPolicy() & Qt.TabFocus
    QTest.keyClick(side.row("Far console"), Qt.Key_Return)
    assert opened[-1] == "Far console"


def test_a_rows_state_says_what_its_dot_shows(window):
    fill(window)

    class Page(QWidget):
        session_kind = "ssh"
        session = SAVED[0]

        def close_session(self):
            pass
    page = Page()
    window._host_session_widget(page, "Bench target", name="Bench target")
    window.open_home()
    settle()
    side = window._start_tab.side
    for state, word in (("ok", "open"), ("busy", "connecting"), ("down", "disconnected")):
        window._set_state(page, state)
        row = side.row("Bench target")
        assert row.state == state and word in row.accessibleDescription()
        assert word in row.second_line()
    assert side.row("Build server").state is None
    window._close_tab(window.tabs.indexOf(window._start_tab))
    window._close_session_widget(page)
    settle()
    assert window._home.side.row("Bench target").state is None


def test_the_first_session_is_saved_from_the_dashed_card(window, monkeypatch):
    asked = []
    monkeypatch.setattr(window, "new_session", lambda *a, **k: asked.append(k))
    side = window._home.side
    assert side.empty.isVisible() and side.rows() == []
    assert side.empty.title.text() == "No sessions yet"
    assert side.empty.button.text() == "Save your first session"
    side.empty.button.click()
    assert asked == [{"connect": False}]                   # saves, does not connect
    fill(window)
    assert not side.empty.isVisible() and len(side.rows()) == len(SAVED)


def test_the_same_list_never_shows_twice(window):
    from shellcentral.gui import settings
    fill(window)
    home = window._home
    assert home.side.isVisible()
    settings.save({"sessions_pinned": False})
    window._set_sessions_pinned(True)
    window.toggle_sidebar(True)
    settle()
    assert not home.side.isVisible()
    window.toggle_sidebar(False)
    settle()
    assert home.side.isVisible()
    window._set_sessions_pinned(False)
    window.set_chrome(sidebar=False)                       # a host with a list of its own
    settle()
    assert not home.side.isVisible()
    window.set_chrome(sidebar=True)
    settle()
    assert home.side.isVisible()


def test_the_floating_panel_covers_an_empty_side(window):
    """The panel is narrower than the page's side: the rows' pins stuck out."""
    fill(window)
    home = window._home
    card = home.card.geometry()
    window.toggle_sidebar(True)
    settle()
    assert window.sessions_float() and home.side.isVisible()
    assert not home.side.row("Build server").isVisible() and not home.side.title.isVisible()
    assert home.card.geometry() == card                    # the page does not jump
    window.toggle_sidebar(False)
    settle()
    assert home.side.row("Build server").isVisible() and home.side.title.isVisible()


def test_the_four_tiles(window, monkeypatch):
    asked = []
    monkeypatch.setattr(window, "new_session", lambda *a, **k: asked.append(k.get("prefer_type")))
    monkeypatch.setattr(window, "open_local_terminal", lambda *a: asked.append("local"))
    monkeypatch.setattr(window, "setup_ssh_server", lambda *a: asked.append("server"))
    tiles = window._home.tiles
    assert [t.accessibleName() for t in tiles.values()] == [
        "New SSH session", "New serial session", "Local terminal", "Set up SSH server"]
    for tile in tiles.values():
        tile.click()
    assert asked == ["ssh", "serial", "local", "server"]


# ------------------------------------------------------------------ the keys
def test_the_shortcuts_are_the_windows_own(window):
    home = window._home
    window.resize(1300, 900)
    settle()
    assert home.keys.isVisible()
    assert home.shown_keys() == [
        ("Ctrl+N", "Save a session"), ("Ctrl+T", "New session"), ("Ctrl+B", "Sessions"),
        ("F11", "Work area"), ("Shift+R", "Reconnect a closed session"),
        ("Ctrl+Wheel", "Text size")]
    window._work_act.setShortcut(QKeySequence("F10"))      # whatever the key is
    window._act_save_session.setShortcuts([])              # none: no line for it
    home.refresh()
    keys = dict((text, key) for key, text in home.shown_keys())
    assert keys["Work area"] == "F10" and "Save a session" not in keys


def test_hosted_the_keys_are_the_ones_that_work_there(qapp):
    from shellcentral.gui.main_window import MainWindow, WindowOptions
    holder = QWidget()
    win = MainWindow(holder, WindowOptions(embedded=True))
    try:
        assert dict((t, k) for k, t in win._home.shown_keys())["Sessions"] == "Ctrl+Shift+B"
        win.set_chrome(sidebar=False)
        assert "Sessions" not in dict((t, k) for k, t in win._home.shown_keys())
    finally:
        win.deleteLater()
        holder.deleteLater()
        settle()


# ------------------------------------------------------------------ the look
@pytest.mark.parametrize("name", ["dark", "light"])
def test_the_text_is_readable(name):
    """At least 4.5:1 for every text on what it stands on."""
    from shellcentral.gui import theme
    c = theme.THEMES[name]
    for text, under in (("section", "panel"), ("text", "panel"), ("text", "sel"), ("text", "raised"),
                        ("dim", "raised"), ("dim", "sel"), ("accent_text", "panel"),
                        ("on_accent", "accent")):
        assert theme.contrast(c[text], c[under]) >= 4.5, (text, under)


@pytest.mark.parametrize("window_colour,text", [("#2b2b2b", "#f0f0f0"), ("#efefef", "#101010")])
def test_a_hosts_own_look_gets_readable_colours_too(qapp, window_colour, text):
    """theme="inherit": no stylesheet, so the colours come from the palette."""
    from PySide6.QtGui import QPalette
    from shellcentral.gui import theme
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(window_colour))
    palette.setColor(QPalette.WindowText, QColor(text))
    palette.setColor(QPalette.Highlight, QColor("#2a82da"))
    c = theme.palette_colors(palette)
    for ink, under in (("text", "panel"), ("text", "sel"), ("text", "raised"), ("dim", "raised"),
                       ("dim", "panel"), ("section", "panel")):
        assert theme.contrast(c[ink], c[under]) >= 4.5, (ink, under, c)
