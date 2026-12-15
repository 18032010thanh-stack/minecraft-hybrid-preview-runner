"""THE WAY BACK — an original courier, kindness and delivery short.

The tram, scooter, groceries, plant, architecture and actors are authored native
geometry. Every frame is an analytic function of absolute time.
"""
from math import sin, cos, pi, hypot, floor

from .art import Canvas, Camera, mix, ease, clamp, rnd
from .rig import pose, walk, draw_actor
from .world import sky, city, ground, dust

ID = "ep04"
TITLE = "THE WAY BACK"
DURATION = 40.0
FPS = 30

SHOTS = [
    {"start": 0.0, "end": 4.0, "purpose": "A courier runs after the last tram with a small living delivery."},
    {"start": 4.0, "end": 7.0, "purpose": "A bag spills behind them. Momentum becomes a planted brake and a look back."},
    {"start": 7.0, "end": 11.1, "purpose": "The courier returns, kneels, and lifts the first rolling item."},
    {"start": 11.1, "end": 14.5, "purpose": "Two people collect the remaining objects and steady the bag together."},
    {"start": 14.5, "end": 18.0, "purpose": "The tram has gone. A brief disappointed sit leaves room for a response."},
    {"start": 18.0, "end": 22.3, "purpose": "The traveler unfolds a scooter and offers the handlebars."},
    {"start": 22.3, "end": 29.5, "purpose": "A slow sidewalk glide and accompanying walk carry them onward together."},
    {"start": 29.5, "end": 35.0, "purpose": "The plant passes through the delivery window and is placed beside an empty pot."},
    {"start": 35.0, "end": 40.0, "purpose": "Warm light opens; a grateful handshake completes the changed relationship."},
]

AUDIO = {
    "mood": "Light urgent plucked strings over city air; stop for a quiet human choice, then a gentle rolling pulse and warm piano resolution.",
    "quiet": [(15.2, 17.7), (31.3, 33.3), (36.7, 38.0)],
    "build": [(0, 4.7), (23.0, 28.0)],
    "events": [
        {"time": .45, "type": "train", "strength": .55, "pan": .45},
        {"time": 1.0, "type": "bell", "strength": .32, "pan": .55},
        {"time": 1.55, "type": "step", "strength": .28, "pan": -.3},
        {"time": 2.0, "type": "step", "strength": .3, "pan": -.3},
        {"time": 2.45, "type": "step", "strength": .32, "pan": -.25},
        {"time": 2.9, "type": "step", "strength": .34, "pan": -.2},
        {"time": 3.35, "type": "step", "strength": .35, "pan": -.15},
        {"time": 4.18, "type": "cloth", "strength": .46, "pan": -.6},
        {"time": 4.8, "type": "rolling", "strength": .35, "pan": -.2},
        {"time": 5.25, "type": "tap", "strength": .42, "pan": -.4},
        {"time": 5.34, "type": "brake", "strength": .55, "pan": .6},
        {"time": 6.15, "type": "train", "strength": .28, "pan": .9},
        {"time": 7.2, "type": "step", "strength": .24, "pan": .35},
        {"time": 7.8, "type": "step", "strength": .22, "pan": .1},
        {"time": 8.5, "type": "step", "strength": .2, "pan": -.05},
        {"time": 9.7, "type": "cloth", "strength": .2, "pan": 0},
        {"time": 11.08, "type": "tap", "strength": .18, "pan": -.3},
        {"time": 11.32, "type": "cloth", "strength": .2, "pan": 0},
        {"time": 12.65, "type": "tap", "strength": .17, "pan": -.3},
        {"time": 13.65, "type": "metal", "strength": .15, "pan": -.45},
        {"time": 16.2, "type": "wood", "strength": .18, "pan": .4},
        {"time": 18.9, "type": "metal", "strength": .25, "pan": -.2},
        {"time": 19.7, "type": "snap", "strength": .34, "pan": .1},
        {"time": 21.95, "type": "cloth", "strength": .17, "pan": .3},
        {"time": 22.55, "type": "wheel", "strength": .3, "pan": .15},
        {"time": 23.65, "type": "step", "strength": .2, "pan": 0},
        {"time": 24.45, "type": "wheel", "strength": .25, "pan": .1},
        {"time": 25.35, "type": "step", "strength": .2, "pan": 0},
        {"time": 26.4, "type": "wheel", "strength": .27, "pan": .1},
        {"time": 27.55, "type": "step", "strength": .18, "pan": .1},
        {"time": 29.15, "type": "brake", "strength": .21, "pan": -.3},
        {"time": 30.7, "type": "cloth", "strength": .17, "pan": -.1},
        {"time": 33.95, "type": "ceramic", "strength": .3, "pan": .4},
        {"time": 34.65, "type": "wood", "strength": .18, "pan": .65},
        {"time": 35.15, "type": "chime", "strength": .25, "pan": .35},
    ],
}

INK = (8, 17, 28)
COURIER = (241, 247, 251)
ELDER = (204, 218, 229)


def _ell(c, cam, x, y, rx, ry, color, z=0):
    c.ellipse(*cam.p((x, y)), rx * cam.scale, ry * cam.scale, color, z)


def _shot(t):
    return next((i for i, s in enumerate(SHOTS) if s["start"] <= t < s["end"]), 8)


