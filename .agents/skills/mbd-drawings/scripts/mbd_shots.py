"""Picture of each drawing sheet (PNG beside the SVG), with headless Chrome or Edge. For the check by eye, and for
posts and slides.

    python mbd_shots.py <out folder>/drawings/*.svg            sheet size, one pixel per sheet unit
    python mbd_shots.py --scale 2 <svg> ...                    twice the pixels (posts, print)

Set the environment variable CHROME to the browser if it is not found.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

CANDIDATES = [
    os.environ.get("CHROME", ""),
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    shutil.which("google-chrome") or "", shutil.which("chromium") or "", shutil.which("chromium-browser") or "",
]


TIMEOUT = 300               # seconds for one sheet


def browser():
    for c in CANDIDATES:
        if c and os.path.exists(c):
            return c
    sys.exit("No Chrome or Edge found. Set CHROME to the browser's path.")


def shot(svg, scale=1.0, exe=None):
    svg = os.path.abspath(svg).replace("\\", "/")
    w, h = map(float, re.search(r'viewBox="0 0 (\S+) (\S+)"', open(svg, encoding="utf8").read()).groups())
    png = svg[:-4] + ".png"
    url = "file:///" + svg.lstrip("/") if ":" in svg[:3] else "file://" + svg
    if os.path.exists(png):
        os.remove(png)                               # so that an old picture is never taken for the new one
    said = ""
    for attempt in (1, 2):                           # a cold browser start can take minutes; the second try is fast
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            cmd = [exe or browser(), "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                   "--disable-extensions", "--disable-background-networking", "--disable-component-update",
                   f"--user-data-dir={profile}", f"--force-device-scale-factor={scale}", "--hide-scrollbars",
                   f"--screenshot={png}", f"--window-size={int(w)},{int(h) + 1}", url]
            try:
                done = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=TIMEOUT)
                said = done.stderr.decode("utf8", "replace")
            except subprocess.TimeoutExpired as late:
                said = f"no answer after {TIMEOUT} s. " + (late.stderr or b"").decode("utf8", "replace")
        if os.path.exists(png):
            break
    else:
        sys.exit(f"No picture of {os.path.basename(svg)} after two tries. The browser said:\n{said[-800:]}")
    print(os.path.basename(png), int(w * scale), "x", int(h * scale))
    return png


if __name__ == "__main__":
    args, scale = sys.argv[1:], 1.0
    if args[:1] == ["--scale"]:
        scale, args = float(args[1]), args[2:]
    files = [f for a in args for f in (glob.glob(a) or [a])]
    if not files:
        sys.exit(__doc__)
    exe = browser()
    for f in files:
        shot(f, scale, exe)
