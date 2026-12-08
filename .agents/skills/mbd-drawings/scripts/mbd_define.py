"""Make the model-based definition of a part, check it against the implicit model, and cut the views for its drawing.

A part is a Part with one Spec per characteristic. run() does this for each part:

1. Measures the nominal of every dimension on the model (mbd_geom.Meter) and compares it with the annotation.
2. Gives every characteristic a tag (PC001 ..., GT500 ... for general tolerances and reference dimensions) and a UUID,
   and stores the definition in <definitions>/<part number>.rev<letter>.mbd.json. A later run reads the tags and UUIDs
   back from the newest stored revision, so they do not change when the model is rebuilt.
3. Parses each annotation text into drawing segments (mbd_callout.frame).
4. Cuts the section outline, the visible edges behind the cut and, if asked, the end view.

It writes <out>/mbd.json and <out>/outlines/<slug>.json. mbd_drawing.py makes the sheets from those two.

Revisions. A part with released=True is frozen: if its content changes while the revision letter stays the same,
run() stops. Give the part the next letter and list each change in Part.changes as (key, what changed). The tags
carry over and the change goes into the history of the definition.

The tag and criticality notation follows the DMSC Model-Based Characteristics standard (MBC 1.0): tag "PC014",
criticality "<CR:Z>", verification plan "/CMM:100%/". The stored file is this module's own JSON, not a Bill of
Characteristics exchange file. If the reader needs that file, build it with a full MBC implementation and keep
the same tags.
"""
from __future__ import annotations

import datetime
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbd_callout as callout
import mbd_geom as geom

TEXT_KINDS = {"thread", "load", "note", "count"}     # annotations that are shown as written, not parsed
LENGTH_MATCH = 0.005        # a measured nominal within this of the annotation's nominal counts as a match
ANGLE_MATCH = 0.1           # degrees


# ------------------------------------------------------------------------------------------------ what the user writes
@dataclass
class Spec:
    """One characteristic.

    text      the annotation in plain words (see references/writing-specs.md). "{nominal}" is replaced by the
              nominal with `places` decimals, so the text and the number cannot disagree.
    measure   a function of an mbd_geom.Meter that returns the value on the model. For a pattern (count > 1) it may
              return one value (one instance measured) or a list with one value per instance; a list is checked for
              its length and every value in it.
    draw      where the callout points on the sheet, in model coordinates (a = z along the axis, x across):
                ("dia", a, r, side)            an arrow to the surface at axial position a and radius r. It is only
                                               an anchor: the diameter sign comes from "DIA" in the text, so a width
                                               across flats uses the same anchor with no "DIA".
                ("len", a0, a1, x0, x1, side)  a length from a0 to a1; the extension lines start at heights x0, x1
                ("pt", a, x, side)             a leader to the point (a, x) on a surface
                None                           no leader: listed under the view
              side is "t" (callout above the view) or "b" (below). Outside features read best above, inside below.
    stack     the key of another Spec on the same feature: this callout is drawn under that one, on its leader.
    source    "model" measured on the model, "mass" calculated from the volume, "calc" a value from a calculation
              elsewhere, "" not evaluated on the nominal model (geometric tolerances, texture, notes).
    """
    key: str
    kind: str
    text: str
    description: str
    feature: str | None = None
    nominal: float | None = None
    tol: tuple | None = None            # (minus, plus), both positive
    lower: float | None = None
    upper: float | None = None
    unit: str = "mm"
    count: int = 1
    cc: tuple = ()                      # criticality, for example (">CR:Z>",) or ("<MJ:F>",)
    pra: tuple = ()                     # requirements this protects: (("REQ-001", "urn:..."), ...)
    vpr: tuple = ()                     # verification plan, for example ("/CMM:100%/",)
    general: bool = False               # a general tolerance or a reference or basic dimension: tag GT...
    measure: Callable | None = None
    draw: tuple | None = None
    stack: str | None = None
    places: int = 2
    source: str = "model"


