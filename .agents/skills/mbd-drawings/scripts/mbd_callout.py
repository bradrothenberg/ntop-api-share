"""The presentation of a characteristic: drawing symbols for the annotation, and a reading in plain words.

``frame`` reads the annotation text of a characteristic and gives a list of segments. A viewer draws each segment
as a drawing symbol (ASME Y14.5 style): a count, a dimension with its tolerance, a feature control frame, a datum
feature symbol, a datum target, a surface texture symbol, or plain text. The annotation text stays the source: the
segments are a second form of the same data.

The annotation text uses plain words for the symbols. ``CATALOG`` lists each word with an example. A segment has the
keys of the first version of this module, plus optional keys that are present only when the annotation uses them
(``modifiers``, ``zone``, ``per_unit``, ``composite``, ``rows``, ``below``, ``limits``, ``limit``).

``meanings`` and ``requirement`` give sentences for a person who does not know the symbols.
"""
from __future__ import annotations

import re

# Geometric characteristics of a feature control frame: annotation words -> symbol name.
GEOMETRIC = {
    "POSITION": "position", "PROFILE OF A SURFACE": "profile_of_a_surface", "PROFILE OF A LINE": "profile_of_a_line",
    "CIRCULAR RUNOUT": "circular_runout", "TOTAL RUNOUT": "total_runout", "FLATNESS": "flatness",
    "STRAIGHTNESS": "straightness", "CIRCULARITY": "circularity", "CYLINDRICITY": "cylindricity",
    "PERPENDICULARITY": "perpendicularity", "PARALLELISM": "parallelism", "ANGULARITY": "angularity",
    "CONCENTRICITY": "concentricity", "SYMMETRY": "symmetry",
}
GEOMETRIC_WORDS = sorted((tuple(k.split()) for k in GEOMETRIC), key=len, reverse=True)
UNITS = {"kg": "kg", "g": "g", "mm": "mm", "DEG": "deg"}
# The symbol before the value of a dimension: annotation word -> prefix name.
PREFIXES = {"DIA": "diameter", "R": "radius", "SDIA": "spherical_diameter", "SR": "spherical_radius",
            "CR": "controlled_radius", "SQ": "square", "ARC": "arc_length", "DEPTH": "depth"}
# The shape of a tolerance zone: annotation word -> zone name.
ZONES = {"DIA": "diameter", "SDIA": "spherical_diameter"}
# Modifiers after a tolerance, a dimension or a datum reference: annotation word -> modifier name.
MODIFIERS = {
    "(M)": "maximum_material_condition", "(L)": "least_material_condition", "(S)": "regardless_of_feature_size",
    "(P)": "projected_tolerance_zone", "(F)": "free_state", "(T)": "tangent_plane", "(U)": "unequally_disposed",
    "(I)": "independency", "(ST)": "statistical_tolerance", "(CF)": "continuous_feature", "(DYN)": "dynamic_profile",
    "(TR)": "translation",
}
VALUED = ("projected_tolerance_zone", "unequally_disposed")      # a number follows these modifiers
# Symbols that go before a dimension, and symbols with a ratio.
HOLE_SYMBOLS = {"CBORE": "counterbore", "CSK": "countersink", "SF": "spotface"}
RATIO_SYMBOLS = {"TAPER": "conical_taper", "SLOPE": "slope"}
EXTENT_SYMBOLS = {"AROUND": "all_around", "OVER": "all_over"}
TEXTURE = {"MRR": "required", "NMR": "prohibited"}             # material removal of a surface texture symbol

_NUMBER = re.compile(r"^(\d+(?:\.\d+)?)(,?)$")
_RANGE = re.compile(r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)(,?)$")
_RATIO = re.compile(r"^(\d+(?:\.\d+)?:\d+(?:\.\d+)?),?$")
_ZONE = re.compile(r"^(\d+(?:\.\d+)?)(?:/(\d+(?:\.\d+)?(?:X\d+(?:\.\d+)?)?))?,?$")
_COUNT = re.compile(r"^(\d+)X$")
_REFERENCE = re.compile(r"^\((\d+(?:\.\d+)?)\)$")
_PLUS_MINUS = re.compile(r"^\+/-(\d+(?:\.\d+)?)$")
_LIMITS = re.compile(r"^(\+?\d+(?:\.\d+)?)/(-?\d+(?:\.\d+)?)$")
_DATUM_FEATURE = re.compile(r"^\[([A-Z])\]$")
_DATUM_TARGET = re.compile(r"^\[([A-Z]\d+)((?::[A-Z0-9.]+)*)\]$")
_AREA = re.compile(r"^(DIA|SDIA|SQ)?(\d+(?:\.\d+)?(?:X\d+(?:\.\d+)?)?)$")
_DATUM = re.compile(r"^[A-Z](\([ML]\))?(-[A-Z](\([ML]\))?)?(\(TR\))?$")
_LETTER = re.compile(r"^[A-Z]$")
_PARAMETER = re.compile(r"^[RW][a-z]{1,3}$")


def _tolerance(tokens: list[str], k: int) -> tuple[dict | None, int]:
    """The tolerance at token k, and the index of the next token."""
    if k >= len(tokens):
        return None, k
    m = _PLUS_MINUS.match(tokens[k])
    if m:
        percent = k + 1 < len(tokens) and tokens[k + 1] == "%"
        return dict(plus_minus=m.group(1), unit="%" if percent else None), k + (2 if percent else 1)
    m = _LIMITS.match(tokens[k])
    if m:
        return dict(plus=m.group(1), minus=m.group(2)), k + 1
    return None, k


