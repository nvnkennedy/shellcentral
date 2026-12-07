"""Text that reads clearly on every theme (WCAG AA and more on dark and light)
and the New connection dialog's header, type cards and icon choice."""

from __future__ import annotations

import re

import pytest

from sshcentral.gui import theme

SURFACES = ("win", "panel", "raised", "input", "sel", "tab", "ribbon")


def least(colour, c):
    return min(theme.contrast(colour, c[s]) for s in SURFACES)


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_every_theme_passes_wcag_aa_on_every_surface(name):
    """Secondary text was 3.3:1 to 4.4:1 on some surfaces (a selected row, a
    tab strip), under the 4.5:1 WCAG AA asks of normal text."""
    c = theme.THEMES[name]
    assert least(c["text"], c) >= 7.0
    assert least(c["dim"], c) >= 4.5
    assert theme.contrast(theme.field_edge(c), c["input"]) >= 3.0      # a control's edge
    assert theme.contrast(theme.field_edge(c), c["panel"]) >= 3.0
    assert theme.contrast(theme.placeholder(c), c["input"]) >= 4.5
    assert theme.contrast(theme.accent_text(name), c["panel"]) >= 4.5


@pytest.mark.parametrize("name", ["dark", "light"])
def test_dark_and_light_are_clearer_than_aa(name):
    """The bench: "everything is so dull in dark mode and light mode"."""
    c = theme.THEMES[name]
    assert least(c["text"], c) >= 9.0                              # a selected row too
    assert least(c["dim"], c) >= 7.5
    for ground in ("win", "panel", "raised"):                      # the main surfaces
        assert theme.contrast(c["text"], c[ground]) >= 17.0
        assert theme.contrast(c["dim"], c[ground]) >= 14.0
    assert theme.contrast(c["border"], c["panel"]) >= 2.7          # dividers that show
    assert theme.contrast(c["sel"], c["panel"]) >= 1.4             # a selection that shows
    assert theme.contrast(theme.placeholder(c), c["input"]) >= 7.0
    assert least(theme.accent_text(name), c) >= 5.5               # headings


@pytest.mark.parametrize("name", ["dark", "light"])
def test_labels_are_in_the_text_colour(qapp, name):
    """Every QLabel was in the secondary (dim) colour: form labels, captions."""
    sheet = theme.stylesheet(name)
    c = theme.THEMES[name]
    rule = re.search(r"\n\s*QLabel \{([^}]*)\}", sheet).group(1)
    assert f"color: {c['text']}" in rule
    assert f"placeholder-text-color: {theme.placeholder(c)}" in sheet


def test_no_fixed_grey_text_in_the_dialogs():
    """A fixed #8a8a8a was 2.9:1 on the light theme and on a light host."""
    import inspect
    from sshcentral.gui import session_dialog, settings_dialog
    for module in (session_dialog, settings_dialog):
        assert "#8a8a8a" not in inspect.getsource(module), module.__name__


@pytest.fixture()
def dialog(qapp):
    from sshcentral.gui.session_dialog import SessionDialog
    made = []

    def make(existing=None):
        d = SessionDialog(existing=existing)
        made.append(d)
        return d
    yield make
    for d in made:
        d.deleteLater()


def test_the_dialog_has_a_header_that_follows_the_type(dialog):
    from PySide6.QtWidgets import QLabel
    d = dialog()
    assert d.windowTitle() == "New connection"
    titles = [w.text() for w in d.findChildren(QLabel) if w.objectName() == "dialogTitle"]
    assert titles == ["New connection"]
    assert "Linux or QNX" in d._head_text.text()
    assert d._head_badge.iconSize().width() >= 24
    d.rb["serial"].setChecked(True)
    assert "COM port" in d._head_text.text()
    d.ser_via_ssh.setChecked(True)
    assert "RDP machine" in d._head_text.text()
    edit = dialog({"name": "box", "type": "ssh", "host": "10.0.0.2"})
    assert edit.windowTitle() == "Edit connection"


def test_the_type_cards_and_the_icon_choice(dialog):
    from PySide6.QtWidgets import QDialogButtonBox
    d = dialog({"name": "car", "type": "serial", "device": "COM6", "icon": "🚗"})
    assert d.rb["serial"].isChecked() and d.rb["serial"].objectName() == "typeCard"
    assert d.rb["ssh"].iconSize().width() >= 24 and not d.rb["ssh"].icon().isNull()
    assert d.icon.currentText() == "🚗"                    # what is saved stays the emoji
    assert d.icon.itemData(d.icon.currentIndex(), 0x03) == "Car"     # its name: a tooltip
    assert d.icon.font().pointSizeF() >= 13
    assert d._btns.button(QDialogButtonBox.Ok).text() == "Save"


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_a_control_that_is_off_looks_off(qapp, name):
    """The secondary text came close to the text colour, and disabled buttons,
    links, check boxes and icons (drawn in it) looked as usable as the rest."""
    from sshcentral.gui import glyphs
    c = theme.THEMES[name]
    off = theme.disabled_text(c)
    assert theme.contrast(off, c["text"]) >= 2.0
    assert theme.contrast(off, c["panel"]) >= 2.0
    sheet = theme.stylesheet(name)
    for rule in ("QCheckBox:disabled, QRadioButton:disabled", "QPushButton#quickLink:disabled",
                 "QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled"):
        body = sheet[sheet.index(rule):]
        assert f"color: {off}" in body[:body.index("}")], rule
    assert glyphs.tone_color("off", name) == off


@pytest.mark.parametrize("name", theme.THEME_NAMES)
def test_a_disabled_button_keeps_its_label_readable(qapp, name):
    """A disabled button's label (the "off" colour) was drawn on the border
    colour: 1.1:1 on the light theme, an empty button."""
    c = theme.THEMES[name]
    off = theme.disabled_text(c)
    assert theme.contrast(off, c["raised"]) >= 2.4
    sheet = theme.stylesheet(name)
    for rule in ("QPushButton:disabled {", 'QToolButton[role="ok"]:disabled'):
        body = sheet[sheet.index(rule):]
        body = body[:body.index("}")]
        assert f"background: {c['raised']}" in body and f"color: {off}" in body, rule
