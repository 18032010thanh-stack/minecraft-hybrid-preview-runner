"""NOT WASTED — an original, contact-driven pottery story.

All imagery is native geometry. Absolute-time evaluation is deterministic;
no reference pixels, external asset, audio recording or motion cache is used.
"""
from math import sin, cos, pi, hypot

from .art import Canvas, Camera, mix, ease, clamp, rnd
from .rig import pose, walk, draw_actor
from .world import ground, dust

ID = "ep03"
TITLE = "NOT WASTED"
DURATION = 40.0
FPS = 30

SHOTS = [
    {"start": 0.0, "end": 4.0, "purpose": "A warm workshop, a cold rainy window, and an overambitious form."},
    {"start": 4.0, "end": 8.2, "purpose": "The wheel accelerates; synchronized hands draw the clay too high."},
    {"start": 8.2, "end": 10.0, "purpose": "The upper form buckles. Hands release; the body recoils."},
    {"start": 10.0, "end": 14.0, "purpose": "A held disappointment becomes attention to a useful fragment."},
    {"start": 14.0, "end": 18.0, "purpose": "The fragment is lifted and deliberately returned to a broader base."},
    {"start": 18.0, "end": 24.0, "purpose": "Patient hands reform a stable bowl and connect its visible seams."},
    {"start": 24.0, "end": 28.0, "purpose": "The wheel settles and firelight catches the repaired form."},
    {"start": 28.0, "end": 34.0, "purpose": "A small visitor approaches and places a flower into the bowl."},
    {"start": 34.0, "end": 40.0, "purpose": "Relaxed shoulders, a shared quiet look, and the bowl in use."},
]

AUDIO = {
    "mood": "Warm felt piano, soft wooden pulse, rain behind glass; rushed tremolo breaks into silence, then a spacious hopeful cadence.",
    "quiet": [(9.25, 12.1), (25.2, 28.0), (34.2, 36.1)],
    "build": [(4.0, 8.2), (18.0, 23.8)],
    "events": [
        {"time": 0.25, "type": "wheel", "strength": 0.28, "pan": 0.0},
        {"time": 2.1, "type": "cloth", "strength": 0.16, "pan": -0.2},
        {"time": 4.1, "type": "wheel", "strength": 0.4, "pan": 0.05},
        {"time": 6.15, "type": "wheel", "strength": 0.52, "pan": 0.0},
        {"time": 8.21, "type": "crack", "strength": 0.8, "pan": 0.12},
        {"time": 8.58, "type": "ceramic", "strength": 0.78, "pan": 0.0},
        {"time": 8.95, "type": "tap", "strength": 0.32, "pan": 0.26},
        {"time": 13.45, "type": "ceramic", "strength": 0.18, "pan": 0.14},
        {"time": 15.2, "type": "cloth", "strength": 0.16, "pan": -0.1},
        {"time": 17.5, "type": "ceramic", "strength": 0.28, "pan": 0.1},
        {"time": 20.1, "type": "wheel", "strength": 0.22, "pan": 0.0},
        {"time": 23.4, "type": "chime", "strength": 0.25, "pan": 0.14},
        {"time": 28.55, "type": "step", "strength": 0.18, "pan": 0.7},
        {"time": 29.25, "type": "step", "strength": 0.17, "pan": 0.55},
        {"time": 29.95, "type": "step", "strength": 0.16, "pan": 0.4},
        {"time": 30.65, "type": "step", "strength": 0.14, "pan": 0.25},
        {"time": 32.8, "type": "ceramic", "strength": 0.16, "pan": 0.12},
        {"time": 34.0, "type": "chime", "strength": 0.22, "pan": 0.0},
    ],
}

INK = (10, 17, 26)
CLAY = (170, 101, 70)
GOLD = (247, 188, 91)
WHITE = (242, 247, 249)
CX, CY = 25.0, 133.0


def _ell(c, cam, x, y, rx, ry, color, z=0):
    c.ellipse(*cam.p((x, y)), rx * cam.scale, ry * cam.scale, color, z)


