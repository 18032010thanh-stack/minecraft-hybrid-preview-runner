"""New rooftop night training court, vector only. No 3D scenery or AI images."""
import skia
from render import paint,rgba,line_path
from random import Random
def rooftop(renderer,winter):
    if winter in renderer.backgrounds:return renderer.backgrounds[winter]
    surf=skia.Surface(1080,1920);c=surf.getCanvas();c.clear(rgba((6,6,7)))
    def rect(x,y,w,h,col,a=1.):
        c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),paint(col,a))
    def line(points,col,w=1.,a=1.):
        c.drawPath(line_path(points),paint(col,a,w))
    renderer.radial(c,540,1230,735,(28,36,49),.52)
    # Flat architectural silhouettes in two depth bands. Keep typography area empty.
    for layer,buildings,wall,win in [
        (0,[(-20,1155,140),(118,1087,102),(225,1198,123),(343,1056,139),(480,1138,111),(589,1092,136),(730,1185,113),(848,1050,116),(967,1135,143)],(14,18,25),(51,48,39)),
        (1,[(-15,1270,202),(202,1203,115),(327,1280,145),(489,1172,150),(651,1250,127),(790,1198,130),(933,1250,160)],(19,23,30),(67,57,38))]:
        rng=Random(73+layer)
        for k,(x,y,w) in enumerate(buildings):
            rect(x,y,w,1480-y,wall)
            rect(x+w-7,y,7,1480-y,(10,14,20))
            rect(x-2,y-3,w+3,4,(25,30,38),.8)
            if k%3==0:rect(x+w*.24,y-22,w*.43,22,wall)
            for wy in range(y+23,1380,38):
                for wx in range(x+13,x+w-10,27):
                    if rng.random()<.19:
                        rect(wx,wy,8,15,win,.72 if layer==0 else .87)
    # Distinct rooftop parapet instead of trees, park fence or bar.
    rect(0,1392,1080,174,(25,27,32))
    rect(0,1392,1080,8,(45,47,53))
    rect(0,1400,1080,3,(10,12,17))
    rect(0,1538,1080,28,(20,23,28))
    for x in (0,270,540,810,1080):
        rect(x-3,1406,6,132,(17,20,25))
        rect(x+3,1407,1,131,(37,39,45))
    # Two compact wall-mounted linear lamps, offset from the body lanes.
    for x in (66,1014):
        renderer.radial(c,x,1453,190,(109,76,34),.24)
        rect(x-34,1421,68,13,(42,38,31))
        rect(x-29,1429,58,4,(196,164,110))
        line([(x-24,1435),(x-62,1537),(x+62,1537),(x+24,1435)],(108,80,43),1.,.17)
    # Flat court, subdued surface markings behind the character feet.
    p=skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([(0,1567),(0,1920)],[rgba((26,29,35)),rgba((7,8,11))]))
    c.drawRect(skia.Rect.MakeLTRB(0,1567,1080,1920),p)
    line([(0,1572),(1080,1572)],(49,51,58),1.5,.85)
    line([(27,1630),(1053,1630)],(37,40,48),2.,.65)
    for x in (360,720):line([(x,1582),(x,1629)],(36,39,46),1.5,.60)
    if winter:
        line([(0,1391),(1080,1391)],(106,108,114),2.,.75)
    im=surf.makeImageSnapshot();renderer.backgrounds[winter]=im;return im
