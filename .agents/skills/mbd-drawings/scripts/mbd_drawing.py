"""One drawing sheet per part, as SVG, made from out/mbd.json and out/outlines/<part>.json.

The geometry (a section on the plane y = 0, the edges behind the cut, an end view where it helps) is drawn in neutral
ink. Every characteristic of the model-based definition is drawn in colour by its criticality: its annotation with the
ASME Y14.5 symbols, its DMSC MBC tag in an elongated hexagon and its criticality classification in a forward chevron.
Each callout carries data-tag, so the page can link it to its row in the characteristic table.

Layout: the callouts stand in steps above (outside features) and below (inside features) the view. Every leader is one
straight line from its feature, and the text stands beside the outer end of the leader. The texts on the left stand to
the left of their leaders and step away from the view towards the middle; the texts on the right mirror them. So no
leader meets a text or another leader.

Pure Python, no kernel needed. Run after mbd_define.run(): python mbd_drawing.py <out folder> [slug ...]
"""
import json
import math
import os
import sys
from html import escape as esc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbd_callout as callout
import ntop_logo
W = 1480.0                 # sheet width
M = 24.0                   # sheet margin
F = 13.0                   # callout font size
FN = 11.5                  # note font size
PAD = 8.0                  # clear distance between a callout text and a leader or another text
VGAP = 6.0                 # clear distance between two steps
LOGO_H = 20.0              # nTop logo in the title block: its height, and the height of its row
LOGO_ROW = 36.0
TB_H = 176.0 + LOGO_ROW    # title block height
FONT = "'IBM Plex Mono', ui-monospace, 'Cascadia Mono', Consolas, monospace"

SYM = {
    "diameter": '<circle cx="8" cy="8" r="4.6"/><path d="M3 14 13 2"/>',
    "position": '<circle cx="8" cy="8" r="4.2"/><path d="M8 1v14M1 8h14"/>',
    "profile_of_a_surface": '<path d="M2 11.5A6 6 0 0 1 14 11.5Z"/>',
    "circular_runout": '<path d="M3 13 11.5 4.5"/><path d="M13.5 2.5 12.6 7.4 8.6 3.4Z" fill="currentColor"/>',
    "total_runout": '<path d="M2 13.5 6.2 7.2M9 13.5 13.2 7.2M2 13.5h7"/><path d="M7.6 5 7.4 9 4.4 7Z" fill="currentColor"/><path d="M14.6 5 14.4 9 11.4 7Z" fill="currentColor"/>',
    "flatness": '<path d="M1.5 12 5 4.5h9.5L11 12Z"/>',
    "perpendicularity": '<path d="M8 3v10M2 13h12"/>',
    "parallelism": '<path d="M3 13.5 7 2.5M9 13.5 13 2.5"/>',
    "concentricity": '<circle cx="8" cy="8" r="5.5"/><circle cx="8" cy="8" r="2.6"/>',
    "profile_of_a_line": '<path d="M2 11.5A6 6 0 0 1 14 11.5"/>',
    "straightness": '<path d="M1.5 8h13"/>',
    "circularity": '<circle cx="8" cy="8" r="5.2"/>',
    "cylindricity": '<circle cx="8" cy="8" r="3.6"/><path d="M1.5 13.5 5.5 2.5M10.5 13.5 14.5 2.5"/>',
    "angularity": '<path d="M14 3 2 13h12"/>',
    "symmetry": '<path d="M4.5 4.5h7M2 8h12M4.5 11.5h7"/>',
    "depth": '<path d="M3.5 2.5h9M8 2.5v8"/><path d="M8 14 5.4 9.6h5.2Z" fill="currentColor"/>',
    "texture": '<path d="M1.5 7 5 13.5 13.5 1.5"/>',
    "texture_required": '<path d="M1.5 7 5 13.5 13.5 1.5M1.5 7h8.1"/>',
}
RANK = {"cr": 3, "mj": 2, "mn": 1, "gt": 0, "no": 0}
CIRCLED = {"maximum_material_condition": "M", "least_material_condition": "L", "regardless_of_feature_size": "S",
           "projected_tolerance_zone": "P", "free_state": "F", "tangent_plane": "T", "unequally_disposed": "U",
           "independency": "I"}


def level(c):
    codes = [t.strip("<>").split(":")[0].lower() for t in c["cc"]]
    for k in ("cr", "mj", "mn"):
        if k in codes:
            return k
    return "gt" if c["tag"].startswith("GT") else "no"


def tw(s, f=F):
    return len(s) * 0.6 * f


