# Changelog

All notable changes to Shell Central, from 1.3.0 on. Dates are ISO-8601.

## 1.4.0 — 2026-12-17

### Added
- **An upload the target refuses says why.** SFTP knows no word for a read-only file
  system, a full disk or a file in use: all came as "Failure". The target's shell is
  asked, and the message names the reason. Where the folder's mount is read-only, the
  Files page offers to make that mount writable and to upload again; it runs the
  command only on the click, and the mount stays writable until the target's next
  restart.
- A target that signs in but opens no shell yet, as an embedded one does right after a
  restart, is tried again for a minute. It ended with "the interactive shell could not
  open" and needed a click.
- PowerShell and Command Prompt are one click away: first in the Sessions panel, on the
  start page and under New, also as administrator (in a window of their own, after
  Windows has asked). Their tabs are named after the shell.
- The events `toast` and `progress` tell a host what the cards in the corner say;
  `toasts=False` (`--hide toasts`, `set_chrome`) leaves the cards out, and
  `cancel_progress` cancels a transfer. See EMBEDDING.md, Toasts.

### Fixed
- Uploads into a folder that cannot rename files, such as QNX's shared memory
  (`/dev/shmem`, where `/tmp` often points), arrive; they failed with "Failure". The
  file is written straight to its name, its size is compared, and one that was cut off
  is removed. Shell Central says once that files in shared memory are gone after a
  restart.
- **One refused file cost the rest of its folder.** An upload, a download or a copy on
  the target now goes on, and names only the files that were refused, each with the
  reason. In Python the error has `copied` and `refused`. Where a target refuses every
  file alike, the rest is not tried.
- **A downloaded file is written to the drive before the copy counts as done**, and its
  size is compared: a USB stick unplugged soon after a download could show files with 0
  bytes. For a drive that can be unplugged the finished copy says to eject it first.
- A download could stand still at its end, small files most, until the SFTP time limit
  ended it with an error, although everything had arrived. The same happened with a file
  that was shorter than the target had told, such as a log cut during the copy.
- `scp_pull` and FTP uploads write beside an existing file and replace it once the new
  one is whole, as `push`, `pull` and the Files page always did: one that was cut off
  left half a file in its place.
- Paths longer than 260 characters work also where Windows does not allow them to every
  program. `pull` saves "Readme" and "README" of one folder as two files, as the
  Files page does, and takes a folder or a drive's root as the place for a file.
- The progress does not stand at 0 %: a small file ends at 100 %, a folder upload counts
  all its bytes, and a folder download shows its files and bytes. A file whose size the
  target tells as 0 (`/proc`, shared memory) is searched for its end; it is as fast
  as any other, and where no end is found the page says "size not known".
- A session opened from the Sessions panel takes the typing at once. A box of the Files
  page came up for a moment as a window of its own and took the keyboard with it.
- The Logs page followed nothing by default: on a QNX target it ran `slog2info`, which
  prints once and ends. Its list begins with the commands that follow (`journalctl -f`,
  `slog2info -w`); those that print what is there and end are marked "prints once",
  and "finished: printed once" is said when they have.
- The line that sets up the prompt is not shown on a slow target either, where its echo
  comes letter by letter and late.
- New session is a button at one spot, left of the tabs and over the open session's Pages,
  with no session open too; where there is little room it is a "+".
- The tabs begin over the open session's page, right of its Pages and Actions, and Quick
  connect gets narrower before the tabs are scrolled.
- Check marks in the menus are larger and show in both themes. "Sessions", "Work area",
  "Split / unsplit" and "Show / hide the log" have a box that says whether they are open.
  The log's close button is a button you can see.
- `ShellCentralHost`: a host that deleted the widget while Shell Central was still
  starting in it could end with it (a crash). What the start has to say no longer goes
  through the widget.
- A command's last line without a line end stays readable. Some shells (QNX's) write
  their prompt over its first characters, so that "BUILD_…" read "# ILD_…".
- Save on the Logs page shows the saved card with Open and Show in folder, as the
  terminal's Save output does.
- A target that starts no programs in a plain exec session, or whose user has no home
  folder, is normal: the log has no warnings about it.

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