def _shot(t):
    return next((i for i, s in enumerate(SHOTS) if s["start"] <= t < s["end"]), len(SHOTS) - 1)


def _camera(t):
    if t < 4:
        return Camera(cx=12, cy=32, scale=mix(1.48, 1.72, ease(0, 4, t)), sy=1480)
    if t < 8.2:
        return Camera(cx=-4, cy=72, scale=mix(2.08, 2.23, ease(4, 8.2, t)), sy=1360)
    if t < 10:
        j = max(0, 1 - (t - 8.2) / .45)
        return Camera(cx=-3, cy=70, scale=2.23, sx=540 + 3.5 * j * sin(76 * t), sy=1360 + 2 * j * cos(91 * t))
    if t < 14:
        return Camera(cx=-20, cy=55, scale=2.02, sy=1395)
    if t < 18:
        return Camera(cx=-5, cy=70, scale=2.24, sy=1360)
    if t < 24:
        return Camera(cx=-2 + 9 * ease(18, 24, t), cy=73, scale=2.22, sy=1358)
    if t < 28:
        return Camera(cx=3, cy=62, scale=mix(2.1, 1.82, ease(24, 28, t)), sy=1370)
    if t < 34:
        return Camera(cx=mix(42, 15, ease(28, 32, t)), cy=18, scale=1.66 + .08 * ease(31, 34, t), sy=1478)
    return Camera(cx=15, cy=18, scale=mix(1.76, 1.52, ease(35.3, 39.8, t)), sy=1480)


def _small_pot(c, cam, x, y, w, h, col, z=-3.0):
    pts = [(x - w * .4, y), (x - w * .53, y + h * .64), (x - w * .36, y + h),
           (x + w * .36, y + h), (x + w * .53, y + h * .64), (x + w * .4, y)]
    c.wpoly(cam, pts, INK, z)
    c.wpoly(cam, [(x + (a - x) * .91, y + (b - y) * .94 + 2) for a, b in pts], col, z + .01)
    _ell(c, cam, x, y + h, w * .38, 4, mix(col, (232, 178, 123), .35), z + .02)