def _modifiers(tokens: list[str], k: int) -> tuple[list[dict], int]:
    """The modifiers "(M) (P) 12" at token k, and the index of the next token."""
    found = []
    while k < len(tokens) and tokens[k] in MODIFIERS:
        modifier, k = dict(name=MODIFIERS[tokens[k]]), k + 1
        if modifier["name"] in VALUED and k < len(tokens) and (m := _NUMBER.match(tokens[k])):
            modifier["value"], k = m.group(1), k + 1
        found.append(modifier)
    return found, k


def _datums(tokens: list[str], k: int) -> tuple[list[str], int]:
    """The datum references "| A | B(M)" at token k, and the index of the next token."""
    found = []
    while k + 1 < len(tokens) and tokens[k] == "|" and _DATUM.match(tokens[k + 1]):
        datum, k = tokens[k + 1], k + 2
        while k < len(tokens) and tokens[k] in ("(M)", "(L)", "(TR)"):      # "A (M)" is the same as "A(M)"
            datum, k = datum + tokens[k], k + 1
        found.append(datum)
    return found, k


def _row(tokens: list[str], k: int) -> tuple[dict | None, int]:
    """One row of a feature control frame at token k: the zone, the tolerance, the modifiers and the datums."""
    zone = ZONES.get(tokens[k]) if k < len(tokens) else None
    k += 1 if zone else 0
    m = _ZONE.match(tokens[k]) if k < len(tokens) else None
    if not m:
        return None, k
    modifiers, k = _modifiers(tokens, k + 1)
    datums, k = _datums(tokens, k)
    row = dict(diameter_zone=zone == "diameter", tolerance=m.group(1), datums=datums)
    if zone == "spherical_diameter":
        row["zone"] = zone
    if m.group(2):
        row["per_unit"] = m.group(2)
    if modifiers:
        row["modifiers"] = modifiers
    return row, k


def _control(tokens: list[str], k: int) -> tuple[dict | None, int]:
    """The feature control frame at token k, and the index of the next token. None: no frame starts at token k."""
    composite = tokens[k] == "COMPOSITE"
    j = k + 1 if composite else k
    words = next((w for w in GEOMETRIC_WORDS if tuple(tokens[j:j + len(w)]) == w), None)
    if not words:
        return None, k
    row, j = _row(tokens, j + len(words))
    if row is None:
        return None, k
    segment = dict(type="feature_control_frame", characteristic=GEOMETRIC[" ".join(words)], **row)
    if composite:                                # the lower rows of a composite frame have no symbol of their own
        segment["composite"], segment["rows"] = True, []
        while j < len(tokens) and tokens[j] == "//":
            row, after = _row(tokens, j + 1)
            if row is None:
                break
            segment["rows"].append(row)
            j = after
    return segment, j


def _datum_target(token: str) -> dict | None:
    """The datum target "[A1]", "[A1:DIA6]" or "[A1:DIA6:MOVABLE]"."""
    m = _DATUM_TARGET.match(token)
    if not m:
        return None
    segment = dict(type="datum_target", label=m.group(1))
    for word in m.group(2).split(":")[1:]:
        area = _AREA.match(word)
        if word == "MOVABLE":
            segment["movable"] = True
        elif area and "area" not in segment:
            segment["area"] = dict(prefix=PREFIXES.get(area.group(1)), value=area.group(2))
        else:
            return None
    return segment


