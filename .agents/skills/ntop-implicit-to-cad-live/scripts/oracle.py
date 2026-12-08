"""The running nTop notebook as a field oracle: many points in, signed field values out (mm).

Console         one persistent SSH session to nTop's Python console (never sends exit()).
Oracle          evaluates named implicit bodies at many points per round trip.
AnalyticOracle  the same call interface over Python functions (tests, or a model you have as code).

    from oracle import connect
    c, o = connect({"a": "Body A", "all": "Blended Union"}, workdir="work/probe")
    f = o("all", P)                 # P (..., 3) in mm -> (...) in mm, negative inside
    d = o(["a", "all"], P)          # several bodies at the same points -> dict
    c.close()

The names in `fields` are block ids of the notebook: each must be a named variable that holds an
implicit body or a scalar field. nTop must be running with that notebook and its Python Console
panel open. One console session at a time: two sessions that both drive the probe blocks corrupt
each other's exports.
"""
import json, os, queue, re, subprocess, threading, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
_PROMPT = re.compile(r"(^|\n)(>>>|\.\.\.)$")


def _find_batch_probe():
    """batch_probe.py of the ntop-notebook-api skill: next to this skill, or in the user's skills folder."""
    cands = [os.path.join(os.path.dirname(os.path.dirname(HERE)), "ntop-notebook-api", "scripts", "batch_probe.py"),
             os.path.join(os.path.expanduser("~"), ".claude", "skills", "ntop-notebook-api", "scripts", "batch_probe.py")]
    for c in cands:
        if os.path.exists(c):
            return c
    raise FileNotFoundError("batch_probe.py of the ntop-notebook-api skill was not found; pass batch_probe=<path> to Console")