@dataclass
class Part:
    pid: str                            # part number
    name: str
    slug: str                           # file name stem
    field: Callable                     # f(points (n, 3)) -> n values, negative in the material
    box: tuple                          # ((x0, y0, z0), (x1, y1, z1)) around the part
    material: str
    datums: dict                        # {"A": "bore", "B": "flange face"}
    specs: list = field(default_factory=list)
    density: float | None = None        # g/cm3, for the mass (lengths in mm)
    mass_g: float | None = None         # or the mass itself
    qty: int = 1
    frame: str = ""                     # one line that says where the origin is, printed on the sheet
    end_view: bool = False
    skip_edges: tuple = ()              # axial ranges (a0, a1) with no edge lines: a thread is only noise
    skip_r: float = 1e9                 # in the end view the ranges above apply inside this radius
    revision: str = "A"
    changes: tuple = ()                 # ((key, what changed in this revision), ...)
    released: bool = False
    purchased: bool = False
    units: str = "mm"
    standards: str = "ASME Y14.5-2018  ·  DMSC MBC 1.0"


def size(key, text, desc, feature, nominal, tol, draw, measure, places=2, **kw):
    """A toleranced size or length. tol = (minus, plus)."""
    return Spec(key, "size", text, desc, feature, nominal, tol, draw=draw, measure=measure, places=places, **kw)


def gdt(key, kind, text, desc, feature, upper, draw=None, stack=None, **kw):
    """A geometric tolerance. kind: position, runout, perpendicularity, flatness, profile ..."""
    return Spec(key, kind, text, desc, feature, 0.0, None, upper=upper, draw=draw, stack=stack, source="", **kw)


def tex(key, desc, feature, ra, stack=None, draw=None, removal="MRR", **kw):
    """A surface texture Ra. removal: "MRR" material removal required, "NMR" not allowed, "" either."""
    words = ["TEXTURE"] + ([removal] if removal else []) + ["Ra", f"{ra:g}"]
    return Spec(key, "surface texture", " ".join(words), desc, feature, None, None, upper=ra, unit="µm", stack=stack,
                draw=draw, source="", **kw)


def note(key, text, desc, feature=None, **kw):
    """A note, shown as written under the view. A requirement on the part (material, finish, marking) keeps the
    default and gets a PC tag. A note that only informs the reader ("tolerances proposed, not reviewed", "thread
    modelled as a plain cylinder") takes general=True and gets a GT tag."""
    return Spec(key, "note", text, desc, feature, None, None, unit="", source=kw.pop("source", ""), **kw)


def written(key, kind, text, desc, feature=None, draw=None, stack=None, **kw):
    """A characteristic whose text is shown as written and not parsed. kind: "thread", "load" or "count". It can
    have its own leader (draw) or stand under a size callout (stack), like any other characteristic."""
    if kind not in TEXT_KINDS:
        raise ValueError(f"{key}: kind {kind!r} is parsed; written() is for {sorted(TEXT_KINDS)}")
    return Spec(key, kind, text, desc, feature, None, None, unit="", draw=draw, stack=stack,
                source=kw.pop("source", ""), **kw)


def thread(key, text, desc, feature="Thread", draw=None, stack=None, **kw):
    """A thread designation, shown as written: "G 1/4 A, ISO 228-1, 10.0 MIN FULL THREAD". To make the thread a
    datum feature, put "[A]" on a size callout of its major (or pitch) diameter and stack the thread under it."""
    return written(key, "thread", text, desc, feature, draw, stack, **kw)


def ref(key, text, desc, feature, nominal, draw, measure, places=2, **kw):
    """A reference dimension, written "({nominal})" in the text."""
    return Spec(key, "reference dimension", text, desc, feature, nominal, None, general=True, draw=draw, measure=measure,
                places=places, **kw)


def basic(key, text, desc, feature, nominal, draw, measure, places=2, **kw):
    """A basic dimension, written "BASIC {nominal}" in the text."""
    return Spec(key, "basic dimension", text, desc, feature, nominal, None, general=True, draw=draw, measure=measure,
                places=places, **kw)