def _workshop(c, cam, t):
    warmth = .18 + .38 * ease(18, 27, t) + .15 * ease(33, 38, t)
    c.gradient(0, 0, 1080, 1920, (8, 16, 30), mix((32, 39, 49), (74, 49, 41), warmth), -8)
    c.wr(cam, -1000, 0, 2000, 1400, mix((31, 39, 48), (68, 47, 43), warmth), -6.4)
    for i in range(-5, 6):
        xx = i * 180
        c.wr(cam, xx, 0, 6, 1400, (23, 31, 40), -6.35)
        c.wl(cam, (xx + 8, 70), (xx + 8, 1400), 1.3, (59, 57, 57), -6.34)
    for yy in (305, 620):
        c.wr(cam, -1000, yy, 2000, 18, (43, 34, 33), -6.3)
        c.wl(cam, (-1000, yy + 18), (1000, yy + 18), 2, (104, 74, 53), -6.29)

    # A real framed opening contains the rain. The inside of the room stays dry.
    c.wr(cam, 193, 219, 282, 376, (9, 20, 34), -5.9)
    c.wr(cam, 207, 235, 254, 342, (28, 49, 69), -5.85)
    for i in range(6):
        xx = 210 + 42 * i
        hh = 72 + 138 * rnd(i, 3)
        c.wr(cam, xx, 235, 34, hh, (21, 36, 51), -5.8)
        for j in range(3):
            if rnd(i, j + 9) > .4:
                c.wr(cam, xx + 9, 255 + j * 36, 6, 10, (107, 111, 96), -5.79)
    for i in range(34):
        xx = 211 + rnd(i, 7) * 243
        yy = 243 + ((rnd(i, 8) * 328 - t * (72 + 55 * rnd(i, 9))) % 328)
        c.wl(cam, (xx, yy), (xx - 2, min(574, yy + 9 + 12 * rnd(i, 10))), .65, (82, 119, 142), -5.72)
    for xx in (193, 327, 461):
        c.wr(cam, xx, 219, 14, 376, (90, 71, 57), -5.65)
        c.wl(cam, (xx + 2, 225), (xx + 2, 589), 1.5, (152, 112, 76), -5.64)
    for yy in (219, 396, 581):
        c.wr(cam, 193, yy, 282, 14, (89, 69, 55), -5.65)
    c.wr(cam, 185, 211, 300, 13, (126, 90, 60), -5.6)

    # Unequal shelf objects, handles, and braces make the room specific.
    for yy in (350, 470):
        c.wr(cam, -320, yy, 380, 13, (77, 52, 40), -4.9)
        c.wl(cam, (-300, yy), (-278, yy - 30), 5, (46, 35, 32), -4.89)
        c.wl(cam, (24, yy), (3, yy - 30), 5, (46, 35, 32), -4.89)
    for i, (xx, yy, ww, hh) in enumerate([(-278, 363, 45, 50), (-196, 363, 41, 79), (-104, 363, 54, 47),
                                         (-262, 483, 40, 70), (-168, 483, 62, 45), (-65, 483, 39, 82)]):
        _small_pot(c, cam, xx, yy, ww, hh, mix((103, 94, 85), (170, 116, 77), rnd(i, 21)), -4.8)
    for i in range(4):
        xx = -175 + 31 * i
        c.wd(cam, xx, 288, 2.8, (171, 140, 101), -4.8)
        c.wl(cam, (xx, 285), (xx + 3 * sin(i), 238 - 5 * i), 3, (156, 135, 107), -4.79)
        _ell(c, cam, xx + 3 * sin(i), 233 - 5 * i, 8, 11, (47, 43, 42), -4.78)

    # Kiln and a small restrained fire, reflected by the repair much later.
    gx, gy = cam.p((-326, 130))
    c.glow(gx, gy, 235 * cam.scale, (255, 149, 59), background=(31, 38, 47), strength=.13 + .1 * warmth, z=-5.1, rings=14)
    c.wr(cam, -420, 0, 177, 247, (62, 49, 47), -4.6)
    for row in range(6):
        for col in range(4):
            xx = -416 + col * 43 - (20 if row % 2 else 0)
            if -420 <= xx < -246:
                c.wr(cam, xx, 8 + row * 37, min(39, -244 - xx), 32, mix((68, 49, 44), (117, 71, 48), rnd(row, col)), -4.59)
    c.wr(cam, -390, 38, 116, 153, (18, 23, 29), -4.5)
    c.wr(cam, -379, 51, 94, 127, (88, 44, 31), -4.49)
    for i in range(4):
        xx = -369 + i * 23
        h = 38 + 17 * sin(t * (2.5 + i * .2) + i)
        c.wpoly(cam, [(xx - 9, 58), (xx - 4, 80), (xx + 3, 58 + h), (xx + 11, 68), (xx + 9, 58)],
                (212 + 8 * i, 117 + 9 * i, 49), -4.48 + i * .001)
    c.wl(cam, (-399, 31), (-263, 31), 7, (114, 79, 55), -4.45)

    # A hanging shade supplies motivated warm light over the craft area.
    c.wl(cam, (-15, 1400), (-15, 567), 3, (18, 24, 31), -4.3)
    c.wpoly(cam, [(-48, 535), (-33, 568), (3, 568), (18, 535)], (41, 41, 44), -4.25)
    c.wl(cam, (-48, 534), (18, 534), 5, (238, 184, 101), -4.2)
    ground(c, cam, t, left=-1000, right=1000, theme="wood", depth=430)
    # Stool behind the potter; four planted supports and a worn seat lip.
    for x0, x1 in [(-119, -135), (-50, -37)]:
        c.wl(cam, (x0, 94), (x1, 2), 10, (42, 34, 32), -.5)
        c.wl(cam, (x0 + 2, 91), (x1 + 2, 4), 2, (119, 82, 54), -.49)
    _ell(c, cam, -85, 97, 52, 9, INK, -.45)
    _ell(c, cam, -85, 101, 49, 7, (124, 83, 52), -.44)