def T(x, y, s, f=F, cls="", anchor="start"):
    """A text of fixed width. Leading spaces become an offset: SVG does not draw them."""
    lead = len(s) - len(s.lstrip(" "))
    if lead and anchor == "start":
        x, s = x + lead * 0.6 * f, s.lstrip(" ")
    c = f' class="{cls}"' if cls else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{f:.1f}"{c} text-anchor="{anchor}" dominant-baseline="central" '
            f'textLength="{tw(s, f):.1f}" lengthAdjust="spacingAndGlyphs">{esc(s)}</text>')


def sym(name, x, size, y=0.0):
    k = size / 16.0
    return (f'<g transform="translate({x:.1f} {y - size / 2:.1f}) scale({k:.3f})" class="sym" stroke-width="{1.2 / k:.2f}">'
            f'{SYM[name]}</g>')


# ------------------------------------------------------------------------------------------------ annotation segments
def seg_dimension(s, x, f):
    out, cw = [], 0.6 * f
    if s.get("reference"):
        out.append(T(x, 0, "(", f))
        x += cw
    pre = s.get("prefix")
    if pre == "spherical_diameter":
        out.append(T(x, 0, "S", f, "val"))
        x += cw
    if pre in ("diameter", "spherical_diameter"):
        out.append(sym("diameter", x, f * 1.02))
        x += f * 1.0
    elif pre == "radius":
        out.append(T(x, 0, "R", f, "val"))
        x += cw
    elif pre == "depth":
        out.append(sym("depth", x, f * 1.02))
        x += f * 1.0
    v = (f'{s["limits"]["lower"]}-{s["limits"]["upper"]}' if s.get("limits") else s["value"]) + ("°" if s.get("unit") == "deg" else "")
    if s.get("basic"):
        x += 3
        out.append(f'<rect x="{x - 3.5:.1f}" y="{-0.72 * f:.1f}" width="{tw(v, f) + 7:.1f}" height="{1.44 * f:.1f}" class="box"/>')
    out.append(T(x, 0, v, f, "val"))
    x += tw(v, f)
    if s.get("basic"):
        x += 4
    if s.get("unit") and s["unit"] != "deg":
        out.append(T(x, 0, " " + s["unit"], f, "val"))
        x += tw(" " + s["unit"], f)
    if s.get("reference"):
        out.append(T(x, 0, ")", f))
        x += cw
    tol = s.get("tolerance")
    if tol:
        if "plus_minus" in tol:
            t = " ±" + tol["plus_minus"] + (" " + tol["unit"] if tol.get("unit") else "")
            out.append(T(x, 0, t, f))
            x += tw(t, f)
        else:
            fs = 0.74 * f
            x += 0.35 * f
            out.append(T(x, -0.37 * f, tol["plus"], fs))
            out.append(T(x, 0.40 * f, tol["minus"], fs))
            x += max(tw(tol["plus"], fs), tw(tol["minus"], fs))
    if s.get("limit"):
        t = " " + s["limit"].upper()
        out.append(T(x, 0, t, f))
        x += tw(t, f)
    if s.get("modifiers"):
        t = callout._modifier_text(s["modifiers"])
        out.append(T(x, 0, t, f))
        x += tw(t, f)
    if s.get("suffix"):
        out.append(T(x, 0, s["suffix"], f))
        x += tw(s["suffix"], f)
    return "".join(out), x


def seg_fcf(s, x, f):
    h, out = 1.46 * f, []
    cells = [("sym", s["characteristic"], 1.5 * f)]
    tol = s["tolerance"] + (f'/{s["per_unit"]}' if s.get("per_unit") else "")
    mods = s.get("modifiers", [])
    mods_w = sum(1.15 * f if m["name"] in CIRCLED else tw(callout._modifier_text([m]), f) for m in mods)
    cells.append(("tol", tol, tw(tol, f) + 0.7 * f + (f if s.get("diameter_zone") else 0) + mods_w))
    for d in s.get("datums", []):
        cells.append(("txt", d, tw(d, f) + 0.9 * f))
    for kind, value, w in cells:
        out.append(f'<rect x="{x:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" class="box"/>')
        if kind == "sym":
            out.append(sym(value, x + (w - f * 1.05) / 2, f * 1.05) if value in SYM else T(x + w / 2, 0, value[:2].upper(), 0.8 * f, "val", "middle"))
        elif kind == "tol":
            cx = x + 0.35 * f
            if s.get("diameter_zone"):
                out.append(sym("diameter", cx, f * 1.0))
                cx += f
            out.append(T(cx, 0, value, f, "val"))
            cx += tw(value, f) + 0.1 * f
            for m in mods:                               # a material condition and the like: a letter in a circle
                if m["name"] in CIRCLED:
                    out.append(f'<circle cx="{cx + 0.52 * f:.1f}" cy="0" r="{0.5 * f:.1f}" class="ln"/>'
                               + T(cx + 0.52 * f, 0.3, CIRCLED[m["name"]], 0.72 * f, "val", "middle"))
                    cx += 1.15 * f
                    if m.get("value"):
                        out.append(T(cx, 0, m["value"], f, "val"))
                        cx += tw(m["value"], f)
                else:
                    t = callout._modifier_text([m])
                    out.append(T(cx, 0, t, f, "val"))
                    cx += tw(t, f)
        else:
            out.append(T(x + w / 2, 0, value, f, "val", "middle"))
        x += w
    return "".join(out), x


