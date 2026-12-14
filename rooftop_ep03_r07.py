"""WILLFORGE R07: hand-built planar architectural set. All dimensions in
approved R06 world coordinates; no image generation or 3D style replacement."""
from random import Random
from math import sin,pi
import skia
from render import paint,rgba,line_path

def rect(c,x,y,w,h,col,a=1.):
    c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),paint(col,a))
def line(c,pts,col,w=1.,a=1.,blur=0):
    c.drawPath(line_path(pts),paint(col,a,w,blur))
def poly(c,pts,col,a=1.):
    c.drawPath(line_path(pts,True),paint(col,a))
def gradient(c,bounds,colors,stops):
    x,y,w,h=bounds;p=skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([(x,y),(x,y+h)],[rgba(v) for v in colors],stops))
    c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),p)
def tint(a,b,q):
    return tuple(round(x+(y-x)*q) for x,y in zip(a,b))
# Irregular overlapping silhouettes, from hazy distant towers to nearby
# facades. Three independent depth palettes; no repetitive random skyline.
LAYERS=(
    ((16,22,31),(21,29,39),(43,47,48),[
        (-65,940,122),(54,1034,89),(129,861,104),(222,1005,81),(289,928,119),(393,819,85),
        (463,1010,115),(563,885,98),(646,973,103),(742,820,95),(824,943,112),(918,894,79),(988,1029,145)]),
    ((20,26,34),(13,19,28),(68,65,56),[
        (-36,1102,165),(117,1008,117),(222,1147,145),(352,1050,115),(461,1116,178),
        (621,1042,110),(721,1137,141),(850,1002,113),(948,1086,155)]),
    ((23,28,34),(12,17,23),(83,69,46),[
        (-32,1268,181),(139,1209,111),(246,1303,145),(376,1162,159),(525,1279,128),
        (641,1210,159),(786,1280,114),(888,1156,145),(1020,1255,113)]))
def architecture(c,winter):
    for k,(front,side,window,blocks) in enumerate(LAYERS):
        rng=Random(700+k)
        for i,(x,y,w) in enumerate(blocks):
            h=1520-y; bevel=(9,14,23)[k]
            col=tint(front,(26,34,43) if winter else (31,30,30),rng.uniform(0,.20))
            poly(c,[(x,y+6),(x+w-bevel,y+6),(x+w,y+17),(x+w,1520),(x,1520)],col)
            poly(c,[(x+w-bevel,y+6),(x+w,y+17),(x+w,1520),(x+w-bevel,1520)],side)
            line(c,[(x,y+6),(x+w-bevel,y+6)],tint(col,(65,70,78),.27),1.4,.8)
            if i%3==0:
                rect(c,x+w*.22,y-13,w*.48,19,col)
                line(c,[(x+w*.45,y-13),(x+w*.45,y-37-(i%2)*14)],col,2.2)
                if k==0: c.drawCircle(x+w*.45,y-37-(i%2)*14,1.8,paint((104,53,52),.54))
            elif i%3==1:
                rect(c,x+9,y-4,w*.64,10,col)
            # Different facade modules by depth. Sparse grouped lit offices,
            # not random glitter across every surface.
            pitch=(22,27,34)[k];stride=(33,39,48)[k];ww=(6,9,12)[k];hh=(11,15,19)[k]
            for row,wy in enumerate(range(y+29,1492,stride)):
                for j,wx in enumerate(range(x+11,x+w-bevel-7,pitch)):
                    if (row+i)%5==4: continue
                    rect(c,wx,wy,ww,hh,tint(col,(5,9,14),.32),.84)
                    if rng.random() < (.21,.26,.29)[k]:
                        warm=rng.random()<.72
                        lc=window if warm else tint(window,(52,75,88),.70)
                        rect(c,wx+1,wy+1,ww-2,hh-2,lc,rng.uniform(.56,.96))
                        if k==2:line(c,[(wx+ww/2,wy),(wx+ww/2,wy+hh)],col,1,.72)
                if k==2 and row%3==0:
                    line(c,[(x+3,wy+hh+8),(x+w-bevel-2,wy+hh+8)],(35,40,47),1,.55)
        # Haze between depth bands; far contours stay visible without
        # competing with white actors.
        if k<2:
            p=skia.Paint(AntiAlias=True)
            p.setShader(skia.GradientShader.MakeLinear([(0,920),(0,1510)],
                [rgba((18,25,34),0),rgba((25,32,43),.20 if winter else .13),rgba((29,36,46),.47 if winter else .30)],[0,.64,1]))
            c.drawRect(skia.Rect.MakeLTRB(0,900,1080,1520),p)
def lamp(c,renderer,x,sg,winter):
    # Slim industrial bent-arm roof luminaire; distinct from park lantern.
    # x=outside lane, emitter points inward. Beam sits behind actors/railing.
    hx=x+sg*58; y=946
    renderer.radial(c,hx,y+120,360,(125,86,45),.25 if winter else .31)
    renderer.radial(c,hx,y+19,100,(208,147,64),.23)
    p=skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([(hx,y),(hx,1560)],
        [rgba((154,110,56),.17),rgba((128,92,48),.10),rgba((128,92,48),0)],[0,.5,1]))
    c.drawPath(line_path([(hx-22,y),(hx+22,y),(hx+158,1515),(hx-158,1515)],True),p)
    path=skia.Path();path.moveTo(x,1544);path.lineTo(x,971);path.quadTo(x,936,x+sg*34,936);path.lineTo(hx,936)
    c.drawPath(path,paint((48,45,42),1,10))
    path2=skia.Path();path2.moveTo(x-2,1540);path2.lineTo(x-2,973);path2.quadTo(x-2,934,x+sg*34,934);path2.lineTo(hx,934)
    c.drawPath(path2,paint((102,84,59),.61,1.8))
    rect(c,x-8,1519,16,27,(42,44,45));rect(c,x-13,1542,26,5,(37,39,41))
    poly(c,[(hx-29,935),(hx+24,935),(hx+28,942),(hx+20,950),(hx-24,950),(hx-30,942)],(59,55,45))
    rect(c,hx-22,945,43,5,(224,195,136),.94)
    line(c,[(hx-21,949),(hx+19,949)],(253,218,156),2,.85)
    if winter:line(c,[(hx-24,933),(hx+23,933)],(132,142,155),2,.65)