def _wheel(c, cam, t):
    lift = CY - 123.0
    c.wr(cam, -9, 17, 68, 81 + lift, (27, 39, 48), -.3)
    c.wpoly(cam, [(-14, 18), (62, 18), (52, 9), (-25, 9)], (14, 27, 39), -.28)
    c.wr(cam, -2, 41, 12, 53 + lift, (80, 96, 103), -.27)
    c.wl(cam, (-27, 31), (-65, 10), 7, (48, 55, 59), -.26)
    c.wl(cam, (-74, 12), (-44, 12), 7, (121, 129, 128), -.25)
    _ell(c, cam, CX, 115 + lift, 92, 16, INK, -.21)
    _ell(c, cam, CX, 119 + lift, 88, 13, (111, 128, 132), -.20)
    _ell(c, cam, CX, CY, 79, 9, (138, 147, 141), -.19)
    rate = 10 + 8 * ease(4, 8, t)
    if t >= 8.2:
        rate = 3.7 if t < 18 else mix(4.4, 0.0, ease(24, 27, t))
    angle = t * rate if t < 24 else 24 * 4.4 + 5.1 * (1 - (1 - ease(24, 27, t)) ** 2)
    for i in range(6):
        a = angle + i * pi / 3
        c.wl(cam, (CX + 25 * cos(a), CY + 3 * sin(a)), (CX + 75 * cos(a), CY + 9 * sin(a)), 1.15,
             (88, 102, 105), -.18)
    # Tools remain below the clay; none intersect the active hands.
    c.wl(cam, (-39, 121 + lift), (-15, 125 + lift), 3, (92, 65, 46), -.17)


def _clay_state(t):
    if t < 8.2:
        return {"kind": "vase", "h": 103 + 61 * ease(0, 5, t) + 16 * ease(5, 8.2, t), "repair": 0., "collapse": 0.}
    if t < 10:
        k = ease(8.2, 9.15, t)
        return {"kind": "collapse", "h": mix(180, 26, k), "repair": 0., "collapse": k}
    if t < 14:
        return {"kind": "lump", "h": 26., "repair": 0., "collapse": 1.}
    if t < 18:
        return {"kind": "bowl", "h": 26 + 24 * ease(14, 18, t), "repair": 0., "collapse": 1.}
    return {"kind": "bowl", "h": 50 + 28 * ease(18, 24, t), "repair": ease(18.5, 24.0, t), "collapse": 1.}


def _radius(u, state):
    u = clamp(u)
    tall = 31 + 15 * sin(pi * u) - 16 * ease(.55, .92, u) + 7 * ease(.94, 1, u)
    broad = 35 + 37 * sin(pi * .52 * u) + 3 * u
    if state["kind"] == "vase":
        return tall
    if state["kind"] == "collapse":
        return mix(tall, 54 * (1 - .25 * u), state["collapse"])
    if state["kind"] == "lump":
        return 54 * (1 - .25 * u)
    return broad


def _contact_on_clay(state, side, u):
    u = clamp(u, .1, .97)
    return (CX + side * _radius(u, state), CY + state["h"] * u)


