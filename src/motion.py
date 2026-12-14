"""Deterministic 2D motion for the supplied 365-days pull-up reference.

No renderer or assets are created by this module.  All coordinates are float
pixels in a 1080 x 1920 canvas, origin top-left.  Suffixes _l/_r mean SCREEN
left/right, never an assertion about anatomical side.

Public interface: evaluate(t_seconds) -> JSON-compatible scene dictionary.
Fractional times are supported for shutter samples.  evaluate_frame(n) samples
the 0-based output frame n.  Output coverage is exactly 0..2998 at 60 FPS.

Observed counter anchors are exact; intervening increment/pose timings are a
documented reconstruction, not a claim to recover the author's project.
"""

from __future__ import annotations

from bisect import bisect_right
from math import cos, exp, hypot, isfinite, pi, sin

FPS = 60
N_FRAMES = 2999
DURATION = N_FRAMES / FPS
WIDTH, HEIGHT = 1080, 1920
BAR_Y = 830.0
GROUND_Y = 1570.0
HEAD_RADIUS = 35.5
LINE_WIDTH = 22.0
UPPER_ARM = 77.0
LOWER_ARM = 78.0
CENTRES = {"motivation": 180.0, "discipline": 540.0, "obsession": 900.0}

# (source seconds, day, motivation, discipline, obsession), inspected anchors.
COUNTER_ANCHORS = (
    (.2, 1, 0, 0, 0), (.5, 1, 1, 1, 1), (1., 1, 2, 2, 5),
    (4., 1, 7, 7, 20), (5., 1, 8, 9, 23), (8., 1, 8, 12, 28),
    (9.8, 1, 8, 12, 28), (14.4, 1, 8, 14, 37),
    (16.3, 30, 8, 1346, 5690), (17., 30, 8, 1348, 5694),
    (18., 30, 8, 1350, 5699), (20., 30, 8, 1350, 5704),
    (23.1, 30, 8, 1352, 5711), (25.2, 100, 8, 4235, 18487),
    (26.5, 100, 8, 4237, 18490),
    (27., 100, 8, 4237, 18491), (30., 100, 8, 4240, 18501),
    (34.9, 100, 8, 4242, 18511), (35., 100, 8, 4242, 18512),
    (36.7, 365, 8, 16452, 66341), (38., 365, 8, 16453, 66344),
    (39., 365, 8, 16454, 66345), (40., 365, 8, 16455, 66346),
    (43., 365, 8, 16456, 66351), (45., 365, 8, 16458, 66353),
    (49., 365, 8, 16458, 66358), (2998 / 60, 365, 8, 16458, 66359),
)

# Each increment is discrete.  Deliberate rests contain no increment events.
COUNTER_BASES = {
    1: (0, 0, 0), 30: (8, 1346, 5690),
    100: (8, 4235, 18487), 365: (8, 16452, 66341),
}
COUNTER_EVENTS = {
    1: {
        "motivation": (.43, .80, 1.16, 1.52, 2.08, 2.75, 3.40, 4.48),
        "discipline": (.43, .90, 1.38, 1.85, 2.40, 2.95, 3.50,
                       4.35, 4.82, 5.85, 6.85, 7.85, 11.72, 12.62),
        "obsession": (.45, .59, .74, .89, .99, 1.15, 1.30, 1.467,
                      1.633, 1.817, 2.017, 2.20, 2.40, 2.60, 2.783,
                      2.983, 3.167, 3.367, 3.567, 3.767, 4.20, 4.57,
                      4.93, 5.55, 6.10, 6.65, 7.20, 7.72, 10.90,
                      11.35, 11.80, 12.25, 12.70, 13.15, 13.60, 14.05, 14.40),
    },
    30: {
        "motivation": (),
        "discipline": (16.50, 16.95, 17.40, 17.86, 20.78, 21.68),
        "obsession": (16.45, 16.62, 16.79, 16.97, 17.15, 17.32,
                      17.49, 17.66, 17.85, 18.23, 18.65, 19.07, 19.49,
                      19.91, 20.32, 20.75, 21.18, 21.61, 22.04, 22.47, 22.90),
    },
    100: {
        "motivation": (),
        "discipline": (25.95, 26.40, 27.93, 28.83, 29.42, 32.42, 33.32),
        "obsession": (25.58, 26.00, 26.42, 26.84, 27.13, 27.43,
                      27.73, 28.03, 28.33, 28.63, 28.93, 29.23, 29.53,
                      29.83, 30.33, 30.78, 31.23, 31.68, 32.13, 32.58,
                      33.03, 33.48, 33.93, 34.38, 35.00),
    },
    365: {
        "motivation": (),
        "discipline": (37.30, 38.30, 39.30, 40.30, 43.78, 44.68),
        "obsession": (37.05, 37.43, 37.82, 38.60, 39.80, 40.45,
                      41.05, 41.65, 42.25, 42.90, 43.90, 44.70, 45.50,
                      46.30, 47.10, 47.90, 48.70, 49.40),
    },
}