def _courier_x(t):
    if t < 4:
        return -510 + 740 * clamp(t / 4) ** 1.25
    if t < 5.75:
        return 230 + 110 * (1 - (1 - clamp((t - 4) / 1.75)) ** 2)
    if t < 6.7:
        return 340
    if t < 8.7:
        return mix(340, 90, ease(6.7, 8.7, t))
    if t < 14.3:
        return 90
    if t < 15.8:
        return mix(90, 220, ease(14.3, 15.8, t))
    if t < 21.2:
        return 220
    if t < 22.3:
        return mix(220, 120, ease(21.2, 22.3, t))
    if t < 29.7:
        return _scooter_x(t) - 65
    if t < 30.5:
        return mix(935, 1030, ease(29.7, 30.5, t))
    return 1030


def _scooter_x(t):
    if t < 19.7:
        return -25.
    if t < 21.8:
        return mix(-25., 185., ease(19.7, 21.8, t))
    if t < 22.3:
        return 185.
    if t < 29:
        return 185 + 785 * (.5 - .5 * cos(pi * clamp((t - 22.3) / 6.7)))
    return mix(970, 1000, ease(29, 29.7, t))


def _scooter_geometry(t):
    x = _scooter_x(t)
    angle = 1.33 * (1 - ease(17.1, 19.7, t))
    base = (x, 27)
    grip = (x - 173 * sin(angle), 27 + 173 * cos(angle))
    return x, base, grip, angle


def _camera(t):
    if t < 4:
        return Camera(cx=_courier_x(t) + 105, cy=18, scale=mix(1.8, 1.7, ease(0, 4, t)), sy=1490)
    if t < 7:
        return Camera(cx=120, cy=15, scale=1.8, sy=1490)
    if t < 11.1:
        return Camera(cx=mix(160, 38, ease(7, 9.3, t)), cy=25, scale=mix(1.8, 2.1, ease(7, 9.3, t)), sy=1470)
    if t < 14.5:
        return Camera(cx=-3, cy=35, scale=2.1, sy=1470)
    if t < 18:
        return Camera(cx=90, cy=8, scale=1.72, sy=1475)
    if t < 22.3:
        return Camera(cx=66, cy=12, scale=1.85, sy=1490)
    if t < 29.5:
        return Camera(cx=_scooter_x(t) - 30, cy=10, scale=1.73, sy=1480)
    if t < 35:
        return Camera(cx=1130, cy=30, scale=1.95, sy=1495)
    return Camera(cx=1100, cy=14, scale=mix(1.66, 1.46, ease(35.5, 39.8, t)), sy=1480)


def _plant(c, cam, base, t, z=4.5):
    x, y = base
    c.wpoly(cam, [(x - 17, y + 27), (x + 17, y + 27), (x + 13, y), (x - 12, y)], INK, z)
    c.wpoly(cam, [(x - 14, y + 24), (x + 14, y + 24), (x + 10, y + 2), (x - 9, y + 2)], (188, 112, 75), z + .01)
    c.wl(cam, (x - 16, y + 26), (x + 16, y + 26), 4, (232, 157, 99), z + .02)
    _ell(c, cam, x, y + 27, 14, 3.2, (69, 54, 44), z + .03)
    bend = 1.6 * sin(t * 1.7)
    stem = [(x, y + 27), (x + 3, y + 44), (x + bend, y + 63), (x + 3 + bend, y + 81)]
    c.wp(cam, stem, 2.7, (90, 155, 111), z + .04)
    for i, (yy, direction) in enumerate([(42, -1), (54, 1), (66, -1), (77, 1)]):
        xx = x + bend * i / 4
        c.wpoly(cam, [(xx, y + yy), (xx + direction * 16, y + yy + 13),
                     (xx + direction * 24, y + yy + 9), (xx + direction * 16, y + yy - 1)],
                [(81, 139, 100), (130, 180, 119), (88, 152, 102), (156, 193, 123)], z + .05 + i * .001)


def _tram(c, cam, t):
    if t > 12:
        return
    center = -90 + 160 * t + 6.6 * t * t
    rear, front = center - 280, center + 280
    c.wpoly(cam, [(rear, 64), (front - 15, 64), (front + 12, 90), (front, 270),
                 (rear + 30, 280), (rear, 255)], INK, -3.6)
    c.wpoly(cam, [(rear + 5, 78), (front - 15, 78), (front + 4, 94), (front - 9, 256),
                 (rear + 31, 269), (rear + 7, 249)], (60, 98, 113), -3.59)
    c.wr(cam, rear + 7, 90, 548, 24, (191, 156, 107), -3.56)
    for i in range(7):
        xx = rear + 26 + i * 74
        c.wr(cam, xx, 154, 56, 87, (10, 28, 42), -3.55)
        c.wr(cam, xx + 4, 159, 48, 77, (173, 165, 126), -3.54)
        c.wpoly(cam, [(xx + 7, 159), (xx + 27, 236), (xx + 42, 236), (xx + 20, 159)], (143, 151, 134), -3.53)
        if i in (1, 4):
            c.wd(cam, xx + 31, 200, 10, (65, 83, 86), -3.52)
            c.wr(cam, xx + 23, 159, 16, 30, (65, 83, 86), -3.52)
    # Closed folding doors, wheelsets and overhead collector.
    c.wr(cam, rear + 18, 82, 56, 160, (45, 70, 83), -3.5)
    c.wl(cam, (rear + 46, 84), (rear + 46, 240), 2, (125, 151, 151), -3.49)
    c.wr(cam, rear + 25, 160, 15, 66, (191, 178, 131), -3.48)
    c.wr(cam, rear + 51, 160, 15, 66, (191, 178, 131), -3.48)
    for xx in (rear + 104, rear + 440):
        c.wd(cam, xx, 65, 22, (11, 24, 34), -3.47)
        c.wd(cam, xx, 65, 12, (91, 113, 118), -3.46)
    c.wp(cam, [(center - 10, 279), (center + 28, 324), (center - 14, 345)], 3, (44, 64, 75), -3.45)
    c.wl(cam, (center - 36, 345), (center + 16, 345), 4, (86, 110, 122), -3.44)
    c.wd(cam, rear + 3, 121, 5, (231, 91, 73), -3.42)
    c.wd(cam, front - 1, 129, 6, (255, 225, 154), -3.42)


