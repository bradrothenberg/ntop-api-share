"""DDG(X) concept destroyer: the molded hull, the deckhouses, the stacks and the mast as one editable notebook.

  python tools/build_native.py --model ddgx

Ship coordinates in metres: origin on the centre plane at the forward perpendicular (where the stem meets the design
waterline), on the baseline. x aft, y to starboard, z up (a right-handed frame; nTop's X, Y, Z are these axes).

Nothing here is Navy data. The ship follows the public 2022 concept picture in arrangement and the published size
of about 13,500 tons; every dimension is an assumption of this model.

The hull is two overbuilt slabs joined by one bilge blend, then cut by the weather deck and the transom:
  side slab    |y| = S(x, z)     waterline shape and knuckle-line shape, both measured aft of the raked stem line
  bottom slab  z = Zb(x, |y|)    keel line with rise of floor
Every design curve is a `Table` (model/curves.py): a C2 spline through a few points.
"""
import math

import fieldlab as fl
from fieldlab import X, Y, Z, fmin, fmax
from curves import Table, Sum, over, ramp, soft_abs, soft_ramp, smooth_max

STEM = 'ddgx-concept-exterior'
TITLE = 'DDG(X) concept | hull and deckhouse'
DESCRIPTION = ('Exterior of a DDG(X) concept destroyer as editable field formulas: molded hull with raked stem, knuckle '
               'and inward-leaning topsides, two deckhouses, two stacks and the mast. Metres. Ship x runs aft from the '
               'forward perpendicular, y to starboard, z up from the baseline. '
               'Not Navy data: the arrangement follows the public 2022 concept picture and every dimension is an '
               'assumption of this model.')

S_SIZE, S_WL, S_KN, S_KEEL, S_HOUSE = ('01 Inputs | Size and section', '02 Inputs | Waterline half breadths',
                                       '03 Inputs | Knuckle line half breadths', '04 Inputs | Keel line', '05 Inputs | Deckhouse')
S_CO, S_COEF, S_STEM, S_SIDE, S_BOT, S_HULL, S_DH, S_BODY, S_FIX, S_CHECK = (
    '10 Coordinates', '11 Curve coefficients', '20 Stem', '21 Side', '22 Bottom and bilge', '23 Hull',
    '30 Deckhouse', '40 Bodies', '41 Fixed detail bodies', '99 Checks')
SECTIONS = [
    (S_SIZE, 'Overall factors and the numbers that shape the midship section. Units are in the names; a tangent is a slope (0.176 is 10 degrees).'),
    (S_WL, 'Half breadth of the design waterline (6.8 m above the baseline) at fixed distances aft of the stem. The curve is a spline through these values; the stem end is 0.'),
    (S_KN, 'Half breadth of the knuckle line (the widest line of the side, 11.6 m above the baseline amidships) at fixed distances aft of the stem. Forward of 46 m a fixed correction for the bow is added to this curve above the waterline.'),
    (S_KEEL, 'Height of the hull bottom on the centre line, aft of amidships where the bottom rises to the transom. Forward of 90 m the keel is on the baseline.'),
    (S_HOUSE, 'Top heights and wall leans of the mast and the stacks.'),
    (S_CO, 'X, Y and Z give the position of every point in metres. The ship coordinates are made from them by dividing by the three size factors: x runs aft from the forward perpendicular, y to starboard, z up from the baseline. Every shape below is a formula of these fields: negative inside, positive outside.'),
    (S_COEF, 'Coefficients of the three curves that have inputs, computed from the input values. Do not edit; change the inputs.'),
    (S_STEM, 'The stem line and the distance aft of the stem at which the waterline shapes are read. Below the waterline the stem is a fixed curve; above it the stem is straight and raked forward to a point at the knuckle height and leans back from there to the deck.'),
    (S_SIDE, 'Half breadth of the side at every x and z: the waterline curve plus flare up to the knuckle, then the inward lean above it. The two slopes of the side are computed with it, so that the side formula can be divided by its gradient and read as a distance.'),
    (S_BOT, 'The bottom: keel line plus rise of floor, and the bilge blend that joins bottom and side.'),
    (S_HULL, 'Side and bottom joined, cut by the weather deck (sheer line) and the raked transom.'),
    (S_DH, 'Each tier is a prism whose flat walls lean inboard: at its reference height the plan is a fixed polygon, and every wall moves inboard by lean times height above it.'),
    (S_BODY, 'The finished bodies. Show or hide them here.'),
    (S_FIX, 'Detail that is stored in the notebook as finished implicit bodies: underwater appendages, weapons, sensors, anchors and boats. '
            'These bodies do not change with the inputs: they fit the ship at the default input values.'),
    (S_CHECK, 'Bodies evaluated at fixed points; the same numbers are computed outside nTop in the checks file.'),
]
COLORS = {'hull': (0.62, 0.65, 0.68), 'house': (0.70, 0.72, 0.75), 'dark': (0.25, 0.26, 0.28), 'red': (0.48, 0.10, 0.08),
          'bronze': (0.72, 0.56, 0.30), 'white': (0.88, 0.89, 0.90), 'steel': (0.55, 0.57, 0.60)}
