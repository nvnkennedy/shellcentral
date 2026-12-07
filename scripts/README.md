# shellcentral — full capability & usage guide

`shellcentral` is an extensive SSH / SFTP / SCP / FTP / **serial** automation
toolkit built on Paramiko, usable three ways from one install:

1. **Python API** — import and script it (test frameworks, automation).
2. **CLI** — `shellcentral …` / `python -m shellcentral …` (argument-driven).
3. **Qt (PySide6) GUI** — `shellcentral-gui` (every operation as a button; build a
   standalone `.exe` with the bundled Shell Central icon).

```bash
pip install shellcentral          # on Windows with PySide6-Essentials, for the GUI
pip install "shellcentral[gui]"   # Linux and macOS: also PySide6-Essentials
```
Batteries included: `paramiko`, `scp`, `pyserial`, `keyring`, `pywinrm` and
`pyte` are all pulled in automatically; PySide6 too on Windows (elsewhere it is
the `gui` extra).

---

## What it can do

| Capability | API | CLI |
|---|---|---|
| Run a command | `ssh.run("uname -a")` → `.text` / `.stdout` / `.exit_code` | `shellcentral run …` |
| Many commands | `ssh.run_many([...])` | — |
| sudo | `ssh.sudo("cmd", password)` | — |
| Interactive shell | `ssh.open_shell()` (send / read_until) | — |
| **Continuous logs** | `ssh.iter_lines(cmd)` / `ssh.stream(cmd, match=, save_to=)` | `shellcentral stream …` |
| Upload (SFTP) | `ssh.push(local, remote, recursive=)` | `shellcentral push …` |
| Download (SFTP) | `ssh.pull(remote, local, recursive=)` | `shellcentral pull …` |
| SCP transfers | `ssh.scp_push` / `ssh.scp_pull` | — |
| FTP / FTPS | `FTPHandler(...)` | — |
| Remote FS ops | `listdir/stat/mkdir/makedirs/rename/remove/chmod/read_text/write_text/walk` | — |
| **Serial (local)** | `SerialHandler("COM5").stream(...)` | `shellcentral serial-monitor …` |
| **Serial (remote/RDP)** | `ssh.serial_stream("COM5"/"/dev/ttyUSB0", match=, save_to=)` | — |
| List serial ports | `list_serial_ports()` | `shellcentral list-serial` |
| Jump host (RDP) | `SSHConfig(jump_host=…)` | `--`(set in API) |
| Parallel fleet | `SSHPool([...]).run("cmd")` | — |
| Credential vault | `CredentialStore`, `Secret`, `prompt_password` | `shellcentral store-credential …` |
| Connectivity check | `ssh.diagnose()` | `shellcentral info …` |
| Install OpenSSH (offline) | — | `shellcentral-setup` |
| Open docs | — | `shellcentral-docs` |
| GUI | — | `shellcentral-gui` |

Every action returns a structured result (`CommandResult`, `TransferResult`,
`ShellResult`) or, in safe mode, an `OperationResult`. Passwords are wrapped in
`Secret` and never appear in logs.

---

## Local vs Remote (via RDP / jump host)

The **only difference is the config** — every method is identical. Add a
`jump_host` to route through your RDP machine.

### Connect — local (direct)
```python
from shellcentral import SSHHandler, SSHConfig
cfg = SSHConfig(host="10.0.0.5", username="root", password="pw",
                host_key_policy="ignore")
with SSHHandler(cfg, quiet=True) as ssh:
    print(ssh.run("uname -a").text)
```

### Connect — via RDP (laptop → RDP machine → target)
```python
rdp = SSHConfig(host="10.0.0.22", domain="CORP", username="user", password="pw")
target = SSHConfig(host="10.0.1.91", username="root", password="pw",
                   jump_host=rdp, host_key_policy="ignore")
with SSHHandler(target, quiet=True) as ssh:
    print(ssh.run("uname -a").text)
```

### Files (SFTP) — local and via RDP (same calls)
```python
ssh.push("firmware.bin", "/tmp/firmware.bin")           # upload
ssh.pull("/var/log/messages", "messages.log")           # download
ssh.push("./build", "/tmp/build", recursive=True)       # folder up
ssh.pull("/etc/nginx", "./nginx", recursive=True)       # folder down
# with progress:
ssh.pull("/big.img", "big.img",
         callback=lambda done, total: print(f"\r{done}/{total}", end=""))
```
Via RDP: identical — the transfer rides the `jump_host` tunnel automatically.