def mass(key, feature=None, percent=3):
    return Spec(key, "mass", "MASS {nominal} g +/-%g %%" % percent, "Part mass (calculated from the model)", feature, None,
                (percent / 100, percent / 100), unit="g", places=1, source="mass")


def general_profile(key, value=0.2, datums="A | B"):
    """The tolerance of every surface that has no callout of its own. A model-based definition needs one: without
    it most of the part has no requirement at all."""
    return Spec(key, "profile", f"UNLESS SPECIFIED: PROFILE OF A SURFACE {value:g} | {datums}",
                "General tolerance: every surface without its own callout, to the model", None, 0.0, None, upper=value,
                general=True, source="")


# ------------------------------------------------------------------------------------------------ the check on the model
def _fmt(value, places):
    return f"{value:.{places}f}" if places else f"{int(round(value))}"


def _measure(spec, meter):
    if spec.measure is None:
        return None, ""
    try:
        v = spec.measure(meter)
        return ([float(x) for x in v] if isinstance(v, (list, tuple)) else float(v)), ""
    except Exception as error:                       # a measuring line that misses the feature is a finding, not a crash
        return None, f"{type(error).__name__}: {error}"


def _check(spec, nominal, lower, upper, measured):
    """(status, deviation). matches / differs: the nominal on the model against the annotation. in limits / out of
    limits: a MIN or MAX annotation. no data: the measurement failed. calculated, from a calculation, not evaluated."""
    if spec.source == "mass":
        return "calculated", None
    if spec.source == "calc":
        return "from a calculation", None
    if spec.measure is None or spec.source != "model":
        return "not evaluated", None
    if measured is None:
        return "no data", None
    values = measured if isinstance(measured, list) else [measured]
    if isinstance(measured, list) and spec.count > 1 and len(values) != spec.count:
        return "differs", None
    worst = max(values, key=lambda v: abs(v - nominal)) - nominal
    if spec.tol is None and not spec.general and (lower is not None or upper is not None):
        ok = all((lower is None or v >= lower) and (upper is None or v <= upper) for v in values)
        return ("in limits" if ok else "out of limits"), worst
    limit = ANGLE_MATCH if spec.unit == "deg" else 0.5 if spec.unit == "count" else LENGTH_MATCH
    return ("matches" if abs(worst) <= limit else "differs"), worst


# ------------------------------------------------------------------------------------------------ the stored definition
def _content(doc):
    return {k: v for k, v in doc.items() if k not in ("history", "state")}