# Approximate head-apex evidence where tracking was reliable; rest of a set is
# interpolated between observed/reconstructed apexes.  No image is embedded.
M_PEAKS = (.45, .80, 1.167, 1.517, 2.083, 2.75, 3.40, 4.48)
D_PEAKS = {
    1: (.517, .95, 1.40, 1.867, 2.417, 2.95, 3.50, 4.25,
        4.900, 5.867, 6.867, 7.867),
    30: (16.35, 16.80, 17.25, 17.70),
    100: (25.35, 26.333, 27.317, 28.333, 29.34),
    # R02/source F2280 and F2400: phase-calibrated head heights ~825/873 px.
    365: (37.35, 38.15, 39.233, 40.29),
}
O_EARLY = (.517, .683, .833, .983, 1.15, 1.30, 1.467, 1.633,
           1.817, 2.017, 2.20, 2.40, 2.60, 2.783, 2.983, 3.167,
           3.367, 3.567, 3.767, 4.333, 4.833, 5.383, 5.90,
           6.433, 6.967, 7.50)
O_DAY30 = (16.4, 16.56, 16.72, 16.883, 17.05, 17.217, 17.383,
           17.533, 17.70, 17.85, 18.25, 18.70, 19.15, 19.60,
           20.05, 20.50, 20.817, 21.267, 21.717, 22.167, 22.617, 23.067)
O_DAY100 = (25.367, 25.783, 26.217, 26.617, 27.033, 27.45, 27.867,
            28.267, 28.683, 28.983, 29.30, 29.65, 30.00, 30.45,
            30.90, 31.35, 31.80, 32.25, 32.70, 33.15, 33.60, 34.05, 34.50, 34.95)
O_ONEARM = (39.10, 39.90, 40.45, 41.05, 41.65, 42.25, 42.90,
            43.90, 44.70, 45.50, 46.30, 47.10, 47.90, 48.70, 49.40, 50.08)
O_PRE_DETACH = (36.70, 37.50, 38.205, 39.10, 39.90)
DETACH_TIME = 39.18

POINT_NAMES = (
    "head", "neck", "chest", "pelvis", "shoulder_l", "shoulder_r",
    "elbow_l", "elbow_r", "wrist_l", "wrist_r", "hip_l", "hip_r",
    "knee_l", "knee_r", "ankle_l", "ankle_r",
)
FULL_CHAINS = (
    ("neck", "chest", "pelvis"),
    ("shoulder_l", "chest", "shoulder_r"),
    ("shoulder_l", "elbow_l", "wrist_l"),
    ("shoulder_r", "elbow_r", "wrist_r"),
    ("hip_l", "knee_l", "ankle_l"),
    ("hip_r", "knee_r", "ankle_r"),
)


