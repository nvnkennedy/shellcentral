# Changelog

All notable changes to Shell Central, from 1.3.0 on. Dates are ISO-8601.

## 1.8.0 — 2026-12-23

### Changed
- **Every size has its exact bytes at hand.** Sizes are counted in 1024s, as Windows
  Explorer and `ls -lh` count (1 MB = 1,048,576 bytes): a 501,234,567-byte file is
  478.0 MB here, where a phone or a website, counting in 1000s, says 501 MB. The Size
  column of the remote and PC lists and of the Transfers panel says so in its header's
  tooltip, and a size of 1 KB and more has its exact bytes in its cell's tooltip
  ("501,234,567 bytes"). What a finished copy tells - the line when it is done, the
  notification, the Transfers report, a saved file's card and the `push` / `pull`
  result of the command line - gives the exact bytes after the size: "478.0 MB ·
  501,234,567 bytes", or just "15 bytes" under 1 KB; progress while a copy runs shows
  the size alone. The same goes for a terminal's history size in Copy all, the free
  space and the file's size when a target has no room for an upload, and the size of
  the OpenSSH package sent over WinRM. Every size is worked out by the same code, so
  the lists, the Transfers panel and the command line always give the same number; the
  `push` / `pull` line writes its speed the same way ("8.2 MB/s").

### Added
- **`exact_bytes`, `size_text`, `size_and_bytes`, `size_tip` and `SIZE_COUNTING` in
  `shellcentral.results`**, for a host program that shows sizes the same way.

## 1.7.1 — 2026-12-22

### Fixed
- **The window keeps answering when a copy ends with a program.** After a large setup `.exe`
  was downloaded, the window stood still for seconds ("not responding") until the copy was
  done: the local pane asked Windows for the new file's own icon on the window's thread, and
  Windows opens the file for it - which Windows Defender holds until it has scanned a program
  just written. Those pictures (programs, icons, folders) are now looked up on the shell's
  thread, as the remote pane's are; the row shows the plain icon until its own is in.

## 1.7.0 — 2026-12-21

### Fixed
- **A serial port that is not there is no longer called "in use".** A port that
  does not exist (the adapter unplugged, the board switched off, or Windows gave it
  another number) brought up "in use by another program - Shell Central cannot see
  which". The serial tab now goes by what the engine says the error is, not by the
  words "could not open", which both errors share. A missing port says so: plug in
  the adapter (or switch on the board), or it has another number now, with the
  serial ports there are now; then open the session again. A port in use still
  asks about the program that holds it. Any other error opening a port (a Linux
  port without the right group, for one) is shown as it is, not as a port in use.
- **What a failed serial open is, by Windows' own error number.** A port held as
  some USB-serial drivers report it (Windows errors 33, 170 and 2404, as the
  serial-over-SSH check already knew) counts as in use. A hung adapter ("a device
  attached to the system is not functioning"), a device that is not ready, or a
  timeout no longer counts as in use: Windows' number decides, not the wording
  around it.

## 1.6.0 — 2026-12-21

### Added
- **"↓ Latest" in every log and terminal.** The app's Log, a session's Logs, and
  the SSH, serial and local terminals follow the newest line while they are at the
  bottom. Scrolled up, they stay where you are while lines keep coming. The
  **↓ Latest** button in the row shows which: greyed while following; enabled
  while scrolled up, with how many lines came meanwhile (**↓ Latest (+12)**).
  A click, scrolling back to the bottom, or Ctrl+End (in the logs) goes back to
  the newest line and follows again. Pause in the Logs tab stays as it was.

### Changed
- The app's Log follows only while it is right at the bottom (before: within four
  lines of it), so a view scrolled up a little stays where it is too. What you
  select in it stays selected while new lines come in (it was dropped at each line).
- A log at its line limit (it drops its oldest lines) keeps the lines you are
  reading in view, and keeps following while it is at the bottom.

### Tests
- A local shell counts as quiet only after 1.5 s with no program of its own: one
  look before its start-up ran `groups` was taken for quiet (seen once on Linux).
- The terminal's painting speed, and the time the terminals share in one tick, are
  measured in the thread's own time, not the clock's: other programs on a busy PC
  took the clock past the limit.
- The remote editor's save test waits for the save to end before reading the file.
  Read while the test server was putting the new file in its place, the file could
  not be opened on Windows.

## 1.5.5 — 2026-12-21

### Fixed
- **"Close it and connect" no longer goes round in a loop.** When a serial port was
  in use, Shell Central asked the program holding it to close, waited 10 s and tried
  the port again, whether the program had closed or not. A program that did not
  close brought the same question back, again and again, and nothing said why. Now
  the port is tried again only once the program is gone. Otherwise Shell Central
  says why:
  - the program has no window that Shell Central can close. If it runs inside
    another program's window (as a tab), that program is named and brought to the
    front: close the port there.
  - it did not close in 10 s. It may be asking something in its own window, which
    is brought to the front.
  Only then is ending it offered: **End <program> (PID n)**. That one program is
  ended, by its number and its start time, never by its name; what it has open is
  lost. If it cannot be ended, the reason is shown, and the port is not tried
  again by itself. On Try again, while the same program (the same number and
  start) still holds the port, the reason and End come back instead of asking it
  to close again.

## 1.5.4 — 2026-12-20

### Changed
- **A local terminal's programs are looked up when asked.** What `busy`,
  `session_busy` and the close question name of a program a local terminal's shell
  started is now looked up on the GUI thread when asked, at most every 2 s. 1.5.3
  looked once a second, on a thread of its own for each local terminal, whether
  anyone asked or not.