def _clay(c, cam, t, state, held_fragment=None):
    h = state["h"]
    collapse = state["collapse"] if state["kind"] == "collapse" else 0
    pts = []
    for side, seq in [(-1, range(25)), (1, range(24, -1, -1))]:
        for i in seq:
            u = i / 24
            shift = 27 * sin(pi * collapse) * u * u
            pts.append((CX + side * _radius(u, state) + shift, CY + h * u))
    _ell(c, cam, CX, CY - .8, _radius(0, state) * 1.025, 2.1, (36, 30, 28), .41)
    c.wpoly(cam, pts, INK, .42)
    c.wpoly(cam, [(CX + (x - CX) * .966, CY + (y - CY) * .987 + 1.7) for x, y in pts], CLAY, .44)
    # Broad, shaded side and subtle throwing rings stay within the silhouette.
    strip = [(CX + .48 * _radius(i / 20, state), CY + h * i / 20) for i in range(21)]
    strip += [(CX + .83 * _radius(i / 20, state), CY + h * i / 20) for i in range(20, -1, -1)]
    c.wpoly(cam, strip, (145, 82, 61), .45)
    for i in range(1, 6):
        u = i / 6
        rr = _radius(u, state) * .88
        c.wp(cam, [(CX - rr, CY + h * u), (CX - rr * .4, CY + h * u - 2),
                   (CX + rr * .4, CY + h * u - 2), (CX + rr, CY + h * u)], .85,
             (188, 118, 80), .46)
    top_r = _radius(1, state)
    _ell(c, cam, CX + 27 * sin(pi * collapse), CY + h, top_r, 6 + 3 * (state["kind"] == "bowl"), (214, 143, 96), .47)
    _ell(c, cam, CX + 27 * sin(pi * collapse), CY + h + 1, max(3, top_r - 5), 4.3 + 2.5 * (state["kind"] == "bowl"), (85, 54, 47), .48)

    if t >= 8.25 and t < 18:
        for i in range(4):
            if i == 0 and t >= 17.5:
                continue  # This fragment is now part of the bowl, not back on the wheel.
            if i == 0 and held_fragment is not None:
                xx, yy = held_fragment
            else:
                targets = [(83, CY + 5), (-23, CY + 5), (61, CY + 5), (-12, CY + 5)]
                xx, yy = targets[i]
                flight = clamp((t - 8.25) / (.65 + i * .09))
                if t < 9.4:
                    xx = mix(CX + i * 3, xx, flight)
                    yy = mix(CY + 100 + i * 11, yy, flight) + 20 * sin(pi * flight)
                if t >= 14 and i > 0:
                    xx = mix(xx, CX - 12 + 9 * i, ease(14, 17.7, t))
            rr = 10 if i == 0 else 7 + i
            dep = .39 if t >= 14 and i > 0 else .72
            c.wpoly(cam, [(xx - rr, yy - 3), (xx - rr * .25, yy + rr), (xx + rr, yy + 4), (xx + rr * .7, yy - 5)],
                    (113, 64, 48), dep + i * .001)
            c.wl(cam, (xx - rr, yy - 2), (xx - rr * .25, yy + rr), 1.5, (217, 153, 105), dep + .01 + i * .001)

    if state["repair"] > 0:
        repair = state["repair"]
        paths = [
            [(-15, 137), (-6, 152), (-15, 169), (-4, 183), (-8, 202)],
            [(44, 137), (39, 154), (49, 170), (39, 187), (55, 207)],
            [(-7, 174), (9, 170), (22, 178), (44, 176)],
        ]
        for j, line in enumerate(paths):
            count = clamp(repair * 1.2 - j * .1) * (len(line) - 1)
            n = int(count)
            visible = line[:n + 1]
            if n < len(line) - 1:
                visible.append(mix(line[n], line[n + 1], count - n))
            # Surface-local seams scale with the changing bowl height.
            visible = [(x, CY + (y - CY) * h / 78) for x, y in visible]
            c.wp(cam, visible, 5, (117, 77, 46), .80)
            c.wp(cam, visible, 2.8, GOLD, .81)
            c.wp(cam, visible, .9, (255, 226, 152), .82)