FIXED = dict(folder='fixed', section=S_FIX, bodies=[
    ('sonar-dome.implicit', 'Sonar dome', 'red', True), ('bilge-keels.implicit', 'Bilge keels', 'red', True), ('skeg.implicit', 'Skeg', 'red', True),
    ('shaft-lines.implicit', 'Shaft lines, struts and bossings', 'red', True), ('propellers.implicit', 'Propellers', 'bronze', True),
    ('rudders.implicit', 'Rudders', 'red', True), ('gun.implicit', 'Gun mount', 'steel', True),
    ('launchers.implicit', 'Launcher hatches and coamings', 'steel', True), ('radar-arrays.implicit', 'Radar and planar arrays', 'white', True),
    ('mast-sensors.implicit', 'Mast sensors', 'steel', True), ('weapons-and-directors.implicit', 'Close-in weapons, launchers and directors', 'steel', True),
    ('anchors-and-boats.implicit', 'Stem anchor and boats', 'dark', True)])
VIEW = dict(eye=(-150.0, 170.0, 95.0), target=(82.0, 0.0, 12.0), half_height=62.0)
RECIPE = dict(min_shared=6)

# ---- fixed dimensions (metres) ----------------------------------------------------------------------------------------
P = dict(LWL=176.0, T=6.80, D=14.60, r_stem=0.16)
BOW = dict(x_point=-14.038, x_tip=-11.352, z_tip=14.95, blend=56.0, r0=0.020, r1=0.030)
TUMBLE_IN = 38.0          # distance aft of the stem over which the inward lean builds up
R_KNUCKLE = 0.045         # rounding of the knuckle edge
SPAN_IN = 1.6             # height above the waterline over which the side takes up the bow's knuckle height

WL_X = [0.0, 9.0, 22.0, 40.0, 58.0, 76.0, 92.0, 104.0, 124.0, 144.0, 162.0, 177.0]
WL_V = [0.0, 1.62, 4.05, 7.05, 9.20, 10.35, 10.78, 10.80, 10.55, 9.85, 8.95, 8.00]
DK_X = [0.0, 8.0, 20.0, 36.0, 54.0, 74.0, 94.0, 110.0, 130.0, 150.0, 166.0, 178.0]
DK_V = [0.0, 2.60, 5.55, 8.45, 10.45, 11.50, 11.88, 11.90, 11.75, 11.30, 10.75, 10.25]
KEEL_X = [0.0, 90.0, 102.0, 116.0, 132.0, 148.0, 163.0, 177.0]
KEEL_V = [0.0, 0.0, 0.12, 0.70, 1.95, 3.55, 5.05, 6.25]