### Fixed
- **A host bridge's busy check ends with Shell Central.** The half-second check
  behind `session_busy` kept running after Shell Central had shut down or the host
  had ended it. It now stops then.
- **The window no longer keeps a host bridge alive.** It held the bridge through its
  list of what runs where; it now holds it weakly.

### Tests
- **The test run collects garbage on the GUI thread, as Shell Central does.** Some
  test runs crashed in Qt's event loop (an access violation): Python's garbage
  collector, set off on a thread of the test SSH server, destroyed a host bridge a
  test had left behind, its busy check's timer still running. Shell Central's own
  processes (the desktop app, `--embed`, `--control`) already collect on the GUI
  thread only; the tests now do the same.

## 1.5.3 — 2026-12-19

### Added
- **A host can tell two sessions of one name apart.** A second session opened under
  the same name (`twin`) came back from `sessions`, `session_opened` and
  `confirm_close` with the same name and address as the first. Each now also has
  `title`, its tab's own name ("board (2)"). Feature `session_title`.
- **A running command counts as busy.** `busy` named running copies only. It now
  also names a program a local terminal's shell started that still runs (Windows
  and Linux, looked at once a second) and a host's `run` that has not ended. A
  command typed into an SSH or serial terminal is not named: whether one still runs
  there cannot be known. Shell Central's own close question names them too ("1
  command still running: …"). Feature `busy_commands`.
- **`session_busy` tells a host when that changes:** a copy or a command started or
  ended (a copy's progress alone sends none). Feature `busy_event`.

### Changed
- EMBEDDING.md names every flag that must be JSON `true` / `false` and the error a
  flag given as text gets, describes `title`, `busy` and `session_busy`, and lists
  all features.

## 1.5.2 — 2026-12-19

### Fixed
- **Explaining a refused upload writes nothing on the target.** To say why the target
  refused an upload, Shell Central made and removed an empty file in the destination
  folder and opened an existing destination file to append nothing, all before any
  click. It now only asks: the mount that holds the folder (`df`, through links) and
  whether `mount` lists it read-only; whether the user may write there (`[ -w ]`;
  root on BusyBox is told by the mount table); and the room left. A file in use is no
  longer named as the reason, because that cannot be told without opening the file
  to write.
- **An upload no longer replaces a file that came to its name meanwhile.** A new file
  is written under a temporary name and moved into place. When its name was last seen
  free a second or more before (a long upload, or a folder upload listed earlier),
  Shell Central looks again before the move; a file another program put there is left
  as it is ("… was not written: a file came there during the upload"), and the
  temporary copy is removed. This costs a folder upload one request more per new file
  once its listing is a second old.

## 1.5.1 — 2026-12-19

### Fixed
- **Inside a host's window, Shell Central's dialogs stay in front.** A click on the host
  put an open dialog of Shell Central's behind the host's window. When the host's window
  comes to the front, or covers one of Shell Central's dialogs while the host or Shell
  Central is in front, the dialog goes above it again, without taking the keyboard.

## 1.5.0 — 2026-12-19

### Added
- **A COM port in use names the program that has it.** "COM13 is in use by another
  application" said nothing more. The program is found (the port's device, then the
  open handles of the user's programs) and named with its file, process number and
  start time; "Close <program> and connect" asks only that process to close, as its
  own close button does, then opens the port. Cancel is the default. A program Windows
  does not show (run as administrator, another user) is said to be unknown, with Try
  again.
- **The close question names what it ends**: each open session with its kind, address
  and state, then the copies still running and the remote files not saved. Cancel is
  first and the default. The same inside a host's window, and a host's session rows
  (`sessions`, `confirm_close` with `detail`) carry `address` and `busy`.
- **A reconnect is one line per state, with the time**: "connection lost hh:mm:ss ·
  reconnecting for 30 s", "reconnected hh:mm:ss · was away m:ss", "SSH closed
  hh:mm:ss · Shift+R reconnects", each across the terminal and written once (no
  progress dots).
- An open request may give the parts of a session's name: `console`, `link`, `project`
  and `hu`. The tab's hover shows the unit, where the session goes and when it opened;
  Save all output and the Logs page offer `project_console_link_YYYY-MM-DD_HHMM`.
- Open requests take `focus` (default true: the new session gets the keyboard) and
  `twin` (a second session at once). In `features` as `open_focus`, `open_twin`,
  `session_labels`.
- The log names where a sign-in's time goes (TCP, the server's SSH hello, the keys,
  the password or key), and a channel that does not open says how many the connection
  has open.
- The start page's tiles and the Sessions panel's shell rows are enabled as their
  action is: a host locks them by the action.
- With the Black theme the title bars of Shell Central's own windows are dark.

### Fixed
- **Enter after a host's button opened a session opened another one**, each time: the
  new session did not get the keyboard. An open request gives it the keyboard while the
  host's window is in front and Shell Central's is shown. The same request again within
  two seconds, while its session still connects, is answered with that session.
- **Typing went nowhere after a unit lost power and came back.** Its connection stayed
  open on this side, and keys went into it until TCP gave up. Typed with no answer for
  3 s, the session checks the connection; a dead one is closed and the session
  reconnects. What is typed while there is no connection is not sent, then or later,
  and the terminal says so once.
- A reconnect asked while the old connection still ran could take the new one down:
  typing went nowhere right after "reconnected".
- Inside a host, a close message to Shell Central's window asks first while a session
  is open; it ended every session without a word.
- A job's result that arrived for a page that had just closed could fail with "Internal
  C++ object already deleted".
- A click queued just before a window shut down (a host closing it) opened a shell after
  it, which nothing closed.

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