def frame(kind: str, text: str) -> list[dict]:
    """The segments of an annotation text. A note is one text segment."""
    if kind == "note":
        return [dict(type="text", text=text)]
    tokens, out, words, k, basic = text.split(), [], [], 0, False

    def flush():
        if words:
            out.append(dict(type="text", text=" ".join(words)))
            words.clear()

    def number(j: int):
        return _NUMBER.match(tokens[j]) if j < len(tokens) else None

    def dimension(value: str, prefix: str | None, after: int, comma: str = "", reference: bool = False,
                  limits: dict | None = None) -> int:
        nonlocal basic
        unit = None
        if after < len(tokens) and tokens[after] in UNITS:
            unit, after = UNITS[tokens[after]], after + 1
        fixed = reference or basic or limits is not None
        tolerance, after = (None, after) if fixed else _tolerance(tokens, after)
        segment = dict(type="dimension", prefix=prefix, value=value, unit=unit, basic=basic, reference=reference,
                       tolerance=tolerance, suffix=comma or None)
        if limits is not None:
            segment["limits"] = limits
        if not fixed and tolerance is None and after < len(tokens) and tokens[after] in ("MIN", "MAX"):
            segment["limit"], after = tokens[after].lower(), after + 1
        modifiers, after = _modifiers(tokens, after)
        if modifiers:
            segment["modifiers"] = modifiers
        flush()
        out.append(segment)
        basic = False
        return after

    def size(j: int, prefix: str | None) -> int | None:
        """A dimension value or a limit dimension at token j. None: no value at token j."""
        if m := number(j):
            return dimension(m.group(1), prefix, j + 1, m.group(2))
        if j < len(tokens) and (m := _RANGE.match(tokens[j])):
            low, high = sorted((m.group(1), m.group(2)), key=float)
            return dimension(m.group(1), prefix, j + 1, m.group(3), limits=dict(lower=low, upper=high))
        return None

    while k < len(tokens):
        token = tokens[k]
        segment, j = _control(tokens, k)
        if segment is None and token == "//" and out and out[-1]["type"] == "feature_control_frame" and not words:
            segment, j = _control(tokens, k + 1)             # a second frame below the first one
            if segment is not None:
                segment["below"] = True
        if segment is not None:
            flush()
            out.append(segment)
            k = j
            continue
        if token == "BASIC":
            basic, k = True, k + 1
            continue
        if m := _COUNT.match(token):
            flush()
            out.append(dict(type="count", count=int(m.group(1))))
            k += 1
            continue
        if m := _REFERENCE.match(token):
            k = dimension(m.group(1), None, k + 1, reference=True)
            continue
        if m := _DATUM_FEATURE.match(token):
            flush()
            out.append(dict(type="datum_feature", letter=m.group(1)))
            k += 1
            continue
        if segment := _datum_target(token):
            flush()
            out.append(segment)
            k += 1
            continue
        if token in PREFIXES and (j := size(k + 1, PREFIXES[token])) is not None:
            k = j
            continue
        if token in HOLE_SYMBOLS and k + 1 < len(tokens) and (tokens[k + 1] in PREFIXES or number(k + 1)):
            flush()
            out.append(dict(type="symbol", name=HOLE_SYMBOLS[token]))
            k += 1
            continue
        if token in RATIO_SYMBOLS and k + 1 < len(tokens) and (m := _RATIO.match(tokens[k + 1])):
            flush()
            out.append(dict(type="symbol", name=RATIO_SYMBOLS[token], text=m.group(1)))
            k += 2
            continue
        if token == "ALL" and k + 1 < len(tokens) and tokens[k + 1] in EXTENT_SYMBOLS:
            flush()
            out.append(dict(type="symbol", name=EXTENT_SYMBOLS[tokens[k + 1]]))
            k += 2
            continue
        if _LETTER.match(token) and k + 2 < len(tokens) and tokens[k + 1] == "<->" and _LETTER.match(tokens[k + 2]):
            flush()
            out.append(dict(type="between", start=token, end=tokens[k + 2]))
            k += 3
            continue
        if token == "TEXTURE":
            j = k + 2 if k + 1 < len(tokens) and tokens[k + 1] in TEXTURE else k + 1
            if j + 1 < len(tokens) and _PARAMETER.match(tokens[j]) and (m := number(j + 1)):
                segment = dict(type="surface_texture", parameter=tokens[j], value=m.group(1))
                if j > k + 1:
                    segment["removal"] = TEXTURE[tokens[k + 1]]
                flush()
                out.append(segment)
                k = j + 2
                continue
        if m := _NUMBER.match(token):
            # A number is a dimension when it is basic, when a tolerance or MIN or MAX follows it (also after a unit),
            # or when it is the angle of "X 90 DEG".
            unit = tokens[k + 1] if k + 1 < len(tokens) and tokens[k + 1] in UNITS else None
            j = k + 2 if unit else k + 1
            angle = unit == "DEG" and k > 0 and tokens[k - 1] == "X"
            if basic or angle or _tolerance(tokens, j)[0] is not None or (j < len(tokens) and tokens[j] in ("MIN", "MAX")):
                k = dimension(m.group(1), None, k + 1, m.group(2))
                continue
        if _RANGE.match(token):
            k = size(k, None)
            continue
        if token == "|":
            datums, j = _datums(tokens, k)
            if datums:
                flush()
                out.append(dict(type="datum_reference", datums=datums))
                k = j
                continue
        words.append(token)
        k += 1
    flush()
    return out


# ------------------------------------------------------------------------------------------------------- one line of text
_CHARACTERISTIC_TEXT = {
    "position": "⌖", "profile_of_a_surface": "⌓", "profile_of_a_line": "⌒", "circular_runout": "↗",
    "total_runout": "⌰", "flatness": "⏥", "straightness": "⏤", "circularity": "○", "cylindricity": "⌭",
    "perpendicularity": "⟂", "parallelism": "∥", "angularity": "∠", "concentricity": "◎", "symmetry": "⌯"}
_MODIFIER_TEXT = {
    "maximum_material_condition": "Ⓜ", "least_material_condition": "Ⓛ", "regardless_of_feature_size": "Ⓢ",
    "projected_tolerance_zone": "Ⓟ", "free_state": "Ⓕ", "tangent_plane": "Ⓣ", "unequally_disposed": "Ⓤ",
    "independency": "Ⓘ", "statistical_tolerance": "⟨ST⟩", "continuous_feature": "⟨CF⟩", "dynamic_profile": "△",
    "translation": "▷"}
_PREFIX_TEXT = {"diameter": "⌀", "radius": "R", "spherical_diameter": "S⌀", "spherical_radius": "SR",
                "controlled_radius": "CR", "square": "□", "arc_length": "⌒", "depth": "↧", None: ""}
_SYMBOL_TEXT = {"counterbore": "⌴", "countersink": "⌵", "spotface": "⌴SF", "conical_taper": "⌲", "slope": "⌳",
                "all_around": "ALL AROUND", "all_over": "ALL OVER"}
_TEXTURE_TEXT = {None: "√", "required": "√(MRR)", "prohibited": "√(NMR)"}


def _modifier_text(modifiers: list[dict]) -> str:
    return "".join(_MODIFIER_TEXT[m["name"]] + m.get("value", "") for m in modifiers)


def _datum_text(datum: str) -> str:
    return datum.replace("(M)", "Ⓜ").replace("(L)", "Ⓛ").replace("(TR)", "▷")


