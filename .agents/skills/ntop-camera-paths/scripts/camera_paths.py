"""Camera moves for nTop's viewport: turntable, fly along a curve, look at a point.

Run inside nTop's Python console:

    import sys; sys.path.append(r"<path-to>/skills/ntop-camera-paths/scripts")
    from camera_paths import turntable, fly_along_curve, look_at, frames_to

    turntable([0, 0, 0], width=120)                      # live, ~6 s
    fly_along_curve("PATH", target=[0, 0, 0])            # live, perspective
    look_at("Sphere Center", direction=[1, -1, 1], seconds=2)

Every move plays live by default, paced by wall-clock time. Pass `frames=N` to
step through exactly N evenly spaced cameras instead (no pacing), with
`on_frame=frames_to(folder)` to screenshot each one for a GIF.

Points (`target`, `eye`) may be [x, y, z] or the id of a point block or point
variable, read with get_block_output_meta().
"""
import math
import os
import time

_POINT_ALONG = "point_along_curve<curve_interface,real>[5.23.0]"


# --------------------------------------------------------------------------- moves

def turntable(target, width=None, elevation=30.0, seconds=6.0, turns=1.0,
              start_angle=-45.0, projection="orthographic", up=(0, 0, 1),
              frames=None, on_frame=None, fps=30, restore=True,
              view=None, notebook=None):
    """Orbit the camera around `target` about the `up` axis.

    target      point to orbit (or a point block id)
    width       view_width to frame; None keeps the current zoom
    elevation   degrees above the plane normal to `up`
    seconds     time for one turn; `turns` may be fractional or negative
    start_angle degrees in that plane, from +X (with +Z up)
    projection  "orthographic", "perspective" or None to keep the current one
    """
    view = view or _console("view")
    center = _point(target, notebook)
    saved = view.get_camera()

    # Frame with w along up; u is +X (or +Y if up is near X) projected into the
    # orbit plane, so with +Z up the angle is measured from +X as usual.
    w = _unit(up)
    seed = (0, 1, 0) if abs(w[0]) > 0.9 else (1, 0, 0)
    u = _unit(_sub(seed, _scale(w, _dot(seed, w))))
    v = _cross(w, u)
    # With view_width set, the distance only sets a direction (both projections),
    # so any value outside the model is fine.
    if width is not None or projection != "perspective":
        d = 10.0 * (width or saved.get("view_width") or 100.0)
    else:
        d = _dist(saved["eye"], saved["target"])
    el = math.radians(elevation)

    base = {"target": center, "up": list(w)}
    if width is not None:
        base["view_width"] = width
    if projection is not None:
        base["projection"] = projection

    def cam_at(f):
        a = math.radians(start_angle) + 2 * math.pi * turns * f
        r = (math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el))
        eye = [c + d * (r[0] * uu + r[1] * vv + r[2] * ww)
               for c, uu, vv, ww in zip(center, u, v, w)]
        return dict(base, eye=eye)

    periodic = float(turns).is_integer()
    return _play(cam_at, abs(turns) * seconds, frames, on_frame, fps, restore,
                 view, saved, endpoint=not periodic)


def fly_along_curve(curve, target=None, seconds=10.0, loops=1.0, samples=64,
                    look_ahead=0.02, up=(0, 0, 1), closed=None, frames=None,
                    on_frame=None, fps=30, restore=True, view=None, notebook=None):
    """Move a perspective camera along `curve` at constant speed.

    curve       a curve variable's id (sampled with sample_curve) or a list of points
    closed      for a list: whether it loops; None means first point == last point.
                Pass sample_curve()'s flag with its points
    target      point to look at (or a point block id); None keeps the current
                target; "ahead" looks along the curve, `look_ahead` of a loop ahead
    seconds     time for one pass; `loops` may be fractional on a closed curve, and
                negative flies it backwards
    samples     points sampled along a curve id (Catmull-Rom between them)

    No view_width is passed, so distance to the target is real: close passes zoom.
    """
    view = view or _console("view")
    if isinstance(curve, str):
        pts, closed = sample_curve(curve, samples, notebook)
    else:
        pts = [[float(x) for x in q] for q in curve]
        if closed is None:
            closed = _dist(pts[0], pts[-1]) < 1e-9
        if closed and _dist(pts[0], pts[-1]) < 1e-9:
            pts = pts[:-1]
    if not closed and not float(loops).is_integer():
        raise ValueError("an open curve needs whole loops")
    saved = view.get_camera()
    eye_at = curve_path(pts, closed)
    ahead = isinstance(target, str) and target == "ahead"
    aim = None if ahead else (_point(target, notebook) if target is not None
                              else saved["target"])
    sign = 1.0 if loops >= 0 else -1.0

    def cam_at(f):
        u = loops * f
        # An open curve lands exactly on its end point; curve_path would wrap.
        eye = pts[-1] if (not closed and f >= 1.0 and loops > 0) else eye_at(u)
        if ahead:
            t = eye_at(u + sign * look_ahead)
            if not closed and loops > 0 and (u % 1.0) + look_ahead >= 1.0:
                t = _add(eye, _sub(eye, eye_at(u - look_ahead)))   # extrapolate
            return {"eye": eye, "target": t, "up": list(up)}
        return {"eye": eye, "target": aim, "up": list(up)}

    view.set_camera(projection="perspective")
    return _play(cam_at, abs(loops) * seconds, frames, on_frame, fps, restore,
                 view, saved, endpoint=not closed)