def _working(t, state, broad=False):
    if broad:
        hip = (-108, 112 + 1.2 * sin(t * 1.5))
        lean = .65
        u1 = .66 + .075 * sin((t - 18) * 1.7)
        u2 = .78 + .07 * sin((t - 18) * 1.7 + .6)
        feet = [(-156, 10), (-46, 10)]
    else:
        hip = (-108 + 3 * sin(t * .8), 115 + 2 * sin(t * 1.4))
        lean = .50 + .035 * sin(t * 1.1)
        speed = 1.4 + .8 * ease(4, 8.2, t)
        u1 = .61 + .1 * sin(t * speed)
        u2 = .70 + .11 * sin(t * speed + .5)
        feet = [(-156, 10), (-46, 10)]
    hands = [_contact_on_clay(state, -1, u1), _contact_on_clay(state, 1, u2)]
    return pose(hip=hip, lean=lean, feet=feet, hands=hands, head_tilt=.12, face=1)


def _potter(t, state):
    fragment = None
    contacts = []
    if t < 8.2:
        p = _working(t, state)
        contacts = [("wrist_l", p["_meta"]["intended"]["wrist_l"], "clay_surface"),
                    ("wrist_r", p["_meta"]["intended"]["wrist_r"], "clay_surface")]
        action = "draw_tall_clay" if t < 4 else "rush_the_wheel"
    elif t < 10:
        old = _working(8.19, _clay_state(8.19))
        k = ease(8.2, 8.85, t)
        hands = [mix(old["wrist_l"], (-138, 226), k), mix(old["wrist_r"], (-66, 216), k)]
        p = pose(hip=mix(old["hip"], (-115, 112), k), lean=mix(.515, -.23, k),
                 feet=[(-156, 10), (-46, 10)], hands=hands, head_tilt=-.13, face=1)
        action = "release_and_recoil"
    elif t < 14:
        k = ease(11.8, 13.8, t)
        p = pose(hip=mix((-112, 109), (-108, 113), k), lean=mix(.30, .60, k),
                 feet=[(-156, 10), (-46, 10)],
                 hands=[mix((-93, 224), (-14, 151), k), mix((-48, 153), (83, CY + 5), k)],
                 head_tilt=mix(.25, .10, k), face=1)
        action = "frustration_hold" if t < 11.8 else "notice_fragment"
        if t >= 13.8:
            contacts = [("wrist_r", (83, CY + 5), "clay_fragment")]
    elif t < 18:
        u = ease(14, 17.5, t)
        destination = _contact_on_clay(state, 1, .84)
        hand = mix((83, CY + 5), destination, u)
        hand = (hand[0], hand[1] + 23 * sin(pi * u))
        left = _contact_on_clay(state, -1, .56)
        p = pose(hip=(-108 + 3 * u, 113), lean=.64, feet=[(-156, 10), (-46, 10)],
                 hands=[left, hand], head_tilt=.11, face=1)
        fragment = hand if t < 17.5 else None
        contacts = [("wrist_l", left, "bowl_base"), ("wrist_r", hand, "held_fragment" if t < 17.5 else "joined_fragment")]
        action = "lift_and_join_fragment"
    elif t < 24.35:
        p = _working(t, state, broad=True)
        contacts = [("wrist_l", p["_meta"]["intended"]["wrist_l"], "bowl_surface"),
                    ("wrist_r", p["_meta"]["intended"]["wrist_r"], "bowl_surface")]
        action = "patient_reforming"
    elif t < 28:
        start = _working(24.35, _clay_state(24.35), broad=True)
        u = ease(24.35, 25.55, t)
        p = pose(hip=mix(start["hip"], (-105, 112), u), lean=mix(.65, .17, u),
                 feet=[(-156, 10), (-46, 10)], hands=[mix(start["wrist_l"], (-79, 144), u),
                 mix(start["wrist_r"], (-10, 150), u)], head_tilt=.06, face=1)
        action = "let_the_wheel_settle"
    else:
        quiet = ease(33.0, 35.8, t)
        welcome = sin(pi * ease(28.8, 33, t))
        p = pose(hip=(-105 - 5 * quiet, 112 - 3 * quiet), lean=mix(.18, .08, quiet),
                 feet=[(-156, 10), (-46, 10)],
                 hands=[(-81, 145 - 3 * quiet), (-13 + 10 * welcome, 151 + 33 * welcome)],
                 head_tilt=.06 + .04 * sin(t * .9), face=1)
        action = "welcome_visitor" if t < 34 else "shoulders_relax"
    return p, fragment, contacts, action


