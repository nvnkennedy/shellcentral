"""SSH Central themes — a clean BLACK dark theme (default, neutral grays, no blue
tint) and a soft, not-glaring light theme. Applied at the QApplication level so
every window and dialog is styled — or, when SSH Central is embedded in another
application, only to its own widget tree. Accent is a clean cyan-teal with an
automotive coral redline."""

from __future__ import annotations

import os

_ON_WINDOWS = os.name == "nt"
# brand accents (clean cyan-teal + speedometer amber/coral redline)
ACCENT = "#28c2d6"        # cyan-teal (clean, not greenish)
ACCENT_2 = "#48d6e8"      # brighter cyan
ACCENT_DARK = "#034a53"   # darker cyan — readable as TEXT on a light background (6:1+)
ACCENT_TEXT = "#7ee6f2"   # brighter cyan — as TEXT on a dark background (6:1+)
DANGER = "#ff6b5e"        # coral/redline
DANGER_DEEP = "#c63b2f"   # a red button's fill (Ctrl-C), white text on it
CLOSE_RED = "#e81123"     # a hovered close button: Windows' own close red
WARN = "#ffc34d"          # amber
TERM_BG = "#000000"       # true black terminal


# The UI font. Qt 5 on Windows starts from "MS Shell Dlg 2",
# which Windows draws as Tahoma: an old look, and its weights between regular
# and bold come out bold. None elsewhere: the system's own font stays.
UI_FONT_FAMILY = "Segoe UI"
UI_FONT_POINTS = 11


def ui_font():
    """The QFont SSH Central's own windows use (Segoe UI 11 pt), or None off
    Windows. Widgets with a font of their own (the terminal, the logs) keep it."""
    if not _ON_WINDOWS:
        return None
    from PySide6.QtGui import QFont
    return QFont(UI_FONT_FAMILY, UI_FONT_POINTS)


def apply_app_style(app) -> None:
    """Windows: Qt's "windowsvista" style under SSH Central's stylesheet, for an
    application SSH Central runs itself (the desktop app, the --embed process).
    Qt 6.7+ starts with "windows11", whose item views size their rows their
    own way under a stylesheet (the sessions list came out half again as
    tall); SSH Central's look is made on this one. A host's style is never
    changed."""
    if not _ON_WINDOWS:
        return
    from PySide6.QtWidgets import QStyleFactory
    if "windowsvista" in (key.lower() for key in QStyleFactory.keys()):
        app.setStyle("windowsvista")


def accent_text(name: str = "dark") -> str:
    """Accent colour to use for TEXT (group titles, section labels…). The bright
    cyan is fine on dark, but needs a darker shade to be readable on light."""
    return ACCENT_DARK if is_light(name) else ACCENT_TEXT


LOG_COLORS = {
    "ERROR": "#ff7a6e", "WARNING": "#ffc34d", "WARN": "#ffc34d", "stderr": "#ffb37a",
    "OK": "#5be39a", "SUCCESS": "#5be39a", "INFO": "#cfe3f7", "DEBUG": "#8a8a8a",
}
# darker, saturated variants that stay readable on the LIGHT theme's pale bg
LOG_COLORS_LIGHT = {
    "ERROR": "#c0392b", "WARNING": "#9a6700", "WARN": "#9a6700", "stderr": "#9a6700",
    "OK": "#1e7e45", "SUCCESS": "#1e7e45", "INFO": "#1f2937", "DEBUG": "#6b7280",
}


def log_colors(name: str = "dark") -> dict:
    """Log-level colours for the current theme (light needs darker hues)."""
    return LOG_COLORS_LIGHT if is_light(name) else LOG_COLORS

# dark = near-black, neutral grays (no blue tint), cyan accent
_DARK = {
    "win": "#0a0a0a", "panel": "#131313", "raised": "#1c1c1c",
    "border": "#5c5c5c", "text": "#ffffff", "dim": "#f0f0f0",
    "sel": "#1d4f57", "input": "#0e0e0e", "tab": "#161616", "ribbon": "#0c0c0c",
}
# light = soft, not glaring
_LIGHT = {
    "win": "#eef0f2", "panel": "#f6f7f8", "raised": "#ffffff",
    "border": "#868f98", "text": "#000000", "dim": "#0a0c0e",
    "sel": "#a3d8e3", "input": "#ffffff", "tab": "#e6e9ec", "ribbon": "#e6e9ec",
}
# More palettes on the same ten tokens — so the one stylesheet below renders all
# of them. Each dark theme has a light counterpart the light / dark switch goes to.
_MIDNIGHT = {
    "win": "#0b1020", "panel": "#111833", "raised": "#18213f",
    "border": "#2a3558", "text": "#e3e9f7", "dim": "#909bb7",
    "sel": "#22305a", "input": "#0d1429", "tab": "#141c38", "ribbon": "#0c1226",
}
_NORD = {
    "win": "#2e3440", "panel": "#343b49", "raised": "#3b4252",
    "border": "#4c566a", "text": "#eceff4", "dim": "#b6becc",
    "sel": "#434c5e", "input": "#2b303b", "tab": "#353c4a", "ribbon": "#2b303b",
}
_NORD_LIGHT = {
    "win": "#e5e9f0", "panel": "#eceff4", "raised": "#f4f6f9",
    "border": "#c2cad8", "text": "#2e3440", "dim": "#565f70",
    "sel": "#d0dcec", "input": "#f8f9fb", "tab": "#d8dee9", "ribbon": "#d8dee9",
}
_SOLARIZED_DARK = {
    "win": "#002b36", "panel": "#04323d", "raised": "#073642",
    "border": "#1c4b57", "text": "#e4e0cf", "dim": "#a0aba7",
    "sel": "#0d4250", "input": "#00252f", "tab": "#063540", "ribbon": "#00252f",
}
_SOLARIZED_LIGHT = {
    "win": "#eee8d5", "panel": "#f4efdc", "raised": "#fdf6e3",
    "border": "#cfc8b0", "text": "#28424a", "dim": "#4e656d",
    "sel": "#dfe5c8", "input": "#fffbf0", "tab": "#e6dfc8", "ribbon": "#e6dfc8",
}
_DRACULA = {
    "win": "#21222c", "panel": "#282a36", "raised": "#303341",
    "border": "#44475a", "text": "#f8f8f2", "dim": "#a4aac3",
    "sel": "#3a3d4f", "input": "#1e1f29", "tab": "#2b2d3a", "ribbon": "#1e1f29",
}
_PAPER = {
    "win": "#f3f1ec", "panel": "#f8f6f1", "raised": "#fffdf8",
    "border": "#d2cdc1", "text": "#26231d", "dim": "#6a655a",
    "sel": "#e3ecd9", "input": "#ffffff", "tab": "#e9e5dc", "ribbon": "#e9e5dc",
}
THEMES = {
    "dark": _DARK, "light": _LIGHT,
    "midnight": _MIDNIGHT, "paper": _PAPER,
    "nord": _NORD, "nord-light": _NORD_LIGHT,
    "solarized-dark": _SOLARIZED_DARK, "solarized-light": _SOLARIZED_LIGHT,
    "dracula": _DRACULA,
}
THEME_NAMES = list(THEMES)
_LIGHT_THEMES = frozenset(("light", "paper", "nord-light", "solarized-light"))
_PAIRS = {"dark": "light", "midnight": "paper", "nord": "nord-light",
          "solarized-dark": "solarized-light", "dracula": "light"}