def _street(c, cam, t):
    warm = .08 + .27 * ease(22.3, 30, t) + .2 * ease(34, 36, t)
    sky(c, t, sun=warm, camera_x=cam.cx)
    city(c, cam, t, base=1055, density=.85)
    # Receding street wall, tram rail corridor and overhead supply line.
    c.wr(cam, -1800, 40, 3900, 68, (28, 45, 60), -4.0)
    for yy in (48, 63):
        c.wl(cam, (-1800, yy), (2100, yy), 3.3, (102, 131, 145), -3.91)
    for xx in range(-1600, 2000, 260):
        c.wl(cam, (xx, 105), (xx, 540), 5, (21, 39, 56), -3.95)
        c.wl(cam, (xx, 540), (xx + 78, 346), 2, (46, 67, 83), -3.94)
    c.wl(cam, (-1800, 346), (2100, 346), 2, (62, 86, 102), -3.93)
    _tram(c, cam, t)
    ground(c, cam, t, left=-1800, right=2300, theme="stone", depth=440)
    # Pavement edge, drain plates and discrete damp reflections.
    for xx in range(-1500, 2300, 180):
        c.wr(cam, xx, -46, 47, 15, (24, 41, 55), -1.32)
        for j in range(4):
            c.wl(cam, (xx + 8 + j * 9, -44), (xx + 8 + j * 9, -33), 1, (76, 103, 118), -1.31)
    for xx in (-210, 460, 790, 1490):
        c.wl(cam, (xx, 0), (xx, 440), 7, (21, 36, 49), -1.15)
        c.wp(cam, [(xx, 440), (xx + 11, 464), (xx + 61, 464)], 6, (34, 51, 64), -1.14)
        c.wpoly(cam, [(xx + 42, 446), (xx + 75, 446), (xx + 70, 466), (xx + 48, 466)], (25, 38, 48), -1.13)
        c.wl(cam, (xx + 42, 444), (xx + 75, 444), 4, (239, 198, 127), -1.12)
        # Small pools sit on the floor plane, beneath all actors.
        _ell(c, cam, xx + 54, -3, 63, 3.6, mix((70, 95, 112), (131, 115, 92), warm), -1.1)
    # Stop marker and clock are fixed landmarks during the decision.
    c.wl(cam, (145, 0), (145, 373), 6, (30, 52, 65), -.9)
    c.wr(cam, 111, 335, 68, 44, (113, 138, 144), -.89)
    c.wr(cam, 116, 340, 58, 34, (24, 52, 67), -.88)
    tx, ty = cam.p((145, 348))
    c.text("TRAM", tx, ty, size=max(17, 12 * cam.scale), color=(205, 225, 225), z=-.8)
    c.wd(cam, 145, 298, 22, INK, -.88)
    c.wd(cam, 145, 298, 18, (177, 190, 187), -.87)
    c.wl(cam, (145, 298), (145, 309), 1.8, (37, 54, 63), -.86)
    c.wl(cam, (145, 298), (157, 291), 1.8, (37, 54, 63), -.86)
    # One functional bench supports the actual sitting beat.
    for xx in (157, 276):
        c.wl(cam, (xx, 4), (xx, 104), 7, (25, 43, 54), -.7)
    for yy in (101, 132, 154):
        c.wr(cam, 145, yy, 150, 14, (91, 89, 75), -.68)
        c.wl(cam, (147, yy + 13), (292, yy + 13), 1.2, (144, 126, 91), -.67)
    c.wr(cam, 141, 91, 160, 12, (128, 108, 75), -.64)
    _delivery_architecture(c, cam, t, foreground=False)