### Continuous logs (slog2info / tail -f) with match + save
```python
ssh.stream("slog2info -w", on_line=print,
           match=r"error|fail", save_to="device.log", timeout=120)
```
Works local or via RDP. Output is auto-cleaned of ANSI escape codes.

### Serial
- **Port on the machine running the code (e.g. your laptop):**
  ```python
  from shellcentral import SerialHandler
  with SerialHandler("COM5", baudrate=115200, quiet=True) as ser:
      ser.write_line("version")
      ser.stream(on_line=print, match=r"login:", save_to="com5.log")
  ```
- **Port on a remote machine (via RDP/SSH):** auto-detects COM (Windows) vs
  `/dev/tty*` (Linux):
  ```python
  with SSHHandler(cfg_of_machine_with_port, quiet=True) as ssh:
      ssh.serial_write("COM5", "version", baudrate=115200)
      ssh.serial_stream("COM5", baudrate=115200, on_line=print,
                        match=r"login:", save_to="com5.log")
  ```

---

## CLI quick reference

```bash
shellcentral run    --host H --user U [--domain CORP] [--use-stored] uname -a
shellcentral push   --host H --user U ./build /tmp/build --recursive
shellcentral pull   --host H --user U /var/log ./logs --recursive
shellcentral info   --host H --user U --json
shellcentral stream --host H --user U --match "error|fail" --save run.log -- slog2info -w
shellcentral list-serial
shellcentral serial-monitor --port COM5 --baud 115200 --match "login:" --save c.log
shellcentral store-credential --user U --domain CORP --service my_lab
shellcentral-setup                 # install OpenSSH Server on THIS machine (offline)
shellcentral-gui                   # launch the GUI
shellcentral-docs                  # open the docs in a browser
```
Password options: `--password` (hidden prompt), `--use-stored` (OS vault),
`--key FILE`. Add `--json` for machine-readable output.

---

## GUI application

```bash
shellcentral-gui
```
A window with a Connection panel (incl. a "Via jump host (RDP machine)" toggle),
and tabs for **Command**, **Files (SFTP)**, **Serial**, and **Log stream** — each
operation is a button, and all commands, results, and live logs appear in one log
pane (with Clear / Save log). Opens the docs on first launch.

### Build the Windows app (with the Shell Central icon)
```bash
pip install "shellcentral[gui]" pyinstaller
python scripts/build_exe.py            # -> dist/shellcentral-gui/ and shellcentral/bin/shellcentral-gui.zip
python scripts/build_exe.py --onefile  # -> dist/shellcentral-gui.exe (the GitHub release download)
```
The wheel ships the one-folder app zipped; it is unpacked once per version, on
first use, to `%LOCALAPPDATA%\Shell Central\app-<version>\` and started from there
(`shellcentral/bundled.py`): the Desktop and Start-menu shortcuts run it, and so does
`shellcentral-gui` where PySide6 is missing. The single-file exe unpacks itself to the
temporary folder on every start, so it opens slower.
The bundled `shellcentral/assets/icon.ico` (a hub of six devices around a `>_`
prompt) is used as the executable and window icon. `python scripts/draw_icon.py`
draws it, every size from its own master, and writes the icon files of the package
and the website (`--preview DIR` also writes a sheet of every size to look at).

---

## Enabling SSH on a Windows / RDP machine (offline)

```bash
shellcentral-setup            # self-elevates, installs OpenSSH Server from the
                             # bundled ZIP (ARM64/Win64/Win32), starts sshd,
                             # opens the firewall, generates + fixes host keys
```
No Windows Update / internet needed. After this, connect to that machine over SSH
(directly or as a `jump_host`).

---

## Releasing (maintainers)

```bash
python scripts/release.py 2.1.2 --dry-run --wait-ci  # CI passed? checks, tests, build
python scripts/release.py 2.1.2 --skip-tests         # the same checks, then upload
```
It publishes only the tip of `main`, and only once CI has passed on it; the
steps are in CONTRIBUTING.md. twine asks for the PyPI token (or reads
`TWINE_PASSWORD`); it is never hard-coded.