def rail(c,winter):
    # Open powder-coated industrial rail atop a low structural curb. Slender
    # rectangular modules with posts, lower inset and metal edge light.
    rect(c,0,1519,1080,47,(25,30,35))
    rect(c,0,1519,1080,5,(59,62,65))
    rect(c,0,1555,1080,11,(17,20,24))
    for x in range(0,1081,180):
        rect(c,x-4,1525,8,28,(17,22,26))
        rect(c,x+5,1526,1,26,(48,52,56),.74)
    for x in range(24,1080,36):
        rect(c,x-1.8,1363,3.6,154,(40,46,51),.91)
        line(c,[(x-1,1367),(x-1,1514)],(77,83,86),.8,.50)
    for y,w in [(1356,7),(1380,3),(1507,4)]:
        line(c,[(0,y),(1080,y)],(47,54,60),w,.97)
        line(c,[(0,y-w*.42),(1080,y-w*.42)],(89,94,96),1,.62)
    for x in range(0,1081,180):
        rect(c,x-5,1350,10,172,(37,43,48))
        rect(c,x-7,1348,14,6,(69,75,79))
        rect(c,x-9,1513,18,8,(40,45,49))
        line(c,[(x-3,1356),(x-3,1510)],(81,86,91),1.2,.71)
    if winter:
        line(c,[(0,1351),(1080,1351)],(136,148,160),2.8,.72)
        line(c,[(0,1518),(1080,1518)],(110,120,133),2.1,.57)
def court(c,renderer,winter):
    # Dark blue-gray rubber training tiles, restrained perspective seams.
    gradient(c,(0,1566,1080,500),[(40,44,50),(27,31,37),(14,17,22),(8,9,12)],[0,.22,.64,1])
    c.save();c.clipRect(skia.Rect.MakeLTRB(0,1566,1080,2066))
    for x in (102,978):
        renderer.radial(c,x,1574,215,(130,94,53),.25 if winter else .29)
        renderer.radial(c,x,1665,185,(112,78,42),.11)
    # Ground edge and lanes use low contrast and no labels; action remains
    # foreground. Each lane has its own thin painted boundary, not a stage.
    line(c,[(0,1570),(1080,1570)],(79,82,86),2,.74)
    for y in (1622,1710,1848,2015):
        line(c,[(0,y),(1080,y)],(64,69,76),1.4,.48)
        line(c,[(0,y+2),(1080,y+2)],(8,11,14),1.1,.63)
    for x in (360,720):
        line(c,[(x,1576),(540+(x-540)*1.72,2040)],(78,83,88),2,.39)
    for x in (180,540,900):
        # Broken training zone line in front of each lane, not under foot.
        line(c,[(x-82,1626),(x+82,1626)],(106,104,90),2.1,.42)
        line(c,[(x-82,1626),(x-100,1675)],(83,86,83),2,.38)
        line(c,[(x+82,1626),(x+100,1675)],(83,86,83),2,.38)
    rng=Random(711)
    for i in range(1250):
        x=rng.uniform(0,1080);y=rng.uniform(1575,2025)
        a=.10+.10*rng.random()
        line(c,[(x,y),(x+rng.uniform(1,3.8),y)],(95,101,110) if i%4 else (6,9,12),.8,a)
    if winter:
        for x in (0,1080):
            renderer.radial(c,x,1569,155,(145,159,172),.19)
    c.restore()
def rooftop(renderer,winter):
    if winter in renderer.backgrounds:return renderer.backgrounds[winter]
    s=skia.Surface(1080,1920);c=s.getCanvas();c.clear(rgba((6,6,7)))
    renderer.radial(c,540,1140,790,(31,43,59),.55 if winter else .46)
    architecture(c,winter)
    # Atmosphere fades tall towers into empty upper typography band.
    p=skia.Paint(AntiAlias=True);p.setShader(skia.GradientShader.MakeLinear([(0,680),(0,1090)],
        [rgba((6,6,7),1),rgba((6,6,7),.84),rgba((6,6,7),0)],[0,.31,1]))
    c.drawRect(skia.Rect.MakeLTRB(0,0,1080,1090),p)
    for x,sg in [(48,1),(1032,-1)]:lamp(c,renderer,x,sg,winter)
    rail(c,winter);court(c,renderer,winter)
    # Fade the far foreground to pure black before the raised world canvas
    # ends. No abrupt lower edge or newly exposed black strip.
    p=skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([(0,1780),(0,1918)],
        [rgba((0,0,0),0),rgba((0,0,0),1)]))
    c.drawRect(skia.Rect.MakeLTRB(0,1780,1080,1920),p)
    im=s.makeImageSnapshot();renderer.backgrounds[winter]=im;return im