class Console:
    def __init__(self, key=None, port=2222, host="localhost", batch_probe=None):
        key = key or os.path.join(os.path.expanduser("~"), ".ssh", "id_ntopcli")
        self.p = subprocess.Popen(
            ["ssh", "-tt", "-i", key, "-p", str(port), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
             "-o", "StrictHostKeyChecking=accept-new", "-o", "LogLevel=ERROR", host],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.q = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        if not self._read(15)[1]:
            self.close()
            raise RuntimeError("No nTop console prompt: is nTop running with the Python Console panel open?")
        if "42" not in self.run("print(40+2)", 10):
            self.close()
            raise RuntimeError("The nTop console does not execute lines: open the Python Console panel.")
        fwd = lambda p_: os.path.abspath(p_).replace("\\", "/")
        f = fwd(os.path.join(HERE, "console_helpers.py"))
        self.run('exec(compile(open(r"%s", encoding="utf-8").read(), r"%s", "exec"))' % (f, f), 60)
        self.run('b2c_init(r"%s")' % fwd(batch_probe or _find_batch_probe()), 60)

    def _pump(self):
        fd = self.p.stdout.fileno()
        while True:
            b = os.read(fd, 65536)
            if not b:
                self.q.put(None)
                return
            self.q.put(b)

    def _read(self, timeout):
        buf, end = b"", time.time() + timeout
        while time.time() < end:
            try:
                b = self.q.get(timeout=0.002)
            except queue.Empty:
                continue
            if b is None:
                return buf.decode("utf-8", "replace"), False
            buf += b
            t = _ANSI.sub("", buf.decode("utf-8", "replace")).rstrip()
            if _PROMPT.search(t):
                return t, True
        return _ANSI.sub("", buf.decode("utf-8", "replace")), False

    def run(self, line, timeout=300):
        """Send ONE line (a compound statement on one line would leave the console waiting)."""
        assert "\n" not in line and "exit()" not in line
        self.p.stdin.write((line + "\n").encode("utf-8"))
        self.p.stdin.flush()
        text, ok = self._read(timeout)
        if not ok:
            raise TimeoutError("nTop console: no prompt after %ss for: %s" % (timeout, line[:120]))
        if "Traceback (most recent call last)" in text:
            raise RuntimeError("nTop console error for: %s\n%s" % (line[:200], text[-1500:]))
        return text

    def ask(self, expr, timeout=300):
        """Evaluate a Python expression in the console and return its value (JSON round trip)."""
        text = self.run("b2c_say(%s)" % expr, timeout)
        for l in reversed(text.splitlines()):
            l = l.strip()
            if l.startswith("@@"):
                return json.loads(l[2:])
        raise RuntimeError("no answer from the console: " + text[-500:])

    def close(self):
        """Drop the connection (exit() is never sent: it can close the console panel)."""
        try:
            self.p.kill()
        except Exception:
            pass


class Oracle:
    """fields: {short key: block id of an implicit body or scalar field}."""

    CHUNK = 200000          # points per round trip

    def __init__(self, console, fields, workdir):
        self.c, self.fields = console, dict(fields)
        self.workdir = os.path.abspath(workdir)
        os.makedirs(self.workdir, exist_ok=True)
        self.n_calls = self.n_points = 0
        self.seconds = 0.0
        self._k = 0
        self.c.ask("b2c_setup(%r, %r)" % (sorted(set(self.fields.values())), self.workdir.replace("\\", "/")), 600)

    def __call__(self, which, pts):
        """which: one key or a list of keys. pts (..., 3) mm. Returns (...) or a dict of (...), in mm."""
        keys = [which] if isinstance(which, str) else list(which)
        pts = np.asarray(pts, float)
        shape = pts.shape[:-1]
        P = pts.reshape(-1, 3)
        if not np.isfinite(P).all():
            raise ValueError("oracle: %d points are not finite" % int((~np.isfinite(P)).any(1).sum()))
        out = {k: np.empty(len(P)) for k in keys}
        t0 = time.time()
        for a in range(0, len(P), self.CHUNK):
            part = P[a:a + self.CHUNK]
            self._k += 1
            fin = os.path.join(self.workdir, "pts_%d.csv" % (self._k % 4)).replace("\\", "/")
            with open(fin, "w") as fh:
                fh.write("\n".join("%.12g,%.12g,%.12g" % (p[0], p[1], p[2]) for p in part.tolist()) + "\n")
            outs = self.c.ask("b2c_probe(%r, %r)" % ([self.fields[k] for k in keys], fin), 900)
            for k in keys:
                out[k][a:a + self.CHUNK] = self._read(outs[self.fields[k]], len(part))
        self.n_calls += 1
        self.n_points += len(P) * len(keys)
        self.seconds += time.time() - t0
        res = {k: v.reshape(shape) for k, v in out.items()}
        return res[which] if isinstance(which, str) else res

    @staticmethod
    def _read(path, n, timeout=120):
        """The export has one row per point, the value last, in metres. Wait until all rows are there."""
        t0 = time.time()
        while True:
            try:
                with open(path) as fh:
                    rows = fh.read().split("\n")
                if rows and rows[-1] == "":
                    rows.pop()
                if len(rows) == n:
                    return np.array([float(r[r.rindex(",") + 1:]) for r in rows]) * 1000.0
            except (OSError, ValueError, IndexError):
                pass
            if time.time() - t0 > timeout:
                raise RuntimeError("the probe export never reached %d rows: %s" % (n, path))
            time.sleep(0.002)

    def stats(self):
        return dict(calls=self.n_calls, points=self.n_points, seconds=round(self.seconds, 1))


class AnalyticOracle:
    """Same interface as Oracle over Python functions {key: f(P (..., 3)) -> (...)}. For tests, and
    for the parts of a model you have as code."""

    def __init__(self, funcs):
        self.funcs = dict(funcs)
        self.n_calls = self.n_points = 0

    def __call__(self, which, pts):
        keys = [which] if isinstance(which, str) else list(which)
        pts = np.asarray(pts, float)
        self.n_calls += 1
        self.n_points += pts[..., 0].size * len(keys)
        res = {k: np.asarray(self.funcs[k](pts), float) for k in keys}
        return res[which] if isinstance(which, str) else res

    def stats(self):
        return dict(calls=self.n_calls, points=self.n_points, seconds=0.0)


def connect(fields, workdir, **console_kw):
    c = Console(**console_kw)
    try:
        return c, Oracle(c, fields, workdir)
    except Exception:
        c.close()
        raise


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        raise SystemExit('usage: python oracle.py "<body block id>" [more ids]   (times a few probe calls)')
    names = sys.argv[1:]
    c, o = connect({n: n for n in names}, os.path.join(os.getcwd(), "probe_work"))
    try:
        rng = np.random.default_rng(0)
        for n in (10, 1000, 20000, 100000):
            P = rng.uniform(-100.0, 100.0, (n, 3))
            t = time.time()
            r = o(names[0], P)
            print("%7d points: %.2f s, field range %.3f .. %.3f mm" % (n, time.time() - t, r.min(), r.max()))
    finally:
        c.close()
