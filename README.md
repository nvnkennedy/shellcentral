<p align="center"><img src="https://raw.githubusercontent.com/nvnkennedy/shellcentral/main/shellcentral/assets/icon.png" width="112" height="112" alt="Shell Central icon"></p>

# Shell Central

[![PyPI](https://img.shields.io/pypi/v/shellcentral?label=PyPI)](https://pypi.org/project/shellcentral/)
[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://pypi.org/project/shellcentral/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://github.com/nvnkennedy/shellcentral/blob/main/LICENSE)

> **Shell Central is the successor of TurboSSH** (formerly TurboSSH), as a new
> project: `pip install shellcentral`. TurboSSH
> ([github.com/nvnkennedy/turbossh](https://github.com/nvnkennedy/turbossh),
> `pip install turbossh`) is archived and gets no more updates. Moving over:
> `import turbossh` becomes `import shellcentral`, the `turbossh…` commands become
> `shellcentral…`, `TurboSSHWidget` / `TurboSSHProcess` become `ShellCentralWidget` /
> `ShellCentralProcess`, and `TURBOSSH_…` environment variables become
> `SHELLCENTRAL_…`. Shell Central keeps its own settings and saved sessions (in
> `~/.shellcentral`), so it starts empty and both can be installed side by side.

SSH, serial, and SFTP for people who work on embedded and automotive boxes all
day. One toolkit, three ways to drive it: a **Python library** for your test
framework, a **command-line tool** for scripts, and a **desktop GUI** with a
real VT100 terminal. On Windows `pip install shellcentral` brings Qt (PySide6)
along, and a self-contained build of the GUI ships in the package too, so you
don't have to fight a Qt install to use it.

It came out of a specific headache: getting a shell on a QNX target that's only
reachable through a Windows RDP jump box, reading a debug board hanging off a
COM port on that same box, and pulling logs off the target — without juggling
three tools to do it.

```bash
pip install shellcentral          # library + CLI + the GUI launcher
shellcentral-gui                  # launch the GUI
```

Every feature below shows you all three ways to use it: **in a script**, **in
the GUI**, and **on the command line**.

## Contents

- [Install](#install)
- [The three interfaces, in 30 seconds](#the-three-interfaces-in-30-seconds)
- [Connecting](#connecting) · [Running commands](#running-commands) ·
  [Live logs](#live-logs) · [Files (SFTP / SCP)](#files-sftp--scp)
- [Serial ports](#serial-ports) · [Serial over RDP](#serial-over-rdp) ·
  [Scanning remote ports](#scanning-remote-ports)
- [Port forwarding](#port-forwarding) ·
  [Installing an SSH server](#installing-an-ssh-server) ·
  [Credentials](#credentials)
- [The GUI tour](#the-gui-tour) ·
  [Embedding the GUI](#embedding-the-gui-in-your-own-application) ·
  [CLI reference](#cli-reference) ·
  [Results & errors](#results--errors)
- [Architecture](https://github.com/nvnkennedy/shellcentral/blob/main/ARCHITECTURE.md) · [Changelog](https://github.com/nvnkennedy/shellcentral/blob/main/CHANGELOG.md)

---

## Install

```bash
pip install shellcentral
```

That gives you the `shellcentral` library, the `shellcentral` CLI, and `shellcentral-gui`.
On Windows pip installs PySide6 (its Essentials wheel) with it, and the GUI runs
from source. The Desktop and Start-menu shortcuts start the GUI's own Windows
build, which ships in the package: it is unpacked once per version, the first
time, to `%LOCALAPPDATA%\Shell Central\`. Where PySide6 has no wheel for your
Python (ARM64 Windows with Python 3.8) `shellcentral-gui` runs that build too. On
32-bit Python and on a free-threaded Python (3.13t, 3.14t), which have no
PySide6 wheels either, a plain `pip install shellcentral` quietly picks 1.0.0, the
last version without PySide6: install with `pip install --no-deps shellcentral`
and the dependencies in `requirements.txt` but PySide6 (the shortcuts and
`shellcentral-gui` then run the bundled build). On Linux and macOS, for the GUI:

```bash
pip install "shellcentral[gui]"
```

Python 3.8 or newer. Paramiko, scp, pyserial, keyring, pywinrm and pyte come
along automatically.

## The three interfaces, in 30 seconds

The library is one object, `SSHHandler`. By default it raises typed exceptions
(what you want in a test); pass `safe=True` and every call returns a result
object instead (what the GUI uses so a dropped socket logs a line instead of
crashing the window).

```python
from shellcentral import SSHHandler, SSHConfig

with SSHHandler(SSHConfig(host="192.168.1.50", username="root", password="…")) as ssh:
    print(ssh.run("uname -a").text)
```

The CLI wraps the same calls behind `shellcentral <command> --host … --user …`. The
GUI wraps them behind tabs and buttons. Nothing is GUI-only.

---

## Connecting

The starting point for everything. Direct, through a jump host, or to old gear
that needs deprecated crypto.

**In a script.** A connection is an `SSHConfig`. Nest one in `jump_host` to hop
through an RDP/Windows box first.

```python
from shellcentral import SSHHandler, SSHConfig

# direct
cfg = SSHConfig(host="10.0.0.5", username="root", password="…")

# through a jump host: laptop -> RDP box -> target
cfg = SSHConfig(
    host="target-ecu", username="root",
    jump_host=SSHConfig(host="10.0.0.20", username="CORP\\myuser", password="…"),
)

# an old ECU that only speaks legacy ciphers/kex
cfg = SSHConfig(host="10.0.0.9", username="root", enable_legacy_algorithms=True)

# lab gear that gets re-imaged constantly: skip host-key checking
cfg = SSHConfig(host="10.0.0.9", username="root", host_key_policy="ignore")

with SSHHandler(cfg) as ssh:
    ...
```

**Head units that log in without a password.** A QNX or RichOS head unit often
takes SSH's `none` login: no password and no key. Give no password (or
`password=""`) and no key file, and Shell Central tries `none` first, then a blank
password and your keys and agent, all on one connection. When you have keys
(`~/.ssh/id_*`, or an agent holding some), they go before the blank password: a
blank password is a "Failed password" line a fail2ban counts, and a strict
`MaxAuthTries` can run out before the right key. The server's answer to `none`
lists the methods it allows, so the others are skipped. Afterwards
`ssh.auth_method` says what worked: `"none"`, `"password"`,
`"empty-password"`, `"key"` or `"agent"`. Pass `allow_none_auth=False` to skip
the `none` attempt.

```python
ssh = SSHHandler(SSHConfig(host="10.0.0.9", username="root"))
ssh.connect()
ssh.auth_method                  # "none"
```

**Fast links and quick checks.** These settings tune the connection:
- `window_size` and `max_packet_size` set the SSH window and the largest packet
  of every channel. `window_size=2**26` (64 MiB) lets a 5 MB screenshot or a
  live audio stream through without waiting for window updates.
- `tcp_nodelay=True` sends small writes at once (touch events, request and
  reply).
- `keepalive_interval=5` shows a target that powered off as a dead connection
  within seconds.
- `max_retries=1` is exactly one attempt, with no retry and no wait: right for
  a check that runs every second.

```python
cfg = SSHConfig(host="10.0.0.9", username="root", window_size=2**26,
                tcp_nodelay=True, keepalive_interval=5, max_retries=1)
```

**Is the target up?** `ssh.check(timeout=5)` makes one full login on a
connection of its own, closes it, and says what happened. The handler's own
connection is left alone. It returns a dict with `ok`, `kind`, `seconds`,
`banner` (the server's version string) and `error`. `kind` is one of:
- `"ok"`: logged in;
- `"refused"`: the network is up, the SSH server is not (yet);
- `"reset"`: the connection was closed during the handshake;
- `"banner-timeout"`: connected, but no SSH greeting in time;
- `"auth-failed"`;
- `"timeout"`: no TCP answer;
- `"unreachable"`: no route to the host, or it is down;
- `"cancelled"` or `"error"`.

Lines a server prints before its SSH greeting are accepted. A boot watch can
count two or three `"ok"` in a row as booted, and three `"timeout"` or
`"unreachable"` in a row as off; `"refused"` and `"reset"` mean the target is
there. `check()` logs nothing below a warning, so it can poll every second.

```python
state = ssh.check(timeout=3)
if state["kind"] == "refused":
    print("network up, SSH server still starting")
```

`connect(cancel=stop)` stops at once when `stop` is set (see
[Running commands](#running-commands)).

**In the GUI.**
1. Click **New session → New SSH session…** in the tab row (or type `user@host` in
   **Quick connect**, top right, and press Enter).
2. **SSH** is picked as the connection type.
3. Fill in **Host**, **User**, **Password**. Tick **Connect through a jump
   host** if you need one (its fields pre-fill from Settings).
4. Tick **Enable legacy algorithms** for old ECUs, or leave **Ignore host key**
   on for lab boxes.
5. Click **OK** — it is saved, connects and opens a terminal tab.

The jump host you use most often goes in **Settings → Jump host** once, and
every session reuses it.

**On the command line.** The connection flags are shared by every command:

```bash
shellcentral run --host 10.0.0.5 --user root --password uname -a
#   --domain CORP     for CORP\user logins
#   --key id_rsa      key-based auth
#   --use-stored      pull the password from the OS vault (see Credentials)
```

---

## Running commands

Get an exit code and output back as a structured object — no parsing exit codes
out of stdout.

**In a script.**

```python
res = ssh.run("systemctl is-active sshd")
res.ok            # True if exit code == 0
res.text          # stdout, stripped
res.stderr        # stderr
res.exit_code     # the actual number
res.duration      # seconds it took

ssh.run("reboot", check=True)        # raise SSHCommandError on a non-zero exit
ssh.sudo("mount -o remount,rw /")    # sudo; the password is sent only if sudo asks
ssh.run_many(["sync", "reboot"])     # several commands over one channel
```

**Stopping a command.** Every blocking call takes `cancel`: a
`threading.Event`, or a callable that returns True to stop. It is checked at
least every 0.25 s. When it fires, the command's channel is closed (the remote
command gets SIGHUP) and the call comes back at once. The connection stays
usable.
- `run` returns its result with `cancelled=True` and the output so far; with
  `check=True` it raises `SSHCancelledError` instead.
- `stream` returns its dict with `"cancelled": True`.
- `open_shell().read_until(..., cancel=...)` returns a `ShellResult` with
  `cancelled=True`; the shell's channel is closed.
- `push` and `pull` raise `SSHCancelledError` and leave no partial file.
- `connect` raises `SSHCancelledError` and closes the half-made connection.

```python
import threading
stop = threading.Event()          # set it from a Stop button or another thread
res = ssh.run("long_test.sh", cancel=stop)
if res.cancelled:
    print(f"stopped after {res.duration:.1f} s")
```

**Targets whose exec sessions cannot start programs.** On some QNX head units
a plain exec session fails (`sh: mount: cannot execute`) while an interactive
login works. `ssh.run_login(command)` runs the command in a login shell with a
pty. It waits for the prompt, turns echo and the prompts off, runs the command
between markers, and returns its exit code and its output (no echoed input, no
prompts). Each call is a fresh login shell, and the command runs in a subshell
there, so a syntax error, `exit 3` or `set -e` ends only the command and its
status comes back. A shell that closes early raises `SSHConnectionError`;
`timeout` and `cancel` work as for `run`. The command is typed into a terminal,
so keep it free of tabs and control characters, and its lines under 4 KB. To make `run()` itself work this way, set
`command_mode`:
- `"login"` runs every command in a login shell;
- `"auto"` tries `uname` once per handler: by exec, then by exec with a pty,
  then in the login shell. The way that works is kept for the handler's life,
  and `ssh.command_way` says which it was.

```python
cfg = SSHConfig(host="10.0.0.9", username="root", command_mode="auto")
with SSHHandler(cfg) as ssh:
    ssh.run("mount").text         # works where exec alone cannot
    ssh.run_login("echo $PATH")   # one command in a login shell
```

**Binary streams.** `ssh.open_channel(command)` starts a command on a channel
of its own and returns the paramiko `Channel`. It is unbuffered and you read
the raw bytes: a screenshot sent with `cat`, or raw PCM audio from `parec`
(keep `pty=False`, so line ends are not translated). `ssh.exec_bytes(command,
on_bytes)` hands the bytes to your callback chunk by chunk and returns the exit
code and stderr; it takes `cancel` and `timeout` too. For anything else,
`ssh.transport` is the connection's paramiko `Transport`.

```python
with open("shot.png", "wb") as fh:
    ssh.exec_bytes("cat /tmp/shot.png", fh.write)
```

**In the GUI.** Open the session's **Terminal** tab and just type — it's a real
terminal, so arrow keys, Tab-completion and Ctrl-C all work. The **Quick**
buttons (top of the tab) fire common commands in one click; **Ctrl-C** sends an
interrupt; **Clear** wipes the screen.

**On the command line.**

```bash
shellcentral run --host H --user U uname -a
shellcentral run --host H --user U --json systemctl status sshd   # machine-readable
```

The CLI exits with the remote command's exit code, so it drops into shell
scripts cleanly.

---

## Live logs

Follow a command that never ends — `slog2info -w`, `journalctl -f`, `dmesg -w`,
`tail -f` — and react to it.

**In a script.** `iter_lines()` yields output as it arrives; `stream()` adds
regex matching and a tee-to-file.

```python
# print every line, stop the instant one matches
ssh.stream("slog2info -w", on_line=print, match=r"E/.*panic", stop_on_match=True)

# follow a log into a local file while watching for a string
result = ssh.stream("journalctl -f", save_to="boot.log", match="Started Target")
print(result["matched"], result["matches"])
```

**In the GUI.** Each SSH session has a **Logs** tab:
1. Pick a preset from the dropdown (`slog2info -w`, `journalctl -f`, …; those marked
   "prints once" show what is there and end) or type
   your own command.
2. Add a **regex filter** if you only care about some lines.
3. Click **Start**. Use **Pause**, **Clear**, and **Save…** as needed. The view
   follows the newest line; scroll up and it stays there while lines keep coming,
   and **↓ Latest** (with how many came meanwhile) goes back to the newest.

The log runs on a pseudo-terminal in the login's environment, so a tool that
buffers its output in a pipe still shows each line as it comes. A profile that is
missing or fails does not keep the command from running. On a QNX unit where only
a login can start programs, the log runs in a login shell of its own, never in your
terminal, and the page shows only the command's output.

The text has the terminals' font and size. Ctrl+wheel, Ctrl+Plus, Ctrl+Minus and
Ctrl+0 in the log change the size there and in every terminal.

The first time the page shows (or Start is pressed) it asks the target once which logs
it has; a look that fails is taken again at the next Start. The ones it lacks are grey
in the list, with the reason. If `journalctl` is missing, Start shows what there is
instead: `logread`, `dmesg` or `/var/log/messages` on Linux, and `sloginfo` for
`slog2info` on QNX. A command you type yourself always runs as typed. On a Windows
target the page asks nothing. A line of more than 10,000 characters is cut short in the
view; **Save** writes it whole.

**Stop**, and closing the session, end the command on the target too. If a command
fails, the page shows what ran, its exit code and its last lines of output. The
full text sent to the target is in the session log.

To follow a log of your own, put its command in **Log command** in the New / Edit
connection dialog. It is offered first on that session's Logs page.

**On the command line.**

```bash
shellcentral stream --host H --user U slog2info -w
shellcentral stream --host H --user U --match "panic" --save boot.log journalctl -f
```

Ctrl-C stops it.

---

## Files (SFTP / SCP)

A full remote filesystem, not just put and get.

**In a script.**

```python
ssh.push("dist/", "/opt/app", recursive=True)     # upload
ssh.pull("/var/log/messages", "logs/")            # download
ssh.listdir("/etc")
ssh.exists("/tmp/lock")
ssh.read_text("/proc/version")
ssh.write_text("/tmp/flag", "1")
ssh.makedirs("/opt/app/cache")
ssh.remove("/tmp/old")
for root, dirs, files in ssh.walk("/etc/network"):
    ...
```

SCP is there too — `ssh.scp_push(...)` / `ssh.scp_pull(...)` — for servers where
it's faster or SFTP is disabled.

`push` and `pull` take `cancel` too (see [Running commands](#running-commands)).
A cancelled transfer leaves the target file as it was, as a failed one does.

Starting SFTP cannot hang. A target that accepted the login but stopped
answering used to keep the caller waiting for an hour. Now SFTP has to start
within `sftp_start_timeout` seconds (20 by default; `open_sftp(timeout=...)` for
a client of your own). Past that, the connection is closed and
`SSHTimeoutError` is raised: "SFTP did not start within 20 s - the target
accepted the login but stopped answering". The next call reconnects.

A transfer leaves no half-written file under the real name. `push`,
`pull`, the GUI's uploads and downloads and the remote editor all write to a
temporary `.<name>.<n>.tsp` next to the target. They rename it over the target
once complete, keeping the old file's mode, owner and group, so a dropped VPN
link leaves the old file as it was. Where replacing would change what the file
is, or cannot be done, it is written in place as before, and the log says so.
That covers:
- a file with hard links;
- a device such as `/dev/null`;
- a folder you may not create files in;
- a bind mount;
- a disk with no room for a second copy, when the new file fits where the old
  one is. If it doesn't fit, the transfer fails and the old file is kept.

A folder that cannot rename files, such as QNX's shared memory (`/dev/shmem`, where
`/tmp` often points), gets the file straight under its name. Its size is compared at the
end and one that was cut off is removed, an older one it was written over too. Only a
dropped link can leave part of a file there. Files in shared memory are gone after a
restart.

A symlink stays a symlink, and the file it points at is the one replaced.

A folder goes on after a file that is refused. At the end `push` and `pull` raise
`SSHTransferError` with `copied` (how many files arrived) and `refused` (`{file: why}`).
A downloaded file is written to the drive and its size compared before the call
returns; `result.eject` names a removable drive to eject before it is unplugged.

**In the GUI.** Every SSH session has a **File transfer** page: a two-pane browser. Double-
click folders to navigate, use the buttons to upload, download, make a
directory, rename, or delete. Transfers run on their own channel, so a big copy
never freezes the terminal.

**On the command line.**

```bash
shellcentral push --host H --user U ./build /opt/app --recursive
shellcentral pull --host H --user U /var/log ./logs --recursive
```

---

## Serial ports

A serial port on the machine you're sitting at.

**In a script.**

```python
from shellcentral import SerialHandler, list_serial_ports

print(list_serial_ports())                        # what's plugged in

with SerialHandler("COM5", baudrate=115200) as ser:
    ser.write("version\n")
    ser.stream(on_line=print, match="login:")     # follow it
```

**Ports that come and go.** Pass `auto_reopen=True` to keep a session alive when
the port goes away while it is open: a USB console that is unplugged, or an ECU
power cycle that drops its USB-serial adapter.
- The handler closes the dead handle and tries to open the same port again,
  with the same settings, about once a second, until it is back or you call
  `close()`.
- Meanwhile reads do not raise. `read_available()` returns `b""` after its usual
  timeout, and `iter_lines()` and `stream()` keep going, still stopping on
  `stop_event` or their `timeout`.
- A write while the port is gone raises `SerialMissingError`, so your code
  decides whether to wait and send it again.
- When the port is back, an INFO line says how long it was gone, and
  `on_gap(started, ended)` is called with the two `time.time()` values. An
  exception from the callback is logged and ignored.

Errors are typed. `open()` raises `SerialBusyError` when another program has
the port open ("Access is denied", "Zugriff verweigert"), `SerialMissingError`
when there is no such port, and `SerialError` otherwise. Every `SerialError` has
a `kind` of `"busy"`, `"missing"` or `"error"`, and the OS error is chained.
Without `auto_reopen`, a port that goes away makes reads and writes raise
`SerialMissingError`.

One thread may read while another writes, also across a reopen. Reads take
turns with reads and writes with writes, each write goes out whole, a write
never waits behind a read that is waiting for data, and `close()` is safe from
any thread. `write_bytes` keeps its write timeout.

```python
from shellcentral import SerialHandler, SerialBusyError, SerialMissingError

def gap(started, ended):
    print(f"console was gone for {ended - started:.1f} s")

try:
    with SerialHandler("COM5", baudrate=115200, auto_reopen=True, on_gap=gap) as ser:
        for line in ser.iter_lines(timeout=600):   # survives ECU power cycles
            print(line)
except SerialBusyError:
    print("COM5 is open in another program")
except SerialMissingError:
    print("COM5 is not there")
```

`write()` gives up when no byte has gone out for `write_timeout` seconds (5 by
default), and its error says how many bytes were sent. A slow port does not
trigger it as long as bytes keep moving. With flow control (`rtscts`,
`xonxoff`, `dsrdtr`), the default is to wait as long as the device holds the
line, as 2.0 did. A USB virtual COM port (CDC-ACM) can hold writes back without
flow control while the device is busy. Pass `write_timeout=None` to wait there.

**In the GUI.** New session → **Serial** → pick the **Device** and **Baud** →
**OK**. The console is a native terminal: type straight into it.

**On the command line.**

```bash
shellcentral list-serial                              # list local ports
shellcentral serial-monitor --port COM5 --baud 115200 --match "login:"
```

---

## Serial over RDP

The automotive bread-and-butter: the debug board is plugged into the Windows
RDP box, not your laptop. Shell Central runs the serial bridge *on that box* and pipes
it back over SSH, as a native terminal.

**In a script.** Read the remote port with `serial_stream` (auto-detects COM vs
`/dev`), write to it with `serial_write`.

```python
# stream a COM port on the RDP machine, save the console to a file
ssh.serial_stream("COM4", baudrate=115200, on_line=print, save_to="console.log")

# send a line to it
ssh.serial_write("COM4", "reboot\n", baudrate=115200)
```

For a fully interactive, character-by-character session there's `serial_bridge()`
(it returns a raw channel you read/write), with `serial_in_use()` and
`serial_release()` around it — that's what the GUI drives.

**In the GUI.**
1. New session → **Serial**.
2. Tick **Port is on the RDP machine (connect to it remotely)**. The section
   above relabels to the **RDP machine** — fill in its IP, your Windows login,
   and password.
3. Click **Scan remote** to list that machine's COM ports, and pick yours.
4. Set the **Baud** and click **OK**.
5. You get a native terminal — type into it directly, with Tab-completion and
   Ctrl-C. If the port's already in use it asks before taking it, and it
   releases the port cleanly when you close the tab or the app.

**On the command line.**

```bash
shellcentral serial-ssh --host 10.0.0.20 --user "CORP\\myuser" \
    --device COM4 --baud 115200 --save console.log
#   --send "reboot"      write a line first
#   --match "login:"     flag matching lines
#   --force              first stop a stale Shell Central reader holding the port
```

A port that another program, or an Shell Central session in the GUI, holds is never
taken from it. The command says it cannot open the port.

---

## Scanning remote ports

Ask the box you're about to connect to which COM ports it actually has.

**In a script.**

```python
for p in ssh.remote_serial_ports():
    print(p["device"], "-", p["description"])
    # COM4 - Silicon Labs CP210x USB to UART Bridge (COM4)
```

**In the GUI.** It's the **Scan remote** button in the serial session dialog —
it fills the device dropdown for you.

**On the command line.**

```bash
shellcentral scan-ports --host H --user U
```

---

## Port forwarding

`ssh -L` and `ssh -R` tunnels through the same connection or jump host.

**In a script.**

```python
fwd = ssh.forward_local("10.0.0.9", 80, local_port=8080)   # -L
print(fwd.local_port)                                       # browse localhost:8080
# ... use it ...
fwd.close()

ssh.forward_remote(9000, "127.0.0.1", 3000)                 # -R
```

**On the command line.** Runs until you Ctrl-C:

```bash
shellcentral forward --host H --user U --local-port 8080 --to-host 10.0.0.9 --to-port 80
```

(The GUI doesn't expose forwarding yet — use the library or CLI.)

---

## Installing an SSH server

The catch with the RDP-jump-box workflow is that the box often doesn't have SSH
yet, and corporate networks block the Windows-Update path that would install it.
So Shell Central bundles the OpenSSH binaries (ARM64 / x64 / x86) and installs them
with zero downloads. It's a **one-time** install — `sshd` is registered as an
automatic service, so it's back on every reboot and listening at the login
screen. You don't re-run it.

**On the machine itself.**

```bash
shellcentral-setup                         # self-elevates, installs + starts sshd,
                                       # opens the firewall, fixes host keys
shellcentral setup-server --install-pip --port 22   # also pip-install shellcentral; custom port
```

Or in the GUI: the **SSH server** button → **This PC**. A window shows progress,
and the GUI tells you when `sshd` is listening, or which step failed and what
Windows said. Running it again repairs a broken or disabled install. Where a
company policy stops PowerShell scripts, the setup says so and changes nothing:
ask that PC's administrator.

**On a remote machine, from your laptop** (needs WinRM reachable on the target
and a local-admin account on it) — pushes the bundled OpenSSH over WinRM and
installs it there:

```bash
shellcentral install-ssh-remote --host 10.0.0.20 --user "CORP\\myuser"
```

Or in the GUI: the **SSH server** button → **A remote machine (WinRM)**.

**When a connection fails because the PC has no SSH server** (it refuses the SSH
port and Remote Desktop answers), the session shows a bar with **Set up SSH on
<PC>…**. Behind a jump host it names the PC that refused. The button looks whether
WinRM answers there. If it does, it asks for an administrator's login and installs;
if not, it opens Remote Desktop to the PC and has the two commands to run there.

The remote setup sends its scripts as plain text and the OpenSSH package as it is,
through WinRM's standard input, and compares the package's SHA-256. If that PC's
antivirus stops something, you see its message and the setup ends.

**In a script** (the remote, WinRM path):

```python
from shellcentral import enable_openssh_via_winrm_offline
enable_openssh_via_winrm_offline(
    "10.0.0.20", "CORP\\myuser", "password",
    openssh_dir="…/shellcentral/openssh", log=print)
```

---

## Credentials

Passwords belong in the OS vault, not in a script.

**In a script.**

```python
from shellcentral import CredentialStore, SSHHandler, SSHConfig

CredentialStore("my_lab").set("CORP\\myuser", "the-password")   # store once
pw = CredentialStore("my_lab").get("CORP\\myuser")              # later
ssh = SSHHandler(SSHConfig(host="…", username="myuser", password=pw))
```

Passwords are wrapped in a `Secret` that masks itself in logs and reprs, so they
don't bleed into your test output.

**In the GUI.** Saved-session passwords go straight into the OS keyring, never
plaintext on disk. Show/hide them with the eye icon in the dialog.

> **Terminal captures.** So *Save all output* can cover a whole session, the GUI
> tees each terminal to a temporary file under `~/.shellcentral/captures/`. These are
> deleted when the session closes cleanly and any strays older than a day are
> swept on startup — but a hard crash can leave a session's output on disk until
> the next launch. Don't type secrets into a terminal on a shared machine, or
> clear that folder yourself if you need to.

**On the command line.**

```bash
shellcentral store-credential --user myuser --domain CORP --host H --service my_lab
shellcentral run --host H --user myuser --domain CORP --use-stored --service my_lab uname -a
```

---

## The GUI tour

```bash
shellcentral-gui
```

- **One tab row** under the menu bar: **New session** (a "+" where there is little
  room), always at the left over the open session's Pages, then the session tabs (each
  with its kind's icon and a dot: amber while it connects, green, red when it is down).
  New session offers New SSH session, New serial session, Save a session without
  connecting (Ctrl+N), PowerShell (Ctrl+Shift+L) and Command Prompt, also as
  administrator, and Set up SSH server. At the right are **Quick connect**
  (`user@host[:port]`, a saved session's name or a COM port; Enter connects) and the
  **work area** button (F11: only the tabs and the page).
- **Sessions panel** (Ctrl+B, Ctrl+Shift+B in a terminal): PowerShell and Command
  Prompt first (one click; the shield opens them as administrator), then the sessions
  open now and the saved ones, each with its host or port below its name. It stands
  beside the page; the slim handle between the two, as tall as the page, hides and
  shows it with one click, and it stays as you left it. A double-click connects, the
  pin at a row's right lists a session first, and while nothing is saved a card there
  saves the first one. Right-click for open / edit / duplicate / delete.
  Sessions log in with a password, a key file, or your SSH agent.
- **Tabbed sessions**: each tab has a strip down its left edge. Under *Pages* are
  flat rows, the open one filled: **Terminal**, **Files** (file transfer) and **Logs**
  for SSH, **Terminal** for a serial or local terminal. Under *Actions* are round
  buttons: **Split** (sessions side by side), **Reconnect** for SSH, and **More**. A
  tab too narrow for the names shows the icons alone. The page's own buttons sit in
  one row above it. A new terminal starts with a three-line intro: Shell Central's name, then
  the session (its kind, name, address, OS or USB adapter, jump host). Nothing
  is sent to the target.
- A **start page** while no session is open (File → Start page brings it back as a
  tab): New SSH session, New serial session, PowerShell, Command Prompt, the two as
  administrator, Set up SSH server, and
  the shortcuts shown as keys. In a small window or an embedding host's slot the
  shortcuts go first, then the tiles' lines of text.
- **View → Layout**: Standard (names beside the icons) or Compact (icons
  only, slimmer rows), remembered.
- **Real terminal** — htop, vim, less render correctly and give the screen back
  when they exit. Select with the mouse, Ctrl+C copies a selection. The text is
  11 pt; Ctrl+wheel, Ctrl+Plus and Ctrl+Minus change it in every open terminal,
  and Shell Central remembers the size (Ctrl+0: back to 11). Every other key goes
  to the shell (the window's own shortcuts are Ctrl+Shift+T for a new session and
  Ctrl+Shift+W to close the tab).
- **↓ Latest**: a terminal follows the newest line; scrolled up, it stays where you
  are while output keeps coming, and **↓ Latest** in its row (with how many lines
  came meanwhile) goes back to the newest. The app's Log works the same way.
- **10,000 lines of scrollback** (configurable in Settings), and **Save all
  output**, which writes the whole session to disk, not just what's on screen.
- **Dual-pane file browser** — this PC on
  the left (with its drive box), the remote host on the right, both listing Name,
  Size, Date Modified and Permissions (and the remote Owner while the pane is
  wide enough; in a narrow pane Permissions and then the date step aside for the
  names), with `..` on top and `<DIR>` for folders, and Windows' own icon
  for each file type on both sides. Each pane has one row on top, so the lists
  get the height: its folder shortcuts (Home, Desktop and Downloads on this PC;
  the remote home, `/` and `/tmp`), its name and item count, the path, Up,
  Refresh and its buttons as icons: **New folder**, **New file**, **Open**,
  **Edit**, **Copy**, **Paste**, **Rename** and **Delete**. One click on `..`
  goes up. **New tab** opens another file browser on the same connection. Move
  files and folders with **Push →** and **← Pull**, by dragging between the
  panes or in from Explorer; sort by any column. Copy and Paste share one
  clipboard: pasted in the same pane it copies (on the remote host itself for
  remote files), pasted in the other pane it uploads or downloads. **Open** on a
  remote file opens a copy in this PC's app for it, and each save goes back to
  the remote (programs are never started; scripts open in Shell Central's editor);
  **Edit** (F4) opens a text file in Shell Central's editor, local or remote. The
  **Transfers** panel underneath appears with the first transfer and keeps the
  history with progress, speed, time left, cancel and retry.
- **Logs** tab — follow `journalctl -f` / `slog2info -w` (the list shows which logs
  the target has), filter by regex, lines coloured by level, Ctrl+F to find.
- **Local terminal** — PowerShell or Command Prompt (your shell on Linux / macOS)
  in a tab, next to the remote sessions. On Windows 10 1809 and later it is a
  real console: Tab completion, the shell's own line editing and history, and
  Ctrl+C. As administrator it opens in a window of its own, after Windows has asked:
  a program without those rights may not hold a shell that has them. Started as
  administrator itself, Shell Central opens such shells in its tabs.
- **Split view**: pages of several sessions side by side in a Split tab of their
  own — two hosts' terminals, or one's Terminal beside another's File transfer. Right-click
  a tab › Add to split (or Split for every session's terminal); closing the Split
  tab gives each page back to its tab.
- **Pinned sessions**: pin up to four (right-click a tab › Pin, or More › Pin) and
  they stay side by side in one tab: two next to each other, three and four in
  two rows. Each has its state, name and address on top, its pages as icons, and
  a button to maximise it (a double-click on its header does too) and to unpin it.
  Settings › Appearance › Sessions: **Auto** shows them side by side on a screen
  with 1600 × 900 or more of room and as ordinary tabs on a smaller one, also
  when the window moves between the two; **Compact** always shows tabs, **Pinned**
  always the grid. "Close other tabs" leaves pinned sessions open. A page of a
  pinned session can still go into the Split tab.
- **Toasts** in the corner for news that needs no click: connected, connection
  lost, a transfer's progress (with Cancel) and how it ended; a saved file with
  Open, Show in folder and Copy path; an error in red with Show log and Copy.
- **Menu bar** (File / Edit / View / Session / Themes / Help); the status bar's
  chips show the log (red, with a count, when an error came while it was
  hidden; click to show it), the sessions open and the version.
- **Check updates** compares with PyPI and, for a pip-installed copy, updates
  in place and reopens.
- Two themes, Black and White (one look with ADB Central), in the Themes menu,
  which also switches between them in one click; a desktop and Start-menu
  shortcut on first run.

## Embedding the GUI in your own application

The whole GUI can live inside another application and be driven from it —
whatever that application is written in. It looks and works exactly like the
desktop app, because it is the desktop app, running as a guest.

**Any toolkit, any language** (C# WinForms / WPF, C++, Electron, Java, Tk,
wxPython, PySide6 …): start Shell Central inside one of your windows and talk to it
over JSON lines on its stdin / stdout.

```text
shellcentral-gui.exe --embed <window handle> --control stdio
```

It fills that window and follows its size; you send `{"id": 1, "cmd":
"connect_ssh", "args": {…}}` and receive events such as `session_connected`.
From Python there is a ready-made client, no Qt needed:

```python
from shellcentral.embed_client import ShellCentralProcess

gui = ShellCentralProcess.launch(parent=frame.winfo_id())     # a Tk frame, a wx panel …
session = gui.connect_ssh("10.0.0.5", username="root", password="…")
gui.wait_for("session_connected", session)
gui.send_line(session, "uname -a")
```

Tested on Windows with Tk and C# WinForms hosts, using both the Python
package and the bundled exe; [examples/embed_host_tk.py](https://github.com/nvnkennedy/shellcentral/blob/main/examples/embed_host_tk.py)
and [examples/embed_host_winforms.cs](https://github.com/nvnkennedy/shellcentral/blob/main/examples/embed_host_winforms.cs) are complete
host applications.

**PySide6 applications** can also take the whole GUI as a plain `QWidget`, in
their own process (a PyQt5 or PyQt6 application embeds the Shell Central process
above instead: two Qt bindings cannot share one process):

```python
from shellcentral.gui import ShellCentralWidget

central = ShellCentralWidget(parent=self, log_dock=False)
tabs.addTab(central, "SSH")

session = central.connect_ssh("10.0.0.5", username="root", password="…")
session.connected.connect(lambda: session.send_line("uname -a"))
```

It behaves like a native part of the host: its theme stays inside the widget (or
it takes the host's look with `theme="inherit"`), its shortcuts only work while
the focus is in it, it never quits the application, and it closes its
connections by itself when the application quits or the widget is deleted. You
choose which parts show (menu bar, the tab row's tools, the Sessions panel, the
log, the status bar), can
put its commands on your own toolbar and its menus in your own menu bar, and get
signals for every session that opens, connects, drops or closes.

[EMBEDDING.md](https://github.com/nvnkennedy/shellcentral/blob/main/EMBEDDING.md) is the full reference, and
[examples/embed_demo.py](https://github.com/nvnkennedy/shellcentral/blob/main/examples/embed_demo.py) a complete host application.

## CLI reference

The full reference — every command, every option, exit codes — is in
[CLI.md](https://github.com/nvnkennedy/shellcentral/blob/main/CLI.md). In short:

Connection flags (`--host --user [--domain] [--key] [--password|--password-stdin|--use-stored]`)
are shared, and `--session NAME` (`-s`) uses a session saved in the GUI instead.

```bash
shellcentral run     --host H --user U uname -a
shellcentral stream  --host H --user U --match "panic" slog2info -w
shellcentral push    --host H --user U ./build /opt/app --recursive
shellcentral pull    --host H --user U /var/log ./logs --recursive
shellcentral info    --host H --user U --json

shellcentral serial-ssh  --host H --user U --device COM4 --baud 115200 --save log.txt
shellcentral scan-ports  --host H --user U
shellcentral forward     --host H --user U --local-port 8080 --to-host 10.0.0.9 --to-port 80

shellcentral list-serial
shellcentral serial-monitor --port COM5 --baud 115200

shellcentral sudo    --host H --user U --password mount -o remount,rw /
shellcentral ls      --host H --user U /var/log
shellcentral run     -s my-saved-session uname -a      # a session saved in the GUI
shellcentral sessions                                  # list those sessions

shellcentral install-ssh-remote --host H --user "DOMAIN\\admin"
shellcentral store-credential --user U --host H
shellcentral keygen ~/.ssh/lab && shellcentral copy-id --host H --user U --password --public-key ~/.ssh/lab.pub
shellcentral diagnose --host H                         # is the SSH port reachable?
shellcentral check-update

shellcentral-gui          # the GUI
shellcentral-gui --embed <window handle> --control stdio   # the GUI inside another app
shellcentral-setup        # install OpenSSH Server on THIS machine (offline)
shellcentral-shortcut     # (re)create the desktop / Start-menu shortcut
shellcentral-docs         # open the documentation
```

## Results & errors

- `CommandResult` — `.exit_code`, `.stdout`, `.stderr`, `.text`, `.duration`, `.ok`, `.cancelled`
- `TransferResult` — `.size_bytes`, `.duration`, `.human_speed`, `.files`
- `OperationResult` — the safe-mode wrapper: `bool(res)`, `.value`, `.error`,
  `.unwrap()`

Raise mode (the default) gives you typed exceptions to catch precisely —
`SSHConnectionError`, `SSHAuthenticationError`, `SSHTimeoutError`,
`SSHCommandError`, `SSHCancelledError`, `SSHTransferError`, `SerialError`
(with `SerialBusyError` and `SerialMissingError`), `WinRMError`,
`CredentialError`, all under `SSHError`. Safe mode (`SSHHandler(cfg, safe=True)`)
turns every call into an `OperationResult` instead.

## A real-world example

A hardware-in-the-loop check that reboots a target through the RDP box's serial
port and waits for it to come back:

```python
from shellcentral import SSHHandler, SSHConfig

def test_target_boots_clean(rdp_box, target):
    jump = SSHConfig(host=rdp_box.ip, username=rdp_box.user, password=rdp_box.pw)
    cfg  = SSHConfig(host=target.ip, username="root", jump_host=jump)
    with SSHHandler(cfg, safe=True) as ssh:
        ssh.serial_write("COM4", "reboot\n")
        res = ssh.serial_stream("COM4", match=r"login:", stop_on_match=True,
                                timeout=120, save_to="boot.log")
        assert res["matched"], "target never reached the login prompt"
        assert ssh.run("slog2info | grep -c FATAL").text.strip() == "0"
```

## Developer

Designed and developed by [Naveen Daniel Kennedy](https://github.com/nvnkennedy),
Test Automation Lead & Architect, Automotive Infotainment.

## License

Copyright (C) 2026 Naveen Daniel Kennedy

Shell Central is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License version 3 (GPL-3.0-only) as published by
the Free Software Foundation. It is distributed in the hope that it will be
useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [LICENSE](https://github.com/nvnkennedy/shellcentral/blob/main/LICENSE) for
the full text.

