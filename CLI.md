# Shell Central command-line reference

Everything the `shellcentral` command can do. `tests/test_cli_docs.py` compares this
file with the real parser, so every command and every option below exists, and
nothing that exists is missing here.

```text
shellcentral <command> [options]        # or: python -m shellcentral <command> [options]
shellcentral --help                     # the command list
shellcentral <command> --help           # one command's options
shellcentral --version                  # or -V
```

Installed entry points: `shellcentral` (this CLI), `shellcentral-gui`, `shellcentral-setup`,
`shellcentral-docs`, `shellcentral-shortcut`.

- [Conventions](#conventions): credentials, saved sessions, JSON, exit codes
- [Connection options](#connection-options)
- Remote commands: [run](#shellcentral-run) · [sudo](#shellcentral-sudo) ·
  [stream](#shellcentral-stream) · [info](#shellcentral-info) · [ls](#shellcentral-ls) ·
  [push](#shellcentral-push) · [pull](#shellcentral-pull) · [forward](#shellcentral-forward) ·
  [copy-id](#shellcentral-copy-id)
- Serial: [list-serial](#shellcentral-list-serial) ·
  [serial-monitor](#shellcentral-serial-monitor) · [serial-ssh](#shellcentral-serial-ssh) ·
  [scan-ports](#shellcentral-scan-ports)
- Setup: [setup-server](#shellcentral-setup-server) ·
  [install-ssh-remote](#shellcentral-install-ssh-remote) · [diagnose](#shellcentral-diagnose)
- Keys and credentials: [store-credential](#shellcentral-store-credential) ·
  [keygen](#shellcentral-keygen) · [sessions](#shellcentral-sessions)
- The app: [gui](#shellcentral-gui) · [docs](#shellcentral-docs) ·
  [shortcut](#shellcentral-shortcut) · [check-update](#shellcentral-check-update) ·
  [version](#shellcentral-version)

## Conventions

### Credentials

A password is never taken from the command line (it would show up in the process
list and the shell history). It comes from, in this order:

1. `--use-stored`: the OS credential vault (see [store-credential](#shellcentral-store-credential));
2. `--password`: a hidden prompt;
3. `--password-stdin`: one line read from standard input, for scripts;
4. the `SHELLCENTRAL_PASSWORD` environment variable;
5. the password stored with a saved session, when `--session` is used.

With none of these, Shell Central logs in with your SSH key (`--key`, the SSH agent,
or the default keys in `~/.ssh`) and, failing that, tries a blank password, which
is what many lab targets use. `--passwordless` restricts it to keys.

A jump host's password comes from `SHELLCENTRAL_JUMP_PASSWORD` or, with `--session`,
the session's own jump password, else the shared one from the GUI's Settings
(also when `--jump-host` adds a jump host to a session saved without one).

```bash
echo "$PW" | shellcentral run --host 10.0.0.5 --user root --password-stdin uname -a
SHELLCENTRAL_PASSWORD=secret shellcentral run --host 10.0.0.5 --user root uname -a
```

### Saved sessions

`--session NAME` (or `-s NAME`) uses a session saved in the GUI: its host, port,
user, key file, jump host, host-key setting and stored passwords. Any connection
flag given as well overrides that one value. [`shellcentral sessions`](#shellcentral-sessions)
lists the names.

```bash
shellcentral run -s lab-qnx slog2info
shellcentral pull -s lab-qnx /var/log/messages ./messages.txt
```

### JSON output

Commands that print data take `--json` and then print one JSON document on
standard output; progress and messages always go to standard error, so the
output can be piped.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | the operation failed (cannot connect, wrong password, transfer error, …) |
| 2 | bad usage or a missing prerequisite (no target, unknown session) |
| 130 | interrupted with Ctrl+C |
| other | `run` and `sudo` return the remote command's own exit code |

Expected failures print `ERROR: …` on standard error; they do not end in a
traceback.

### Output encoding

Output that is redirected to a file or piped is written in the system's code
page (cp1252 on most Windows PCs), so a program reading it decodes it as usual.
A character that code page cannot hold, such as the `●` of `systemctl status` or
the `�` a serial port shows for a garbled byte, is written as `?`; it never stops
the command. Set `PYTHONUTF8=1` (or `PYTHONIOENCODING=utf-8`) to get UTF-8 with
every character instead.

### State folder

Saved sessions and settings live in `~/.shellcentral`. Set
`SHELLCENTRAL_HOME` to use another folder.

## Connection options

Every command that connects to a host accepts these:

| Option | Meaning |
|---|---|
| `-s NAME`, `--session NAME` | use a session saved in the GUI |
| `--host HOST` | host name or address (required unless `--session` is given) |
| `--port PORT` | SSH port, default 22 |
| `--user USER` | login user |
| `--domain DOMAIN` | Windows domain, for `DOMAIN\user` logins |
| `--key FILE` | private key file |
| `--password` | prompt for the password |
| `--password-stdin` | read the password from standard input |
| `--use-stored` | read the password from the OS credential vault |
| `--service NAME` | credential-vault namespace, default `shellcentral` |
| `--passwordless` | keys / agent only; never send a password |
| `--jump-host HOST` | connect through this jump host (bastion) |
| `--jump-user USER` | user on the jump host |
| `--jump-port PORT` | SSH port of the jump host, default 22 |
| `--host-key-policy POLICY` | `auto` (default: accept new keys, reject changed ones), `reject` (known hosts only), `warn`, or `ignore` (lab devices that get re-imaged) |
| `--legacy` | also offer old key-exchange and cipher algorithms (old ECUs) |
| `--timeout SECONDS` | how long a remote command may run |
| `--no-fast-auth` | probe keys and the agent even when a password is given |
| `--json` | machine-readable output |

## Remote commands

### `shellcentral run`

Run a command on the remote host. Its output is printed as it was produced
(stdout to stdout, stderr to stderr) and its exit code becomes the exit code.

```bash
shellcentral run --host 10.0.0.5 --user root uname -a
shellcentral run --host 10.0.0.5 --user root "ls -l /tmp | head"
shellcentral run -s lab-qnx --timeout 20 --json pidin info
```

Arguments are joined with spaces, as `ssh` does. To keep a command's own quoting
or to use pipes and `&&`, pass it as one quoted argument. A `--` before the
command ends Shell Central's options and is not sent (`shellcentral run --host h -- ls -la`;
the same goes for `sudo` and `stream`). With `--json` the
result is `{command, exit_code, stdout, stderr, duration, host, started_at}`.
A command still running after `--timeout` seconds is stopped and reported as an
error.

Options: the [connection options](#connection-options).

### `shellcentral sudo`

Run a command through `sudo`. The connection's password is sent to sudo only if
sudo asks for one, so it never appears in the output. The exit code is the
command's.

```bash
shellcentral sudo --host 10.0.0.5 --user admin --password mount -o remount,rw /
```

| Option | Meaning |
|---|---|
| `--pty` | allocate a terminal, for hosts whose sudoers has `requiretty` |

Plus the [connection options](#connection-options).

### `shellcentral stream`

Run a command that keeps printing (`tail -f`, `journalctl -f`, `slog2info -w`)
and show its lines live until it ends or you press Ctrl+C.

```bash
shellcentral stream --host 10.0.0.5 --user root --match "error|fail" --save run.log slog2info -w
shellcentral stream -s lab-qnx --match "login:" --stop-on-match "cat /dev/ser1"
```

| Option | Meaning |
|---|---|
| `--match REGEX` | count the lines that match (reported at the end) |
| `--save FILE` | also append every line to this local file |
| `--stop-on-match` | stop as soon as a line matches |

Plus the [connection options](#connection-options).

### `shellcentral info`

Connect and report what kind of system the host is (`linux` or `windows`).

```bash
shellcentral info --host 10.0.0.5 --user root --json
```

Options: the [connection options](#connection-options).

### `shellcentral ls`

List a remote folder over SFTP: permissions, size, modification time, name,
folders first. The path defaults to the login folder.

```bash
shellcentral ls --host 10.0.0.5 --user root /var/log
shellcentral ls -s lab-qnx --json /tmp
```

Options: the [connection options](#connection-options).

### `shellcentral push`

Upload a file, or a folder with `--recursive`, over SFTP. Missing remote folders
are created.

```bash
shellcentral push --host 10.0.0.5 --user root app.bin /opt/app/app.bin
shellcentral push -s lab-qnx --recursive ./build /tmp/build
```

| Option | Meaning |
|---|---|
| `--recursive` | upload a folder and everything in it |

Plus the [connection options](#connection-options).

### `shellcentral pull`

Download a file, or a folder with `--recursive`, over SFTP. A download that
fails part-way does not leave a partial file behind.

```bash
shellcentral pull --host 10.0.0.5 --user root /var/log/messages ./messages.txt
shellcentral pull -s lab-qnx --recursive /var/log ./logs
```

| Option | Meaning |
|---|---|
| `--recursive` | download a folder and everything in it |

Plus the [connection options](#connection-options).

### `shellcentral forward`

Open a local port that leads, through the SSH connection, to a host and port
reachable from the remote side (`ssh -L`). It runs until Ctrl+C or until the
connection drops.

```bash
shellcentral forward --host gateway --user me --local-port 8080 --to-host 192.168.7.2 --to-port 80
```

| Option | Meaning |
|---|---|
| `--local-port PORT` | the port to open on this machine |
| `--to-host HOST` | the destination, as seen from the SSH server |
| `--to-port PORT` | the destination port |

Plus the [connection options](#connection-options).

### `shellcentral copy-id`

Add a public key to the remote account's `~/.ssh/authorized_keys`, so later
logins need no password (`ssh-copy-id`). For Linux / QNX hosts.

```bash
shellcentral copy-id --host 10.0.0.5 --user root --password
shellcentral copy-id -s lab-qnx --public-key ~/.ssh/lab.pub
```

| Option | Meaning |
|---|---|
| `--public-key FILE` | the `.pub` file; default `~/.ssh/id_ed25519.pub`, then `~/.ssh/id_rsa.pub` |

Plus the [connection options](#connection-options).

## Serial

### `shellcentral list-serial`

List the serial / COM ports on this machine.

```bash
shellcentral list-serial
shellcentral list-serial --json
```

| Option | Meaning |
|---|---|
| `--json` | machine-readable output |

### `shellcentral serial-monitor`

Show what arrives on a local serial port, live, until Ctrl+C.

```bash
shellcentral serial-monitor --port COM5 --baud 115200 --match "login:" --save console.log
```

| Option | Meaning |
|---|---|
| `--port PORT` | the port, e.g. `COM5` or `/dev/ttyUSB0` |
| `--baud RATE` | baud rate, default 115200 |
| `--match REGEX` | count the lines that match |
| `--save FILE` | also append every line to this local file |
| `--stop-on-match` | stop as soon as a line matches |
| `--timeout SECONDS` | stop after this long |

### `shellcentral serial-ssh`

Monitor a serial port that is plugged into the *remote* machine, over SSH. The
command's own reader on that machine is stopped when it ends. A port that
another program — or an Shell Central session in the GUI — holds is not taken: the
command says it cannot open it. `--force` first stops a stale Shell Central reader of
the port (one an earlier run left behind on Windows), never another program.

```bash
shellcentral serial-ssh --host rdp-box --user me --password --device COM4 --baud 115200
shellcentral serial-ssh -s rdp-box --device COM4 --send "reset" --match "U-Boot" --stop-on-match
```

| Option | Meaning |
|---|---|
| `--device PORT` | the remote port, e.g. `COM4` or `/dev/ser1` |
| `--baud RATE` | baud rate, default 115200 |
| `--match REGEX` | count the lines that match |
| `--save FILE` | also append every line to this local file |
| `--stop-on-match` | stop as soon as a line matches |
| `--send TEXT` | write this line to the port before monitoring |
| `--force` | first stop a stale Shell Central reader holding the port (Windows) |

Plus the [connection options](#connection-options).

### `shellcentral scan-ports`

List the serial ports on the remote machine (COM ports with their friendly names
on Windows, device nodes on Linux / QNX).

```bash
shellcentral scan-ports --host rdp-box --user me --password
shellcentral scan-ports -s rdp-box --json
```

Options: the [connection options](#connection-options).

## Setup

### `shellcentral setup-server`

Install and start OpenSSH Server on *this* Windows machine from the copy bundled
with Shell Central (no internet needed), and open the firewall. Windows asks for
Administrator rights.

```bash
shellcentral setup-server
shellcentral setup-server --port 2222
```

| Option | Meaning |
|---|---|
| `--port PORT` | the port sshd should listen on, default 22 |
| `--install-pip` | also install Shell Central with pip on this machine |

### `shellcentral install-ssh-remote`

Install OpenSSH Server on *another* Windows machine over WinRM, uploading the
bundled copy. The account must be a local administrator there, and WinRM must be
reachable. The password comes from `--use-stored`, `--password` or
`--password-stdin` (see [Credentials](#credentials)); without one of them it is
asked for with a hidden prompt. `SHELLCENTRAL_PASSWORD` is used only when there is
no terminal to ask on (a script, CI): it is usually set for the SSH targets, and
a wrong password sent to a domain account counts toward locking it. With no
password and no terminal the command stops with exit code 2. Where the password
came from is printed on standard error.

The install step is stopped after `--timeout` seconds (default 600), each
smaller step (a probe, the upload) after two minutes, and reported as an error.
A failure names its step and the remote PC's own words. If nothing answers on the
WinRM port, the command says so within seconds.

```bash
shellcentral install-ssh-remote --host 10.0.0.9 --user admin --domain CORP
echo "$PW" | shellcentral install-ssh-remote --host 10.0.0.9 --user admin --password-stdin
```

| Option | Meaning |
|---|---|
| `--host HOST` | the machine to install on |
| `--user USER` | a local-administrator account on it |
| `--domain DOMAIN` | Windows domain of that account |
| `--ssh-port PORT` | the port sshd should listen on, default 22 |
| `--winrm-port PORT` | WinRM port, default 5985 |
| `--password` | prompt for the password |
| `--password-stdin` | read the password from standard input |
| `--use-stored` | read the password from the OS credential vault |
| `--service NAME` | credential-vault namespace, default `shellcentral` |
| `--timeout SECONDS` | how long the remote install step may run, default 600 |

### `shellcentral diagnose`

Check whether a host's SSH port can be reached, without logging in. Exit code 0
if it can, 1 if not; the message says whether the host looks up but has no SSH
server.

```bash
shellcentral diagnose --host 10.0.0.5
shellcentral diagnose --host 10.0.0.5 --port 2222 --json
```

| Option | Meaning |
|---|---|
| `--host HOST` | the host to probe |
| `--port PORT` | its SSH port, default 22 |
| `--json` | machine-readable output |

## Keys and credentials

### `shellcentral store-credential`

Save a password in the OS credential vault (Windows Credential Manager, macOS
Keychain, Secret Service) for `--use-stored`. The password is asked for with a
hidden prompt.

```bash
shellcentral store-credential --user root --host 10.0.0.5
shellcentral run --host 10.0.0.5 --user root --use-stored uname -a
```

| Option | Meaning |
|---|---|
| `--user USER` | the account |
| `--domain DOMAIN` | Windows domain of the account |
| `--host HOST` | store it for this host only (recommended); without it, one entry is shared by every host for that user |
| `--service NAME` | vault namespace, default `shellcentral` |

### `shellcentral keygen`

Generate an RSA key pair: the private key at the given path and the public key
next to it as `<path>.pub`. The public key line is printed.

```bash
shellcentral keygen ~/.ssh/lab
shellcentral copy-id --host 10.0.0.5 --user root --password --public-key ~/.ssh/lab.pub
shellcentral run --host 10.0.0.5 --user root --key ~/.ssh/lab uname -a
```

| Option | Meaning |
|---|---|
| `--bits N` | key size, default 3072 |
| `--comment TEXT` | the comment at the end of the public key, default `shellcentral` |
| `--passphrase-stdin` | read a passphrase for the key from standard input |
| `--force` | overwrite an existing key file |

### `shellcentral sessions`

List the sessions saved in the GUI. Their names work with `--session`.

```bash
shellcentral sessions
shellcentral sessions --json
```

| Option | Meaning |
|---|---|
| `--json` | machine-readable output |

### `shellcentral settings`

List, read or change the GUI's settings. The GUI need not run, and no PySide6 is
needed; one that runs takes a change in when it next reads its settings.

```bash
shellcentral settings                              # all of them, as `settings list`
shellcentral settings get term_font_size
shellcentral settings set term_font_size 12
shellcentral settings set highlight_keywords off
shellcentral settings set machines '[{"name": "Lab", "host": "10.0.0.20"}]'
shellcentral settings set jump_password            # asks for it
```

A value is checked as in the Settings dialog; a wrong one changes nothing and ends
with exit code 2. A password is never printed (`(set)` or `(not set)`) and not taken
as an argument, where other programs could read it.

| Option | Meaning |
|---|---|
| `--json` | machine-readable output |
| `--password-stdin` | `set`: read the password from standard input |

## The app

### `shellcentral gui`

Open the graphical app. Same as the `shellcentral-gui` entry point (and the bundled
`shellcentral-gui.exe`, which takes the same options).

The options make it run inside another application, whatever its UI toolkit
([EMBEDDING.md](EMBEDDING.md) has the protocol and examples):

| Option | Meaning |
|---|---|
| `--embed WINDOW` | native handle of the window to live in (an HWND on Windows, decimal or `0x…`); Shell Central fills it and follows its size |
| `--control stdio` | take commands and send events as JSON lines on stdin / stdout |
| `--hide PARTS` | comma-separated parts not to show: `menu_bar`, `ribbon`, `sidebar`, `log_dock`, `status_bar`, `home` |
| `--theme NAME` | a theme name, or `inherit` for no Shell Central styling |
| `--hosting child\|owned` | with `--embed`: a child window of that one (the default), or a window of its own kept exactly over it (Windows) |
| `--frameless` | without `--embed`: a frameless window, hidden until the host places and shows it |
| `--layout standard\|compact` | View › Layout, for this run |
| `--font-family NAME`, `--font-size POINTS` | the font of Shell Central's own text (8 to 12 points), for this run; the terminals keep theirs |

`--hide` and `--theme` need `--embed` or `--control`.

```bash
shellcentral-gui --embed 0x1A2B3C --control stdio --hide log_dock
```

### `shellcentral docs`

Open the documentation in a browser. Same as `shellcentral-docs`.

### `shellcentral shortcut`

Create the Desktop and Start-Menu shortcuts (Windows). Same as
`shellcentral-shortcut`.

### `shellcentral check-update`

Compare the installed version with the latest release on PyPI. Exit code 1 if
PyPI could not be reached.

```bash
shellcentral check-update
shellcentral check-update --json
```

| Option | Meaning |
|---|---|
| `--json` | machine-readable output: `{installed, latest, update_available}` |

### `shellcentral version`

Print the version. Same as `shellcentral --version`.
