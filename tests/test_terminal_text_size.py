"""The terminal's text size: 11 pt unless the user chose another one, the same
value wherever it is read."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyte")


@pytest.fixture()
def settings(qapp, tmp_path, monkeypatch):
    """The settings module on a file of its own."""
    from shellcentral.gui import settings as module
    monkeypatch.setattr(module, "_FILE", str(tmp_path / "settings.json"))
    monkeypatch.setattr(module, "_cache", None)
    monkeypatch.setattr(module, "_unsaved", {})
    monkeypatch.setattr(module, "_run_only", {})
    yield module
    module._cache = None


def saved(settings, **values):
    with open(settings._FILE, "w", encoding="utf-8") as fh:
        json.dump(values, fh)
    settings._cache = None


def sizes(settings):
    """The size in the settings, the Settings dialog, a new terminal and the API."""
    from shellcentral.gui import settings_api
    from shellcentral.gui.settings_dialog import SettingsDialog
    from shellcentral.gui.vt100 import Vt100Terminal
    dialog = SettingsDialog()
    term = Vt100Terminal(lambda data: None)
    try:
        return (settings.get("term_font_size"), dialog.font_size.value(),
                term._font_size, settings_api.values()["term_font_size"])
    finally:
        term.cleanup()
        term.deleteLater()
        dialog.deleteLater()


def test_eleven_by_default_everywhere(settings):
    from shellcentral.gui import settings_api
    assert sizes(settings) == (11, 11, 11, 11)
    fields = [f for s in settings_api.schema()["sections"] for f in s["fields"]]
    assert next(f for f in fields if f["key"] == "term_font_size")["default"] == 11


def test_an_older_settings_file_without_a_chosen_size_gets_eleven(settings):
    """Only what the user changed is in the file: no size there is the default."""
    saved(settings, theme="light", default_baud=9600)
    assert sizes(settings) == (11, 11, 11, 11)


@pytest.mark.parametrize("size", [9, 10, 14])
def test_a_size_the_user_chose_stays(settings, size):
    saved(settings, term_font_size=size)
    assert sizes(settings) == (size,) * 4


def test_the_old_font_migration_keeps_a_chosen_size(settings, tmp_path, monkeypatch):
    from shellcentral.gui import app
    monkeypatch.setattr(app, "_FLAG_DIR", str(tmp_path / "flags"))
    saved(settings, term_font="Consolas", term_font_size=9)
    app._migrate_settings_once()
    assert settings.get("term_font") == "Cascadia Mono"
    assert settings.get("term_font_size") == 9


def test_a_size_that_is_no_number_falls_back_to_the_default(settings):
    """(a settings file edited by hand: the Settings dialog opens, too)"""
    saved(settings, term_font_size="big")
    assert sizes(settings)[1:3] == (11, 11)