_PAIRS.update({light: dark for dark, light in list(_PAIRS.items())
               if dark != "dracula"})


def is_light(name: str) -> bool:
    """Whether a theme has a light background (text / icon / log colours that
    stay readable depend on this, not on the theme's name)."""
    return name in _LIGHT_THEMES


def counterpart(name: str) -> str:
    """The theme the one-click toggle switches to: each dark theme's light
    partner and back."""
    return _PAIRS.get(name, "light" if not is_light(name) else "dark")


# A theme chosen by the application SSH Central is embedded in. It applies for this
# process only and is never written to settings.json (the user's own choice for
# the desktop app stays as it was).
_active = None


def set_active(name) -> None:
    """Use *name* instead of the saved theme; ``None`` goes back to the saved one."""
    global _active
    _active = name


def current_name() -> str:
    """The theme in force: the embedding application's choice, else the saved one."""
    if _active:
        return _active
    from . import settings as _s
    return _s.get("theme") or "dark"


def closest_to_palette(palette) -> str:
    """"dark" or "light", whichever suits a Qt palette. Used when the host's own
    styling is kept, so icon and log colours stay readable on it."""
    return "light" if palette.window().color().lightness() > 127 else "dark"


def _assets_dir():
    import os
    return os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")


def icon_path(name: str = "dark", ext: str = "png") -> str:
    """The app icon's file (*ext*: "png" or "ico") for theme *name*: the dark
    tile, or in a light theme the light one."""
    import os
    base = "icon-light" if is_light(name) else "icon"
    return os.path.join(_assets_dir(), f"{base}.{ext}")


def app_icon(name: str = "dark"):
    """QIcon for the app / taskbar in theme *name*: the dark tile, or the light
    one in a light theme (the ICO holds the small sizes, drawn bolder)."""
    import os
    from PySide6.QtGui import QIcon
    ic = QIcon()
    for ext in ("ico", "png"):
        path = icon_path(name, ext)
        if os.path.exists(path):
            ic.addFile(path)
    return ic


# themes whose arrow image was written during this run (stylesheet() is called
# on every theme application; re-drawing and re-saving the PNG each time is waste)
_ARROWS_WRITTEN: set = set()
# rendered emoji icons, keyed by (glyph, colour): menus and ribbons ask for the
# same handful again and again
_ICON_CACHE: dict = {}


def _arrow_image(name: str) -> str:
    """Generate (cached) a filled down-arrow PNG in the theme's text colour and
    return a Qt-stylesheet url() path. CSS border-triangles were rendering as a
    tiny dot; a real image always shows, clearly, in both themes."""
    import os
    from PySide6.QtCore import Qt, QPointF
    from PySide6.QtGui import QPixmap, QPainter, QColor, QPolygonF
    c = THEMES.get(name, _DARK)
    try:
        from .. import paths
        cache = paths.state_path("cache")
        path = os.path.join(cache, f"arrow-{name}.png")
        if name in _ARROWS_WRITTEN and os.path.exists(path):
            return path.replace("\\", "/")     # drawn already in this run
        os.makedirs(cache, exist_ok=True)
        pm = QPixmap(16, 16); pm.fill(Qt.transparent)
        p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen); p.setBrush(QColor(c["text"]))
        p.drawPolygon(QPolygonF([QPointF(3, 5.5), QPointF(13, 5.5), QPointF(8, 11.5)]))
        p.end()
        pm.save(path, "PNG")
        _ARROWS_WRITTEN.add(name)
        return path.replace("\\", "/")
    except Exception:
        return ""


ON_ACCENT = "#042830"     # text / marks drawn on the accent colour

# image files written during this run, by file name (see _png)
_PNGS_WRITTEN: set = set()