def _child_scaled(p, x=0, scale=.72):
    out = {k: (x + v[0] * scale, v[1] * scale) for k, v in p.items() if k != "_meta"}
    meta = dict(p.get("_meta", {}))
    meta["intended"] = {k: (x + v[0] * scale, v[1] * scale) for k, v in meta.get("intended", {}).items()}
    meta["reach_errors"] = {k: v * scale for k, v in meta.get("reach_errors", {}).items()}
    meta["floor"] = 0
    out["_meta"] = meta
    return out


def _flower(c, cam, base, t, z=3.4, occlude_below=None):
    x, y = base
    bend = 2 * sin(t * 1.1)
    stem = [(x, y), (x + 3, y + 27), (x - 1 + bend, y + 56), (x + bend, y + 85)]
    if occlude_below is not None:
        while len(stem) > 1 and stem[1][1] <= occlude_below:
            stem.pop(0)
        if len(stem) > 1 and stem[0][1] < occlude_below:
            stem[0] = mix(stem[0], stem[1], (occlude_below - stem[0][1]) / (stem[1][1] - stem[0][1]))
    c.wp(cam, stem, 2.8, (103, 153, 107), z)
    c.wpoly(cam, [(x + 1, y + 32), (x + 20, y + 46), (x + 17, y + 32)], (91, 145, 94), z + .01)
    c.wpoly(cam, [(x + 1, y + 52), (x - 17, y + 64), (x - 14, y + 51)], (119, 171, 112), z + .01)
    for i in range(6):
        a = i * pi / 3 + .08
        _ell(c, cam, x + bend + 8 * cos(a), y + 85 + 8 * sin(a), 7, 8, (241, 205, 167), z + .02 + i * .001)
    c.wd(cam, x + bend, y + 85, 5, (221, 158, 65), z + .04, n=24)


def _visitor(t):
    if t < 28:
        return None, None, []
    if t < 31:
        x = mix(450, 137, ease(28, 31, t))
        local = walk(x / .72, t=t, face=-1, energy=.48, stride=123)
        # walk uses an absolute x; scaling all points gives the intended world x.
        p = _child_scaled(local)
        shoulder = p["shoulder_l"]
        held = (x - 25, 160 + 1.2 * sin(t * 4))
        # Replace arm endpoints with supported reaching poses, keeping walking feet.
        local_pose = pose(hip=(x / .72, local["hip"][1]), lean=-.16,
                          feet=[local["ankle_l"], local["ankle_r"]],
                          hands=[(held[0] / .72, held[1] / .72), (x / .72 + 26, 150)], face=-1)
        p = _child_scaled(local_pose)
        return p, (held[0], held[1] - 38), [("wrist_l", held, "flower_stem")]
    x = mix(137, 130, ease(31, 31.8, t)) if t < 34 else mix(130, 160, ease(34, 35.6, t))
    u = ease(31, 32.8, t)
    # Lift the cut end to the rim plane before carrying it across the bowl.
    # Carry at that clearance, then lower through the opening instead of its wall.
    if t < 31.5:
        held = mix((112, 160), (112, 249), ease(31, 31.5, t))
    elif t < 32.35:
        held = mix((112, 249), (45, 249), ease(31.5, 32.35, t))
    else:
        held = mix((45, 249), (45, 226), ease(32.35, 32.8, t))
    if t >= 33.15:
        held = mix((45, 226), (x - 23, 137), ease(33.15, 34.6, t))
    local = pose(hip=(0, 158 - 3 * sin(pi * ease(31.1, 33.2, t))), lean=-.08 - .08 * sin(pi * u),
                 feet=[(-24, 10), (24, 10)],
                 hands=[((held[0] - x) / .72, held[1] / .72), (24, 148)],
                 head_tilt=-.13, face=-1)
    p = _child_scaled(local, x)
    base = (45, 188) if t >= 32.8 else (held[0], held[1] - 38)
    contacts = [("wrist_l", held, "flower_stem")] if t < 33.15 else []
    return p, base, contacts