def _delivery_architecture(c, cam, t, foreground=False):
    warm = ease(34.65, 35.55, t)
    if foreground:
        c.wr(cam, 1095, 0, 365, 181, (40, 62, 73), 5.0)
        for row in range(4):
            for col in range(5):
                xx = 1096 + col * 73 - (32 if row % 2 else 0)
                if xx >= 1095:
                    c.wl(cam, (xx, row * 42 + 2), (min(xx + 67, 1456), row * 42 + 2), 1.2, (22, 43, 57), 5.01)
        c.wr(cam, 1080, 179, 390, 17, (124, 105, 80), 5.03)
        c.wl(cam, (1082, 195), (1468, 195), 2.5, mix((170, 153, 122), (247, 199, 128), warm), 5.04)
        return
    c.wr(cam, 1095, 0, 365, 610, (36, 57, 69), -.55)
    c.wr(cam, 1110, 194, 335, 340, (16, 31, 44), -.54)
    c.wr(cam, 1125, 199, 305, 320, mix((35, 55, 62), (159, 117, 70), warm), -.53)
    # Interior shelves become clearer when the warm blind lifts.
    for yy in (276, 403):
        c.wr(cam, 1138, yy, 278, 9, mix((54, 67, 65), (112, 80, 47), warm), -.52)
    for i in range(5):
        xx = 1152 + 52 * i
        c.wr(cam, xx, 412, 23, 39 + (i % 2) * 17, mix((55, 73, 71), (176, 142, 84), warm), -.51)
    c.wr(cam, 1109, 522, 336, 15, (106, 92, 73), -.50)
    for xx in (1109, 1432):
        c.wr(cam, xx, 194, 13, 343, (101, 90, 75), -.49)
    # The lowered blind is actually raised by the recipient's cord pull.
    bottom = mix(395, 516, warm)
    c.wr(cam, 1124, bottom, 307, 518 - bottom, mix((42, 66, 76), (95, 90, 74), warm), -.48)
    for yy in range(402, 517, 13):
        if yy > bottom:
            c.wl(cam, (1125, yy), (1430, yy), .8, (23, 44, 59), -.47)
    cord_y = _cord_y(t)
    c.wl(cam, (1320, 520), (1320, cord_y), 1.5, (180, 169, 138), -.45)
    c.wd(cam, 1320, cord_y, 4, (190, 172, 132), -.44)
    # An empty pot is deliberately visible next to the eventual delivery.
    _empty_pot(c, cam, (1295, 196), z=1.0)
    sx, sy = cam.p((1277, 571))
    c.text("WINDOW GARDEN", sx, sy, size=max(20, 16 * cam.scale), color=(181, 193, 186), z=-.4)
    c.wpoly(cam, [(1074, 555), (1477, 555), (1434, 596), (1119, 596)], (69, 94, 105), -.39)
    for j in range(8):
        xx = 1080 + 49 * j
        c.wpoly(cam, [(xx, 555), (xx + 24, 555), (xx + 43, 594), (xx + 20, 594)], (109, 121, 118), -.38)


def _empty_pot(c, cam, base, z=1):
    x, y = base
    c.wpoly(cam, [(x - 27, y + 43), (x + 27, y + 43), (x + 21, y), (x - 20, y)], INK, z)
    c.wpoly(cam, [(x - 23, y + 39), (x + 23, y + 39), (x + 18, y + 3), (x - 17, y + 3)], (125, 97, 76), z + .01)
    _ell(c, cam, x, y + 42, 26, 6.5, (165, 130, 91), z + .02)
    _ell(c, cam, x, y + 43, 20, 3.5, (43, 45, 41), z + .03)


def _bag_base(t, elder):
    if t < 4.15:
        return (-45, 94)
    if t < 5.3:
        return (-45, mix(94, 8, ease(4.15, 5.3, t)))
    if t < 13.8:
        return (-45, 8)
    if t < 15.2:
        return (-45, mix(8, 94, ease(13.8, 14.6, t)))
    k = ease(15.2, 16.4, t)
    hip = elder["hip"]
    return mix((-45, 94), (hip[0] + 29, hip[1] - 48), k)


def _bag(c, cam, base, open_top=False, z=3.1):
    x, y = base
    c.wpoly(cam, [(x - 26, y), (x + 28, y), (x + 31, y + 41), (x + 20, y + 45),
                 (x - 22, y + 45), (x - 29, y + 36)], INK, z)
    c.wpoly(cam, [(x - 23, y + 3), (x + 25, y + 3), (x + 27, y + 38),
                 (x + 18, y + 41), (x - 19, y + 41), (x - 25, y + 34)], (152, 120, 78), z + .01)
    c.wp(cam, [(x - 16, y + 40), (x - 13, y + 49), (x + 13, y + 49), (x + 17, y + 40)], 3.5, (210, 175, 117), z + .02)
    if open_top:
        _ell(c, cam, x, y + 41, 24, 5.5, (65, 57, 46), z + .025)
    c.wl(cam, (x - 15, y + 8), (x - 15, y + 34), 1.1, (194, 155, 100), z + .03)


def _courier_bag(c, cam, p, t):
    h, chest = p["hip"], p["chest"]
    base = (h[0] - 25, h[1] - 4)
    c.wp(cam, [(chest[0] + 11, chest[1] - 8), (base[0] - 17, base[1] + 12)], 7, INK, 3.20)
    c.wp(cam, [(chest[0] + 11, chest[1] - 8), (base[0] - 17, base[1] + 12)], 4, (73, 136, 155), 3.21)
    c.wpoly(cam, [(base[0] - 24, base[1] - 17), (base[0] + 21, base[1] - 17),
                 (base[0] + 24, base[1] + 22), (base[0] - 23, base[1] + 24)], INK, 3.22)
    c.wpoly(cam, [(base[0] - 21, base[1] - 14), (base[0] + 18, base[1] - 14),
                 (base[0] + 20, base[1] + 19), (base[0] - 20, base[1] + 21)], (61, 117, 135), 3.23)
    c.wl(cam, (base[0] - 19, base[1] + 9), (base[0] + 18, base[1] + 9), 2, (144, 191, 193), 3.24)
    return (h[0] - 25, h[1] + 11)