def _row_text(row: dict) -> list[str]:
    zone = "S⌀" if row.get("zone") == "spherical_diameter" else "⌀" if row["diameter_zone"] else ""
    zone += row["tolerance"] + (f"/{row['per_unit']}" if row.get("per_unit") else "") + _modifier_text(row.get("modifiers", []))
    return [zone, *map(_datum_text, row["datums"])]


def frame_text(segments: list[dict]) -> str:
    """The segments as one line of text with Unicode drawing symbols. For logs, tests and plain-text handoff."""
    out = []
    for s in segments:
        if s["type"] == "count":
            out.append(f"{s['count']}X")
        elif s["type"] == "text":
            out.append(s["text"])
        elif s["type"] == "datum_feature":
            out.append(f"[{s['letter']}]")
        elif s["type"] == "datum_reference":
            out.append("|" + "|".join(map(_datum_text, s["datums"])) + "|")
        elif s["type"] == "datum_target":
            area = s.get("area")
            out.append("(" + (_PREFIX_TEXT[area["prefix"]] + area["value"] + "/" if area else "") + s["label"] + ")"
                       + (" MOVABLE" if s.get("movable") else ""))
        elif s["type"] == "symbol":
            out.append(_SYMBOL_TEXT[s["name"]] + s.get("text", ""))
        elif s["type"] == "between":
            out.append(f"{s['start']}↔{s['end']}")
        elif s["type"] == "surface_texture":
            out.append(f"{_TEXTURE_TEXT[s.get('removal')]}{s['parameter']} {s['value']}")
        elif s["type"] == "feature_control_frame":
            rows = [_row_text(s)] + [_row_text(r) for r in s.get("rows", [])]
            text = " // ".join("|" + "|".join(([_CHARACTERISTIC_TEXT[s["characteristic"]]] if k == 0 else []) + r) + "|"
                               for k, r in enumerate(rows))
            out.append(("// " if s.get("below") else "") + text)
        else:
            unit = {"deg": "°", None: ""}.get(s["unit"], " " + (s["unit"] or ""))
            limits = s.get("limits")
            value = _PREFIX_TEXT[s["prefix"]] + (f"{limits['upper']}/{limits['lower']}" if limits else s["value"]) + unit
            value = f"[{value}]" if s["basic"] else f"({value})" if s["reference"] else value
            t = s["tolerance"]
            if t and "plus_minus" in t:
                value += f" ±{t['plus_minus']}" + (f" {t['unit']}" if t["unit"] else "")
            elif t:
                value += f" {t['plus']}/{t['minus']}"
            if s.get("limit"):
                value += " " + s["limit"].upper()
            if s.get("modifiers"):
                value += " " + _modifier_text(s["modifiers"])
            out.append(value + (s["suffix"] or ""))
    return " ".join(out)


# -------------------------------------------------------------------------------------------- the symbols in plain words
CHARACTERISTIC_MEANING = {
    "position": "Position: the feature must be at its true position, in the tolerance zone.",
    "profile_of_a_surface": "Profile of a surface: each point of the surface must be in a zone about the true profile.",
    "profile_of_a_line": "Profile of a line: each line element of the surface must be in a zone about the true profile.",
    "circular_runout": "Circular runout: at each circular section, the surface must not move more than the tolerance "
                       "when the part turns about the datum axis.",
    "total_runout": "Total runout: the complete surface must not move more than the tolerance when the part turns about "
                    "the datum axis.",
    "flatness": "Flatness: the surface must be between two parallel planes.",
    "straightness": "Straightness: each line element, or the axis, must be in a straight zone.",
    "circularity": "Circularity: each circular section must be between two concentric circles.",
    "cylindricity": "Cylindricity: the surface must be between two coaxial cylinders.",
    "perpendicularity": "Perpendicularity: the feature must be at 90 degrees to the datum, in the tolerance zone.",
    "parallelism": "Parallelism: the feature must be parallel to the datum, in the tolerance zone.",
    "angularity": "Angularity: the feature must be at the basic angle to the datum, in the tolerance zone.",
    "concentricity": "Concentricity: the median points of the feature must be in a zone about the datum axis.",
    "symmetry": "Symmetry: the median points of the feature must be in a zone about the datum center plane.",
}
MODIFIER_MEANING = {
    "maximum_material_condition": "Circled M: the tolerance applies at maximum material condition. The tolerance "
                                  "becomes larger when the feature has less material.",
    "least_material_condition": "Circled L: the tolerance applies at least material condition. The tolerance becomes "
                                "larger when the feature has more material.",
    "regardless_of_feature_size": "Circled S: the tolerance applies regardless of the feature size. This is the default "
                                  "since 1994.",
    "projected_tolerance_zone": "Circled P: a projected tolerance zone. The zone is outside the feature, along the height "
                                "after the symbol.",
    "free_state": "Circled F: the tolerance applies in the free state, without restraint of the part.",
    "tangent_plane": "Circled T: the tolerance applies to the plane that is tangent to the high points of the surface.",
    "unequally_disposed": "Circled U: an unequally disposed profile. The value after the symbol is the part of the zone "
                          "that adds material.",
    "independency": "Circled I: independency. The limits of size do not control the form of the feature.",
    "statistical_tolerance": "ST: a statistical tolerance. The process must be in statistical control.",
    "continuous_feature": "CF: a continuous feature. The interrupted surfaces are one feature.",
    "dynamic_profile": "Triangle: a dynamic profile. The zone controls the form, and its size can change.",
    "translation": "Open triangle: the datum feature simulator can translate.",
}
PREFIX_MEANING = {
    "diameter": "The circle with a line is the diameter symbol.",
    "radius": "R: a radius.",
    "spherical_diameter": "S and the diameter symbol: a spherical diameter.",
    "spherical_radius": "SR: a spherical radius.",
    "controlled_radius": "CR: a controlled radius. The contour must be a fair curve without reversals.",
    "square": "The square: a square feature. The value is the distance across the flats.",
    "arc_length": "The arc above the value: the dimension is an arc length.",
    "depth": "The arrow down: a depth.",
}
SYMBOL_MEANING = {
    "counterbore": "The open box: a counterbore.",
    "countersink": "The V: a countersink.",
    "spotface": "The open box with SF: a spotface.",
    "conical_taper": "The triangle on a center line: a conical taper. The ratio is the change of diameter for each unit "
                     "of length.",
    "slope": "The right triangle: a slope. The ratio is the change of height for each unit of length.",
    "all_around": "The circle on the leader: the tolerance applies all around the outline of the view.",
    "all_over": "The two circles on the leader: the tolerance applies all over the part.",
}
TEXTURE_MEANING = {None: "the process is free", "required": "material removal is necessary",
                   "prohibited": "material removal is not permitted"}