def seg_datum(s, x, f):
    h, w = 1.46 * f, 1.4 * f
    out = [f'<rect x="{x:.1f}" y="{-h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" class="box"/>',
           T(x + w / 2, 0, s["letter"], f, "val", "middle")]
    x += w
    out.append(f'<path d="M{x:.1f} 0h{0.4 * f:.1f}" class="ln"/>')
    x += 0.4 * f
    out.append(f'<path d="M{x:.1f} 0l{0.55 * f:.1f} {-0.36 * f:.1f}v{0.72 * f:.1f}z" class="fill"/>')
    return "".join(out), x + 0.55 * f


def seg_texture(s, x, f):
    name = {"required": "texture_required"}.get(s.get("removal"), "texture")
    out = [sym(name, x, f * 1.2, -0.1 * f)]
    x += f * 1.15
    t = f'{s["parameter"]} {s["value"]}'
    out.append(T(x, 0, t, f, "val"))
    return "".join(out), x + tw(t, f)


def segments(segs, x, f):
    out = []
    for k, s in enumerate(segs):
        if k:
            x += 0.45 * f
        kind = s["type"]
        if kind == "dimension":
            g, x = seg_dimension(s, x, f)
        elif kind == "feature_control_frame":
            g, x = seg_fcf(s, x, f)
        elif kind == "datum_feature":
            g, x = seg_datum(s, x, f)
        elif kind == "surface_texture":
            g, x = seg_texture(s, x, f)
        elif kind == "count":
            t = f'{s["count"]}X'
            g, x = T(x, 0, t, f, "val"), x + tw(t, f)
        else:
            # plain words, and the segment types that have no drawn symbol here (datum target, between, hole symbols):
            # those are written with the parser's one-line text, so nothing is dropped from the sheet
            t = (s["text"] if kind == "text" else callout.frame_text([s])).replace("+/-", "±")
            g, x = T(x, 0, t, f), x + tw(t, f)
        out.append(g)
    return "".join(out), x


def hexagon(tag, x, f):
    fs = 0.8 * f
    h = 0.74 * fs
    w = tw(tag, fs) + 0.9 * h + h
    pts = [(x + h / 2, -h), (x + w - h / 2, -h), (x + w, 0), (x + w - h / 2, h), (x + h / 2, h), (x, 0)]
    p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return f'<polygon points="{p}" class="tag"/>' + T(x + w / 2, 0.3, tag, fs, "tagt", "middle"), x + w


def chevron(code, x, f):
    fs = 0.8 * f
    h = 0.74 * fs
    w = tw(code, fs) + 0.9 * h + h
    pts = [(x, -h), (x + w - h / 2, -h), (x + w, 0), (x + w - h / 2, h), (x, h), (x + h / 2, 0)]
    p = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    return f'<polygon points="{p}" class="cc"/>' + T(x + w / 2 + h / 8, 0.3, code, fs, "cct", "middle"), x + w


def split_frame(frame):
    """(segments of the main line, words of the second line). A text that a dimension follows stays in the main line."""
    if all(s["type"] == "text" for s in frame):
        text = " ".join(s["text"] for s in frame)
        marks = [m for m in (", ", ": ") if m in text]
        if marks and len(text) > 24:
            for mark in [min(marks, key=text.index)]:
                k = text.index(mark)
                return [dict(type="text", text=text[:k + (1 if mark == ": " else 0)])], text[k + len(mark):]
        return frame, ""
    main, words = [], []
    for k, s in enumerate(frame):
        if s["type"] == "text" and not (k + 1 < len(frame) and frame[k + 1]["type"] == "dimension"):
            words.append(s["text"])
        else:
            main.append(s)
    return main, " ".join(words)