def _record(c, cam, name, p, contacts):
    c.meta.setdefault("actors", {})[name] = {
        "reach_errors": dict(p["_meta"]["reach_errors"]),
        "hip": p["hip"], "head": p["head"],
        "head_screen": cam.p(p["head"]),
        "ankles": [p["ankle_l"], p["ankle_r"]],
    }
    for joint, target, prop in contacts:
        actual = p[joint]
        c.meta.setdefault("contacts", []).append({"actor": name, "joint": joint, "prop": prop,
            "target": target, "actual": actual, "error": hypot(actual[0] - target[0], actual[1] - target[1]), "required": True})


def frame(t):
    t = clamp(float(t), 0, DURATION - 1 / FPS)
    c = Canvas()
    cam = _camera(t)
    state = _clay_state(t)
    potter, fragment, contacts, action = _potter(t, state)
    visitor, flower_base, visitor_contacts = _visitor(t)
    c.meta.update({"episode": ID, "time": t, "shot": _shot(t), "action": action,
                   "clay": dict(state), "camera": {"cx": cam.cx, "cy": cam.cy, "scale": cam.scale},
                   "contacts": [], "actors": {}})
    _workshop(c, cam, t)
    _wheel(c, cam, t)
    _clay(c, cam, t, state, fragment)
    if 8.5 <= t < 9.25:
        dust(c, cam, (25, 131), t - 8.5, amount=.55, z=.9)
    draw_actor(c, cam, potter, color=WHITE, accent=(231, 175, 95), z=2)
    # Clay-marked apron follows the torso; its seams do not replace the body.
    hip, chest = potter["hip"], potter["chest"]
    c.wpoly(cam, [(chest[0] - 9, chest[1] - 22), (chest[0] + 10, chest[1] - 22),
                 (hip[0] + 21, hip[1] - 8), (hip[0] - 17, hip[1] - 8)], (91, 125, 132), 2.16)
    c.wl(cam, (chest[0] - 8, chest[1] - 18), (hip[0] - 13, hip[1] - 4), 1.5, (163, 184, 176), 2.17)
    _record(c, cam, "potter", potter, contacts)
    if visitor is not None:
        draw_actor(c, cam, visitor, color=(230, 239, 248), accent=(153, 172, 235), z=2.6, head_radius=18)
        _record(c, cam, "visitor", visitor, visitor_contacts)
        c.meta["actors"]["visitor"]["entering"] = t < 29.3
    if flower_base is not None:
        _flower(c, cam, flower_base, t, z=3.2, occlude_below=CY + state["h"] if t >= 32.35 else None)
        c.meta["flower"] = {"base": flower_base, "placed": t >= 32.8}
    c.meta["wheel_support_y"] = CY
    c.meta["clay_base_y"] = CY
    if t >= 32.35:
        # Foreground rim occludes the inserted stem at the bowl's surface.
        _ell(c, cam, CX, CY + state["h"] - 2.7, _radius(1, state) * .97, 2.8, (209, 142, 92), 3.3)
    if t < 3.3:
        k = ease(.25, 1.0, t) * (1 - ease(2.45, 3.3, t))
        c.text("AFTER THE BREAK", 540, 325, size=37, color=mix((14, 23, 34), (223, 215, 202), k))
    if t >= 36.1:
        k = ease(36.1, 37.2, t)
        c.text("NOT WASTED.", 540, 355, size=48, color=mix((23, 27, 37), (246, 226, 186), k))
        c.text("Made into something new.", 540, 419, size=29, color=mix((23, 27, 37), (192, 202, 202), k))
    return c