def _list(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _row_meaning(row: dict, lower: bool = False) -> list[str]:
    name = "The lower row has" if lower else "The tolerance zone is"
    tolerance, per = row["tolerance"], row.get("per_unit")
    if row.get("zone") == "spherical_diameter":
        out = [f"{name} a sphere with a diameter of {tolerance} mm."]
    elif row["diameter_zone"]:
        out = [f"{name} a cylinder with a diameter of {tolerance} mm."]
    else:
        out = [f"{name} {'a zone that is ' if lower else ''}{tolerance} mm wide."]
    if per:
        out.append(f"The tolerance applies to each {'area of ' + per.replace('X', ' x ') if 'X' in per else per} mm"
                   + ("." if "X" in per else " of length."))
    for m in row.get("modifiers", []):
        out.append(MODIFIER_MEANING[m["name"]] + (f" The value is {m['value']} mm." if "value" in m else ""))
    datums = row["datums"]
    if datums:
        letters = [re.sub(r"\((M|L|TR)\)", "", d) for d in datums]
        out.append(f"The datum reference is {letters[0]}." if len(datums) == 1
                   else f"The datum references are {_list(letters)}, in this sequence.")
        for d, letter in zip(datums, letters):
            if "-" in letter:
                out.append(f"{letter}: the two datum features together make one datum.")
            for word, text in (("(M)", "at its maximum material boundary"), ("(L)", "at its least material boundary")):
                if word in d:
                    out.append(f"Datum {letter} applies {text}.")
            if "(TR)" in d:
                out.append(f"The simulator of datum {letter} can translate.")
    return out


def meanings(segments: list[dict]) -> list[str]:
    """The drawing symbols of an annotation in sentences, in the sequence of the segments."""
    out = []
    for s in segments:
        if s["type"] == "count":
            out.append(f"{s['count']}X: the callout applies to {s['count']} features.")
        elif s["type"] == "datum_feature":
            out.append(f"The triangle with the letter {s['letter']} in a box: this feature is datum feature {s['letter']}.")
        elif s["type"] == "datum_reference":
            out.append(f"The letter{'s' if len(s['datums']) > 1 else ''} in the frame: the measurement uses datum "
                       f"{_list([re.sub(r'[(](M|L|TR)[)]', '', d) for d in s['datums']])}.")
        elif s["type"] == "datum_target":
            area = s.get("area")
            shape = {"diameter": "a circle with a diameter of", "spherical_diameter": "a sphere with a diameter of",
                     "square": "a square of", None: "a rectangle of"}
            text = f"The circle with {s['label']}: a datum target."
            text += (f" The target area is {shape[area['prefix']]} {area['value'].replace('X', ' x ')} mm." if area
                     else " The target is a point.")
            out.append(text + (" The target can move." if s.get("movable") else ""))
        elif s["type"] == "symbol":
            out.append(SYMBOL_MEANING[s["name"]])
        elif s["type"] == "between":
            out.append(f"The arrow between {s['start']} and {s['end']}: the tolerance applies only between these two points.")
        elif s["type"] == "surface_texture":
            out.append(f"The check mark: a surface texture. {s['parameter']} must not be more than {s['value']} µm, "
                       f"and {TEXTURE_MEANING[s.get('removal')]}.")
        elif s["type"] == "feature_control_frame":
            out.append(CHARACTERISTIC_MEANING[s["characteristic"]])
            if s.get("below"):
                out.append("This frame is below the first frame: the feature must obey the two frames.")
            out.extend(_row_meaning(s))
            if s.get("composite"):
                out.append("This is a composite frame. The top row locates the pattern. Each lower row is a smaller "
                           "tolerance for the features in the pattern.")
            for row in s.get("rows", []):
                out.extend(_row_meaning(row, lower=True))
        elif s["type"] == "dimension":
            if s["prefix"]:
                out.append(PREFIX_MEANING[s["prefix"]])
            if s["basic"]:
                out.append("The box: a basic dimension. The value is theoretically exact, and a geometric tolerance "
                           "controls the feature.")
            if s["reference"]:
                out.append("The parentheses: a reference dimension. It is information only.")
            t = s["tolerance"]
            if t and "plus_minus" in t:
                out.append(f"±{t['plus_minus']}{' %' if t['unit'] else ''}: the value can be this much more or less than "
                           "the nominal value.")
            elif t:
                out.append(f"{t['plus']} above {t['minus']}: the upper and the lower deviation from the nominal value.")
            if s.get("limits"):
                out.append("Two values, one above the other: the upper limit and the lower limit.")
            if s.get("limit"):
                out.append(f"{s['limit'].upper()}: the value is a {'minimum' if s['limit'] == 'min' else 'maximum'}. "
                           "The other limit is free.")
            out.extend(MODIFIER_MEANING[m["name"]] for m in s.get("modifiers", []))
    return list(dict.fromkeys(out))


# The symbols that the annotation text can have: (group, name, words in the annotation text, example, meaning).
CATALOG = [
    ("Geometric characteristics", "Position", "POSITION", "POSITION DIA 0.10 | A | B", CHARACTERISTIC_MEANING["position"]),
    ("Geometric characteristics", "Profile of a surface", "PROFILE OF A SURFACE", "PROFILE OF A SURFACE 0.2 | A",
     CHARACTERISTIC_MEANING["profile_of_a_surface"]),
    ("Geometric characteristics", "Profile of a line", "PROFILE OF A LINE", "PROFILE OF A LINE 0.1 | A",
     CHARACTERISTIC_MEANING["profile_of_a_line"]),
    ("Geometric characteristics", "Circular runout", "CIRCULAR RUNOUT", "CIRCULAR RUNOUT 0.05 | A",
     CHARACTERISTIC_MEANING["circular_runout"]),
    ("Geometric characteristics", "Total runout", "TOTAL RUNOUT", "TOTAL RUNOUT 0.05 | A-B",
     CHARACTERISTIC_MEANING["total_runout"]),
    ("Geometric characteristics", "Flatness", "FLATNESS", "FLATNESS 0.05", CHARACTERISTIC_MEANING["flatness"]),
    ("Geometric characteristics", "Straightness", "STRAIGHTNESS", "STRAIGHTNESS DIA 0.02", CHARACTERISTIC_MEANING["straightness"]),
    ("Geometric characteristics", "Circularity", "CIRCULARITY", "CIRCULARITY 0.02", CHARACTERISTIC_MEANING["circularity"]),
    ("Geometric characteristics", "Cylindricity", "CYLINDRICITY", "CYLINDRICITY 0.02", CHARACTERISTIC_MEANING["cylindricity"]),
    ("Geometric characteristics", "Perpendicularity", "PERPENDICULARITY", "PERPENDICULARITY 0.05 | A",
     CHARACTERISTIC_MEANING["perpendicularity"]),
    ("Geometric characteristics", "Parallelism", "PARALLELISM", "PARALLELISM 0.05 | A", CHARACTERISTIC_MEANING["parallelism"]),
    ("Geometric characteristics", "Angularity", "ANGULARITY", "ANGULARITY 0.1 | A", CHARACTERISTIC_MEANING["angularity"]),
    ("Geometric characteristics", "Concentricity", "CONCENTRICITY", "CONCENTRICITY DIA 0.05 | A",
     CHARACTERISTIC_MEANING["concentricity"]),
    ("Geometric characteristics", "Symmetry", "SYMMETRY", "SYMMETRY 0.1 | A", CHARACTERISTIC_MEANING["symmetry"]),

    ("Tolerance zones and modifiers", "Diameter zone", "DIA before the tolerance", "POSITION DIA 0.10 | A",
     "The tolerance zone is a cylinder."),
    ("Tolerance zones and modifiers", "Spherical zone", "SDIA before the tolerance", "POSITION SDIA 0.2 | A | B | C",
     "The tolerance zone is a sphere."),
    ("Tolerance zones and modifiers", "Maximum material condition", "(M)", "POSITION DIA 0.10 (M) | A | B (M)",
     MODIFIER_MEANING["maximum_material_condition"]),
    ("Tolerance zones and modifiers", "Least material condition", "(L)", "POSITION DIA 0.10 (L) | A",
     MODIFIER_MEANING["least_material_condition"]),
    ("Tolerance zones and modifiers", "Regardless of feature size", "(S)", "POSITION DIA 0.10 (S) | A",
     MODIFIER_MEANING["regardless_of_feature_size"]),
    ("Tolerance zones and modifiers", "Projected tolerance zone", "(P) and the height", "POSITION DIA 0.10 (M) (P) 12 | A | B",
     MODIFIER_MEANING["projected_tolerance_zone"]),
    ("Tolerance zones and modifiers", "Free state", "(F)", "CIRCULARITY 0.5 (F)", MODIFIER_MEANING["free_state"]),
    ("Tolerance zones and modifiers", "Tangent plane", "(T)", "PARALLELISM 0.1 (T) | A", MODIFIER_MEANING["tangent_plane"]),
    ("Tolerance zones and modifiers", "Unequally disposed profile", "(U) and the value", "PROFILE OF A SURFACE 0.3 (U) 0.1 | A",
     MODIFIER_MEANING["unequally_disposed"]),
    ("Tolerance zones and modifiers", "Statistical tolerance", "(ST)", "POSITION DIA 0.10 (ST) | A",
     MODIFIER_MEANING["statistical_tolerance"]),
    ("Tolerance zones and modifiers", "Dynamic profile", "(DYN)", "PROFILE OF A SURFACE 0.1 (DYN) | A",
     MODIFIER_MEANING["dynamic_profile"]),
    ("Tolerance zones and modifiers", "Tolerance for each unit", "a slash and the length or the area", "FLATNESS 0.05/25",
     "The tolerance applies to each unit of length or to each unit area."),
    ("Tolerance zones and modifiers", "Composite frame", "COMPOSITE, and // before each lower row",
     "COMPOSITE POSITION DIA 0.8 (M) | A | B | C // DIA 0.25 (M) | A",
     "One symbol for two or more rows. The top row locates the pattern. Each lower row refines the features in the pattern."),
    ("Tolerance zones and modifiers", "Two frames", "// between two frames",
     "POSITION DIA 0.5 | A | B // PERPENDICULARITY DIA 0.1 | A", "The feature must obey each frame."),
    ("Tolerance zones and modifiers", "All around", "ALL AROUND", "ALL AROUND PROFILE OF A SURFACE 0.2 | A",
     SYMBOL_MEANING["all_around"]),
    ("Tolerance zones and modifiers", "All over", "ALL OVER", "ALL OVER PROFILE OF A SURFACE 0.5 | A", SYMBOL_MEANING["all_over"]),
    ("Tolerance zones and modifiers", "Between", "two letters with <->", "PROFILE OF A SURFACE 0.1 | A C <-> D",
     "The tolerance applies only between the two points."),

    ("Datums", "Datum feature", "the letter in brackets", "DIA 23.000 +0.021/0 [A]", "The feature is a datum feature."),
    ("Datums", "Datum reference", "a bar and the letter", "R 54.833 +/-0.03 | A", "The measurement uses this datum."),
    ("Datums", "Common datum", "two letters with a hyphen", "TOTAL RUNOUT 0.05 | A-B",
     "Two datum features together make one datum."),
    ("Datums", "Datum at a material boundary", "(M) or (L) after the letter", "POSITION DIA 0.2 (M) | A | B(M) | C(L)",
     "The datum feature applies at its maximum or least material boundary."),
    ("Datums", "Translation", "(TR) after the letter", "POSITION DIA 0.2 | A | B | C(TR)", MODIFIER_MEANING["translation"]),
    ("Datums", "Datum target point", "the letter and a number in brackets", "[A1]", "A point of contact that makes the datum."),
    ("Datums", "Datum target area", "a colon and the size of the area", "[B2:DIA6]", "An area of contact that makes the datum."),
    ("Datums", "Movable datum target", ":MOVABLE", "[C1:MOVABLE]", "A datum target that is not fixed in its direction of motion."),

    ("Dimensions", "Number of places", "the number and X", "6X DIA 5.5 +/-0.1", "The callout applies to this number of features."),
    ("Dimensions", "Diameter", "DIA", "DIA 12.5 +/-0.1", PREFIX_MEANING["diameter"]),
    ("Dimensions", "Radius", "R", "R 3 +/-0.2", PREFIX_MEANING["radius"]),
    ("Dimensions", "Spherical diameter", "SDIA", "SDIA 20 +/-0.1", PREFIX_MEANING["spherical_diameter"]),
    ("Dimensions", "Spherical radius", "SR", "SR 10 +/-0.1", PREFIX_MEANING["spherical_radius"]),
    ("Dimensions", "Controlled radius", "CR", "CR 3 +/-0.2", PREFIX_MEANING["controlled_radius"]),
    ("Dimensions", "Square", "SQ", "SQ 12 +/-0.1", PREFIX_MEANING["square"]),
    ("Dimensions", "Arc length", "ARC", "ARC 48 +/-0.5", PREFIX_MEANING["arc_length"]),
    ("Dimensions", "Basic dimension", "BASIC", "BASIC DIA 86.401", "A theoretically exact value. A geometric tolerance controls the feature."),
    ("Dimensions", "Reference dimension", "the value in parentheses", "(54.8)", "Information only."),
    ("Dimensions", "Equal tolerance", "+/- and the value", "25 +/-0.1", "The value can be this much more or less than the nominal value."),
    ("Dimensions", "Unequal tolerance", "the upper and the lower deviation with a slash", "DIA 23.000 +0.021/0",
     "The upper and the lower deviation from the nominal value."),
    ("Dimensions", "Limit dimension", "the two limits with a hyphen", "DIA 12.00-12.05", "The upper limit and the lower limit of the value."),
    ("Dimensions", "Single limit", "MIN or MAX", "R 0.5 MAX", "The value is a minimum or a maximum. The other limit is free."),
    ("Dimensions", "Independency", "(I)", "DIA 12.5 +/-0.1 (I)", MODIFIER_MEANING["independency"]),
    ("Dimensions", "Continuous feature", "(CF)", "DIA 12.5 +/-0.1 (CF)", MODIFIER_MEANING["continuous_feature"]),
    ("Dimensions", "Statistical tolerance", "(ST)", "DIA 12.5 +/-0.1 (ST)", MODIFIER_MEANING["statistical_tolerance"]),
    ("Dimensions", "Counterbore", "CBORE", "CBORE DIA 10 +/-0.2", SYMBOL_MEANING["counterbore"]),
    ("Dimensions", "Countersink", "CSK", "CSK DIA 10 +/-0.2 X 90 DEG", SYMBOL_MEANING["countersink"]),
    ("Dimensions", "Spotface", "SF", "SF DIA 14 +/-0.2", SYMBOL_MEANING["spotface"]),
    ("Dimensions", "Depth", "DEPTH", "DEPTH 5 +/-0.2", PREFIX_MEANING["depth"]),
    ("Dimensions", "Conical taper", "TAPER and the ratio", "TAPER 1:5", SYMBOL_MEANING["conical_taper"]),
    ("Dimensions", "Slope", "SLOPE and the ratio", "SLOPE 1:20", SYMBOL_MEANING["slope"]),

    ("Surface texture", "Surface texture", "TEXTURE, the parameter and the value", "TEXTURE Ra 1.6",
     "The roughness limit of the surface, in micrometres. The process is free."),
    ("Surface texture", "Material removal necessary", "TEXTURE MRR", "TEXTURE MRR Ra 0.8", "The surface must be machined."),
    ("Surface texture", "Material removal not permitted", "TEXTURE NMR", "TEXTURE NMR Ra 6.3",
     "The surface must stay as the process before made it."),
]


# The standard that governs the dimensions and the tolerances of the annotations, and the symbols from other editions.
GDT_STANDARD = "ASME Y14.5-2018"
GDT_TITLE = "Dimensioning and Tolerancing"
TEXTURE_STANDARD = "ASME Y14.36-2018"           # the standard of the surface texture symbols
TEXTURE_KIND = "surface texture"                # the annotation kind of a surface texture callout
EDITIONS = {
    "Concentricity": "ASME Y14.5-2009. The 2018 edition removed this symbol.",
    "Symmetry": "ASME Y14.5-2009. The 2018 edition removed this symbol.",
    "Regardless of feature size": "ANSI Y14.5M-1982. Later editions do not use this symbol.",
    "Surface texture": "ASME Y14.36-2018, Surface Texture Symbols.",
    "Material removal necessary": "ASME Y14.36-2018, Surface Texture Symbols.",
    "Material removal not permitted": "ASME Y14.36-2018, Surface Texture Symbols.",
}


def catalog() -> list[dict]:
    """The symbols that the annotation text can have, each with an example and its segments. ``edition`` is null for
    a symbol of ``GDT_STANDARD``."""
    return [dict(group=group, name=name, words=words, example=example, meaning=meaning, edition=EDITIONS.get(name),
                 frame=frame("example", example), frame_text=frame_text(frame("example", example)))
            for group, name, words, example, meaning in CATALOG]


# ---------------------------------------------------------------------------------------------------------------- reading
def _value(value, unit: str) -> str:
    text = f"{value:g}" if isinstance(value, float) else str(value)
    return text if unit in ("", "count") else f"{text} {unit}"


def requirement(description: str, unit: str, nominal, lower, upper, count: int, general: bool, evaluated: bool) -> list[str]:
    """What the annotation requires, in sentences."""
    if general:
        out = [f"{description}. This is a General Tag: reference information for the model. It is not a Product "
               "Characteristic and it has no inspection result."]
        if nominal is not None:
            out.append(f"The value is {_value(nominal, unit)}.")
        return out
    if lower is not None and upper is not None and lower == upper:
        out = [f"{description}: the value must be {_value(lower, unit)}."]
    elif lower is not None and upper is not None:
        out = [f"{description}: each measured value must be from {_value(lower, unit)} to {_value(upper, unit)}."]
        if nominal is not None:
            out.append(f"The nominal value is {_value(nominal, unit)}.")
    elif upper is not None:
        out = [f"{description}: each measured value must not be more than {_value(upper, unit)}."]
    elif lower is not None:
        out = [f"{description}: each measured value must not be less than {_value(lower, unit)}."]
    else:
        out = [f"{description}: a note without numeric limits."]
    if count > 1:
        out.append(f"The requirement applies to each of the {count} instances of the pattern. Each instance has its own "
                   "instance tag, instance UUID and result.")
    if not evaluated:
        out.append("The virtual inspection does not evaluate this characteristic.")
    return out


def criticality(level: str | None, category: str | None, caveat: str | None) -> str:
    text = f"{level or 'Unclassified'} characteristic"
    if category:
        text += f", category {category}"
    if caveat:
        text += f", caveat {caveat}"
    return text + "."


def association(designator: str, link: str | None) -> str:
    return f"This characteristic satisfies the product requirement {designator}" + (f" ({link})." if link else ".")


def sampling(plan) -> str:
    """A sampling plan of a Verification Plan Requirement in plain words. ``plan`` is an mbc SamplingPlan or None."""
    if plan is None:
        return "No sampling plan is given."
    kind = plan.kind.name
    if kind == "FULL":
        return "Inspect each part (100 % sampling)."
    if kind == "LAS":
        return (f"Lot acceptance sampling: inspect {plan.sample_size} parts of the lot and accept the lot when not more than "
                f"{plan.allowed_defectives} of them are defective.")
    if kind == "AQL":
        return "Acceptable quality limit sampling: " + "; ".join(
            f"level {e.level}, defect category {e.defect}, limit {e.limit:g}" for e in plan.aql) + "."
    if kind == "SCL":
        name = plan.control_limit + (f" ({plan.control_name})" if plan.control_name else "")
        return f"Statistical control limit: {name} {plan.operator} {plan.limit:g}."
    return f"{plan.kind.value}: {plan.text}."


def verification(v) -> str:
    """A Verification Plan Requirement in plain words. ``v`` is an mbc VerificationPlanRequirement."""
    text = "Alternative method: " if v.alternative else "Verify with: "
    text += v.method.value + (f' ("{v.method_text}")' if v.method_text else "") + "."
    if v.context:
        text += f" Context: {v.context.value}."
    return text + " " + sampling(v.sampling)
