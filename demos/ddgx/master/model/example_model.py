"""Smallest complete model module for the notebook tools: a flanged tube with a ring of bolts and a lever.

Copy this file to start a new notebook. It shows everything tools/INTERFACE.md asks for:
inputs first, a coordinates section, named steps, a pattern (one bolt repeated by wrapping the azimuth),
a moving part driven by an input, finished bodies with colours, and check points.

  python tools/build_native.py --model example_model --no-convert
"""
import math
import fieldlab as fl
from fieldlab import X, Y, Z, fmin, fmax

STEM = 'example-flange'
TITLE = 'Example | flanged tube'
DESCRIPTION = ('A flanged tube with a ring of bolts and a lever that turns with an input. Metres, Z along the tube axis. '
               'Sizes are invented: this notebook only demonstrates the method.')

S_IN, S_CO, S_TUBE, S_BOLT, S_LEVER, S_BODY, S_CHECK = ('00 Inputs', '10 Coordinates', '20 Tube', '21 Bolts', '22 Lever', '40 Bodies', '99 Checks')
SECTIONS = [
    (S_IN, 'The numbers you are meant to change. Units are in the names.'),
    (S_CO, 'X, Y and Z give the position of every point in metres; Z runs along the tube. Radius and azimuth are made from them. '
           'Every shape below is a formula of these fields: negative inside the part, positive outside.'),
    (S_TUBE, 'The tube and its flange: two cylinders joined, with the bore cut away.'),
    (S_BOLT, 'One bolt, repeated round the flange by wrapping the azimuth into the sector of the nearest bolt.'),
    (S_LEVER, 'A lever on the tube, evaluated in coordinates turned about Z by the lever angle.'),
    (S_BODY, 'The finished bodies. Show or hide them here.'),
    (S_CHECK, 'Bodies evaluated at fixed points; the same numbers are computed outside nTop in the checks file.'),
]
COLORS = {'steel': (0.78, 0.79, 0.82), 'dark': (0.25, 0.26, 0.28), 'brass': (0.80, 0.62, 0.30)}
VIEW = dict(eye=(1.6, -1.8, 1.4), target=(0.0, 0.0, 0.25), half_height=0.6)

DEFAULTS = dict(lever_angle=20.0, bolt_count=8, flange_radius=0.30)


def design(**overrides):
    """The input values of one build: defaults with overrides (key=value on the command line)."""
    unknown = set(overrides) - set(DEFAULTS)
    assert not unknown, f'unknown inputs {unknown}'
    return dict(DEFAULTS, **overrides)


class Model:
    pass


def build(d=None):
    d = d or design()
    m = Model()
    # inputs: real variables in the notebook, constants in Python
    angle = fl.param('Lever angle [deg]', d['lever_angle'], S_IN, 'Turns the lever about the tube axis.')
    r_fl = fl.param('Flange radius [m]', d['flange_radius'], S_IN, 'Outer radius of the flange.')
    n = int(d['bolt_count'])                                   # a count is fixed when the notebook is written
    radius = fl.length2(X, Y).named('Radius from the axis [m]', S_CO)
    azimuth = fl.atan2(Y, X).named('Azimuth [rad]', S_CO)
    # tube
    wall = fmax(radius - 0.10, fl.slab(Z, 0.0, 0.50)).named('Tube outer cylinder', S_TUBE)
    flange = fmax(radius - r_fl, fl.slab(Z, 0.0, 0.04)).named('Flange disc', S_TUBE)
    tube = fmax(fmin(wall, flange), 0.085 - radius).named('Tube with flange', S_TUBE)
    # bolts: the azimuth wrapped into one sector, then one bolt at radius 0.22
    cell = fl.TAU / n
    local = (fl.wrap(azimuth * (1.0 / cell)) * cell).named('Azimuth inside a bolt sector [rad]', S_BOLT)
    bx, by = radius * fl.cos(local) - (r_fl - 0.08), radius * fl.sin(local)
    bolts = fl.can((bx, by, Z), (0.0, 0.0), 0.018, 0.04, 0.065).named('Bolt heads', S_BOLT)
    # lever: coordinates turned by the angle
    lx, ly = fl.rotate2(X, Y, angle * (math.pi / 180.0))
    lever = fl.rod((lx, ly, Z), (0.10, 0.0, 0.40), (0.42, 0.0, 0.40), 0.02).named('Lever', S_LEVER)
    m.parts = [
        fl.Part('Tube', tube, 'steel', S_BODY, (-0.45, -0.45, -0.01), (0.45, 0.45, 0.51), h=0.004),
        fl.Part('Bolts', bolts, 'dark', S_BODY, (-0.45, -0.45, 0.03), (0.45, 0.45, 0.07), h=0.002),
        fl.Part('Lever body', lever, 'brass', S_BODY, (-0.46, -0.46, 0.37), (0.46, 0.46, 0.43), h=0.003),
    ]
    m.checks = [('Tube, inside the wall', 'Tube', (0.092, 0.0, 0.3)), ('Tube, in the bore', 'Tube', (0.0, 0.0, 0.3)),
                ('Bolts, inside a bolt head', 'Bolts', (d['flange_radius'] - 0.08, 0.0, 0.05))]
    m.d = d
    return m