def _scooter(c, cam, t):
    x, base, grip, angle = _scooter_geometry(t)
    for xx in (x - 140, x + 10):
        c.wd(cam, xx, 12, 13, INK, .9)
        c.wd(cam, xx, 12, 9.3, (113, 139, 148), .91)
        a = x / 12
        for j in range(3):
            aa = a + j * pi / 3
            c.wl(cam, (xx - 7 * cos(aa), 12 - 7 * sin(aa)), (xx + 7 * cos(aa), 12 + 7 * sin(aa)), 1, (46, 77, 92), .92)
    c.wp(cam, [(x - 151, 26), (x - 126, 29), (x - 9, 29), (x + 8, 20)], 8, INK, .94)
    c.wp(cam, [(x - 148, 27), (x - 126, 30), (x - 9, 30), (x + 8, 22)], 4.5, (130, 170, 175), .95)
    c.wl(cam, base, grip, 8, INK, 1.0)
    c.wl(cam, base, grip, 4.6, (124, 174, 182), 1.01)
    c.wl(cam, (grip[0] - 22, grip[1]), (grip[0] + 22, grip[1]), 9, INK, 1.02)
    c.wl(cam, (grip[0] - 20, grip[1]), (grip[0] + 20, grip[1]), 4.7, (151, 192, 191), 1.03)
    c.wd(cam, *base, 8, (181, 138, 76), 1.04)
    return grip


def _courier(t):
    x = _courier_x(t)
    con = []
    if t < 4:
        p = walk(x, t=t, face=1, energy=1.07, stride=145)
        action = "chase_departing_tram"
    elif t < 5.75:
        k = ease(4, 5.75, t)
        feet = [mix((205, 10), (278, 10), ease(4, 5.3, t)), mix((262, 10), (353, 10), ease(4, 5.3, t))]
        p = pose(hip=(x, mix(158, 149, k)), lean=mix(.25, -.32, k), feet=feet,
                 hands=[(x - 29, 176), (x - 44, 219)], head_tilt=-.15 * k, face=1)
        action = "brake_and_look_back"
    elif t < 6.7:
        p = pose(hip=(x, 150), lean=-.19, feet=[(308, 10), (357, 10)],
                 hands=[(x - 35, 183), (x + 27, 163)], head_tilt=-.2, face=-1)
        action = "choose_to_return"
    elif t < 8.7:
        p = walk(x, t=t, face=-1, energy=.72, stride=138)
        action = "return_to_traveler"
    elif t < 9.7:
        k = ease(8.7, 9.7, t)
        p = pose(hip=(90, mix(156, 76, k)), lean=mix(-.20, -.60, k),
                 feet=[mix((62, 10), (50, 10), k), mix((115, 10), (125, 10), k)],
                 hands=[mix((120, 166), (122, 48), k), mix((80, 172), (88, 19), k)], head_tilt=-.12, face=-1)
        action = "kneel_and_reach"
    elif t < 13.8:
        if t < 11.1:
            u = ease(9.7, 11.1, t)
            hand = mix((88, 19), (-45, 58), u)
            hand = (hand[0], hand[1] + 54 * sin(pi * u))
            prop = "apple"
        elif t < 11.3:
            hand = mix((-45, 58), (36, 20), ease(11.1, 11.3, t))
            prop = None
        elif t < 12.7:
            u = ease(11.3, 12.7, t)
            hand = mix((36, 20), (-45, 58), u)
            hand = (hand[0], hand[1] + 52 * sin(pi * u))
            prop = "notebook"
        else:
            hand = (-25, 56)
            prop = "bag_handle"
        left = (122, 48) if t < 12.7 else (-61, 56)
        p = pose(hip=(90, 76), lean=-.60, feet=[(50, 10), (125, 10)],
                 hands=[left, hand], head_tilt=-.12, face=-1)
        if prop:
            con.append(("wrist_r", hand, prop))
        if t >= 12.7:
            con.append(("wrist_l", left, "bag_handle"))
        action = "gather_and_return_items" if t < 12.7 else "steady_the_bag"
    elif t < 14.3:
        k = ease(13.8, 14.3, t)
        p = pose(hip=(90, mix(76, 153, k)), lean=mix(-.6, -.12, k), feet=[(50, 10), (125, 10)],
                 hands=[mix((-61, 56), (65, 151), k), mix((-25, 56), (119, 154), k)], head_tilt=-.06, face=1)
        action = "stand_after_helping"
    elif t < 15.8:
        p = walk(x, t=t, face=1, energy=.46, stride=128)
        action = "notice_the_empty_stop"
    elif t < 21.2:
        k = ease(15.8, 16.45, t)
        p = pose(hip=(220, mix(154, 111, k)), lean=mix(.12, .04, k),
                 feet=[(185, 10), (258, 10)], hands=[(195, 139), (244, 139)],
                 head_tilt=.2 * (1 - ease(18.3, 20.6, t)), face=1)
        action = "disappointed_sit" if t < 18.3 else "notice_the_offer"
    elif t < 22.3:
        k = ease(21.2, 22.3, t)
        grip = _scooter_geometry(t)[2]
        targets = [(grip[0] - 12, grip[1]), (grip[0] + 12, grip[1])]
        p = pose(hip=(x, mix(111, 159, k)), lean=mix(.04, .25, k),
                 feet=[mix((185, 10), (100, 40), k), mix((258, 10), (145, 10), k)],
                 hands=[mix((195, 139), targets[0], k), mix((244, 139), targets[1], k)], head_tilt=.04, face=1)
        if t >= 22.28:
            con = [("wrist_l", targets[0], "scooter_grip"), ("wrist_r", targets[1], "scooter_grip")]
        action = "accept_and_step_on"
    elif t < 29.7:
        sx, _, grip, _ = _scooter_geometry(t)
        q = max(0, (sx - 185) / 150)
        cycle, f = floor(q), q - floor(q)
        if f <= .55:
            push = (185 + cycle * 150 - 40, 10)
        else:
            u = (f - .55) / .45
            push = (sx + mix(-122.5, -40, ease(0, 1, u)), 10 + 38 * sin(pi * u))
        if t >= 29:
            push = mix(push, (sx - 27, 10), ease(29, 29.7, t))
        feet = [(sx - 85, 40), push]
        hands = [(grip[0] - 12, grip[1]), (grip[0] + 12, grip[1])]
        # Rise over the supporting deck leg as the pushing foot recovers.
        # This transfers weight visibly and keeps both knees behind the stem.
        recovery = max(0., (f - .55) / .45)
        hip_y = 159 + 2.5 * sin(pi * f) + 30 * sin(pi * recovery)
        hip_y = mix(hip_y, 160, ease(29, 29.7, t))
        p = pose(hip=(sx - 65, hip_y), lean=.25, feet=feet, hands=hands, head_tilt=.04, face=1)
        p["_meta"]["floor"] = 0  # Shadow belongs to the pavement even when both feet are above it.
        con = [("wrist_l", hands[0], "scooter_grip"), ("wrist_r", hands[1], "scooter_grip"),
               ("ankle_l", feet[0], "scooter_deck")]
        if f <= .55:
            con.append(("ankle_r", feet[1], "pavement_push" if t < 29 else "pavement_brake"))
        action = "sidewalk_push_and_glide" if t < 29 else "gentle_scooter_stop"
    elif t < 30.5:
        p = walk(x, t=t, face=1, energy=.42, stride=125)
        action = "approach_delivery_window"
    elif t < 32.6:
        base = _delivery_plant(t)
        hands = [(base[0] - 16, base[1] + 18), (base[0], base[1] + 6)]
        p = pose(hip=(1030, 160), lean=.10, feet=[(1005, 10), (1054, 10)],
                 hands=hands, head_tilt=.08, face=1)
        con = [("wrist_l", hands[0], "plant_pot"), ("wrist_r", hands[1], "plant_pot")]
        action = "lift_and_offer_plant"
    elif t < 35.4:
        k = ease(32.6, 33.4, t)
        p = pose(hip=(1030, 160), lean=.10, feet=[(1005, 10), (1054, 10)],
                 hands=[mix((1121, 229), (1000, 169), k), mix((1137, 217), (1060, 170), k)], head_tilt=.08, face=1)
        action = "see_the_delivery_take_root"
    else:
        reach = ease(35.4, 36.3, t) * (1 - ease(37.6, 38.5, t))
        point = (1000, 205 + 2.4 * sin((t - 36.3) * 4) * (1 if 36.3 <= t < 37.6 else 0))
        hand = mix((1000, 169), point, reach)
        p = pose(hip=(1030, 158), lean=-.12 + .19 * ease(38, 39.3, t), feet=[(1005, 10), (1054, 10)],
                 hands=[hand, (1060, 167)], head_tilt=-.10 + .18 * ease(38, 39.3, t), face=-1 if t < 38 else 1)
        if 36.3 <= t < 37.6:
            con = [("wrist_l", point, "traveler_hand")]
        action = "thank_the_traveler" if t < 38 else "share_the_warm_window"
    return p, con, action


