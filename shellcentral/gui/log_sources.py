"""What the Logs page can show on a target, and the command that shows it.

No Qt here. :class:`LogTarget` asks a connection once (one exec) for its system
and its log tools; :func:`offers` says which of :data:`SOURCES` exist there and
why the others do not; :func:`build_command` is the exec string a log command
is sent as.
"""

from __future__ import annotations

import logging
import re
import shlex
import threading
from typing import Dict, NamedTuple, Optional, Tuple

# A log runs over a NON-login exec channel with a bare PATH, so a QNX target's
# tools (slog2info) are not found there: the usual folders are added to it.
_DIRS = ("/ifs/bin", "/ifs/usr/bin", "/ifs/usr/sbin", "/ifs/sbin", "/proc/boot",
         "/system/bin", "/system/xbin", "/usr/bin", "/usr/sbin", "/bin", "/sbin")


def _login_file(path: str) -> str:
    """Read the profile *path* (quoted for the shell) into this shell.

    ``.`` is a special builtin: in a POSIX sh (dash, bash as sh) a file it
    cannot read ENDS a shell that is not interactive, and so does a syntax
    error or an ``exit`` in the file. A login without a home folder (a head
    unit's root) has no ~/.profile, so the log command never ran. The file is
    looked for first, then read in a subshell, and only one that gets to its
    end there is read here."""
    quiet = "</dev/null >/dev/null 2>&1"
    return (f'if [ -r {path} ] && [ "$(. {path} {quiet}; echo read)" = read ]; '
            f'then . {path} {quiet}; fi; ')


# The login's environment, the PATH with the folders above, and no pagers
# (journalctl on a terminal would wait in `less`)
_ENVIRONMENT = (_login_file("/etc/profile") + _login_file('"$HOME/.profile"')
                + f'export PATH="$PATH:{":".join(_DIRS)}"; '
                + 'export SYSTEMD_PAGER=cat PAGER=cat GIT_PAGER=cat; ')

# the first line a log command prints: the process it runs in (Stop ends it)
_PID_LINE = re.compile(r"#shellcentral-logs (\d+)\Z")


class Source(NamedTuple):
    command: str
    system: str             # the only system that has it ("" = any may)


_MESSAGES, _SYSLOG = "/var/log/messages", "/var/log/syslog"
_LINUX, _QNX = "Linux", "QNX"
SOURCES = (
    Source("journalctl", _LINUX), Source("slog2info", _QNX), Source("dmesg", _LINUX),
    Source("journalctl -f", _LINUX), Source("slog2info -w", _QNX), Source("dmesg -w", _LINUX),
    Source("logread", _LINUX), Source("logread -f", _LINUX),
    Source("sloginfo", _QNX), Source("sloginfo -w", _QNX),
    Source(f"tail -F {_MESSAGES}", ""), Source(f"tail -F {_SYSLOG}", ""))
PRESETS = tuple(source.command for source in SOURCES)
_TOOLS = tuple(dict.fromkeys(command.split()[0] for command in PRESETS))
# what stands in for a source that is not there: the first of these that is
_ONCE = ("slog2info", "sloginfo", "journalctl", "logread", "dmesg")
_FOLLOW = ("slog2info -w", "sloginfo -w", "journalctl -f", "logread -f", "dmesg -w",
           f"tail -F {_MESSAGES}", f"tail -F {_SYSLOG}")

_BEGIN, _END = "shellcentral-target-begin", "shellcentral-target-end"


def probe_command() -> str:
    """One exec string that prints the system, where each tool is, which log
    files there are, and whether dmesg can follow. Only what the shell has
    built in, uname and dmesg's own help."""
    return (
        _ENVIRONMENT + f'echo {_BEGIN}; echo "os $(uname -s 2>/dev/null)"; '
        'if [ -d /proc/boot ]; then echo procboot; fi; '
        f'for t in {" ".join(_TOOLS)}; do p=$(command -v $t 2>/dev/null); '
        # no path: a builtin or an alias, or no `command` in this shell
        'case "$p" in /*) ;; *) q=$p; p=; '
        f'for d in {" ".join(_DIRS)}; do if [ -x $d/$t ]; then p=$d/$t; break; fi; done; '
        'if [ -z "$p" ] && [ -n "$q" ]; then p=$t; fi ;; esac; '
        'if [ -n "$p" ]; then echo "tool $t $p"; fi; done; '
        f'for f in {_MESSAGES} {_SYSLOG}; do if [ -e $f ]; then echo "file $f"; fi; '
        'if [ -r $f ]; then echo "read $f"; fi; done; '
        # (busybox has a dmesg without -w)
        'case "$(dmesg --help </dev/null 2>&1)" in *-w*) echo "follow dmesg" ;; esac; '
        f'echo {_END}')