def line(c, f, inline=False):
    """One characteristic as a line: tag, annotation, criticality. Returns (svg, width, second line)."""
    main, words = (c["frame"], "") if inline else split_frame(c["frame"])
    g, x = hexagon(c["tag"], 0.0, f)
    x += 0.5 * f
    s, x = segments(main, x, f)
    g += s
    for t in c["cc"]:
        x += 0.45 * f
        s, x = chevron(t.strip("<>"), x, f)
        g += s
    return g, x, words


def co_group(c, inner, w, h, x, y, extra=""):
    """A callout group at (x, y): y is the centre of its first line."""
    return (f'<g class="co lv-{level(c)}" data-tag="{c["tag"]}" data-key="{c["key"]}" transform="translate({x:.1f} {y:.1f})">'
            f'<title>{esc(c["tag"] + "  " + c["description"])}</title>'
            f'<rect class="hit" x="-3" y="{-0.85 * F:.1f}" width="{w + 6:.1f}" height="{h:.1f}" rx="3"/>{inner}</g>{extra}')


# ------------------------------------------------------------------------------------------------ the sheet
class Sheet:
    def __init__(self, part, outline):
        self.p, self.o = part, outline
        self.chars = {c["key"]: c for c in part["characteristics"]}
        sec = [pt for loop in outline["section"] for pt in loop]
        self.a0, self.a1 = min(p[0] for p in sec), max(p[0] for p in sec)
        self.half = max(abs(p[1]) for p in sec)
        end = [pt for loop in outline["end"] for pt in loop]
        self.end_half = max([max(abs(p[0]), abs(p[1])) for p in end], default=0.0)
        self.half = max(self.half, self.end_half)
        self.length = self.a1 - self.a0
        self.has_end = bool(end)
        self.s0 = min(760.0 / self.length, 215.0 / self.half, 44.0)
        self.place((W - self.width(self.s0)) / 2, self.s0)

    def width(self, s):
        return self.length * s + (70 + 2 * self.end_half * s if self.has_end else 0)

    def place(self, x0, s):
        self.x0, self.s = x0, s
        self.xe = x0 + self.length * s + 70 + self.end_half * s

    def X(self, a):
        return self.x0 + (a - self.a0) * self.s

    def blocks(self, side):
        out = []
        for c in self.p["characteristics"]:
            if not c["draw"] or c["draw"][-1] != side:
                continue
            members = [c] + [k for k in self.p["characteristics"] if k["stack"] == c["key"]]
            lines, y, w = [], 0.0, 0.0
            for m in members:
                g, lw, words = line(m, F)
                h = 1.72 * F + (1.08 * F if words else 0)
                sub = T(0.0, 1.38 * F, words, 0.8 * F, "sub") if words else ""
                lw = max(lw, tw(words, 0.8 * F))
                lines.append((m, g + sub, lw, h, y))
                y += h
                w = max(w, lw)
            lv = max((level(m) for m in members), key=lambda v: RANK[v])
            out.append(dict(c=c, lines=lines, w=w, h=y, lv=lv, draw=c["draw"]))
        return out

    def anchors(self, blocks, side):
        """Where each leader meets the view: point callouts on the part, length callouts on their dimension line.
        Returns the number of dimension-line levels on this side."""
        sign = 1 if side == "t" else -1
        lens = sorted([b for b in blocks if b["draw"][0] == "len"], key=lambda b: abs(b["draw"][2] - b["draw"][1]))
        levels = []
        for b in lens:
            a0, a1 = sorted((self.X(b["draw"][1]), self.X(b["draw"][2])))
            k = 0
            while any(not (a1 + 6 < q0 or q1 + 6 < a0) for q0, q1 in (levels[k] if k < len(levels) else [])):
                k += 1
            while len(levels) <= k:
                levels.append([])
            levels[k].append((a0, a1))
            b["level"] = k
            far = b["draw"][1] if abs(b["draw"][1]) > abs(b["draw"][2]) else b["draw"][2]
            near = b["draw"][2] if far == b["draw"][1] else b["draw"][1]
            run = self.X(near) - self.X(far)
            b["ax"] = self.X(far) + math.copysign(min(0.3 * abs(run), 40.0), run) if abs(run) > 60 else (a0 + a1) / 2
        for b in blocks:
            d = b["draw"]
            if d[0] == "dia":
                b["ax"], b["ay"] = self.X(d[1]), sign * d[2]
            elif d[0] == "pt":
                b["ax"], b["ay"] = self.X(d[1]), d[2]
        return len(levels)

    def steps(self, blocks):
        """Callouts in steps. Every leader is one straight line from the feature, and the text stands beside its outer
        end. The texts left of a split stand to the left of their leaders and step away from the view towards the
        middle; the others mirror them. So no leader meets a text or another leader. Returns the height of the steps,
        or None if a text does not fit on the sheet."""
        if not blocks:
            return 0.0
        blocks.sort(key=lambda b: (b["ax"], b.get("ay", 0.0)))
        xs = [b["ax"] for b in blocks]                       # leaders at the view: 9 apart at least
        for k in range(1, len(xs)):
            xs[k] = max(xs[k], xs[k - 1] + 9.0)
        for k in reversed(range(len(xs) - 1)):
            xs[k] = min(xs[k], xs[k + 1] - 9.0) if xs[k + 1] - xs[k] < 9.0 else xs[k]
        for b, x in zip(blocks, xs):
            b["lx"] = x
        left, right = M + 6, W - M - 6
        best = None
        for k in range(len(blocks) + 1):
            placed = []
            for b, way in [(b, -1) for b in blocks[:k]] + [(b, 1) for b in reversed(blocks[k:])]:
                x0, x1 = (b["lx"] - 7 - b["w"], b["lx"]) if way < 0 else (b["lx"], b["lx"] + 7 + b["w"])
                if x0 < left or x1 > right:
                    placed = None
                    break
                # a text that reaches over an earlier leader stands farther out than that leader's text
                d = max([q["d"] + q["h"] + VGAP for q in placed if x0 - PAD < q["x1"] and q["x0"] < x1 + PAD], default=0.0)
                placed.append(dict(b=b, way=way, x0=x0, x1=x1, d=d, h=b["h"]))
            if placed is None:
                continue
            height = max(q["d"] + q["h"] for q in placed)
            if best is None or height < best[0] - 0.01:
                best = (height, [(q["b"], q["way"], q["d"]) for q in placed])
        if best is None:
            return None
        for b, way, d in best[1]:
            b["way"], b["d"] = way, d
        return best[0]

    def arrange(self, top, bot):
        """The place and scale of the view that give the lowest steps. The view moves to the right, and if that is not
        enough it gets smaller, until the texts of the outer leaders have room beside them."""
        best = None
        for k in (1.0, 0.94, 0.88, 0.82, 0.76, 0.7):
            s = self.s0 * k
            c0 = (W - self.width(s)) / 2
            x0 = c0
            while x0 + self.width(s) <= W - M - 16:
                self.place(x0, s)
                self.anchors(top, "t"), self.anchors(bot, "b")
                ht, hb = self.steps(top), self.steps(bot)
                if ht is not None and hb is not None:
                    cost = ht + hb + (1 - k) * 1500 + 0.15 * (x0 - c0)
                    if best is None or cost < best[0]:
                        best = (cost, x0, s)
                x0 += 16.0
        if best is None:
            raise RuntimeError(self.p["pid"] + ": the callouts do not fit on the sheet")
        self.place(best[1], best[2])
        self.n_top, self.n_bot = self.anchors(top, "t"), self.anchors(bot, "b")
        return self.steps(top), self.steps(bot)

    def build(self):
        top, bot = self.blocks("t"), self.blocks("b")
        ht, hb = self.arrange(top, bot)
        s = self.s
        base_t = M + 30.0 + ht + (6 if top else 0)                 # near edge of the steps above the view
        view_top = base_t + 14 * self.n_top + 20
        yc = view_top + self.half * s
        view_bot = yc + self.half * s
        base_b = view_bot + 14 * self.n_bot + 20 + (6 if bot else 0)
        y = base_b + hb
        self.yc = yc
        Y = lambda x: yc - x * s
        g = []
        g.append(self.geometry(yc))
        for side, blocks in (("t", top), ("b", bot)):
            up = side == "t"
            edge = view_top if up else view_bot
            for b in blocks:
                lv, d, lx = b["lv"], b["draw"], b["lx"]
                by = (base_t - b["d"] - b["h"]) if up else (base_b + b["d"])       # top of the block
                bx = lx - 7 - b["w"] if b["way"] < 0 else lx + 7
                path = f'M{lx:.1f} {(by - 2) if up else (by + b["h"] - 0.3 * F):.1f}'
                extra = []
                if d[0] == "len":
                    ly = edge - (14 + 14 * b["level"]) * (1 if up else -1)
                    xa, xb = self.X(d[1]), self.X(d[2])
                    path += f'V{ly:.1f}'
                    extra.append(f'<circle class="fill" cx="{lx:.1f}" cy="{ly:.1f}" r="1.9"/>')
                    ov = -4 if up else 4
                    extra.append(f'<path class="ext" d="M{xa:.1f} {Y(d[3]) + (-3 if up else 3):.1f}V{ly + ov:.1f}M{xb:.1f} {Y(d[4]) + (-3 if up else 3):.1f}V{ly + ov:.1f}"/>')
                    extra.append(f'<path class="dm" d="M{xa:.1f} {ly:.1f}H{xb:.1f}"/>')
                    lo, hi = sorted((xa, xb))
                    if hi - lo > 26:
                        extra.append(f'<path class="fill" d="M{lo:.1f} {ly:.1f}l7 -2.4v4.8zM{hi:.1f} {ly:.1f}l-7 -2.4v4.8z"/>')
                    else:
                        extra.append(f'<circle class="fill" cx="{lo:.1f}" cy="{ly:.1f}" r="1.6"/><circle class="fill" cx="{hi:.1f}" cy="{ly:.1f}" r="1.6"/>')
                else:
                    ax, ay = b["ax"], Y(b["ay"])
                    back = ay + (-13 if up else 13)
                    if abs(lx - ax) > 0.5:
                        path += f'V{back:.1f}L{ax:.1f} {ay:.1f}'
                        ang = math.atan2(ay - back, ax - lx)
                    else:
                        path += f'V{ay:.1f}'
                        ang = math.pi / 2 if up else -math.pi / 2
                    c_, s_ = math.cos(ang), math.sin(ang)
                    tip = [(ax, ay), (ax - 7.5 * c_ + 2.5 * s_, ay - 7.5 * s_ - 2.5 * c_), (ax - 7.5 * c_ - 2.5 * s_, ay - 7.5 * s_ + 2.5 * c_)]
                    extra.append('<path class="fill" d="M' + "L".join(f"{u:.1f} {v:.1f}" for u, v in tip) + 'z"/>')
                extra.insert(0, f'<path class="ld" d="{path}"/>')
                tags = " ".join(m["tag"] for m, *_ in b["lines"])
                g.append(f'<g class="lead lv-{lv}" data-tag="{b["c"]["tag"]}" data-tags="{tags}">' + "".join(extra) + "</g>")
                for m, inner, lw, h, ly_ in b["lines"]:
                    g.append(co_group(m, inner, b["w"], h, bx, by + ly_ + 0.86 * F))
        # footer: notes, legend, title block
        fy = max(y + 14, view_bot + 40)
        notes = [c for c in self.p["characteristics"] if not c["draw"] and not c["stack"]]
        tb_w = 440.0
        col_w = (W - 2 * M - tb_w - 24) / 2
        drawn = [line(c, FN, inline=True) for c in notes]
        widest = max((lw for _, lw, _ in drawn), default=0.0)
        if widest > 2 * col_w - 8:
            long = notes[max(range(len(notes)), key=lambda k: drawn[k][1])]
            raise RuntimeError(f'{self.p["pid"]} {long["key"]}: the note is too long for the sheet '
                               f'(about {int((2 * col_w - 8) / (0.6 * FN))} characters fit). Split it into two notes.')
        two = len(notes) > 4 and widest <= col_w - 8        # a note wider than a column: one column, so none is overprinted
        rows_n = math.ceil(len(notes) / 2) if two else len(notes)
        g.append(T(M + 2, fy + 8, "NOTES AND CHARACTERISTICS WITHOUT A LEADER", 10.0, "hd"))
        for k, c in enumerate(notes):
            col, row = (k // rows_n, k % rows_n) if rows_n else (0, 0)
            inner, lw, _ = drawn[k]
            g.append(co_group(c, inner, lw, 1.6 * FN, M + 4 + col * col_w, fy + 30 + row * 1.72 * FN))
        notes_h = 30 + rows_n * 1.72 * FN + 4
        g.append(self.title_block(W - M - tb_w, fy, tb_w))
        H = fy + max(notes_h, TB_H) + M
        head = (f'{self.p["pid"]}  {self.p["name"].upper()}  ·  SECTION ON THE PLANE y = 0'
                + ("  ·  END VIEW ALONG THE AXIS" if self.o["end"] else "") + f'  ·  FRAME: {self.p["frame"]}')
        g.insert(0, T(M + 2, M + 10, head, 10.0, "hd"))
        return self.wrap("".join(g), H)

    def geometry(self, yc):
        s = self.s
        Y = lambda x: yc - x * s
        slug = self.p["slug"]
        d = "".join("M" + "L".join(f"{self.X(a):.2f} {Y(x):.2f}" for a, x in loop) + "Z" for loop in self.o["section"])
        out = [f'<path d="{d}" fill="url(#hatch-{slug})" fill-rule="evenodd" class="geo"/>']
        e = "".join("M" + "L".join(f"{self.X(a):.2f} {Y(x):.2f}" for a, x in line) for line in self.o["edges"])
        if e:
            out.append(f'<path d="{e}" class="edge"/>')
        out.append(f'<path d="M{self.X(self.a0) - 16:.1f} {yc:.1f}H{self.X(self.a1) + 16:.1f}" class="cl"/>')
        if self.o["end"]:
            d = "".join("M" + "L".join(f"{self.xe + y * s:.2f} {Y(x):.2f}" for y, x in loop) + "Z" for loop in self.o["end"])
            out.append(f'<path d="{d}" fill-rule="evenodd" class="endv"/>')
            e = "".join("M" + "L".join(f"{self.xe + y * s:.2f} {Y(x):.2f}" for y, x in line) for line in self.o.get("end_edges", []))
            if e:
                out.append(f'<path d="{e}" class="edge"/>')
            r = self.end_half * s + 12
            out.append(f'<path d="M{self.xe - r:.1f} {yc:.1f}H{self.xe + r:.1f}M{self.xe:.1f} {yc - r:.1f}V{yc + r:.1f}" class="cl"/>')
        return "".join(out)

    def title_block(self, x, y, w):
        p = self.p
        datums = "  ·  ".join(f"{k} {v}" for k, v in p["datums"].items()) or "none"
        state = "  DRAFT" if p.get("state") == "draft" else ""
        rows = [("PART NO.", p["pid"], "REV " + p["revision"] + state + "   QTY " + str(p["qty"]), 16.0),
                ("NAME", p["name"].upper(), "BOUGHT PART" if p["purchased"] else "MADE PART", 16.0),
                ("MATERIAL", p["material"], "", 12.0),
                ("DATUMS", datums, "", 12.0),
                ("STANDARDS", p.get("standards", "ASME Y14.5-2018  ·  DMSC MBC 1.0") + "  ·  " + p.get("units", "mm"), "", 12.0)]
        out, yy = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{TB_H:.0f}" class="tb"/>'], y
        # the nTop logo has its own row at the top of the title block
        out.append(f'<path d="M{x:.1f} {yy + LOGO_ROW:.1f}h{w:.1f}" class="tbl"/>')
        out.append(ntop_logo.svg(x + 10, yy + (LOGO_ROW - LOGO_H) / 2, LOGO_H))
        out.append(T(x + w - 8, yy + LOGO_ROW / 2, "MODEL-BASED DEFINITION", 8.5, "hd", "end"))
        yy += LOGO_ROW
        for label, value, right, fs in rows:
            h = 30.0 if fs > 13 else 24.0
            out.append(f'<path d="M{x:.1f} {yy + h:.1f}h{w:.1f}" class="tbl"/>')
            out.append(T(x + 8, yy + h / 2, label, 8.5, "hd"))
            out.append(T(x + 84, yy + h / 2, value, fs, "tbv"))
            if right:
                out.append(T(x + w - 8, yy + h / 2, right, 10.5, "tbv2", "end"))
            yy += h
        # legend
        yy += 14
        xx = x + 8
        for lv, label in (("cr", "CRITICAL"), ("mj", "MAJOR"), ("no", "MINOR OR NOT CLASSED")):
            g, x1 = hexagon("PC", 0.0, 11.0)
            out.append(f'<g class="lv-{lv}" transform="translate({xx:.1f} {yy:.1f})">{g}{T(x1 + 5, 0, label, 9.5, "lg")}</g>')
            xx += x1 + 5 + tw(label, 9.5) + 16
        yy += 20
        g, x1 = hexagon("PC001", 0.0, 11.0)
        c, x2 = chevron("CR:Z", x1 + 4, 11.0)
        out.append(f'<g class="lv-no" transform="translate({x + 8:.1f} {yy:.1f})">{g}{c}'
                   f'{T(x2 + 6, 0, "TAG, THEN CRITICALITY (LEVEL:CATEGORY)", 9.5, "lg")}</g>')
        return "".join(out)

    def wrap(self, body, H):
        slug = self.p["slug"]
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" class="qcd" id="dwg-{slug}" role="img" '
                f'aria-label="Drawing of {esc(self.p["pid"])} {esc(self.p["name"])} with its model-based definition" '
                f'font-family="{FONT}">'
                f'<defs><pattern id="hatch-{slug}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                f'<rect width="7" height="7" fill="#f3f4f6"/><path d="M0 0V7" stroke="#aab1bb" stroke-width="0.8"/></pattern></defs>'
                f'<rect x="0.5" y="0.5" width="{W - 1:.0f}" height="{H - 1:.0f}" class="paper"/>'
                f'<rect x="{M / 2:.0f}" y="{M / 2:.0f}" width="{W - M:.0f}" height="{H - M:.0f}" class="frame"/>'
                f'{body}</svg>')