def _elder(t):
    con = []
    if t < 4.15:
        p = pose(hip=(-100, 148), lean=.12, feet=[(-130, 10), (-73, 10)],
                 hands=[(-146, 144), (-45, 143)], head_tilt=.06, face=1)
        con = [("wrist_r", (-45, 143), "bag_handle")]
    elif t < 6:
        k = ease(4.15, 5.5, t)
        p = pose(hip=(-100, mix(148, 130, k)), lean=mix(.12, .24, k), feet=[(-130, 10), (-73, 10)],
                 hands=[(-145, 145), mix((-45, 143), (-20, 192), k)], head_tilt=.15, face=1)
    elif t < 8:
        k = ease(6, 8, t)
        p = pose(hip=(-100, mix(130, 95, k)), lean=mix(.24, .55, k), feet=[(-132, 10), (-70, 10)],
                 hands=[mix((-145, 145), (-140, 92), k), mix((-20, 192), (-45, 57), k)], head_tilt=.12, face=1)
    elif t < 12.5:
        p = pose(hip=(-100, 95), lean=.55, feet=[(-132, 10), (-70, 10)],
                 hands=[(-140, 92), (-45, 57)], head_tilt=.16, face=1)
        con = [("wrist_r", (-45, 57), "bag_handle")]
    elif t < 13.8:
        low = sin(pi * ease(12.5, 13.8, t))
        if t < 13.1:
            right = mix((-45, 57), (-20, 12), ease(12.5, 13.1, t))
        else:
            u = ease(13.1, 13.7, t)
            right = mix((-20, 12), (-45, 58), u)
            right = (right[0], right[1] + 20 * sin(pi * u))
        p = pose(hip=(-100, 95 - 20 * low), lean=.55, feet=[(-132, 10), (-70, 10)],
                 hands=[(-45, 54), right], head_tilt=.12, face=1)
        con = [("wrist_l", (-45, 54), "bag_handle")]
        if 13.1 <= t < 13.7:
            con.append(("wrist_r", right, "coin"))
    elif t < 16.4:
        k = ease(13.8, 14.6, t)
        h = mix(95, 148, k)
        hand = (-45, 57 + 86 * k)
        p = pose(hip=(-100, h), lean=mix(.55, .12, k), feet=[(-132, 10), (-70, 10)],
                 hands=[(-143, 142), hand], head_tilt=.07, face=1)
        if t < 15.2:
            con = [("wrist_r", hand, "bag_handle")]
    elif t < 17.1:
        k = ease(16.4, 17.1, t)
        grip = _scooter_geometry(t)[2]
        mid = mix((-25, 27), grip, .70)
        p = pose(hip=mix((-100, 148), (-130, 100), k), lean=mix(.12, -.15, k),
                 feet=[(-162, 10), (-82, 10)], hands=[mix((-143, 142), mid, k), mix((-45, 143), grip, k)], head_tilt=-.12, face=1)
    elif t < 19.7:
        k = ease(17.1, 19.7, t)
        _, base, grip, _ = _scooter_geometry(t)
        mid = mix(base, grip, .70)
        p = pose(hip=mix((-130, 100), (-95, 148), k), lean=mix(-.15, .12, k),
                 feet=[(-162, 10), (-65, 10)], hands=[mid, grip], head_tilt=.05, face=1)
        con = [("wrist_l", mid, "folding_stem"), ("wrist_r", grip, "scooter_grip")]
    elif t < 21.8:
        k = ease(19.7, 21.8, t)
        x = mix(-95, 68, k)
        sx, base, grip, _ = _scooter_geometry(t)
        gait = walk(x, t=t, face=1, energy=.35, stride=120)
        p = pose(hip=(x, 148 + 1.2 * sin(t * 3)), lean=.18, feet=[gait["ankle_l"], gait["ankle_r"]],
                 hands=[(sx, 145), (grip[0] - 12, grip[1])], head_tilt=.04, face=1)
        con = [("wrist_l", (sx, 145), "scooter_stem"), ("wrist_r", (grip[0] - 12, grip[1]), "scooter_grip")]
    elif t < 22.3:
        k = ease(21.8, 22.3, t)
        p = pose(hip=(68, 148), lean=.14, feet=[(38, 10), (97, 10)],
                 hands=[mix((185, 145), (46, 155), k), mix((173, 200), (99, 158), k)], head_tilt=.05, face=1)
    elif t < 29.7:
        x = _scooter_x(t) - mix(117, 215, ease(22.3, 24.4, t))
        p = walk(x, t=t, face=1, energy=.53, stride=125)
    elif t < 34.5:
        x = mix(785, 925, ease(29.7, 34.5, t))
        p = walk(x, t=t, face=1, energy=.40, stride=123)
    else:
        reach = ease(35.4, 36.3, t) * (1 - ease(37.6, 38.5, t))
        point = (1000, 205 + 2.4 * sin((t - 36.3) * 4) * (1 if 36.3 <= t < 37.6 else 0))
        p = pose(hip=(925, 151), lean=.11, feet=[(897, 10), (952, 10)],
                 hands=[(901, 154), mix((954, 157), point, reach)], head_tilt=.06, face=1)
        if 36.3 <= t < 37.6:
            con = [("wrist_r", point, "courier_hand")]
    return p, con


