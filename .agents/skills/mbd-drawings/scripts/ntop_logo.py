"""The nTop logo (mark and word) for the title block of a drawing sheet, as vector outlines.

    svg(x, y, h)          an SVG group, top left corner at (x, y), h high
    on_canvas(c, x, y, h) the same on a reportlab canvas, lower left corner at (x, y)
    width(h)              the width that goes with the height h

The outlines come from assets/ntop-logo-black.svg. Do not redraw, recolour, stretch or crop the logo, and never set it
as text. Keep a clear space of a quarter of its height on every side.
"""
import os
import re

_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "ntop-logo-black.svg")
X0, Y0, X1, Y1 = 65.48, 20.07, 1180.75, 361.98          # the drawn area inside the file
PATHS = re.findall(r'<path[^>]*\sd="([^"]+)"', open(_FILE, encoding="utf8").read())


def width(h):
    return h * (X1 - X0) / (Y1 - Y0)


def svg(x, y, h, colour="#000"):
    k = h / (Y1 - Y0)
    d = "".join(f'<path d="{p}"/>' for p in PATHS)
    return (f'<g class="ntop-logo" fill="{colour}" fill-rule="evenodd" stroke="none" '
            f'transform="translate({x - X0 * k:.3f} {y - Y0 * k:.3f}) scale({k:.6f})"><title>nTop</title>{d}</g>')


def segments(d):
    """The path as absolute ('M', x, y), ('L', x, y), ('C', x1, y1, x2, y2, x, y) and ('Z',) steps."""
    words = re.findall(r"[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", d)
    out, i, cmd, x, y, sx, sy, cx, cy = [], 0, "", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    size = dict(M=2, L=2, H=1, V=1, C=6, S=4, Z=0)
    while i < len(words):
        if words[i].isalpha():
            cmd = words[i]
            i += 1
        up, rel = cmd.upper(), cmd.islower()
        if up not in size:
            raise ValueError("path command not supported: " + cmd)
        n = size[up]
        v = [float(t) for t in words[i:i + n]]
        i += n
        ox, oy = (x, y) if rel else (0.0, 0.0)
        last = out[-1][0] if out else ""
        if up == "Z":
            out.append(("Z",))
            x, y = sx, sy
            continue
        if up == "H":
            x = ox + v[0]
            out.append(("L", x, y))
        elif up == "V":
            y = oy + v[0]
            out.append(("L", x, y))
        elif up in "ML":
            x, y = ox + v[0], oy + v[1]
            out.append((up, x, y))
            if up == "M":
                sx, sy = x, y
                cmd = "l" if rel else "L"               # further pairs after a move are lines
        else:
            p = [q + (ox if j % 2 == 0 else oy) for j, q in enumerate(v)]
            if up == "S":
                p = ([2 * x - cx, 2 * y - cy] if last == "C" else [x, y]) + p
            cx, cy, x, y = p[2:]
            out.append(("C", *p))
    return out


def on_canvas(c, x, y, h):
    k = h / (Y1 - Y0)
    X, Y = (lambda a: x + (a - X0) * k), (lambda b: y + (Y1 - b) * k)
    c.saveState()
    c.setFillGray(0)
    for d in PATHS:
        p = c.beginPath()
        for s in segments(d):
            if s[0] == "Z":
                p.close()
            elif s[0] == "C":
                p.curveTo(X(s[1]), Y(s[2]), X(s[3]), Y(s[4]), X(s[5]), Y(s[6]))
            else:
                (p.moveTo if s[0] == "M" else p.lineTo)(X(s[1]), Y(s[2]))
        c.drawPath(p, stroke=0, fill=1, fillMode=0)
    c.restoreState()