def _mix(a: str, b: str, amount: float) -> str:
    """Colour *a* moved *amount* (0..1) of the way to colour *b*."""
    from PySide6.QtGui import QColor
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() + (cb.red() - ca.red()) * amount),
                  round(ca.green() + (cb.green() - ca.green()) * amount),
                  round(ca.blue() + (cb.blue() - ca.blue()) * amount)).name()


def _png(file_name: str, draw) -> str:
    """Write ``file_name`` (16 px) and its ``@2x`` twin (32 px) to the cache
    folder, drawn by ``draw(painter, side)``, and return the stylesheet url
    path ("" if they cannot be written — the rule then goes without its
    image). Drawn once per run."""
    import os
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter
    try:
        from .. import paths
        cache = paths.state_path("cache")
        path = os.path.join(cache, file_name)
        if file_name in _PNGS_WRITTEN and os.path.exists(path):
            return path.replace("\\", "/")
        os.makedirs(cache, exist_ok=True)
        stem, ext = os.path.splitext(path)
        for side, target in ((16, path), (32, f"{stem}@2x{ext}")):
            img = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
            img.fill(Qt.transparent)
            p = QPainter(img)
            p.setRenderHint(QPainter.Antialiasing)
            draw(p, side)
            p.end()
            if not img.save(target, "PNG"):
                return ""
        _PNGS_WRITTEN.add(file_name)
        return path.replace("\\", "/")
    except Exception:
        return ""


def close_glyph(side: int, color: str):
    """A *side* px QImage of the tabs' close glyph: a thin × in *color*,
    drawn here: the style's own title-bar glyph was an old boxed
    one on Windows."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPen
    img = QImage(side, side, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.0, side * 0.1))
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    lo, hi = side * 0.31, side * 0.69
    p.drawLine(QPointF(lo, lo), QPointF(hi, hi))
    p.drawLine(QPointF(hi, lo), QPointF(lo, hi))
    p.end()
    return img


def close_color(name: str = None, hover: bool = False) -> str:
    """The colour of the close glyph on a tab of theme *name*: near the text
    colour, so it is plain to see; white on the red of a hovered button
    (CLOSE_RED)."""
    if hover:
        return "#ffffff"
    c = THEMES.get(name or current_name(), _DARK)
    return _mix(c["text"], c["tab"], 0.15)


def _close_image(color: str, tag: str) -> str:
    """The tab close button's image (:func:`close_glyph`) in *color*."""
    def draw(p, side):
        p.drawImage(0, 0, close_glyph(side, color))
    return _png(f"close-{tag}-{color.lstrip('#')}.png", draw)


def _check_image(color: str) -> str:
    """The tick of a checked checkbox (a stylesheet cannot draw one)."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor, QPen, QPolygonF

    def draw(p, side):
        pen = QPen(QColor(color))
        pen.setWidthF(side / 7.0)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        s = side / 16.0
        # one QPolygonF: PySide6 reads loose QPointF arguments as the C++
        # (pointer, count) overload, and Qt aborts the process
        p.drawPolyline(QPolygonF([QPointF(3.5 * s, 8.5 * s), QPointF(6.5 * s, 11.5 * s),
                                  QPointF(12.5 * s, 4.5 * s)]))
    return _png(f"check-{color.lstrip('#')}.png", draw)


def _dot_image(color: str) -> str:
    """The dot of a checked radio button."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QColor

    def draw(p, side):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(side / 2.0, side / 2.0), side * 0.22, side * 0.22)
    return _png(f"dot-{color.lstrip('#')}.png", draw)


def _css_url(path: str) -> str:
    """``url('path')`` — in double quotes if the path has an apostrophe (a
    home folder like C:/Users/O'Brien); "" if it has both kinds of quote
    (a stylesheet has no way to write that)."""
    if "'" in path and '"' in path:
        return ""
    quote = '"' if "'" in path else "'"
    return f"url({quote}{path}{quote})"


