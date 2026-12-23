"""Design curves and blends for hull laws, written with fieldlab fields.

`Table` is a fair curve v(x) through a few design points: a C2 cubic spline in the truncated power form, so in the
notebook it is plain arithmetic (clamp, multiply, add, max). The point values may be notebook inputs: the spline's
coefficients are sums of the inputs times fixed numbers, so the curve stays live when an input changes.
The point stations (x) are fixed when the notebook is written.

The blends are polynomial: a rounded max(d, 0), a rounded |d| and a rounded max(a, b) that change nothing outside a
stated width and join with three continuous derivatives.
"""
import numpy as np
from scipy.interpolate import CubicSpline

import fieldlab as fl
from fieldlab import fmax


def ramp(v, i0, i1, o0, o1, kind='g0'):
    """o0 where v <= i0, o1 where v >= i1; linear (g0), smoothstep (g1) or smootherstep (g2) between."""
    t = fl.clamp((fl.lift(v) - i0) * (1.0 / (i1 - i0)), 0.0, 1.0)
    if kind == 'g1':
        t = t * t * (3.0 - 2.0 * t)
    elif kind == 'g2':
        t = t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
    return o0 + (o1 - o0) * t


def _g(t):
    """Even polynomial that replaces |t| on [-1, 1]: (5 + 15 t^2 - 5 t^4 + t^6) / 16."""
    t2 = t * t
    return (5.0 + t2 * (15.0 + t2 * (t2 - 5.0))) * (1.0 / 16.0)


def soft_abs(d, w):
    """|d| with the kink replaced by a polynomial over |d| < w. w: number or field."""
    d = fl.lift(d)
    t = fl.clamp(d / w, -1.0, 1.0)
    return w * _g(t) + fl.absf(d) - w * fl.absf(t)


def soft_ramp(d, r):
    """max(d, 0) with the corner rounded: exactly 0 for d < -1.875 r and exactly d for d > 1.875 r."""
    return (fl.lift(d) + soft_abs(d, 1.875 * r)) * 0.5


def smooth_max(a, b, r):
    """max(a, b) with the edge replaced by a blend confined to |a - b| < 3.75 r. r: number or field."""
    a, b = fl.lift(a), fl.lift(b)
    return (a + b + soft_abs(a - b, r * 3.75)) * 0.5


class Table:
    """v(x) through the points [(x, v), ...]; slopes: optional (start, end) dv/dx, a natural end otherwise.
    x is clamped to the range of the points. A value may be a fieldlab input (fl.param)."""

    def __init__(self, name, points, slopes=(None, None), section=None):
        self.name = name
        self.x = np.array([float(p[0]) for p in points])
        vals = [p[1] for p in points]
        n = len(vals)
        assert n >= 3
        self.L = float(self.x[-1] - self.x[0])
        t = (self.x - self.x[0]) / self.L
        self.knots = [float(k) for k in t[1:-1]]

        def coef(v, sl):
            bc = tuple((1, s * self.L) if s is not None else (2, 0.0) for s in sl)
            cs = CubicSpline(t, v, bc_type=bc)
            c3, c2, c1, c0 = cs.c[:, 0]
            return np.array([c0, c1, c2, c3] + [cs.c[0, j] - cs.c[0, j - 1] for j in range(1, n - 1)])

        zero = tuple(0.0 if s is not None else None for s in slopes)
        fixed = coef(np.zeros(n), slopes)                       # the part that comes from the end slopes
        live = []
        for i, v in enumerate(vals):
            k = coef(np.eye(n)[i], zero)                        # the curve through 1 at point i and 0 at the others
            if isinstance(v, fl.F) and not v.is_const:
                live.append((v, k))
            else:
                fixed = fixed + float(v.val if isinstance(v, fl.F) else v) * k
        self.c = []
        for j in range(len(fixed)):
            e = fl.const(fixed[j])
            for v, k in live:
                if abs(k[j]) > 1e-15:
                    e = e + v * float(k[j])
            if live and section and not e.is_const:
                e = e.named(f'{name} | curve coefficient {j + 1}', section)
            self.c.append(e)

    def _t(self, x):
        return fl.clamp((fl.lift(x) - float(self.x[0])) * (1.0 / self.L), 0.0, 1.0)

    def __call__(self, x):
        t = self._t(x)
        c = self.c
        y = c[0] + t * (c[1] + t * (c[2] + c[3] * t))
        for k, j in zip(self.knots, c[4:]):
            d = fmax(t - k, 0.0)
            y = y + j * (d * d * d)
        return y

    def d(self, x):
        """dv/dx (of the end polynomial beyond the ends)."""
        t = self._t(x)
        c = self.c
        y = c[1] + t * (c[2] * 2.0 + c[3] * 3.0 * t)
        for k, j in zip(self.knots, c[4:]):
            d = fmax(t - k, 0.0)
            y = y + j * 3.0 * (d * d)
        return y * (1.0 / self.L)

    def val(self, x):
        """The curve's number at x, with the inputs at their present values."""
        return fl.num(self(fl.const(float(x))))

    def slope0(self):
        return self.c[1] * (1.0 / self.L)

    def ext(self, x):
        """The curve, continued as a straight line before its first point."""
        x = fl.lift(x)
        return self(x) + self.slope0() * fl.fmin(x - float(self.x[0]), 0.0)


class Sum:
    """Two curves added."""

    def __init__(self, a, b):
        self.a, self.b, self.x = a, b, a.x

    def __call__(self, x):
        return self.a(x) + self.b(x)

    def d(self, x):
        return self.a.d(x) + self.b.d(x)

    def val(self, x):
        return self.a.val(x) + self.b.val(x)

    def slope0(self):
        return self.a.slope0() + self.b.slope0()

    def ext(self, x):
        x = fl.lift(x)
        return self(x) + self.slope0() * fl.fmin(x - float(self.x[0]), 0.0)


def over(name, base, pts, x_end):
    """`base` with a local correction that takes it through `pts` and ends, with no slope, at x_end."""
    return Sum(base, Table(name, [(x, v - base.val(x)) for x, v in pts] + [(x_end, 0.0)], slopes=(0.0, 0.0)))