CSS = """
.qcd{display:block;width:100%;height:auto;background:#fff}
.qcd .paper{fill:#fff;stroke:none}
.qcd .frame{fill:none;stroke:#23262b;stroke-width:1}
.qcd text{fill:#23262b}
.qcd .hd{fill:#6b7280;letter-spacing:.04em}
.qcd .geo{stroke:#1f2328;stroke-width:1.5;stroke-linejoin:round}
.qcd .edge{stroke:#1f2328;stroke-width:.8;fill:none;stroke-linejoin:round;stroke-linecap:round}
.qcd .cl{stroke:#8a9099;stroke-width:.8;stroke-dasharray:14 3 2 3;fill:none}
.qcd .endv{fill:#eceef1;stroke:#1f2328;stroke-width:1.5;stroke-linejoin:round}
.qcd .tb{fill:#fff;stroke:#23262b;stroke-width:1}
.qcd .tbl{stroke:#23262b;stroke-width:.6}
.qcd .tbv{font-weight:600}
.qcd .tbv2{fill:#4a525c}
.qcd .lv-cr{color:#d8481c}
.qcd .lv-mj{color:#1558d6}
.qcd .lv-mn,.qcd .lv-no,.qcd .lv-gt{color:#4a525c}
.qcd .co text,.qcd .lead text{fill:currentColor}
.qcd .co .val{font-weight:600}
.qcd .co .sub{fill:#6b7280;letter-spacing:.03em}
.qcd .lg{fill:#4a525c}
.qcd .sym{fill:none;stroke:currentColor;stroke-linecap:round;stroke-linejoin:round}
.qcd .box{fill:none;stroke:currentColor;stroke-width:1}
.qcd .ln{fill:none;stroke:currentColor;stroke-width:1}
.qcd .fill{fill:currentColor;stroke:none}
.qcd .ld{fill:none;stroke:currentColor;stroke-width:.9;stroke-linejoin:round}
.qcd .dm{fill:none;stroke:currentColor;stroke-width:.9}
.qcd .ext{fill:none;stroke:currentColor;stroke-width:.6;opacity:.75}
.qcd .tag{fill:#fff;stroke:currentColor;stroke-width:1.1}
.qcd .cc{fill:#fff;stroke:currentColor;stroke-width:1.1}
.qcd .tagt,.qcd .cct{fill:currentColor;font-weight:600}
.qcd .lv-cr .tag{fill:#d8481c}
.qcd .lv-cr .tagt{fill:#fff}
.qcd .lv-mj .tag{fill:#e7efff}
.qcd .lv-gt .tag{stroke-dasharray:3 2}
.qcd .hit{fill:currentColor;opacity:0}
.qcd .co{cursor:pointer}
.qcd .co:hover .hit,.qcd .co.on .hit{opacity:.13}
.qcd .lead.on .ld,.qcd .lead.on .dm{stroke-width:2}
.qcd.filtered .co:not(.keep),.qcd.filtered .lead:not(.keep){opacity:.14}
"""