def clamp(x, lo=0., hi=1.):
    return max(lo, min(hi, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3. - 2. * x)


def ramp(t, a, b):
    return smooth((t - a) / (b - a))


def mix(a, b, u):
    return a + (b - a) * u


def point_mix(a, b, u):
    return (mix(a[0], b[0], u), mix(a[1], b[1], u))


def chapter(t):
    if t < 16.22:
        return 1
    if t < 25.10:
        return 30
    if t < 36.60:
        return 100
    return 365


def counter_values(t, day=None):
    day = chapter(t) if day is None else day
    return {
        name: COUNTER_BASES[day][i] + bisect_right(COUNTER_EVENTS[day][name], t + 1e-9)
        for i, name in enumerate(CENTRES)
    }


def _cycle(t, peaks):
    """0 at the apex, 1 at the low hang; smooth across cadence changes."""
    j = bisect_right(peaks, t)
    if j == 0:
        p1 = peaks[0]
        p0 = p1 - (peaks[1] - p1)
    elif j == len(peaks):
        p0 = peaks[-1]
        p1 = p0 + (p0 - peaks[-2])
        # Complete the final descent, then hold low until the explicit release.
        # This avoids inventing a third repetition in the two-rep mini-sets.
        if t >= (p0 + p1) * .5:
            return 1.
    else:
        p0, p1 = peaks[j - 1], peaks[j]
    phase = (t - p0) / max(.05, p1 - p0)
    q = .5 - .5 * cos(2. * pi * phase)
    return smooth((q - .10) / .82)


def two_bone(shoulder, hand, side, l1=UPPER_ARM, l2=LOWER_ARM):
    """Fixed-target 2D IK, chosen outward elbow branch, no limb stretching."""
    dx, dy = hand[0] - shoulder[0], hand[1] - shoulder[1]
    d = hypot(dx, dy)
    if not abs(l1 - l2) + 1e-6 < d < l1 + l2 - 1e-6:
        raise ValueError(f"unreachable arm: d={d:.6f}, shoulder={shoulder}, hand={hand}")
    ex, ey = dx / d, dy / d
    a = (l1 * l1 - l2 * l2 + d * d) / (2. * d)
    h = max(0., l1 * l1 - a * a) ** .5
    cx, cy = shoulder[0] + a * ex, shoulder[1] + a * ey
    candidates = ((cx - ey * h, cy + ex * h), (cx + ey * h, cy - ex * h))
    return min(candidates, key=lambda p: p[0]) if side == "l" else max(candidates, key=lambda p: p[0])


def _record(name, state, pts, contact_l=False, contact_r=False, strain=0., hidden=()):
    x = CENTRES[name]
    return {
        "name": name, "state": state, "points": pts,
        "chains": [list(c) for c in FULL_CHAINS if not ("arm_l" in hidden and c[0] == "shoulder_l" and "elbow_l" in c)],
        "head_radius": HEAD_RADIUS, "line_width": LINE_WIDTH,
        "contacts": {
            "left": {"active": bool(contact_l), "target": (x - 70., BAR_Y)},
            "right": {"active": bool(contact_r), "target": (x + 70., BAR_Y)},
        },
        "hidden_limbs": list(hidden), "strain": float(strain),
        "phone": {"visible": False},
    }


def _hanging(name, t, peaks, one_arm=False):
    q = _cycle(t, peaks)
    x = CENTRES[name]
    if one_arm:
        x = 938. + 5. * q
    elif name == "motivation":
        x -= 5. * q
    head_y = 808. + 105. * q
    sway = (1.4 * sin(t * 5.1) if name == "obsession" else .6 * sin(t * 3.3))
    if name == "motivation":
        sway += 9. * q
    px = x + sway
    # The first GitHub/source comparison exposed a torso about 12 px too long.
    py = head_y + 162.
    pts = {
        "head": (x, head_y), "neck": (x, head_y + 38.),
        "chest": (x, head_y + 48.), "pelvis": (px, py),
        "shoulder_l": (x - 22., head_y + 48.),
        "shoulder_r": (x + 22., head_y + 48.),
        "hip_l": (px - 1., py), "hip_r": (px + 1., py),
    }
    for side, dx in (("l", -70.), ("r", 70.)):
        hand = (CENTRES[name] + dx, BAR_Y)
        pts["wrist_" + side] = hand
        if one_arm and side == "l":
            pts["elbow_l"] = pts["wrist_l"] = pts["shoulder_l"]
        else:
            pts["elbow_" + side] = two_bone(pts["shoulder_" + side], hand, side)
    if name == "motivation":
        # Source lower hang bends the knees outward and brings the feet back
        # inward; two straight parallel shins gave the wrong silhouette.
        pts.update(knee_l=(px - 18., py + 80.), knee_r=(px + 18., py + 80.),
                   ankle_l=(px - 11., py + 150.), ankle_r=(px + 11., py + 150.))
    else:
        pts.update(knee_l=(px - 18., py + 82.), knee_r=(px + 18., py + 82.),
                   ankle_l=(px + 15., py + 164.), ankle_r=(px - 15., py + 164.))
    strain = 0.
    if name == "obsession":
        strain = .95 * ramp(t, 3.3, 4.7) if t < 16.22 else (.78 if t < 25.1 else .94)
        if one_arm:
            strain = 1.
    return _record(name, "pullup_one_arm" if one_arm else "pullup", pts,
                   not one_arm, True, strain, ("arm_l",) if one_arm else ())


def _rest(name, t, full_height=False):
    x = CENTRES[name] + (12. if name == "obsession" else 0.)
    breathing = 1.0 * sin(2. * pi * t / 2.6)
    hy = (1235. if full_height else 1348.) + breathing
    py = 1405. if full_height else 1468.
    sy = hy + (49. if full_height else 47.)
    pts = {
        "head": (x, hy), "neck": (x, hy + 38.),
        "chest": (x, sy), "pelvis": (x, py),
        "shoulder_l": (x - 24., sy), "shoulder_r": (x + 24., sy),
        "elbow_l": (x - 94., sy + (29. if full_height else 37.)),
        "elbow_r": (x + 94., sy + (29. if full_height else 37.)),
        "wrist_l": (x - 59. if full_height else x - 42., py - 27. if full_height else py + 17.),
        "wrist_r": (x + 59. if full_height else x + 42., py - 27. if full_height else py + 17.),
        "hip_l": (x - 1., py), "hip_r": (x + 1., py),
        "knee_l": (x - (14. if full_height else 34.), mix(py, GROUND_Y, .48)),
        "knee_r": (x + (14. if full_height else 34.), mix(py, GROUND_Y, .48)),
        "ankle_l": (x - 28., GROUND_Y), "ankle_r": (x + 28., GROUND_Y),
    }
    rec = _record(name, "rest", pts)
    rec["ground_contact"] = True
    return rec


def _seated(t, phone=False):
    wobble = .9 * sin(2. * pi * t / 3.1)
    x, hy = 178., (1415. if phone else 1446.) + wobble
    chest_x, sy = (166., 1465.) if phone else (178., 1487.)
    pts = {
        "head": (x + (2. * sin(t * .9) if phone else 0.), hy),
        "neck": (x - (4. if phone else 0.), hy + 38.),
        "chest": (chest_x, sy + .5 * wobble), "pelvis": (172., 1566.),
        "shoulder_l": (chest_x - 21., sy), "shoulder_r": (chest_x + 21., sy),
        "elbow_l": (89., 1508. if phone else 1497.),
        "elbow_r": (205. if phone else 264., 1515. if phone else 1497.),
        "wrist_l": (160. if phone else 124., 1518. if phone else 1542.),
        "wrist_r": (198. if phone else 218., 1514. if phone else 1542.),
        "hip_l": (172., 1566.), "hip_r": (172., 1566.),
        "knee_l": (83., 1546.), "knee_r": (257., 1546.),
        "ankle_l": (194., 1569.), "ankle_r": (149., 1569.),
    }
    if phone:
        # F1590: the crossed legs rest above the ground line, not below it.
        pts.update(pelvis=(178., 1553.), hip_l=(178., 1553.), hip_r=(178., 1553.),
                   knee_l=(95., 1537.), knee_r=(262., 1537.),
                   ankle_l=(199., 1559.), ankle_r=(156., 1559.))
        if chapter(t) == 100:
            # The source day-100 phone pose leans a little farther right.
            for key in ("neck", "chest", "shoulder_l", "shoulder_r", "elbow_l",
                        "elbow_r", "wrist_l", "wrist_r"):
                px, py = pts[key]
                pts[key] = (px + 7., py - 10.)
            pts["head"] = (pts["head"][0] + 10., pts["head"][1] - 3.)
    rec = _record("motivation", "seated_phone" if phone else "seated", pts)
    rec["ground_contact"] = True
    if phone:
        rec["phone"] = {"visible": True,
                        "center": (187., 1492.) if chapter(t) == 100 else (180., 1502.),
                        "size": (43., 70.), "angle": 17. + 1.3 * sin(t * .9),
                        "layer": "between_forearms"}
    return rec


def _blend(a, b, u, state):
    u = clamp(u)
    pts = {key: point_mix(a["points"][key], b["points"][key], u) for key in POINT_NAMES}
    rec = _record(a["name"], state, pts, strain=mix(a["strain"], b["strain"], u))
    if u >= 1. - 1e-8:
        rec["contacts"] = b["contacts"]
        rec["ground_contact"] = b.get("ground_contact", False)
    return rec


def _drop(name, t, start, end, peaks, full_height=False):
    u = clamp((t - start) / (end - start))
    a = _hanging(name, start, peaks)
    b = _rest(name, end, full_height)
    return _blend(a, b, u * u, "drop_land")


def _jump(name, t, start, end, peaks, full_height=False):
    u = clamp((t - start) / (end - start))
    a = _rest(name, start, full_height)
    b = _hanging(name, end, peaks)
    return _blend(a, b, 1. - (1. - u) ** 2, "jump_grab")


def _motivation(t, day):
    if t < 4.72:
        return _hanging("motivation", t, M_PEAKS)
    if t < 5.38:
        u = ramp(t, 4.72, 4.98)
        base = _hanging("motivation", 4.72, M_PEAKS)["points"]
        x, hy, px, py = 155., 925., 124., 1085.
        target = dict(base)
        target.update(head=(x, hy), neck=(x - 5., hy + 38.),
                      chest=(x - 9., hy + 48.), pelvis=(px, py),
                      shoulder_l=(x - 31., hy + 48.), shoulder_r=(x + 13., hy + 48.),
                      elbow_r=(x + 88., hy + 47. + 4. * sin(t * 25.)),
                      wrist_r=(x + 60., hy - 18. + 8. * sin(t * 18.)),
                      hip_l=(px - 1., py), hip_r=(px + 1., py),
                      knee_l=(px - 20., py + 83.), knee_r=(px + 13., py + 83.),
                      ankle_l=(px - 28., py + 166.), ankle_r=(px + 1., py + 166.))
        p = {key: point_mix(base[key], target[key], u) for key in POINT_NAMES}
        p["wrist_l"] = (110., BAR_Y)
        p["elbow_l"] = two_bone(p["shoulder_l"], p["wrist_l"], "l")
        return _record("motivation", "struggle", p, True, False)
    if t < 5.90:
        a = _motivation(5.38 - 1e-6, 1)
        b = _seated(5.9, False)
        u = clamp((t - 5.38) / .52)
        return _blend(a, b, u * u, "fall_to_sit")
    rec = _seated(t, day != 1)
    if t < 6.15:
        # Brief absorption/settle on the landing; grounded lower body stays put.
        sink = 9. * exp(-13. * (t - 5.9)) * sin(pi * (t - 5.9) / .25)
        for key in ("head", "neck", "chest", "shoulder_l", "shoulder_r", "elbow_l", "elbow_r"):
            x, y = rec["points"][key]
            rec["points"][key] = (x, y + sink)
        rec["state"] = "sit_settle"
    return rec


# work_begin, release, landed, jump_begin, regrip, release2, landed2, apexes2
D_SCHEDULE = {
    1: (0., 8.60, 9.05, 11.10, 11.40, 13.55, 13.90, (11.717, 12.617)),
    30: (16.22, 18.00, 18.22, 20.10, 20.40, 22.50, 22.85, (20.783, 21.683)),
    100: (25.10, 29.50, 29.75, 31.70, 32.00, 34.20, 34.50, (32.417, 33.317)),
    365: (36.60, 40.80, 41.20, 42.90, 43.20, 45.40, 46.00, (43.783, 44.683)),
}


def _discipline(t, day):
    _, release, landed, jump0, grip, release2, landed2, peaks2 = D_SCHEDULE[day]
    peaks = D_PEAKS[day]
    if t < release:
        return _hanging("discipline", t, peaks)
    if t < landed:
        return _drop("discipline", t, release, landed, peaks)
    if t < jump0:
        return _rest("discipline", t)
    if t < grip:
        return _jump("discipline", t, jump0, grip, peaks2)
    if t < release2:
        return _hanging("discipline", t, peaks2)
    if t < landed2:
        return _drop("discipline", t, release2, landed2, peaks2)
    return _rest("discipline", t)


def _obsession(t, day):
    if day == 1:
        resume = tuple(10.667 + .45 * i for i in range(11))
        if t < 7.8:
            return _hanging("obsession", t, O_EARLY)
        if t < 8.2:
            return _drop("obsession", t, 7.8, 8.2, O_EARLY, True)
        if t < 10.3:
            rec = _rest("obsession", t, True)
            if t < 8.90:
                # Source has a short arms/upper-body gesture before the hip rest.
                u = sin(pi * clamp((t - 8.2) / .7))
                for side, sign in (("l", -1.), ("r", 1.)):
                    x, y = rec["points"]["wrist_" + side]
                    rec["points"]["wrist_" + side] = (x - sign * 20. * u, y - 93. * u)
                rec["state"] = "gesture"
            return rec
        if t < 10.5:
            return _jump("obsession", t, 10.3, 10.5, resume, True)
        return _hanging("obsession", t, resume)
    if day == 30:
        return _hanging("obsession", t, O_DAY30)
    if day == 100:
        return _hanging("obsession", t, O_DAY100)
    if t < DETACH_TIME:
        return _hanging("obsession", t, O_PRE_DETACH)
    if t < DETACH_TIME + .20:
        # Shift the torso toward the remaining hand without resetting its phase.
        rec = _hanging("obsession", t, O_ONEARM, True)
        u = ramp(t, DETACH_TIME, DETACH_TIME + .20)
        dx = -(38. + 5. * _cycle(t, O_ONEARM)) * (1. - u)
        for key in POINT_NAMES:
            if key not in ("wrist_r", "elbow_r"):
                x, y = rec["points"][key]
                rec["points"][key] = (x + dx, y)
        rec["points"]["elbow_r"] = two_bone(rec["points"]["shoulder_r"], rec["points"]["wrist_r"], "r")
        return rec
    return _hanging("obsession", t, O_ONEARM, True)


def _detached_arms(t):
    if t < DETACH_TIME:
        return []
    src = _hanging("obsession", DETACH_TIME, O_PRE_DETACH)["points"]
    original = [src[k] for k in ("shoulder_l", "elbow_l", "wrist_l")]
    centre = (sum(p[0] for p in original) / 3., sum(p[1] for p in original) / 3.)
    u = clamp((t - DETACH_TIME) / .82)
    cx, cy = mix(centre[0], 770., smooth(u)), mix(centre[1], 1570., u * u)
    angle = 3.1 * u
    ca, sa = cos(angle), sin(angle)
    pts = []
    landing_blend = ramp(u, .65, 1.)
    age = max(0., t - DETACH_TIME - .82)
    straighten = ramp(age, 0., .55)
    # F2400 still shows the landed arm bent. It relaxes to the persistent flat
    # pose only after contact, instead of becoming straight during the fall.
    bent_landing = ((-49., -11.), (0., -66.), (55., -25.))
    for i, (x, y) in enumerate(original):
        dx, dy = x - centre[0], y - centre[1]
        rotated = (ca * dx - sa * dy, sa * dx + ca * dy)
        flat = ((i - 1) * 75., 0.)
        landed = point_mix(bent_landing[i], flat, straighten)
        local = point_mix(rotated, landed, landing_blend)
        pts.append((cx + local[0], cy + local[1]))
    if u >= 1.:
        lift = -10. * exp(-11. * age) * abs(sin(12. * pi * age))
        pts = [(x, y + lift) for x, y in pts]
    return [{"actor": "obsession", "side": "screen_left", "points": pts,
             "line_width": LINE_WIDTH, "cut_point": pts[0], "alpha": 1.,
             "state": "ground" if u >= 1. else "falling"}]


def _scene_alpha(t, day):
    if day == 1:
        return ramp(t, 0., .2) * (1. - ramp(t, 14.5, 14.85))
    if day == 30:
        return ramp(t, 16.22, 16.80) * (1. - ramp(t, 23.35, 23.65))
    if day == 100:
        return ramp(t, 25.1, 25.8) * (1. - ramp(t, 34.95, 35.2))
    return ramp(t, 36.6, 37.3)


def _cards(t):
    result = []
    for text, start, full, hold, end in (
        ("30 DAYS LATER", 14.75, 14.95, 16.15, 16.8),
        ("100 DAYS LATER", 23.55, 23.75, 25.05, 26.3),
        ("365 DAYS LATER", 35.20, 35.40, 36.55, 38.1),
    ):
        if start <= t < end:
            fade=clamp((t-hold)/(end-hold)) if text=='365 DAYS LATER' else ramp(t,hold,end)
            result.append({"text": text, "alpha": ramp(t, start, full) * (1. - fade)})
    return result


def evaluate(t: float) -> dict:
    """Evaluate a time in seconds; no I/O, random state, drawing or mutation."""
    if not isfinite(t):
        raise ValueError("time must be finite")
    t = clamp(float(t), 0., DURATION)
    day = chapter(t)
    counts = counter_values(t, day)
    actors = [_motivation(t, day), _discipline(t, day), _obsession(t, day)]
    for actor in actors:
        actor["counter"] = counts[actor["name"]]
        actor["day"] = day
    return {
        "time": t, "day": day, "scene_alpha": _scene_alpha(t, day),
        "counters": counts, "actors": actors, "detached_arms": _detached_arms(t),
        "cards": _cards(t), "weather": "snow" if day == 365 else ("rain" if day == 100 else "none"),
        "timing_status": "source_anchors_verified_intermediate_motion_reconstructed",
    }


def evaluate_frame(frame: int) -> dict:
    if not isinstance(frame, int) or not 0 <= frame < N_FRAMES:
        raise ValueError(f"frame must be an integer in 0..{N_FRAMES - 1}")
    return evaluate(frame / FPS)


def numeric_checks() -> dict:
    """Meaningful coverage/contact/anchor checks, without rasterizing images."""
    max_contact_error = 0.
    max_arm_length_error = 0.
    max_transition_jump = 0.
    for t, day, m, d, o in COUNTER_ANCHORS:
        got = evaluate(t)
        if got["day"] != day or tuple(got["counters"].values()) != (m, d, o):
            raise AssertionError(("counter_anchor", t, got["counters"], (m, d, o)))
    for frame in range(N_FRAMES):
        sc = evaluate_frame(frame)
        if len(sc["actors"]) != 3:
            raise AssertionError(("actor_coverage", frame))
        for actor in sc["actors"]:
            pts = actor["points"]
            for key in POINT_NAMES:
                if not all(isfinite(v) for v in pts[key]):
                    raise AssertionError(("nonfinite", frame, actor["name"], key))
            for key, side in (("left", "l"), ("right", "r")):
                contact = actor["contacts"][key]
                if contact["active"]:
                    wrist, elbow, shoulder = pts["wrist_" + side], pts["elbow_" + side], pts["shoulder_" + side]
                    error = hypot(wrist[0] - contact["target"][0], wrist[1] - contact["target"][1])
                    max_contact_error = max(max_contact_error, error)
                    max_arm_length_error = max(max_arm_length_error,
                        abs(hypot(elbow[0] - shoulder[0], elbow[1] - shoulder[1]) - UPPER_ARM),
                        abs(hypot(wrist[0] - elbow[0], wrist[1] - elbow[1]) - LOWER_ARM))
        if frame / FPS >= DETACH_TIME and len(sc["detached_arms"]) != 1:
            raise AssertionError(("detached_arm_persistence", frame))
    if max_contact_error > 1e-6 or max_arm_length_error > 1e-6:
        raise AssertionError(("contact_geometry", max_contact_error, max_arm_length_error))
    # Chapter changes are hidden by their fades. Visible action transitions must
    # be position-continuous, except the deliberately removed left-arm points.
    for t in (4.72, 5.38, 5.90, 6.15, 7.8, 8.2, 8.6, 8.9, 9.05,
              10.3, 10.5, 11.1, 11.4, 13.55, 13.9, 18., 18.22,
              20.1, 20.4, 22.5, 22.85, 29.5, 29.75, 31.7, 32.,
              34.2, 34.5, DETACH_TIME, DETACH_TIME + .2, 40.8, 41.2,
              42.9, 43.2, 45.4, 46.):
        before, after = evaluate(t - 1e-7), evaluate(t + 1e-7)
        for a, b in zip(before["actors"], after["actors"]):
            for key in POINT_NAMES:
                if t == DETACH_TIME and a["name"] == "obsession" and key in ("elbow_l", "wrist_l"):
                    continue
                p, q = a["points"][key], b["points"][key]
                max_transition_jump = max(max_transition_jump, hypot(p[0] - q[0], p[1] - q[1]))
    if max_transition_jump > .1:
        raise AssertionError(("visible_pose_discontinuity", max_transition_jump))
    # Random access order must not affect evaluation, including shutter samples.
    for t in (49.95, 5.01, 39.201, 16.301, 0., 33.234, 9.8):
        a = evaluate(t)
        evaluate(DURATION - t)
        if a != evaluate(t):
            raise AssertionError(("nondeterminism", t))
    return {"frames_checked": N_FRAMES, "anchors_checked": len(COUNTER_ANCHORS),
            "max_contact_error_px": max_contact_error, "max_arm_length_error_px": max_arm_length_error,
            "max_visible_transition_delta_px": max_transition_jump,
            "visual_status": "NOT_TESTED", "rendering": "none"}


if __name__ == "__main__":
    import json
    print(json.dumps(numeric_checks(), indent=2))