def _delivery_plant(t):
    if t < 31.8:
        return mix((1005, 171), (1137, 211), ease(30.5, 31.8, t))
    if t < 32.6:
        return (1137, 211)
    return mix((1137, 211), (1220, 196), ease(32.6, 34, t))


def _cord_y(t):
    return 362 - 42 * ease(34.65, 35.35, t)


def _recipient(t):
    if t < 29.5:
        return None, []
    con = []
    left, right = (1175, 195), (1260, 195)
    if 31.2 <= t < 31.8:
        left = mix(left, (1153, 229), ease(31.2, 31.8, t))
    elif 31.8 <= t < 34:
        plant = _delivery_plant(t)
        left = (plant[0] + 16, plant[1] + 18)
        con = [("wrist_l", left, "plant_pot")]
    elif 34 <= t < 35.7:
        left = mix((1236, 214), (1195, 215), ease(34, 34.6, t))
        right = mix((1260, 195), (1320, _cord_y(t)), ease(34, 34.65, t))
        if t >= 34.65:
            con = [("wrist_r", (1320, _cord_y(t)), "blind_cord")]
    elif t >= 35.7:
        right = mix((1320, _cord_y(t)), (1261, 239), ease(35.7, 36.6, t))
        left = (1195, 215)
    p = pose(hip=(1220, 198), lean=-.05, feet=[(1190, 72), (1250, 72)],
             hands=[left, right], head_tilt=-.07, face=-1)
    return p, con


def _item_ground(t, release, target, height=123):
    u = clamp((t - release) / 1.12)
    x = mix(-45, target[0] - 15, ease(0, 1, u))
    y = mix(height, target[1], u) + 28 * sin(pi * u)
    if u >= 1:
        v = clamp((t - release - 1.12) / .75)
        x = mix(target[0] - 15, target[0], ease(0, 1, v))
        y = target[1] + 11 * sin(pi * v) * (1 - v)
    return x, y