def look_at(target, eye=None, direction=None, distance=None, up=None,
            view_width=None, projection=None, seconds=0.0, ease=True,
            frames=None, on_frame=None, fps=30, restore=False,
            view=None, notebook=None):
    """Aim the camera at `target`, optionally gliding there from the current camera.

    target      point to look at (or a point block id)
    eye         absolute eye position (or point block id); with `direction`, leave None
    direction   look from this direction (target + direction * distance)
    distance    eye distance from target; None keeps the current distance
    view_width  frame this width (perspective then treats eye as a direction only)
    seconds     0 jumps; otherwise the move eases in and out over this time,
                swinging around the target rather than cutting through it
    restore     defaults False: the new camera is the point of the call

    With neither eye nor direction the camera stays where it is and turns.
    Returns the final camera.
    """
    view = view or _console("view")
    saved = view.get_camera()
    t1 = _point(target, notebook)
    if eye is not None and direction is not None:
        raise ValueError("pass eye or direction, not both")
    if eye is not None:
        e1 = _point(eye, notebook)
    else:
        if direction is None:
            if distance is None:
                e1 = list(saved["eye"])
            else:
                direction = _sub(saved["eye"], t1)
        if direction is not None:
            dist = distance if distance is not None else _dist(saved["eye"], saved["target"])
            e1 = _add(t1, _scale(_unit(direction), dist))
    up1 = list(up) if up is not None else list(saved["up"])
    if projection is not None:
        view.set_camera(projection=projection)

    t0, e0 = list(saved["target"]), list(saved["eye"])
    w0 = saved.get("view_width")
    off0, off1 = _sub(e0, t0), _sub(e1, t1)
    r0, r1 = _norm(off0), _norm(off1)

    def cam_at(f):
        s = f * f * (3 - 2 * f) if ease else f
        t = _lerp(t0, t1, s)
        # Swing the eye's offset around the moving target: slerp the direction,
        # interpolate the distance geometrically.
        r = r0 * (r1 / r0) ** s
        cam = {"eye": _add(t, _scale(_slerp(_unit(off0), _unit(off1), s), r)),
               "target": t, "up": _lerp(saved["up"], up1, s)}
        if view_width is not None:
            cam["view_width"] = w0 + (view_width - w0) * s if w0 else view_width
        return cam

    if seconds <= 0 and not frames:
        return view.set_camera(**cam_at(1.0))
    return _play(cam_at, seconds, frames, on_frame, fps, restore, view, saved,
                 endpoint=True)


def frames_to(folder, width=600, height=600, prefix="f", **screenshot_args):
    """Return an on_frame callback that screenshots each frame to
    folder/<prefix>000.png, folder/<prefix>001.png, ... (folder is created)."""
    folder = os.path.abspath(folder)
    os.makedirs(folder, exist_ok=True)
    view = _console("view")

    def on_frame(i, cam):
        view.screenshot(os.path.join(folder, "%s%03d.png" % (prefix, i)),
                        width=width, height=height, **screenshot_args)
    return on_frame


# --------------------------------------------------------------------------- curves