def _image_rule(url: str) -> str:
    """``image: url(...)`` — or nothing if the image could not be made or
    named (an empty url() is invalid, and Qt then paints its own fallback on
    top)."""
    css = _css_url(url) if url else ""
    return f"image: {css};" if css else ""


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two colours (1 = the same, 21 = black on white)."""
    from PySide6.QtGui import QColor

    def luminance(color):
        def channel(v):
            v /= 255.0
            return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        c = QColor(color)
        return (0.2126 * channel(c.red()) + 0.7152 * channel(c.green())
                + 0.0722 * channel(c.blue()))
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _toward_text(c: dict, against, least: float) -> str:
    """The theme's field colour mixed toward its text until it has *least*
    contrast against each colour in *against*."""
    for step in range(10, 101, 2):
        colour = _mix(c["input"], c["text"], step / 100)
        if all(contrast(colour, other) >= least for other in against):
            return colour
    return c["text"]


def disabled_text(c: dict) -> str:
    """Text and glyphs of a control that cannot be used now: half way from
    the text to the panel, so it reads as off (the secondary text is nearly
    the text colour on the dark and light themes, and showed nothing)."""
    return _mix(c["text"], c["panel"], 0.55)


def field_edge(c: dict) -> str:
    """The edge of a text field, a spin box or a combo box: 3:1 against the
    field and the panel it sits on (WCAG's least for a control's outline;
    the theme's border, for dividers, is softer)."""
    return _toward_text(c, (c["input"], c["panel"]), 3.0)


def placeholder(c: dict) -> str:
    """A field's placeholder text: 7:1 on the field (WCAG AAA), still apart
    from what is typed."""
    return _toward_text(c, (c["input"],), 7.0)


def _tone_rules(c: dict, name: str) -> str:
    """Push / Pull and the other buttons tinted with a tone (``setProperty
    ("tone", "blue")``): a wash of the tone, readable text, a firmer edge."""
    from .glyphs import tone_color
    light = is_light(name)
    rules = []
    for tone in ("blue", "green"):
        hue = tone_color(tone, name)
        wash = _mix(c["panel"], hue, 0.22 if light else 0.30)
        edge = _mix(c["panel"], hue, 0.55)
        hover = _mix(c["panel"], hue, 0.32 if light else 0.42)
        rules.append(
            f'QPushButton[tone="{tone}"] {{ background: {wash}; color: {c["text"]};'
            f' border: 1px solid {edge}; border-radius: 7px; font-weight: 600; }}\n'
            f'    QPushButton[tone="{tone}"]:hover {{ background: {hover}; border-color: {hue}; }}\n'
            f'    QPushButton[tone="{tone}"]:pressed {{ background: {edge}; }}\n'
            f'    QPushButton[tone="{tone}"]:disabled {{ background: {c["panel"]};'
            f' color: {disabled_text(c)}; border-color: {c["border"]}; }}')
    return "\n    ".join(rules)


def _layout_rules(c: dict, name: str) -> str:
    """The window's parts: the tab row, the page bars and the pages' rows of
    buttons, the Sessions panel, the start page, the New menu, the status
    bar's chips and the split view's panes."""
    from .glyphs import tone_color
    atext = accent_text(name)
    arrow = _image_rule(_arrow_image(name))
    tiles = []
    for tone in ("green", "blue", "teal", "amber", "orange"):
        hue = tone_color(tone, name)
        tiles.append(f'QToolButton#startTileIcon[tone="{tone}"] {{ background: '
                     f'{_mix(c["panel"], hue, 0.22)}; border: 1px solid '
                     f'{_mix(c["panel"], hue, 0.45)}; border-radius: 8px; padding: 0; }}')
    tiles = "\n    ".join(tiles)
    return f"""
    /* ---- the tab row (session_tabs.py) ---- */
    QWidget#tabRow {{ background: {c['ribbon']}; border: none;
        border-bottom: 1px solid {c['border']}; }}
    QWidget#tabRowTools {{ background: transparent; }}
    QTabBar#sessionTabs {{ background: transparent; font-weight: 600; }}
    QTabBar#sessionTabs::tab {{ background: transparent; color: {c['dim']}; min-width: 0;
        height: 26px; padding: 0 3px 0 9px; margin: 0 2px 0 0;
        border: 1px solid transparent; border-bottom: none;
        border-top-left-radius: 7px; border-top-right-radius: 7px; }}
    QTabBar#sessionTabs[compact="true"]::tab {{ height: 22px; }}
    QTabBar#sessionTabs::tab:selected {{ background: {c['panel']}; color: {c['text']};
        border-color: {c['border']}; }}
    QTabBar#sessionTabs::tab:hover:!selected {{ color: {c['text']}; background: {c['raised']}; }}
    QToolButton#rowIcon {{ background: transparent; border: 1px solid transparent;
        border-radius: 6px; padding: 0; }}
    QToolButton#rowIcon:hover {{ background: {c['raised']}; border-color: {c['border']}; }}
    QToolButton#rowIcon:checked {{ background: {c['sel']}; border-color: {atext}; }}
    QToolButton#newButton {{ background: transparent; border: 1px solid transparent;
        border-radius: 6px; padding: 0 18px 0 6px; margin-left: 4px; font-weight: 600;
        color: {c['text']}; }}
    QToolButton#newButton:hover, QToolButton#newButton:open {{ background: {c['raised']};
        border-color: {c['border']}; }}
    QToolButton#newButton::menu-indicator {{ {arrow} width: 10px; height: 10px;
        subcontrol-origin: padding; subcontrol-position: right center; right: 5px; }}
    QLineEdit#quickConnect {{ padding: 1px 6px; border-radius: 6px; }}

    /* ---- a session's page bar and its pages' rows (page_bar.py) ---- */
    QFrame#pageBar {{ background: {c['panel']}; border: none;
        border-right: 1px solid {c['border']}; }}
    QScrollArea#pageBarScroll, QScrollArea#pageBarScroll QWidget#qt_scrollarea_viewport,
    QWidget#pageBarList {{ background: transparent; border: none; }}
    QFrame#pageBarRule {{ background: {c['border']}; margin: 0 7px; }}
    QLabel#pageBarName {{ color: {c['text']}; font-weight: 600; font-size: 9.5pt;
        padding: 0 3px; }}
    QToolButton#pageBarIcon {{ background: transparent; border: none; padding: 0; }}
    QToolButton#pageButton {{ background: transparent; border: none; border-radius: 7px;
        color: {c['dim']}; font-size: 10pt; padding: 3px 0 2px 0; }}
    QToolButton#pageButton:hover {{ background: {c['raised']}; color: {c['text']}; }}
    QToolButton#pageButton:checked {{ background: {c['sel']}; color: {c['text']}; }}
    QTabWidget#sessionPages::pane {{ border: none; background: {c['panel']}; }}
    QWidget#pageRow {{ background: {c['panel']}; border: none;
        border-bottom: 1px solid {c['border']}; }}
    QLabel#rowLabel, QLabel#pageStatus {{ color: {c['dim']}; font-size: 10.5pt; }}
    QFrame#rowSep {{ background: {c['border']}; border: none; }}
    QPushButton#rowButton {{ background: transparent; color: {c['text']};
        border: 1px solid transparent; border-radius: 6px; padding: 0 10px; font-weight: 600; }}
    QPushButton#rowButton:hover {{ background: {c['raised']}; border-color: {c['border']}; }}
    QPushButton#rowButton:pressed {{ background: {c['sel']}; }}
    QPushButton#rowButton[role="danger"] {{ background: {DANGER_DEEP}; color: #ffffff;
        border-color: {DANGER_DEEP}; }}
    QPushButton#rowButton[role="danger"]:hover {{ background: {_mix(DANGER_DEEP, DANGER, 0.5)};
        border-color: {DANGER}; }}
    QPushButton#quickCmd {{ background: {c['raised']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 6px; padding: 0 9px; font-weight: 500; }}
    QPushButton#quickCmd:hover {{ border-color: {ACCENT}; background: {c['sel']}; }}
    QPushButton#quickCmd:pressed {{ background: {ACCENT}; color: {ON_ACCENT}; }}
    QComboBox#shellChoice {{ padding: 2px 8px; }}

    /* ---- the Sessions panel (sessions_panel.py) ---- */
    QFrame#sessionsPanel {{ background: {c['raised']}; border: none;
        border-right: 1px solid {c['border']}; }}
    QWidget#sessionsHead {{ background: {c['ribbon']}; border: none;
        border-bottom: 1px solid {c['border']}; }}
    QLabel#sessionsTitle {{ color: {c['text']}; font-weight: 600; }}
    QToolButton#sessionsMark {{ background: transparent; border: none; padding: 0; }}
    QListWidget#sessionTree {{ background: {c['raised']}; border: none; border-radius: 0;
        padding: 2px 0; }}

    /* ---- the start page (start_page.py) ---- */
    QWidget#startPage, QWidget#startBack, QScrollArea#startScroll,
    QScrollArea#startScroll QWidget#qt_scrollarea_viewport {{ background: {c['panel']}; }}
    QFrame#startCard {{ background: {c['raised']}; border: 1px solid {c['border']};
        border-radius: 12px; }}
    QWidget#startPart {{ background: transparent; }}
    QLabel#startName {{ color: {atext}; font-size: 19pt; font-weight: 600; }}
    QLabel#startTagline {{ color: {c['dim']}; font-size: 11.5pt; }}
    QLabel#startSection {{ color: {c['dim']}; font-size: 10pt; font-weight: 600; }}
    QPushButton#startTile {{ background: {c['panel']}; border: 1px solid {c['border']};
        border-radius: 9px; padding: 0; text-align: left; }}
    QPushButton#startTile:hover {{ border-color: {atext}; background: {c['sel']}; }}
    QPushButton#startTile:pressed {{ background: {c['sel']}; }}
    QPushButton#startTile:disabled {{ background: {c['panel']}; border-color: {c['border']}; }}
    QLabel#startTileTitle {{ color: {c['text']}; font-weight: 600; font-size: 11.5pt; }}
    QLabel#startTileText {{ color: {c['dim']}; font-size: 10.5pt; }}
    {tiles}
    QToolButton#startHintIcon, QToolButton#tileIcon, QToolButton#menuRowIcon {{
        background: transparent; border: none; padding: 0; }}
    QLabel#startHint {{ color: {c['text']}; font-size: 11pt; }}
    QLabel#startFooter {{ color: {c['dim']}; font-size: 10.5pt; }}

    /* ---- New ▾ (main_window._MenuRow) ---- */
    QMenu#newMenu {{ padding: 5px; }}
    QWidget#menuRow {{ background: transparent; border-radius: 6px; }}
    QWidget#menuRow:hover, QWidget#menuRow:focus {{ background: {c['sel']}; }}
    QLabel#menuRowTitle {{ color: {c['text']}; }}
    QLabel#menuRowText, QLabel#menuRowKey {{ color: {c['dim']}; font-size: 10pt; }}

    /* ---- the status bar's chips, the log, the split view's panes ---- */
    QStatusBar::item {{ border: none; }}
    QToolButton#statusChip {{ background: {c['raised']}; border: 1px solid {c['border']};
        border-radius: 9px; padding: 0 8px 0 5px; margin: 0 2px; color: {c['text']};
        font-size: 10pt; }}
    QToolButton#statusChip:hover {{ border-color: {atext}; }}
    QMenuBar[compact="true"]::item {{ padding: 4px 10px; }}
    QGroupBox#logPanel {{ margin-top: 0; padding: 0; border: none; border-radius: 0;
        background: {c['panel']}; }}
    QWidget#tileCell {{ background: {c['panel']}; border: 1px solid {c['border']};
        border-radius: 6px; }}
    QWidget#tileHead {{ background: {c['ribbon']}; border: none;
        border-bottom: 1px solid {c['border']}; }}
    QLabel#tileTitle {{ color: {c['text']}; font-weight: 600; }}
    """


def stylesheet(name: str = "dark") -> str:
    c = THEMES.get(name, _DARK)
    atext = accent_text(name)        # accent that's readable as text on this bg
    arrow = _arrow_image(name)
    light = is_light(name)
    close = _image_rule(_close_image(close_color(name), "normal"))
    close_hover = _image_rule(_close_image(close_color(name, hover=True), "hover"))
    check = _image_rule(_check_image(ON_ACCENT))
    dot = _image_rule(_dot_image(ON_ACCENT))
    # ticked but disabled: a muted accent, the mark in the text colour
    muted = _mix(ACCENT, c['panel'], 0.5)
    check_off = _image_rule(_check_image(c['text']))
    dot_off = _image_rule(_dot_image(c['text']))
    # an unticked box: an edge that stands out from the field it sits on
    box_edge = _mix(c["input"], c["text"], 0.62 if light else 0.58)
    field = field_edge(c)
    off = disabled_text(c)
    tones = _tone_rules(c, name)
    return f"""
    QWidget {{ background: {c['win']}; color: {c['text']}; font-size: 11pt; }}
    QMainWindow::separator {{ background: {c['border']}; width: 1px; height: 1px; }}
    QToolBar {{
        background: {c['ribbon']}; border: none;
        border-bottom: 1px solid {c['border']}; spacing: 3px; padding: 5px;
    }}
    QToolButton {{
        background: transparent; border: 1px solid transparent; border-radius: 8px;
        padding: 5px 12px; color: {c['text']};
    }}
    QToolButton:hover {{ background: {c['raised']}; border: 1px solid {c['border']}; }}
    QToolButton:pressed {{ background: {ACCENT}; color: #042830; }}
    QToolButton[role="ok"] {{ background: {ACCENT}; color: #042830; border-radius: 8px;
        padding: 6px 12px; font-weight: 600; }}
    QToolButton[role="ok"]:hover {{ background: {ACCENT_2}; border: 1px solid {ACCENT_2}; }}
    QToolButton[role="ghost"] {{ background: {c['raised']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 8px; padding: 6px 12px; font-weight: 600; }}
    QToolButton[role="ghost"]:hover {{ border: 1px solid {ACCENT}; }}
    QToolButton[role="danger"] {{ background: {DANGER}; color: white; border-radius: 8px;
        padding: 6px 12px; font-weight: 600; }}
    QToolButton[role="ok"]:disabled, QToolButton[role="ghost"]:disabled {{
        background: {c['border']}; color: {off}; border-color: {c['border']}; }}
    QToolBar QToolButton {{ padding: 4px 8px; }}
    QToolButton::menu-indicator {{ subcontrol-position: right center;
        subcontrol-origin: padding; right: 5px; }}
    QDockWidget {{ color: {c['dim']}; }}
    QDockWidget::title {{
        background: {c['ribbon']}; padding: 6px 10px;
        border-bottom: 1px solid {c['border']}; font-weight: 600;
    }}
    QListWidget, QTreeWidget {{
        background: {c['raised']}; border: 1px solid {c['border']}; border-radius: 8px;
        outline: 0;
    }}
    QListWidget::item {{ padding: 5px 8px; border-radius: 6px; }}
    QListWidget::item:selected {{ background: {ACCENT}; color: #042830; }}
    QTableWidget, QTableView {{
        background: {c['raised']}; alternate-background-color: {c['panel']};
        color: {c['text']}; gridline-color: {c['border']};
        border: 1px solid {c['border']}; border-radius: 8px; outline: 0;
    }}
    QTableWidget::item, QTableView::item {{ padding: 4px 6px; }}
    QTableWidget::item:selected, QTableView::item:selected {{
        background: {ACCENT}; color: #042830; }}
    QHeaderView::section {{
        background: {c['ribbon']}; color: {atext}; padding: 6px 8px; border: none;
        border-right: 1px solid {c['border']}; border-bottom: 1px solid {c['border']};
        font-weight: 600;
    }}
    QTableCornerButton::section {{ background: {c['ribbon']}; border: none; }}
    QLineEdit, QSpinBox, QComboBox {{
        background: {c['input']}; border: 1px solid {field}; border-radius: 7px;
        padding: 6px 9px; color: {c['text']}; selection-background-color: {ACCENT};
        placeholder-text-color: {placeholder(c)};
    }}
    QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
    QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled {{
        background: {c['panel']}; color: {off}; border-color: {c['border']};
    }}
    QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: top right;
        width: 24px; border-left: 1px solid {field};
        border-top-right-radius: 7px; border-bottom-right-radius: 7px; }}
    QComboBox::drop-down:hover {{ background: {c['raised']}; }}
    QComboBox::down-arrow {{ {_image_rule(arrow)} width: 13px; height: 13px; }}
    QComboBox QAbstractItemView, QListView {{
        background: {c['raised']}; color: {c['text']}; border: 1px solid {c['border']};
        selection-background-color: {ACCENT}; selection-color: #042830; outline: 0;
    }}
    QComboBox QAbstractItemView::item {{ min-height: 22px; padding: 2px 6px; color: {c['text']}; }}
    QLabel {{ background: transparent; color: {c['text']}; }}
    /* text that reads clearly: labels, fields and their options in semibold */
    QLabel, QCheckBox, QRadioButton, QLineEdit, QComboBox, QSpinBox {{ font-weight: 600; }}
    QPushButton {{
        background: {ACCENT}; color: #042830; border: none; border-radius: 7px;
        padding: 7px 16px; font-weight: 600;
    }}
    QPushButton:hover {{ background: {ACCENT_2}; }}
    QPushButton:disabled {{ background: {c['border']}; color: {off}; }}
    QPushButton[role="ok"] {{ background: {ACCENT_2}; }}
    QPushButton[role="danger"] {{ background: {DANGER}; color: white; }}
    QPushButton[role="ghost"] {{
        background: {c['raised']}; color: {c['text']}; border: 1px solid {c['border']};
        font-weight: 500;
    }}
    QPushButton[role="ghost"]:hover {{ border-color: {ACCENT}; background: {c['sel']}; }}
    QPushButton[role="ghost"]:pressed {{ background: {ACCENT}; color: #042830; }}
    QGroupBox {{
        background: {c['panel']}; border: 1px solid {c['border']}; border-radius: 10px;
        margin-top: 13px; padding: 10px; font-weight: 600;
    }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 6px; color: {atext}; }}
    QTabWidget::pane {{ border: 1px solid {c['border']}; background: {c['panel']}; border-radius: 6px; }}
    QTabBar {{ font-weight: 600; }}
    QTabBar::tab {{
        background: {c['tab']}; color: {c['dim']}; padding: 3px 12px; min-width: 90px;
        border: 1px solid {c['border']}; border-bottom: none;
        border-top-left-radius: 7px; border-top-right-radius: 7px; margin-right: 2px;
    }}
    QTabBar::tab:selected {{ background: {c['panel']}; color: {atext}; }}
    QTabBar::tab:hover {{ color: {c['text']}; }}
    QTabBar::close-button {{ {close} subcontrol-position: right; border-radius: 4px;
        margin: 1px; padding: 1px; }}
    QTabBar::close-button:hover {{ {close_hover} background: {CLOSE_RED}; }}
    QTabBar::close-button:pressed {{ {close_hover} background: {_mix(CLOSE_RED, '#000000', 0.2)}; }}
    QToolButton#innerTabClose {{ background: transparent; border: none; border-radius: 4px;
        padding: 1px; margin: 0; }}
    QToolButton#innerTabClose:hover {{ background: {CLOSE_RED}; border: none; }}
    QToolButton#innerTabClose:pressed {{ background: {_mix(CLOSE_RED, '#000000', 0.2)}; }}
    QTabBar::scroller {{ width: 28px; }}
    QSplitter::handle {{ background: {c['border']}; }}
    QSplitter::handle:hover {{ background: {ACCENT}; }}
    QSplitter::handle:horizontal {{ width: 6px; }}
    QSplitter::handle:vertical {{ height: 6px; }}
    QCheckBox, QRadioButton {{ background: transparent; color: {c['text']}; spacing: 7px; }}
    QRadioButton {{ padding-right: 14px; }}
    QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px;
        border: 2px solid {box_edge}; background: {c['input']}; }}
    QCheckBox::indicator {{ border-radius: 4px; }}
    QRadioButton::indicator {{ border-radius: 10px; }}
    QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {ACCENT}; }}
    QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; {check} }}
    QCheckBox::indicator:checked:hover {{ background: {ACCENT_2}; border-color: {ACCENT_2}; }}
    QRadioButton::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; {dot} }}
    QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
        border-color: {c['border']}; background: {c['panel']}; }}
    QCheckBox::indicator:checked:disabled {{ background: {muted}; border-color: {muted};
        {check_off} }}
    QRadioButton::indicator:checked:disabled {{ background: {muted}; border-color: {muted};
        {dot_off} }}
    QCheckBox:disabled, QRadioButton:disabled {{ color: {off}; }}
    QStatusBar {{ background: {c['ribbon']}; color: {c['dim']}; border-top: 1px solid {c['border']}; }}
    QProgressBar {{ border: 1px solid {c['border']}; border-radius: 6px; background: {c['input']};
        text-align: center; color: {c['text']}; height: 14px; }}
    QProgressBar::chunk {{ background: {ACCENT}; border-radius: 5px; }}
    QScrollBar:vertical {{ background: {c['panel']}; width: 11px; margin: 0; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 5px; min-height: 24px; }}
    QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar:horizontal {{ background: {c['panel']}; height: 11px; margin: 0; }}
    QScrollBar::handle:horizontal {{ background: {c['border']}; border-radius: 5px; min-width: 24px; }}
    QMenuBar {{ background: {c['ribbon']}; color: {c['text']};
        border-bottom: 1px solid {c['border']}; }}
    QMenuBar::item {{ background: transparent; padding: 5px 11px; }}
    QMenuBar::item:selected {{ background: {c['raised']}; color: {atext}; border-radius: 5px; }}
    QMenuBar::item:pressed {{ background: {ACCENT}; color: #042830; border-radius: 5px; }}
    QMenu {{ background: {c['raised']}; border: 1px solid {c['border']}; }}
    QMenu::item {{ padding: 5px 22px 5px 14px; }}
    QMenu::item:selected {{ background: {ACCENT}; color: #042830; }}
    QToolTip {{ background: {c['raised']}; color: {c['text']}; border: 1px solid {ACCENT};
        padding: 4px 7px; }}
    QDialog {{ background: {c['win']}; }}

    /* ---- the Files tab (file_browser.py / sftp_browser.py) ---- */
    QWidget#pageToolbar {{ background: {c['ribbon']}; border-bottom: 1px solid {c['border']}; }}
    QLabel#mutedHint {{ color: {c['dim']}; font-size: 11pt; }}

    /* ---- the New connection dialog (session_dialog.py) ---- */
    QWidget#dialogHead {{ background: {c['ribbon']}; border: none;
        border-bottom: 1px solid {c['border']}; }}
    QLabel#dialogTitle {{ color: {c['text']}; font-size: 15pt; font-weight: 600; }}
    QRadioButton#typeCard {{ background: {c['raised']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 9px; padding: 9px 12px;
        spacing: 10px; font-size: 11.5pt; }}
    QRadioButton#typeCard:hover {{ border-color: {atext}; }}
    QRadioButton#typeCard:checked {{ background: {c['sel']}; border: 1px solid {ACCENT}; }}
    QComboBox#iconChoice {{ font-size: 16pt; padding: 1px 9px; }}
    QComboBox#iconChoice QAbstractItemView {{ font-size: 16pt; }}
    QPushButton#quickLink {{ background: transparent; color: {c['text']};
        border: 1px solid transparent; border-radius: 6px; padding: 3px 8px; font-weight: 500; }}
    QPushButton#quickLink:hover {{ background: {c['raised']}; border-color: {c['border']}; }}
    QPushButton#quickLink:pressed {{ background: {c['sel']}; }}
    QPushButton#quickLink:disabled {{ background: transparent; color: {off}; }}
    QPushButton#paneOp {{ padding: 4px 6px; }}
    QPushButton#paneOp[role="ghost"] {{ background: transparent; color: {c['text']};
        border: 1px solid transparent; font-weight: 500; }}
    QPushButton#paneOp[role="ghost"]:hover {{ background: {c['raised']};
        border-color: transparent; }}
    QPushButton#paneOp[role="ghost"]:pressed {{ background: {c['sel']}; color: {c['text']}; }}
    QPushButton#paneOp[role="ghost"]:disabled {{ background: transparent; color: {off};
        border-color: transparent; }}
    QSplitter#filePanes::handle {{ background: transparent; }}
    QSplitter#filePanes::handle:hover {{ background: {c['border']}; }}
    QToolButton#paneTitle {{ background: transparent; border: none; color: {c['text']};
        padding: 2px 4px 2px 0; font-weight: 600; }}

    QToolButton#iconButton {{ background: transparent; border: 1px solid transparent;
        border-radius: 6px; padding: 3px; }}
    QToolButton#iconButton:hover {{ background: {c['raised']}; border-color: {c['border']}; }}
    {_layout_rules(c, name)}
    QTreeWidget#fileList {{ background: {c['panel']}; alternate-background-color: {c['raised']};
        color: {c['text']}; border: 1px solid {c['border']}; border-radius: 6px;
        selection-background-color: {ACCENT}; selection-color: {ON_ACCENT}; }}
    QTreeWidget#fileList::item {{ padding: 0px 2px; border: none; }}
    QTreeWidget#fileList::item:hover {{ background: {c['sel']}; }}
    QTreeWidget#fileList::item:selected {{ background: {ACCENT}; color: {ON_ACCENT}; }}
    QTreeWidget#fileList QHeaderView::section {{ background: {c['panel']}; color: {c['dim']};
        padding: 6px 8px; border: none; border-bottom: 1px solid {c['border']};
        font-weight: 600; font-size: 10.5pt; }}
    QTreeWidget#fileList QHeaderView::section:hover {{ color: {c['text']}; }}
    {tones}
    """


def attach_eye(line_edit):
    """Add a show/hide-password eye toggle inside a QLineEdit."""
    from PySide6.QtWidgets import QLineEdit
    act = line_edit.addAction(emoji_icon("👁"), QLineEdit.TrailingPosition)
    act.setToolTip("Show / hide password")

    def _toggle():
        normal = line_edit.echoMode() == QLineEdit.Normal
        line_edit.setEchoMode(QLineEdit.Password if normal else QLineEdit.Normal)
    act.triggered.connect(_toggle)
    return act


def _icon_pen_color(color):
    """Default tint for monochrome glyphs: an accent that's readable on the CURRENT
    theme's background (cyan-on-light was nearly invisible)."""
    if color:
        return color
    try:
        return accent_text(current_name())
    except Exception:
        return ACCENT


def emoji_icon(ch: str, color: str = None):
    """Render an emoji/symbol to a QIcon. Colour emojis paint themselves; plain
    symbol glyphs (⚙ ⬆ ⏻ …) draw in the pen colour, which now follows the theme so
    they stay visible in light mode too."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap, QPainter, QFont, QIcon, QColor
    pen = _icon_pen_color(color)
    cached = _ICON_CACHE.get((ch, pen))
    if cached is not None:
        return cached
    pm = QPixmap(28, 28)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setPen(QColor(pen))
    p.setFont(QFont("Segoe UI Emoji", 14))
    p.drawText(pm.rect(), Qt.AlignCenter, ch)
    p.end()
    icon = _ICON_CACHE[(ch, pen)] = QIcon(pm)
    return icon


def split_icon(color: str = None):
    """A clear 'split view' icon: two side-by-side panes (the 🔲 emoji looked like
    a blank patch)."""
    from PySide6.QtCore import Qt, QRectF
    from PySide6.QtGui import QPixmap, QPainter, QIcon, QColor, QPen
    pm = QPixmap(28, 28); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(_icon_pen_color(color))); pen.setWidth(2); p.setPen(pen)
    p.drawRoundedRect(QRectF(4.5, 6.5, 7.5, 15), 2, 2)
    p.drawRoundedRect(QRectF(16, 6.5, 7.5, 15), 2, 2)
    p.end()
    return QIcon(pm)


def server_icon(color: str = None):
    """A clear 'SSH server' icon — a small rack with status LEDs (the globe emoji
    looked wrong)."""
    from PySide6.QtCore import Qt, QRectF
    from PySide6.QtGui import QPixmap, QPainter, QIcon, QColor, QPen
    pm = QPixmap(28, 28); pm.fill(Qt.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.Antialiasing)
    col = QColor(_icon_pen_color(color))
    pen = QPen(col); pen.setWidth(2); p.setPen(pen)
    p.drawRoundedRect(QRectF(6, 5, 16, 7.5), 2, 2)        # upper rack unit
    p.drawRoundedRect(QRectF(6, 15.5, 16, 7.5), 2, 2)     # lower rack unit
    p.setPen(Qt.NoPen); p.setBrush(col)
    p.drawEllipse(QRectF(9, 7.7, 2.2, 2.2))               # LEDs
    p.drawEllipse(QRectF(9, 18.2, 2.2, 2.2))
    p.end()
    return QIcon(pm)