DEFAULTS = dict(length_factor=1.0, beam_factor=1.0, depth_factor=1.0, side_lean=0.176, transom_rake=0.14, keel_width=1.60,
                mast_top=44.5, mast_lean=0.085, stack_lean=0.12, stack1_top=31.5, stack2_top=28.5)
for _i in range(1, len(WL_X)):
    DEFAULTS[f'wl_{_i}'] = WL_V[_i]
    DEFAULTS[f'kn_{_i}'] = DK_V[_i]
for _i in range(2, len(KEEL_X)):
    DEFAULTS[f'keel_{_i}'] = KEEL_V[_i]


def design(**overrides):
    """The input values of one build: defaults with overrides (key=value on the command line)."""
    unknown = set(overrides) - set(DEFAULTS)
    assert not unknown, f'unknown inputs {unknown}'
    return dict(DEFAULTS, **overrides)


# ---- deckhouse plans (metres, ship x and y; from the forward starboard corner) -------------------------------------------
def _oct(x0, x1, hw, ch):
    """Rectangle x0..x1, half width hw, with 45 degree corners of size ch."""
    return [(x0, hw - ch), (x0, -hw + ch), (x0 + ch, -hw), (x1 - ch, -hw), (x1, -hw + ch), (x1, hw - ch), (x1 - ch, hw), (x0 + ch, hw)]


def _sym(side):
    """Closed plan from the starboard side points (bow to stern)."""
    return [(x, -y) for x, y in side] + [(x, y) for x, y in side[::-1]]


#          name: reference height z0, top z1, lean ('side' = the hull's side lean input), plan, foot below z0
TIERS = {
    'Forward deckhouse, level 1': dict(z0=14.6, z1=20.4, lean='side', foot=0.6, plan=_sym([(42.0, 9.346), (54.0, 10.284), (66.0, 10.859), (78.0, 11.190)])),
    'Forward deckhouse, levels 2 and 3': dict(z0=20.4, z1=26.2, lean='side', plan=_oct(44.5, 66.0, 8.9, 5.0)),
    'Forward deckhouse, level 4': dict(z0=26.2, z1=29.1, lean='side', plan=_oct(47.5, 62.0, 5.2, 2.0)),
    'Mast': dict(z0=29.1, z1='mast_top', lean='mast', plan=_oct(55.5, 60.5, 2.5, 1.1)),
    'Forward stack': dict(z0=20.4, z1='stack1_top', lean='stack', plan=_oct(68.5, 77.6, 6.9, 1.5)),
    'Aft deckhouse, level 1': dict(z0=14.6, z1=20.4, lean='side', foot=0.6, plan=_sym([(103.0, 11.364), (110.0, 11.342), (122.0, 11.256), (133.0, 11.083), (144.0, 10.814)])),
    'Aft deckhouse, level 2': dict(z0=20.4, z1=23.3, lean='side', plan=_oct(116.5, 127.0, 6.0, 2.5)),
    'Aft stack': dict(z0=20.4, z1='stack2_top', lean='stack', plan=_oct(103.6, 112.6, 6.9, 1.5)),
}
SCREEN = dict(z0=14.6, z1=17.5, side=[(78.0, 11.190), (84.0, 11.287), (90.0, 11.344), (97.0, 11.368), (103.0, 11.364)], wall=0.20,
              boat=dict(x0=79.5, x1=83.5, z0=14.9, z1=17.0))


def _ccw(plan):
    a = sum(plan[i][0] * plan[(i + 1) % len(plan)][1] - plan[i][1] * plan[(i + 1) % len(plan)][0] for i in range(len(plan)))
    return list(plan) if a > 0 else list(plan)[::-1]