def sample_curve(curve_id, samples=64, notebook=None):
    """Return (points, closed): `samples` points evenly spaced by arc length.

    A temporary Point along Curve block and length variable are added to the
    curve's section, read, and deleted again. `curve_id` should be a named
    variable: a plain block id wired into two scratch inputs drops a connection.
    Each sample is a rebuild (~40 ms); a list output such as Equidistant Points
    on Curve can't be read back, so this is one point per call.
    """
    nb = notebook or _console("notebook")
    section = next(s["id"] for s in nb.list_sections()
                   if any(b["id"] == curve_id for b in nb.list_blocks(s["id"])))
    p = length = None
    try:
        length = nb.add_block("core.var<real>", section)["id"]
        nb.connect_block_property(curve_id, "length", length, "Input")
        total = nb.get_block_output_meta(length)["value"]
        p = nb.add_block(_POINT_ALONG, section)["id"]
        nb.connect_block_property(curve_id, "", p, "Curve")
        if nb.get_block_input_meta(p, "Curve")["type"] != "block":
            raise RuntimeError("curve connection dropped; wrap %r in a variable first" % curve_id)
        pts = []
        for i in range(samples + 1):
            nb.set_block_input(p, "Distance", total * i / samples, "mm")
            pts.append(nb.get_block_output_meta(p)["value"])
    finally:
        if p is not None:
            nb.delete_block(p)
        if length is not None:
            nb.delete_variable(length)
    closed = _dist(pts[0], pts[-1]) < 1e-6 * max(total, 1.0)
    return (pts[:-1] if closed else pts), closed


def curve_path(pts, closed):
    """Return eye_at(u): one unit of u is one pass along the points, interpolated
    with a uniform Catmull-Rom spline. A closed path wraps smoothly; an open one
    jumps back to its start point each loop."""
    n = len(pts)
    segments = n if closed else n - 1

    def at(k):
        return pts[k % n] if closed else pts[min(max(k, 0), n - 1)]

    def eye_at(u):
        s = (u % 1.0) * segments
        i, t = int(s), s - int(s)
        p0, p1, p2, p3 = at(i - 1), at(i), at(i + 1), at(i + 2)
        return [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                       + (3 * b - a - 3 * c + d) * t * t * t)
                for a, b, c, d in zip(p0, p1, p2, p3)]

    return eye_at


# --------------------------------------------------------------------------- driver

def _play(cam_at, seconds, frames, on_frame, fps, restore, view, saved, endpoint):
    """Drive cam_at(f) for f in [0, 1]. Live: f follows wall-clock time, so the move
    takes `seconds` even though set_camera costs ~44 ms (about 22 fps at most);
    `fps` only caps the rate. With `frames`: exactly that many cameras, f = i/frames
    (periodic moves, so the GIF loops without a repeated frame) or i/(frames-1)."""
    cam = None
    try:
        if frames:
            div = (frames - 1 if endpoint else frames) or 1
            for i in range(frames):
                cam = view.set_camera(**cam_at(i / div))
                if on_frame:
                    on_frame(i, cam)
            return cam
        step = 1.0 / fps
        t0 = time.perf_counter()
        i = 0
        while True:
            f = min(1.0, (time.perf_counter() - t0) / seconds) if seconds > 0 else 1.0
            tick = time.perf_counter()
            cam = view.set_camera(**cam_at(f))
            if on_frame:
                on_frame(i, cam)
            i += 1
            if f >= 1.0:
                return cam
            lag = step - (time.perf_counter() - tick)
            if lag > 0:
                time.sleep(lag)
    finally:
        if restore:
            view.set_camera(**saved)


# --------------------------------------------------------------------------- helpers

def _console(name):
    import __main__
    return getattr(__main__, name)


def _point(p, notebook=None):
    if isinstance(p, str):
        nb = notebook or _console("notebook")
        value = nb.get_block_output_meta(p).get("value")
        if not (isinstance(value, (list, tuple)) and len(value) == 3):
            raise ValueError("%r is not a point block (output %r)" % (p, value))
        return [float(x) for x in value]
    return [float(x) for x in p]


def _slerp(a, b, s):
    c = max(-1.0, min(1.0, _dot(a, b)))
    th = math.acos(c)
    if th < 1e-6:
        return _unit(_lerp(a, b, s))
    if math.pi - th < 1e-6:                      # opposite: pick any perpendicular
        perp = _unit(_cross(a, (0, 0, 1) if abs(a[2]) < 0.9 else (1, 0, 0)))
        return _add(_scale(a, math.cos(math.pi * s)), _scale(perp, math.sin(math.pi * s)))
    k0, k1 = math.sin((1 - s) * th), math.sin(s * th)
    return _scale(_add(_scale(a, k0), _scale(b, k1)), 1 / math.sin(th))


def _lerp(a, b, s):
    return [x + (y - x) * s for x, y in zip(a, b)]


def _add(a, b):
    return [x + y for x, y in zip(a, b)]


def _sub(a, b):
    return [x - y for x, y in zip(a, b)]


def _scale(a, k):
    return [x * k for x in a]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _norm(a)
    return [x / n for x in a]


def _dist(a, b):
    return _norm(_sub(a, b))