def _store(part, rows, folder, namespace):
    """Tags and UUIDs for the characteristics of this part, kept from the newest stored revision. Writes the file of
    this revision when its content is new. Returns {key: (tag, uuid)}."""
    path = os.path.join(folder, f"{part.pid}.rev{part.revision}.mbd.json")
    old, old_rev = None, None
    for c in range(ord(part.revision), 64, -1):                       # this revision if stored, else the one before
        q = os.path.join(folder, f"{part.pid}.rev{chr(c)}.mbd.json")
        if os.path.exists(q):
            old, old_rev = json.load(open(q, encoding="utf8")), chr(c)
            break
    known = {c["key"]: (c["tag"], c["uuid"]) for c in old["characteristics"]} if old else {}
    used = {"PC": [int(t[2:]) for t, _ in known.values() if t.startswith("PC")],
            "GT": [int(t[2:]) for t, _ in known.values() if t.startswith("GT")]}
    ns = uuid.uuid5(uuid.NAMESPACE_URL, namespace)
    ids = {}
    for spec in part.specs:
        if spec.key in known:
            ids[spec.key] = known[spec.key]
            continue
        series = "GT" if spec.general else "PC"
        number = max(used[series], default=499 if spec.general else 0) + 1
        used[series].append(number)
        ids[spec.key] = (f"{series}{number:03d}", str(uuid.uuid5(ns, f"{part.pid}/{spec.key}")))
    chars = sorted(({"tag": ids[s.key][0], "uuid": ids[s.key][1], "key": s.key, **rows[s.key], "description": s.description,
                     "feature": s.feature, "count": s.count, "general": s.general, "cc": list(s.cc),
                     "pra": [list(p) for p in s.pra], "vpr": list(s.vpr)} for s in part.specs),
                   key=lambda c: (c["tag"][:2] == "GT", int(c["tag"][2:])))
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    doc = dict(format="mbd-definition/1", part=part.pid, name=part.name, revision=part.revision,
               state="released" if part.released else "draft", characteristics=chars)
    same = old is not None and _content(old) == _content(doc)
    if old is not None and old_rev == part.revision:
        if not same and old["state"] == "released":
            raise RuntimeError(
                f"{part.pid} revision {part.revision} is released and its definition changed. Give the part the next "
                f"revision letter and list each change in Part.changes as (key, what changed).")
        history = old["history"]
    else:
        history = (old["history"] if old else []) + [dict(when=now, action="create" if old is None else "revise", tag="*",
                                                          detail=part.revision if old is None else f"{old_rev} -> {part.revision}")]
        if old is not None:
            if not part.changes and _content(old | {"revision": part.revision}) != _content(doc):
                raise RuntimeError(f"{part.pid}: revision {part.revision} differs from {old_rev} but Part.changes is empty. "
                                   f"List each change as (key, what changed).")
            history += [dict(when=now, action="modify", tag=ids[key][0], detail=text) for key, text in part.changes]
    if part.released and (old is None or old_rev != part.revision or old["state"] != "released"):
        history = history + [dict(when=now, action="release", tag="*", detail=part.revision)]
    doc["history"] = history
    if not (old is not None and old_rev == part.revision and same and old["state"] == doc["state"]):
        os.makedirs(folder, exist_ok=True)
        json.dump(doc, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    return ids, path


# ------------------------------------------------------------------------------------------------ one part
def one_part(part, out_dir, definitions, namespace, pixels=2400):
    t0 = time.time()
    meter = geom.Meter(part.field)
    if part.mass_g is not None:
        mass_g = part.mass_g
    elif part.density is not None:
        mass_g = geom.volume(part.field, part.box) * part.density / 1000.0
    else:
        mass_g = None
    rows, info = {}, {}
    for spec in part.specs:
        nominal = round(mass_g, 1) if spec.source == "mass" and mass_g is not None else spec.nominal
        lower, upper = spec.lower, spec.upper
        if spec.tol is not None and nominal is not None:
            if spec.source == "mass":
                lower, upper = round(nominal * (1 - spec.tol[0]), 2), round(nominal * (1 + spec.tol[1]), 2)
            else:
                lower, upper = round(nominal - spec.tol[0], 6), round(nominal + spec.tol[1], 6)
        text = spec.text.format(nominal=_fmt(nominal, spec.places)) if nominal is not None else spec.text
        measured, problem = _measure(spec, meter) if spec.source == "model" else (None, "")
        status, deviation = _check(spec, nominal, lower, upper, measured)
        rows[spec.key] = dict(kind=spec.kind, text=text, nominal=nominal, lower=lower, upper=upper, unit=spec.unit)
        info[spec.key] = dict(measured=measured, problem=problem, status=status, deviation=deviation)
    keys = [s.key for s in part.specs]
    for s in part.specs:
        if s.stack and s.stack not in keys:
            raise ValueError(f"{part.pid} {s.key}: stack names {s.stack!r}, which is not a key of this part")
        if s.stack and s.draw:
            raise ValueError(f"{part.pid} {s.key}: give stack or draw, not both")
    ids, store = _store(part, rows, definitions, namespace)
    chars = []
    for spec in part.specs:
        a, i = rows[spec.key], info[spec.key]
        frame = [dict(type="text", text=a["text"])] if a["kind"] in TEXT_KINDS else callout.frame(a["kind"], a["text"])
        chars.append(dict(
            key=spec.key, tag=ids[spec.key][0], uuid=ids[spec.key][1], kind=a["kind"], text=a["text"],
            shown=callout.frame_text(frame), frame=frame, description=spec.description, feature=spec.feature,
            nominal=a["nominal"], lower=a["lower"], upper=a["upper"], unit=a["unit"], count=spec.count, general=spec.general,
            cc=list(spec.cc), pra=[p[0] for p in spec.pra], vpr=list(spec.vpr), draw=list(spec.draw) if spec.draw else None,
            stack=spec.stack, source=spec.source, places=spec.places, measured=i["measured"], status=i["status"],
            deviation=i["deviation"], problem=i["problem"]))
    chars.sort(key=lambda c: (c["tag"][:2] == "GT", int(c["tag"][2:])))
    # the views
    loops = geom.section(part.field, part.box)
    lines = [l for l in geom.visible_edges(part.field, part.box, "section", pixels=pixels)
             if not any((l[:, 0] >= a0).all() and (l[:, 0] <= a1).all() for a0, a1 in part.skip_edges)]
    lines = geom.tidy_edges(lines, loops)
    end = geom.end_view(part.field, part.box) if part.end_view else []
    end_lines = geom.tidy_edges(geom.visible_edges(part.field, part.box, "end", pixels=pixels, skip=part.skip_edges,
                                                   skip_r=part.skip_r), end) if part.end_view else []
    os.makedirs(os.path.join(out_dir, "outlines"), exist_ok=True)
    rnd = lambda ls: [np.round(l, 4).tolist() for l in ls]
    json.dump(dict(section=rnd(loops), edges=rnd(lines), end=rnd(end), end_edges=rnd(end_lines),
                   box=[list(map(float, part.box[0])), list(map(float, part.box[1]))]),
              open(os.path.join(out_dir, "outlines", part.slug + ".json"), "w"))
    counts = {}
    for c in chars:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    print(f"{part.pid} {part.name} rev {part.revision}: {len(chars)} characteristics, {counts}, "
          + (f"mass {mass_g:.2f} g, " if mass_g is not None else "")
          + f"{len(loops)} section loops, {len(lines)} edge lines, {len(end)} end loops, {time.time() - t0:.0f} s", flush=True)
    bad = [c for c in chars if c["status"] in ("differs", "no data", "out of limits")]
    for c in bad:
        print("   ", c["status"].upper(), c["tag"], c["key"], "annotation", c["nominal"], "model", c["measured"], c["problem"], flush=True)
    doc = json.load(open(store, encoding="utf8"))
    return dict(pid=part.pid, name=part.name, slug=part.slug, qty=part.qty, material=part.material, datums=part.datums,
                frame=part.frame, purchased=part.purchased, mass_g=None if mass_g is None else round(mass_g, 2),
                revision=part.revision, state=doc["state"], units=part.units, standards=part.standards,
                changes=[dict(tag=ids[k][0], text=t) for k, t in part.changes], history=doc["history"],
                characteristics=chars, store=os.path.relpath(store, os.path.dirname(os.path.abspath(out_dir))).replace("\\", "/")), len(bad)


def run(parts, out_dir, definitions=None, requirements=None, namespace="urn:mbd:parts", only=None, pixels=2400):
    """Define and check every part, write <out_dir>/mbd.json and the outlines. Returns the number of characteristics
    that do not agree with the model: fix those before drawing, the sheet would show a wrong number.

    With `only` (a set of slugs) the other parts keep their stored result in mbd.json."""
    definitions = definitions or os.path.join(os.path.dirname(os.path.abspath(out_dir)), "definitions")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "mbd.json")
    kept = {p["slug"]: p for p in json.load(open(path, encoding="utf8"))["parts"]} if only and os.path.exists(path) else {}
    out, wrong = [], 0
    for part in parts:
        if only and part.slug not in only:
            if part.slug in kept:
                out.append(kept[part.slug])
            continue
        result, bad = one_part(part, out_dir, definitions, namespace, pixels)
        out.append(result)
        wrong += bad
    json.dump(dict(requirements=requirements or {}, parts=out, length_match=LENGTH_MATCH, angle_match_deg=ANGLE_MATCH),
              open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    total = sum(len(p["characteristics"]) for p in out)
    print(f"total {total} characteristics on {len(out)} parts; {wrong} do not agree with the model")
    return wrong