def _items(c, cam, t, courier, elder):
    out = {}
    if 4.18 <= t < 11.1:
        apple = _item_ground(t, 4.18, (88, 13)) if t < 9.7 else (courier["wrist_r"][0], courier["wrist_r"][1] - 6)
        x, y = apple
        c.wd(cam, x, y, 11.5, INK, 4.0)
        c.wd(cam, x, y, 9.7, (192, 91, 71), 4.01)
        c.wd(cam, x - 3, y + 3, 2.5, (233, 153, 112), 4.02)
        c.wl(cam, (x, y + 9), (x + 2, y + 16), 2, (91, 74, 48), 4.03)
        out["apple"] = apple
    if 4.3 <= t < 12.7:
        book = _item_ground(t, 4.3, (36, 12), height=135) if t < 11.3 else (courier["wrist_r"][0], courier["wrist_r"][1] - 8)
        x, y = book
        angle = (1 - ease(4.3, 6.0, t)) * (t - 4.3) * 7
        pts = []
        for a, b in [(-18, -7), (18, -7), (18, 7), (-18, 7)]:
            pts.append((x + a * cos(angle) - b * sin(angle), y + a * sin(angle) + b * cos(angle)))
        c.wpoly(cam, pts, INK, 4.04)
        c.wpoly(cam, [(x + (a - x) * .91, y + (b - y) * .8) for a, b in pts], (117, 159, 148), 4.05)
        c.wl(cam, pts[0], pts[1], 2, (221, 212, 174), 4.06)
        out["notebook"] = book
    if 4.42 <= t < 13.7:
        coin = _item_ground(t, 4.42, (-20, 7), height=118) if t < 13.1 else (elder["wrist_r"][0], elder["wrist_r"][1] - 5)
        x, y = coin
        c.wd(cam, x, y, 6.5, (83, 68, 47), 4.07)
        c.wd(cam, x, y, 4.7, (225, 182, 88), 4.08)
        out["coin"] = coin
    return out


def _record(c, cam, name, p, contacts, entering=False):
    c.meta.setdefault("actors", {})[name] = {"reach_errors": dict(p["_meta"]["reach_errors"]),
        "hip": p["hip"], "head": p["head"], "head_screen": cam.p(p["head"]),
        "ankles": [p["ankle_l"], p["ankle_r"]], "entering": bool(entering)}
    for joint, target, prop in contacts:
        actual = p[joint]
        c.meta.setdefault("contacts", []).append({"actor": name, "joint": joint, "prop": prop,
            "target": target, "actual": actual, "error": hypot(actual[0] - target[0], actual[1] - target[1]), "required": True})


def frame(t):
    t = clamp(float(t), 0, DURATION - 1 / FPS)
    c, cam = Canvas(), _camera(t)
    courier, courier_contacts, action = _courier(t)
    elder, elder_contacts = _elder(t)
    recipient, recipient_contacts = _recipient(t)
    c.meta.update({"episode": ID, "time": t, "shot": _shot(t), "action": action,
                   "contacts": [], "actors": {}, "camera": {"cx": cam.cx, "cy": cam.cy, "scale": cam.scale},
                   "tram_departed": t >= 12, "scooter_x": _scooter_x(t)})
    _street(c, cam, t)
    grip = _scooter(c, cam, t)
    draw_actor(c, cam, elder, color=ELDER, accent=(221, 175, 99), z=1.7)
    # A restrained scarf and silver hair distinguish the traveler without facial detail.
    neck = elder["neck"]
    c.wl(cam, (neck[0] - 8, neck[1] - 7), (neck[0] + 9, neck[1] - 7), 10, (142, 128, 165), 2.05)
    c.wp(cam, [(neck[0] + 5, neck[1] - 9), (neck[0] + 11, neck[1] - 37), (neck[0] + 19, neck[1] - 50)], 7,
         (123, 112, 149), 2.051)
    hx, hy = elder["head"]
    c.wp(cam, [(hx - 19, hy + 12), (hx - 11, hy + 22), (hx + 1, hy + 25), (hx + 12, hy + 20)], 4, (237, 239, 229), 2.06)
    bag_base = _bag_base(t, elder)
    _bag(c, cam, bag_base, open_top=5.1 <= t < 14.3, z=2.1)
    if t >= 15.2:
        chest = elder["chest"]
        c.wp(cam, [(chest[0] - 10, chest[1] - 9), (bag_base[0] + 18, bag_base[1] + 36)], 4,
             (191, 157, 104), 2.14)
    draw_actor(c, cam, courier, color=COURIER, accent=(84, 198, 210), z=2.4)
    carried_plant = _courier_bag(c, cam, courier, t)
    if recipient is not None:
        draw_actor(c, cam, recipient, color=(230, 239, 229), accent=(155, 193, 119), z=2.1)
        _record(c, cam, "recipient", recipient, recipient_contacts)
    # Wall masks only the recipient's lower body; arms and actual sill contacts stay visible.
    _delivery_architecture(c, cam, t, foreground=True)
    objects = _items(c, cam, t, courier, elder)
    if t < 30.5:
        _plant(c, cam, carried_plant, t, z=3.3)
        objects["delivery_plant"] = carried_plant
    else:
        delivered_plant = _delivery_plant(t)
        _plant(c, cam, delivered_plant, t, z=5.3)
        objects["delivery_plant"] = delivered_plant
    if 5.25 <= t < 6.0:
        dust(c, cam, (353, 8), t - 5.25, amount=.65, z=3.0)
    _record(c, cam, "courier", courier, courier_contacts)
    _record(c, cam, "traveler", elder, elder_contacts,
            entering=(t < 4 or 29.5 <= t < 33.0))
    c.meta["objects"] = objects
    c.meta["bag_base"] = bag_base
    c.meta["scooter_grip"] = grip
    c.meta["plant_delivered"] = t >= 34
    c.meta["blind_open"] = ease(34.65, 35.55, t)
    c.meta["blind_cord"] = (1320, _cord_y(t))
    if t >= 37.3:
        k = ease(37.3, 38.4, t)
        c.text("THE WAY BACK.", 540, 332, size=48, color=mix((19, 31, 48), (241, 227, 192), k))
        c.text("Kindness keeps moving.", 540, 395, size=29, color=mix((19, 31, 48), (198, 210, 208), k))
    return c