class Found(NamedTuple):
    """What a target has."""
    system: str                     # "QNX", "Linux", … ("" = it did not say)
    tools: Dict[str, str]           # name -> its path
    files: Tuple[str, ...]
    readable: Tuple[str, ...]
    dmesg_follows: bool


def parse(output: str) -> Optional[Found]:
    """What the probe printed; None when it is not its whole answer."""
    lines = [line.strip() for line in output.replace("\r", "").split("\n")]
    if _BEGIN not in lines or _END not in lines:
        return None
    system, boot, tools = "", False, {}
    files, readable, follows = [], [], False
    for line in lines[lines.index(_BEGIN) + 1:lines.index(_END)]:
        kind, _, rest = line.partition(" ")
        if kind == "os":
            system = rest
        elif kind == "procboot":
            boot = True
        elif kind == "tool":
            name, _, path = rest.partition(" ")
            tools[name] = path
        elif kind == "file":
            files.append(rest)
        elif kind == "read":
            readable.append(rest)
        elif line == "follow dmesg":
            follows = True
    if not system and boot:          # (a QNX whose exec sessions start no uname)
        system = _QNX
    return Found(system, tools, tuple(files), tuple(readable), follows)


def offers(found: Optional[Found]) -> Dict[str, str]:
    """Each source's command -> "" when the target has it, else why not.
    Nothing is known (None): every one is offered."""
    return {source.command: _missing(source, found) if found is not None else ""
            for source in SOURCES}


def _missing(source: Source, found: Found) -> str:
    words = source.command.split()
    tool = words[0]
    if tool not in found.tools:
        if found.system in (_QNX, _LINUX) and source.system not in ("", found.system):
            return f"not on a {found.system} target"
        return f"{tool} not found on this target"
    if tool == "tail":
        file = words[-1]
        if file not in found.files:
            return f"{file} not found on this target"
        if file not in found.readable:
            return f"this login may not read {file}"
    if source.command == "dmesg -w" and not found.dmesg_follows:
        return "this target's dmesg cannot follow"
    return ""


def stand_in(command: str, found: Optional[Found]) -> str:
    """The source to show when the source *command* is not on the target: the
    first of its kind (one that follows, for one that follows) that is, then
    of the other kind; *command* itself when it is there or nothing is."""
    missing = offers(found)
    if not missing.get(command):
        return command
    kinds = (_FOLLOW, _ONCE) if command in _FOLLOW else (_ONCE, _FOLLOW)
    return next((other for kind in kinds for other in kind if not missing[other]), command)


_FIRST_WORD = re.compile(r"\s*([\w.+-]+)(?=\s|$)")


def resolve(command: str, found: Optional[Found]) -> str:
    """*command* with its first word as the path found for it (a log tool's;
    any other command stays as typed)."""
    command = command.replace("\r", "").strip()
    word = _FIRST_WORD.match(command)
    path = found.tools.get(word.group(1), "") if word and found is not None else ""
    return shlex.quote(path) + command[word.end(1):] if path.startswith("/") else command


def build_command(command: str) -> str:
    """The exec string *command* is sent as: the login's environment, a line
    that names the process (:func:`pid_of`), and the command, last: its exit
    code is the shell's."""
    return f'{_ENVIRONMENT}echo "#shellcentral-logs $$"; {command}'


def pid_of(line: str) -> Optional[int]:
    """The process a log command runs in, when *line* is the one that names it."""
    match = _PID_LINE.match(line)
    return int(match.group(1)) if match else None


class LogTarget:
    """What one connection's target has, asked once, on a worker thread."""

    _TIMEOUT = 10.0

    def __init__(self, handler):
        self._handler = handler
        self._lock = threading.Lock()
        self._asked = False
        self._found: Optional[Found] = None
        self._cancel = threading.Event()

    @property
    def found(self) -> Optional[Found]:
        """What is known so far (None: not asked, or no answer). Never waits."""
        return self._found

    def ask(self) -> Optional[Found]:
        """What the target has: the first call asks, one that comes meanwhile
        waits for its answer. None when it gave none. Not on the GUI thread."""
        with self._lock:
            if not self._asked and not self._cancel.is_set():
                self._asked = True
                try:
                    self._found = self._ask()
                except Exception:            # (it is not needed to show a log)
                    self._found = None
            return self._found

    def _ask(self) -> Optional[Found]:
        result = self._handler.run(probe_command(), timeout=self._TIMEOUT,
                                   cancel=self._cancel)
        result = getattr(result, "value", result)          # (a safe handler's)
        found = parse(getattr(result, "stdout", "") or "")
        note = ("no answer on the log tools" if found is None else
                f"{found.system or 'unknown system'}; "
                + (", ".join([*found.tools.values(), *found.readable]) or "no log tools"))
        emit = getattr(self._handler, "_emit", None)
        if emit is not None:
            emit(logging.INFO, f"Logs page: {note}")
        return found

    def forget(self) -> None:
        """The connection is gone or the page closes: stop asking."""
        self._cancel.set()
