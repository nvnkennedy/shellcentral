# Changelog

All notable changes to Shell Central, from 1.3.0 on. Dates are ISO-8601.

## 1.3.0 — 2026-12-13

### Changed
- **The Sessions panel stands beside the page with a handle.** The handle is as
  tall as the page; a click anywhere on it hides or shows the panel at once, and
  the panel stays as it was left, also after a restart and inside a host program.
  It takes the place of the panel's pin, its « button, the Sessions icon in the tab
  row and the panel that floated over the page. Ctrl+B and Ctrl+Shift+B do the same.
- A session in the panel has its address or port below its name (in the Compact
  layout beside it): it was cut off beside longer names.
- The start page shows no sessions of its own: they are in the panel, the pinned
  ones in a group at the top with the pin on the row, and while nothing is saved the
  card that saves the first one.
- `sessions_shown` is a setting a host can change; `sessions_pinned` is gone.

### Added
- `release_port` and `reopen_port` (the widget's session and the process interface):
  a serial session lends its port to another program, a flash tool for example, and
  keeps its tab and its text.
- The event `sidebar` tells a host that the Sessions panel was opened or closed.
- Maximise, Unpin and More of a pinned session by keyboard.

### Fixed
- **The start page could end the program** with a full stack when the theme or the
  font changed at some window widths: the card and its shortcuts went on deciding
  each other's width.
- The status bar's text ends with "…" where the chips leave too little room, and
  the whole text is its tooltip. It was cut off without a sign of it.
- In a narrow host area Quick connect takes the room there is, or leaves. It kept its
  width and made Shell Central wider than the area. With the panel open it fits from
  about 530 pixels.
- The reason of a connection that fails at once is whole in the terminal.
