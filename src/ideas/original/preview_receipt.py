"""The Receipt. Native authored drawings and the existing HeroRig."""

from math import cos, hypot, pi, sin

import bpy

from ...common.native_contours import reset_scene
from .. import native as draw
from .motion import Key, PoseTrack, blend, blink, ease, progress
from .preview_costumes import sky_pilot
from .rig import HeroRig, Pose

INK = (35, 49, 55)
PAPER = (255, 251, 232)
WALL = (239, 230, 209)
TEAL = (27, 98, 94)


def rectangle(name, x, y, w, h, color, z):
    return draw.polygon(name, ((x, y), (x+w, y), (x+w, y+h), (x, y+h)), color, z)


def acting_key(t, x, y, expression, right, left=(-.71, 2.23), head=0, lean=0,
               hips=(0, 2.03), feet=((309, 1422), (439, 1422)), gaze=(.8, .1)):
    pose = Pose(center=(x, y), radius=115, head_angle=head, body_lean=lean,
                expression=expression, gaze=gaze, hip=hips, foreground_hand="R",
                hands={"L": left, "R": right})
    return Key(t, pose), feet


class Receipt:
    def __init__(self, width, height, fps):
        self.scene = reset_scene(width, height, fps)
        self.scene.display.render_aa = "8"
        self.scene.camera.data.ortho_scale = 19.2
        self.hero = HeroRig("ReceiptHero")
        self.scene["preview_title"] = "A | The Receipt"
        self.scene["character_source"] = "src/ideas/original/rig.py"
        self.build_store()
        self.build_insert()
        self.ribbon = draw.mesh("Continuous paper ribbon", [], [], colors=[PAPER, (216, 213, 188), INK])
        self.printer_shadow = draw.ellipse("Printer contact", 777, 1059, 154, 23, (108, 82, 62), z=-.49)
        self.hero_shadow = draw.ellipse("Hero floor contact", 380, 1428, 133, 25, (148, 149, 128), z=-.45)
        keys = [
            acting_key(0, 376, 949, "smile", (.77, 2.03)),
            acting_key(.88, 389, 947, "smile", (1.08, 1.49), head=.05),
            acting_key(1.19, 411, 961, "neutral", (2.05, 1.01), head=.11, lean=.1),
            acting_key(1.48, 380, 948, "skeptical", (.91, 1.85), head=-.11),
            acting_key(2.55, 418, 984, "determined", (1.84, 1.41), left=(-.21, 1.62), head=.17, lean=.14),
            acting_key(3.08, 424, 984, "shock", (1.99, 1.47), left=(.02, 1.48), head=.14),
            acting_key(3.34, 385, 925, "panic", (.94, .63), left=(-1.17, .8), head=-.11),
            acting_key(4.12, 329, 924, "panic", (.99, .54), left=(-1.16, .64), head=-.18,
                       feet=((278, 1415), (395, 1407))),
            acting_key(5.22, 298, 968, "worry", (1.03, 1.3), left=(-1.02, 1.21), head=-.15,
                       feet=((245, 1422), (365, 1422))),
            acting_key(5.56, 300, 937, "shock", (.84, .77), left=(-1, .86), head=-.13,
                       feet=((245, 1422), (365, 1422)), gaze=(.65, .8)),
            acting_key(6.05, 318, 974, "skeptical", (.91, 1.98), head=.12,
                       feet=((245, 1422), (365, 1422)), gaze=(.58, .9)),
            acting_key(6.68, 342, 999, "tired", (1.13, 2.36), head=.21, hips=(.03, 1.86),
                       feet=((245, 1422), (365, 1422)), gaze=(.62, .88)),
            acting_key(7.61, 313, 953, "tired", (.75, 2.25), head=-.08,
                       feet=((245, 1422), (365, 1422)), gaze=(-.1, -.15)),
            acting_key(9.3, 312, 951, "tired", (.72, 2.3), head=-.09,
                       feet=((245, 1422), (365, 1422)), gaze=(-.1, -.15)),
        ]
        self.track = PoseTrack([key for key, _ in keys])
        self.feet = keys

    def build_store(self):
        rectangle("Plaster wall", -50, -100, 1180, 1550, WALL, -8)
        rectangle("Floor", -50, 1350, 1180, 700, (182, 181, 154), -7)
        rectangle("Baseboard", 0, 1312, 1080, 43, (135, 143, 123), -6)
        for y in (1456, 1628, 1810):
            draw.line("Tile course", ((0, y), (1080, y)), (167, 171, 145), 4, -6)
        for x in (-255, 55, 367, 679, 991, 1303):
            draw.line("Tile joint", ((530+.52*(x-530), 1354), (x, 1920)), (163, 169, 143), 4, -6)
        rectangle("Window casing", 78, 381, 422, 380, (107, 126, 115), -5.2)
        rectangle("Window glass", 97, 400, 384, 341, (197, 224, 211), -5)
        draw.polygon("Window light", ((101, 663), (349, 400), (453, 400), (161, 742), (101, 742)),
                     (217, 237, 221), -4.9)
        rectangle("Window upright", 278, 400, 13, 341, (138, 164, 148), -4.8)
        rectangle("Window rail", 97, 574, 384, 11, (138, 164, 148), -4.8)
        rectangle("Window ledge", 67, 740, 444, 31, (118, 138, 119), -4.8)
        draw.rounded_box("Counter cabinet", 549, 1031, 494, 310, 14, (43, 124, 112), INK, 9, -.7)
        for x in (578, 808):
            draw.rounded_box("Cabinet inset", x, 1097, 204, 207, 9, (53, 139, 122), TEAL, 6, -.6)
            draw.rounded_box("Cabinet pull", x+72, 1130, 62, 12, 5, (245, 202, 124), None, 0, -.5)
        draw.rounded_box("Walnut countertop", 520, 1022, 548, 56, 10, (159, 112, 77), INK, 9, -.42)
        draw.line("Counter highlight", [(535, 1032), (1048, 1032)], (210, 157, 104), 5, -.39)
        draw.rounded_box("Printer body", 624, 876, 304, 157, 22, (48, 69, 78), INK, 10, -.24)
        draw.polygon("Printer light side", ((642, 904), (875, 904), (905, 943), (627, 943)),
                     (79, 105, 109), -.19)
        draw.rounded_box("Output slot", 687, 986, 143, 25, 7, (21, 37, 45), None, 0, -.02)
        draw.rounded_box("Print button", 627, 960, 37, 24, 8, (254, 188, 90), INK, 4, -.03)
        draw.ellipse("Printer status LED", 884, 973, 6, 6, (114, 232, 181), z=-.02)
        draw.rounded_box("Hanging checkout sign", 626, 566, 349, 107, 14, TEAL, INK, 7, -4)
        draw.text("Checkout lettering", "CHECKOUT", 799, 634, 37, (245, 233, 203), "CENTER", -3.9)

    def build_insert(self):
        before = set(bpy.data.objects)
        rectangle("Insert wall", 0, 0, 1080, 1920, (51, 114, 106), 2)
        draw.polygon("Paper drop shadow", ((293, 317), (866, 353), (821, 1549), (249, 1512)),
                     (36, 81, 77), 2.1)
        draw.polygon("Printed receipt", ((252, 286), (837, 319), (796, 1514), (753, 1483), (710, 1512),
                     (665, 1479), (622, 1507), (577, 1475), (533, 1503), (489, 1470), (443, 1498),
                     (398, 1466), (353, 1495), (309, 1462), (263, 1490), (220, 1460)), PAPER, 2.2)
        draw.text("Receipt header", "YOUR RECEIPT", 537, 583, 44, TEAL, "CENTER", 2.3)
        draw.line("Receipt rule", [(304, 646), (766, 646)], (111, 148, 138), 4, 2.3)
        draw.text("Receipt single item", "1 GUM", 537, 829, 116, INK, "CENTER", 2.3)
        draw.text("Receipt total", "$0.05", 537, 992, 85, TEAL, "CENTER", 2.3)
        for index in range(41):
            if index % 5 != 1:
                rectangle("Barcode ink", 342+index*9, 1150, 3+2*(index % 3), 77, INK, 2.3)
        self.insert = set(bpy.data.objects)-before

    def update_paper(self, t):
        delivered = .19*ease(progress(t, 1.17, 2.62))+.81*ease(progress(t, 3.12, 6.14))
        self.ribbon.hide_render = t < 1.17 or t >= 8.02
        if self.ribbon.hide_render:
            return
        path = [(759, 1005), (759, 1116), (779, 1245), (875, 1321), (868, 1406),
                (685, 1428), (574, 1370), (486, 1458), (558, 1511), (718, 1516),
                (806, 1584), (648, 1645), (422, 1633), (330, 1561), (197, 1520)]
        vertices, faces, bands = [], [], []
        for i in range(89):
            u = delivered*i/88
            scaled = u*(len(path)-1)
            segment = min(int(scaled), len(path)-2)
            f = scaled-segment
            a, b = path[segment], path[segment+1]
            previous = path[max(segment-1, 0)]
            following = path[min(segment+2, len(path)-1)]
            center = []
            tangent = []
            for p, q, r, s in zip(previous, a, b, following):
                c = (r-p)/2
                d = (s-q)/2
                quadratic = 3*(r-q)-2*c-d
                cubic = 2*(q-r)+c+d
                center.append(q+f*(c+f*(quadratic+f*cubic)))
                tangent.append(c+f*(2*quadratic+3*f*cubic))
            x, y = center
            dx, dy = tangent
            length = max(hypot(dx, dy), 1)
            motion = (1-ease(progress(t, 5.58, 6.45)))*min(1, u*4)
            x += 16*sin(t*16-u*45)*motion
            y += 24*sin(t*13-u*37)*motion
            width = 46*(.74+.26*cos(u*pi*.7))
            z = .014+i*.0017
            for edge in (-1, -.93, .93, 1):
                vertices.append(draw.point(x+dy/length*width*edge, y-dx/length*width*.56*edge, z))
            if i:
                for offset in range(3):
                    j = 4*(i-1)+offset
                    faces.append((j, j+1, j+5, j+4))
                    bands.append(2 if offset != 1 else int(u > .3 and cos(u*95) < -.5))
        self.ribbon.data.clear_geometry()
        self.ribbon.data.from_pydata(vertices, [], faces)
        self.ribbon.data.update()
        for index, band in enumerate(bands):
            self.ribbon.data.polygons[index].material_index = band

    def update(self, t):
        insert = t >= 8.02
        for obj in self.insert:
            obj.hide_render = not insert
        p = self.track.sample(t)
        p.blink = blink(t, 2.02)
        for (a, a_feet), (b, b_feet) in zip(self.feet, self.feet[1:]):
            if a.time <= t < b.time:
                contacts = blend(a_feet, b_feet, ease(progress(t, a.time, b.time)))
                p.foot_pins = dict(zip(("L", "R"), contacts))
                break
        if .93 < t < 1.28:
            u = ease(progress(t, .93, 1.17))
            p.hand_pins["R"] = blend((510, 1087), (645, 973), u)
        self.hero.update(p)
        sky_pilot(self.hero)
        self.hero_shadow.location.x = (p.center[0]-380)/100
        self.update_paper(t)
        camera = self.scene.camera
        if 3.22 <= t < 5.26:
            camera.data.ortho_scale = 13.8
            camera.location.x, camera.location.y = 1.82, -2.37
        else:
            camera.data.ortho_scale = 19.2
            camera.location.x, camera.location.y = 0, 0