def prism(p, plan, z0, lean, inset=0.0):
    """Convex plan polygon whose walls lean inboard by `lean` per metre above z0. inset moves every wall inboard."""
    x, y, z = p
    plan = _ccw(plan)
    n = len(plan)
    norm = fl.sqrt(lean * lean + 1.0)
    faces = []
    for i in range(n):
        (ax, ay), (bx, by) = plan[i], plan[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        ln = math.hypot(ex, ey)
        if ln < 1e-9:
            continue
        ox, oy = ey / ln, -ex / ln                                  # outward normal of a counter-clockwise polygon
        for j in range(n):                                          # the plan must be convex
            assert (plan[j][0] - ax) * ox + (plan[j][1] - ay) * oy < 1e-6, 'plan is not convex'
        faces.append(((x - ax) * ox + (y - ay) * oy + (z - z0) * lean + inset) / norm)
    return fmax(*faces)


class Model:
    pass


def build(d=None):
    d = d or design()
    m = Model()
    T = P['T']
    # ---- inputs -------------------------------------------------------------------------------------------------------
    Lf = fl.param('Length factor', d['length_factor'], S_SIZE, 'Stretches the whole ship along x. 1 gives 176 m on the waterline and 190.1 m overall.')
    Bf = fl.param('Beam factor', d['beam_factor'], S_SIZE, 'Stretches the whole ship across. 1 gives 21.7 m on the waterline and 23.8 m at the knuckle.')
    Df = fl.param('Depth factor', d['depth_factor'], S_SIZE, 'Stretches the whole ship in height. 1 gives a draught of 6.8 m and the weather deck at 14.6 m.')
    lean_in = fl.param('Side lean above the knuckle [tan]', d['side_lean'], S_SIZE, 'Inward lean of the hull side above the knuckle and of the deckhouse walls that continue it.')
    rake = fl.param('Transom rake [tan]', d['transom_rake'], S_SIZE, 'Lean of the transom, top aft.')
    b_keel = fl.param('Flat keel width [m]', d['keel_width'], S_SIZE, 'Width of the flat of the keel; the rise of floor starts at its edge.')
    wl_v = [0.0] + [fl.param(f'Waterline half breadth {WL_X[i]:g} m aft of the stem [m]', d[f'wl_{i}'], S_WL, '') for i in range(1, len(WL_X))]
    kn_v = [0.0] + [fl.param(f'Knuckle half breadth {DK_X[i]:g} m aft of the stem [m]', d[f'kn_{i}'], S_KN, '') for i in range(1, len(DK_X))]
    keel_v = [0.0, 0.0] + [fl.param(f'Keel height at x = {KEEL_X[i]:g} m [m]', d[f'keel_{i}'], S_KEEL, '') for i in range(2, len(KEEL_X))]
    tops = dict(mast_top=fl.param('Mast top height [m]', d['mast_top'], S_HOUSE, 'Height of the top of the mast above the baseline.'),
                stack1_top=fl.param('Forward stack top height [m]', d['stack1_top'], S_HOUSE, 'Height of the top of the forward stack.'),
                stack2_top=fl.param('Aft stack top height [m]', d['stack2_top'], S_HOUSE, 'Height of the top of the aft stack.'))
    leans = dict(side=lean_in, mast=fl.param('Mast wall lean [tan]', d['mast_lean'], S_HOUSE, 'Inward lean of the mast walls.'),
                 stack=fl.param('Stack wall lean [tan]', d['stack_lean'], S_HOUSE, 'Inward lean of the stack walls.'))

    # ---- coordinates ------------------------------------------------------------------------------------------------
    x = (X / Lf).named('Ship x, aft of the forward perpendicular [m]', S_CO)
    y = (Y / Bf).named('Ship y, to starboard [m]', S_CO)
    z = (Z / Df).named('Ship z, above the baseline [m]', S_CO)
    scale = fmin(Lf, Bf, Df).named('Smallest size factor', S_CO)

    # ---- design curves ----------------------------------------------------------------------------------------------
    STEM0 = Table('Stem below the waterline', [(0.0, 14.0), (1.2, 7.4), (2.8, 3.6), (4.6, 1.3), (6.6, 0.0), (9.5, -1.55), (13.0, -3.50), (18.2, -6.45)], slopes=(None, -0.567))
    WL = Table('Waterline', list(zip(WL_X, wl_v)), slopes=(0.175, -0.068), section=S_COEF)
    DK0 = Table('Knuckle line', list(zip(DK_X, kn_v)), slopes=(0.34, -0.045), section=S_COEF)
    DK = Sum(DK0, Table('Knuckle line bow correction', [(0.0, 0.0), (6.0, -0.960), (13.0, -1.452), (21.0, -1.358), (30.0, -0.929), (36.0, -0.576), (41.5, -0.198), (46.0, 0.0)], slopes=(-0.150, 0.0)))
    ZK0 = Table('Knuckle height, first law', [(-7.0, 13.60), (12.0, 12.95), (32.0, 12.25), (54.0, 11.78), (72.0, 11.60), (178.0, 11.60)], slopes=(-0.035, 0.0))
    ZK = over('Knuckle height bow correction', ZK0, [(-18.0, 12.55), (0.0, 12.50), (16.0, 12.34), (34.0, 12.08)], 54.0)
    VEE = Table('Flare share below the waterline', [(0.0, 1.0), (25.0, 0.90), (50.0, 0.55), (80.0, 0.30), (120.0, 0.30), (150.0, 0.42), (177.0, 0.55)])
    KEEL = Table('Keel line', list(zip(KEEL_X, keel_v)), slopes=(0.0, 0.080), section=S_COEF)
    RISE = Table('Rise of floor', [(0.0, 1.00), (15.0, 0.66), (35.0, 0.33), (60.0, 0.17), (85.0, 0.125), (110.0, 0.115), (135.0, 0.085), (160.0, 0.050), (177.0, 0.030)])
    BILGE = Table('Bilge blend size', [(0.0, 0.30), (20.0, 0.55), (45.0, 1.10), (75.0, 1.75), (100.0, 1.95), (130.0, 1.70), (160.0, 1.15), (177.0, 0.85)])
    SHEER0 = Table('Sheer line, first law', [(-7.0, 18.20), (10.0, 17.10), (30.0, 15.95), (50.0, 15.05), (66.0, 14.66), (80.0, 14.60), (178.0, 14.60)], slopes=(-0.07, 0.0))
    SHEER1 = over('Sheer line bow correction', SHEER0, [(-18.0, 15.02), (0.0, 14.92), (22.0, 14.80), (44.0, 14.69), (64.0, 14.62)], 80.0)
    SHEER = over('Sheer line foredeck correction', SHEER1, [(-18.0, 14.95), (-14.0, 14.95), (-10.5, 14.95), (-7.0, 14.945), (-3.5, 14.935)], 1.0)
    FADE = Table('Stem fade', [(0.0, 1.0), (0.5, 0.5), (1.0, 0.0)], slopes=(0.0, 0.0))

    # ---- side -------------------------------------------------------------------------------------------------------
    zk = ZK(x).named('Knuckle height at this x [m]', S_SIDE)
    span1 = zk - T
    span0 = ZK0(x) - T
    rz = ramp(z, T, T + SPAN_IN, 0.0, 1.0, 'g2').named('Share of the bow shape, 0 at the waterline to 1 at 1.6 m above it', S_SIDE)
    span = (span0 + (span1 - span0) * rz).named('Waterline to knuckle height [m]', S_SIDE)
    tau = ((z - T) / span).named('Height in knuckle spans, 0 at the waterline, 1 at the knuckle', S_SIDE)
    # stem: how far the stem at height z stands forward of the underwater stem curve
    z_pt = ZK.val(BOW['x_point'])
    a = STEM0.val(z_pt) - BOW['x_point']
    t_tip = (BOW['z_tip'] - T) / (z_pt - T)
    w0, w1 = 1.875 * BOW['r0'], 1.875 * BOW['r1']
    a = a / (1.0 - w0)
    c2 = (a * (t_tip - w0) + (BOW['x_tip'] - STEM0.val(BOW['z_tip']))) / (t_tip - 1.0)
    low, one = tau - w0, tau - 1.0
    sh = (soft_ramp(low, BOW['r0']) * -a + soft_ramp(one, BOW['r1']) * c2).named('Forward shift of the stem above the waterline [m]', S_STEM)
    dsh = (ramp(low, -w0, w0, 0.0, 1.0, 'g1') * -a + ramp(one, -w1, w1, 0.0, 1.0, 'g1') * c2) / span
    s0 = STEM0(z).named('Stem x below the waterline [m]', S_STEM)
    ds0 = STEM0.d(z)
    u = ramp(x - (s0 + sh), 0.0, BOW['blend'], 0.0, 1.0, 'g0')
    k = FADE(u).named('Share of the raked stem, 1 at the stem to 0 at 56 m aft of it', S_STEM)
    dk = FADE.d(u) * (1.0 / BOW['blend'])
    xi = (x - s0 - sh * k).named('Distance aft of the stem [m]', S_STEM)
    xix = 1.0 - sh * dk
    xiz = ds0 * -1.0 - dsh * k + sh * dk * (ds0 + dsh)
    # breadths
    w = WL.ext(xi).named('Waterline half breadth [m]', S_SIDE)
    d0 = DK0.ext(xi)
    dkn = (d0 + (DK.ext(xi) - d0) * rz).named('Knuckle half breadth [m]', S_SIDE)
    dw = WL.d(xi)
    dd0 = DK0.d(xi)
    dd = dd0 + (DK.d(xi) - dd0) * rz
    kv = VEE(xi)
    up = soft_ramp(tau, 0.10)
    over_k = soft_ramp(tau - 1.0, R_KNUCKLE / 4.5).named('Height above the knuckle in spans', S_SIDE)
    h = (kv * tau + (1.0 - kv) * up - over_k).named('Flare share, 0 at the waterline to 1 at the knuckle', S_SIDE)
    below = ramp(tau, -0.19, 0.19, 0.0, 1.0, 'g1')
    above = ramp(tau, 0.985, 1.015, 0.0, 1.0, 'g1')
    dh = (kv + (1.0 - kv) * below) * (1.0 - above)
    flare = fmax(dkn - w, 0.0).named('Flare from the waterline to the knuckle [m]', S_SIDE)
    lean = (lean_in * ramp(xi, 0.0, TUMBLE_IN, 0.0, 1.0, 'g2')).named('Inward lean above the knuckle at this x [tan]', S_SIDE)
    S = (w + flare * h - lean * span * over_k).named('Side half breadth [m]', S_SIDE)
    Sxi = dw + (dd - dw) * h
    Sx = (Sxi * xix).named('Slope of the side along x', S_SIDE)
    Sz = (xiz * Sxi + (flare * dh / span - lean * above)).named('Slope of the side along z', S_SIDE)
    ay = soft_abs(y, P['r_stem'] * 3.2).named('Distance from the centre plane, rounded at the stem [m]', S_SIDE)
    fs = ((ay - S) / fl.sqrt(Sx * Sx + Sz * Sz + 1.0)).named('Side slab [m]', S_SIDE)
    # ---- bottom -----------------------------------------------------------------------------------------------------
    zkeel = KEEL(x).named('Keel height [m]', S_BOT)
    tb = RISE(x).named('Rise of floor [tan]', S_BOT)
    run = soft_ramp(fl.absf(y) - b_keel * 0.5, 0.120)
    Zb = (zkeel + tb * run).named('Bottom height [m]', S_BOT)
    kx = KEEL.d(x)
    fb = ((Zb - z) / fl.sqrt(kx * kx + tb * tb + 1.0)).named('Bottom slab [m]', S_BOT)
    rb = BILGE(x).named('Bilge blend size [m]', S_BOT)
    shell = smooth_max(fs, fb, rb).named('Hull shell, open at the deck and the stern [m]', S_BOT)
    # ---- deck and transom ---------------------------------------------------------------------------------------------
    sheer = SHEER(x).named('Weather deck height at side [m]', S_HULL)
    transom = (((x - P['LWL']) - rake * (z - T)) / fl.sqrt(rake * rake + 1.0)).named('Transom plane [m]', S_HULL)
    hull_s = fmax(shell, z - sheer, transom).named('Hull in ship coordinates [m]', S_HULL)
    hull = (hull_s * scale).named('Molded hull', S_HULL)
    below_wl = fmax(hull, (z - T) * scale).named('Hull below the design waterline', S_HULL)
    above_wl = fmax(hull, (T - z) * scale).named('Hull above the design waterline', S_HULL)

    # ---- deckhouse ----------------------------------------------------------------------------------------------------
    p = (x, y, z)
    tier = {}
    for name, t in TIERS.items():
        z1 = tops[t['z1']] if isinstance(t['z1'], str) else t['z1']
        f = fmax(prism(p, t['plan'], t['z0'], leans[t['lean']]), z - z1, (t['z0'] - t.get('foot', 0.0)) - z)
        tier[name] = (f * scale).named(name, S_DH)
    sc = SCREEN
    plan = _sym(sc['side'])
    outer = prism(p, plan, sc['z0'], lean_in)
    inner = prism(p, plan, sc['z0'], lean_in, inset=sc['wall'])
    b = sc['boat']
    boat = fmax(fl.slab(x, b['x0'], b['x1']), fl.slab(z, b['z0'], b['z1']), 5.0 - y)
    screens = (fmax(outer, -inner, fl.slab(z, sc['z0'] - 0.3, sc['z1']), fl.slab(x, sc['side'][0][0], sc['side'][-1][0]), -boat) * scale).named(
        'Side screens between the deckhouses, with the boat opening to starboard', S_DH)
    house = fmin(tier['Forward deckhouse, level 1'], tier['Forward deckhouse, levels 2 and 3'], tier['Forward deckhouse, level 4'],
                 tier['Aft deckhouse, level 1'], tier['Aft deckhouse, level 2'], screens).named('Deckhouses and screens', S_DH)
    stacks = fmin(tier['Forward stack'], tier['Aft stack']).named('Stacks', S_DH)

    lo, hi = (-16.0, -13.5, -0.5), (180.0, 13.5, 16.0)
    m.parts = [
        fl.Part('Hull above the waterline', above_wl, 'hull', S_BODY, (-16.0, -13.5, 6.0), (180.0, 13.5, 16.0), h=0.25),
        fl.Part('Hull below the waterline', below_wl, 'red', S_BODY, (-2.0, -13.5, -0.5), (180.0, 13.5, 7.5), h=0.25),
        fl.Part('Deckhouse', house, 'house', S_BODY, (40.0, -13.0, 13.5), (146.0, 13.0, 30.0), h=0.25),
        fl.Part('Stack bodies', stacks, 'house', S_BODY, (66.0, -8.0, 19.5), (115.0, 8.0, 36.0), h=0.2),
        fl.Part('Mast body', tier['Mast'], 'house', S_BODY, (53.0, -4.0, 28.5), (63.0, 4.0, 50.0), h=0.15),
        fl.Part('Whole hull', hull, 'hull', S_BODY, lo, hi, show=False, h=0.25),
    ]
    m.fields = dict(hull_ship=hull_s, hull=hull, tier=tier, screens=screens)
    m.checks = [('Hull, amidships inside', 'Whole hull', (88.0, 0.0, 8.0)), ('Hull, at the waterline side amidships', 'Whole hull', (104.0, 10.8, 6.8)),
                ('Hull, ahead of the stem', 'Whole hull', (-14.0, 0.0, 12.6)), ('Hull, below the keel aft', 'Whole hull', (150.0, 0.0, 3.0)),
                ('Deckhouse, inside the bridge tier', 'Deckhouse', (55.0, 0.0, 23.0)), ('Mast, inside', 'Mast body', (58.0, 0.0, 35.0))]
    m.d = d
    return m
