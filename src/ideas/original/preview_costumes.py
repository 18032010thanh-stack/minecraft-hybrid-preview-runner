"""Headwear and clothing layers for the two selected preview characters."""

from .. import native as draw

INK = (24, 23, 25)


def _chamfer_box(left, top, right, bottom, corner):
    return ((left+corner, top), (right-corner, top), (right, top+corner),
            (right, bottom-corner), (right-corner, bottom), (left+corner, bottom),
            (left, bottom-corner), (left, top+corner))


def _headwear(rig, name, points, color, depth):
    rig._fill("costume_"+name, [rig._local(point, head=True) for point in points], color, depth)


def _jacket(rig, base, details):
    shirt = rig.objects["shirt"]
    shirt.data.materials[0] = draw.material(base)
    top_left, top_right, bottom_right, bottom_left = [vertex.co.copy() for vertex in shirt.data.vertices]
    origin_x, origin_y, _ = draw.point(0, 0)

    def pixel(point):
        u, v = point
        p = top_left.lerp(top_right, u).lerp(bottom_left.lerp(bottom_right, u), v)
        return (100*(p.x-origin_x), 100*(origin_y-p.y))

    for name, points, color, depth in details:
        rig._fill("costume_"+name, [pixel(point) for point in points], color, depth)


def sky_pilot(rig):
    """Look 04. The leather cap follows the original head angle and squash."""
    _jacket(rig, (186, 99, 62), (
        ("left_collar", ((.10,.05),(.39,.06),(.48,.31),(.21,.34)), (232,187,141), .139),
        ("right_collar", ((.53,.30),(.62,.07),(.88,.07),(.78,.35)), (232,187,141), .139),
        ("jacket_center", ((.48,.27),(.53,.28),(.55,.94),(.49,.94)), (245,203,153), .142),
        ("chest_pocket", _chamfer_box(.60,.52,.86,.70,.025), (125,60,43), .141),
        ("pocket_seam", _chamfer_box(.62,.53,.84,.57,.015), (223,147,103), .144),
    ))
    shell = ((-.94,-.62),(-.92,-1.01),(-.69,-1.26),(-.39,-1.40),(-.07,-1.47),
             (.26,-1.44),(.56,-1.30),(.85,-1.09),(.94,-.88),(.96,-.61),
             (.94,-.03),(.80,.20),(.66,.00),(.60,-.63),(-.60,-.63),
             (-.65,-.07),(-.80,.20),(-.93,.02))
    leather = ((-.86,-.65),(-.84,-.98),(-.64,-1.20),(-.36,-1.34),(-.07,-1.40),
               (.24,-1.36),(.51,-1.25),(.78,-1.05),(.86,-.86),(.88,-.61),
               (.87,-.05),(.80,.09),(.74,-.04),(.67,-.70),(-.67,-.70),
               (-.73,-.10),(-.80,.10),(-.86,-.02))
    _headwear(rig, "pilot_border", shell, INK, .500)
    _headwear(rig, "pilot_leather", leather, (141,88,59), .505)
    _headwear(rig, "pilot_top_seam", ((-.66,-1.17),(-.35,-1.31),(-.06,-1.37),
              (.24,-1.33),(.48,-1.22),(.26,-1.27),(-.06,-1.31),(-.34,-1.25)), (198,143,93), .510)
    _headwear(rig, "goggle_strap", _chamfer_box(-.77,-1.01,.77,-.88,.06), (70,45,38), .515)
    for name, mid in (("left", -.34), ("right", .34)):
        _headwear(rig, name+"_goggle_rim", _chamfer_box(mid-.28,-1.17,mid+.28,-.77,.09), INK, .520)
        _headwear(rig, name+"_goggle_metal", _chamfer_box(mid-.24,-1.13,mid+.24,-.81,.06), (220,173,115), .525)
        _headwear(rig, name+"_goggle_lens", _chamfer_box(mid-.17,-1.085,mid+.17,-.855,.035), (174,209,220), .530)


def workshop_tech(rig):
    """Look 02. The cropped bib sits inside the existing torso surface."""
    _jacket(rig, (55,82,117), (
        ("work_undershirt", ((.08,.06),(.92,.06),(.88,.43),(.12,.43)), (244,176,68), .139),
        ("work_bib", ((.21,.39),(.80,.39),(.84,.92),(.16,.92)), (66,99,140), .142),
        ("left_strap", ((.20,.08),(.34,.08),(.36,.53),(.22,.53)), (39,56,85), .145),
        ("right_strap", ((.65,.08),(.80,.08),(.78,.53),(.64,.53)), (39,56,85), .145),
        ("left_rivet", _chamfer_box(.249,.46,.326,.54,.02), (255,204,102), .148),
        ("right_rivet", _chamfer_box(.679,.46,.756,.54,.02), (255,204,102), .148),
        ("work_pocket_seam", _chamfer_box(.29,.62,.71,.87,.035), (152,193,220), .145),
        ("work_pocket", _chamfer_box(.32,.65,.68,.84,.025), (61,91,131), .148),
    ))
    shell = ((-.94,-.60),(-.92,-.92),(-.74,-1.20),(-.51,-1.37),(-.20,-1.49),
             (.20,-1.49),(.51,-1.37),(.74,-1.20),(.92,-.92),(.94,-.60))
    crown = ((-.86,-.64),(-.85,-.90),(-.68,-1.16),(-.47,-1.32),(-.19,-1.43),
             (.19,-1.43),(.47,-1.32),(.68,-1.16),(.85,-.90),(.86,-.64))
    _headwear(rig, "helmet_border", shell, INK, .500)
    _headwear(rig, "helmet_crown", crown, (245,167,43), .505)
    _headwear(rig, "helmet_ridge", ((-.27,-1.42),(-.16,-1.53),(.17,-1.53),(.28,-1.42),
              (.22,-.77),(-.22,-.77)), INK, .510)
    _headwear(rig, "helmet_ridge_light", ((-.215,-1.42),(-.13,-1.48),(.13,-1.48),(.22,-1.42),
              (.17,-.82),(-.17,-.82)), (255,204,91), .515)
    _headwear(rig, "helmet_brim_dark", _chamfer_box(-1.01,-.78,1.01,-.53,.085), INK, .520)
    _headwear(rig, "helmet_brim", _chamfer_box(-.94,-.725,.94,-.585,.045), (249,180,55), .525)
