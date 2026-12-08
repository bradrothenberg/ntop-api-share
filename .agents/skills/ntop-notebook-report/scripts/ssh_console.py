"""Talk to nTop's Python Console over its SSH server (localhost:2222).

The console only accepts an interactive session (a one-shot `ssh host "cmd"` is
refused), so this keeps one `ssh -tt` process open and feeds it a line at a
time. Key auth only; the key is created as described in ntop-notebook-api's
SKILL.md. The Python Console panel must be open in nTop: with it closed, login
succeeds and lines echo but nothing executes.

One line per send, same as the console itself; multi-line code goes through
exec(open(path).read()). A send returns as soon as the console prints its next
`>>>` prompt, so `timeout` is a ceiling on how long a call may take, not a
fixed wait. Stdlib only.
"""

import atexit
import os
import queue
import re
import subprocess
import threading
import time

HOST = "localhost"
PORT = 2222
KEY = os.path.join(os.path.expanduser("~"), ".ssh", "id_ntopcli")

# The console prints this on its own line when it's ready for the next line:
# the only in-band "output is finished" signal it gives. `...` is the
# continuation prompt, which a one-line compound statement leaves it waiting at.
PROMPT = re.compile(r"(?:^|\n)(?:>>>|\.\.\.)[ \t]*$")  # the prompt is ">>> ", trailing space
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")


class ConsoleError(RuntimeError):
    pass


class Session:
    """One `ssh -tt` session to the console."""

    def __init__(self, host=HOST, port=PORT, key=KEY):
        cmd = ["ssh", "-tt", "-i", key, "-p", str(port),
               "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
               "-o", "StrictHostKeyChecking=accept-new", "-o", "LogLevel=ERROR", host]
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT)
        except FileNotFoundError:
            raise ConsoleError("ssh not found on PATH; install the OpenSSH client.")
        self._chunks = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        first = self._read_until_prompt(timeout=10.0)
        if not PROMPT.search(first):
            self.close()
            raise ConsoleError(
                f"No console prompt from {host}:{port}. Check that nTop is running, that the "
                f"Python Console panel is open, and that ssh can authenticate with {key} "
                "(see ntop-notebook-api's SKILL.md)." + (f"\nssh said: {first.strip()}" if first.strip() else ""))
        # Liveness probe. With the panel closed, login and the first prompt still succeed
        # but nothing executes, so check that a harmless line really runs.
        self.proc.stdin.write(b"print(40+2)\n")
        self.proc.stdin.flush()
        probe = self._read_until_prompt(timeout=5.0)
        if not (PROMPT.search(probe) and re.search(r"(?:^|\n)42\s*\n", probe)):
            self.close()
            raise ConsoleError("Logged in, but the console did not run a test line: the Python "
                               "Console panel looks closed. Open it in nTop and retry.")

    def _pump(self):
        # Raw bytes, so partial UTF-8 sequences are only decoded once joined.
        for chunk in iter(lambda: self.proc.stdout.read1(65536), b""):
            self._chunks.put(chunk)
        self._chunks.put(b"")

    def _read_until_prompt(self, timeout):
        raw, deadline = b"", time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                chunk = self._chunks.get(timeout=0.2)
            except queue.Empty:
                continue
            if not chunk:
                break
            raw += chunk
            if PROMPT.search(_clean(raw)):
                break
        return _clean(raw)

    def send(self, line, timeout=2.0):
        """Run one line in the console and return everything it printed.

        Returns when the console's next prompt arrives, or when `timeout` seconds
        have passed with the reply still unfinished, whichever comes first.
        """
        if self.proc.poll() is not None:
            raise ConsoleError("console session closed")
        # UTF-8, no BOM: a BOM on the first line would corrupt it.
        self.proc.stdin.write((line + "\n").encode("utf-8"))
        self.proc.stdin.flush()
        text = self._read_until_prompt(timeout)
        # The console echoes the line back before the output; drop it.
        if text.startswith(line):
            text = text[len(line):]
        return PROMPT.sub("", text.strip()).strip()

    def close(self):
        # Never send exit(): just drop the connection.
        self.proc.kill()


def _clean(raw):
    return ANSI.sub("", raw.decode("utf-8", "replace")).replace("\r\n", "\n").replace("\r", "")


_session = None


def connect(host=HOST, port=PORT, key=KEY):
    """Open (or reuse) the shared session. Raises ConsoleError if unreachable."""
    global _session
    if _session is None or _session.proc.poll() is not None:
        _session = Session(host, port, key)
        atexit.register(_session.close)
    return _session


def send(line, timeout=2.0):
    """Run one line in the console over the shared session."""
    return connect().send(line, timeout=timeout)