def draw(part, out_dir):
    """The sheet of one part of mbd.json as an SVG string without its style: put CSS on the page that shows it, or
    use standalone()."""
    outline = json.load(open(os.path.join(out_dir, "outlines", part["slug"] + ".json")))
    return Sheet(part, outline).build()


def standalone(svg):
    """The sheet with its style inside, for a file that is opened on its own."""
    return svg.replace('font-family=', 'style="background:#fff" font-family=', 1).replace("<defs>", f"<defs><style>{CSS}</style>", 1)


def main(out_dir, only=None):
    """Draw every part of <out_dir>/mbd.json to <out_dir>/drawings/<slug>.svg."""
    data = json.load(open(os.path.join(out_dir, "mbd.json"), encoding="utf8"))
    os.makedirs(os.path.join(out_dir, "drawings"), exist_ok=True)
    for part in data["parts"]:
        if only and part["slug"] not in only:
            continue
        svg = draw(part, out_dir)
        path = os.path.join(out_dir, "drawings", part["slug"] + ".svg")
        open(path, "w", encoding="utf8").write(standalone(svg))
        print(part["pid"], part["slug"], "revision", part["revision"], "->", path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python mbd_drawing.py <out folder that holds mbd.json and outlines/> [slug ...]")
    main(sys.argv[1], set(sys.argv[2:]) or None)
