"""Layered native scene construction. All geometry/colors authored, no textures."""
from math import sin,cos,pi,floor
from .art import mix,ease,clamp,rnd

def sky(c,t=0,palette='night',sun=0,camera_x=0):
    warm=clamp(sun)
    if palette in ('dawn','warm'):warm=max(warm,.75)
    top=mix((5,13,28),(50,35,78),warm);bottom=mix((39,66,91),(237,148,107),warm)
    c.gradient(0,0,1080,1920,top,bottom,-8)
    for i in range(57):
        x=(rnd(i,31)*1180-camera_x*.018)%1180-50;y=90+rnd(i,32)*710
        a=.25+.3*rnd(i,33);col=mix(top,(180,202,220),a*(1-warm))
        c.disc(x,y,.6+1.5*rnd(i,34),col,-7.8,n=10)
    mx=825-camera_x*.028;my=470-110*warm
    c.glow(mx,my,330,mix((121,172,207),(255,224,146),warm),background=mix(top,bottom,.23),strength=.34,z=-7.5,rings=20)
    c.disc(mx,my,36+29*warm,mix((153,183,201),(255,225,162),warm),-7.4,n=64)
    # Broad drifting cloud layers use muted shades instead of distracting noise.
    for j in range(8):
        x=(j*220+t*3-camera_x*.04)%1700-300;y=390+160*rnd(j,40)
        c.ellipse(x,y,160+70*rnd(j,41),20+18*rnd(j,42),mix((18,32,49),(111,78,113),warm),-7.2+j*.002,n=32)

def city(c,cam,t=0,palette='night',base=1160,density=1.0):
    warm=.8 if palette in ('dawn','warm') else 0
    for layer,(space,amplitude,parallax) in enumerate([(114,360,.12),(160,480,.28),(220,430,.52)]):
        z=-6.7+layer*.58;offset=cam.cx*parallax*cam.scale*.55
        lo=floor(offset/space)-2
        for i in range(lo,lo+int(1080/space)+6):
            x=i*space-offset;w=space*(.63+.27*rnd(i,layer+55));h=130+amplitude*rnd(i,layer+62)
            yy=base-h+layer*55+cam.cy*.08
            col=mix([(19,36,57),(19,41,61),(14,31,45)][layer],[(65,56,85),(66,70,89),(50,69,79)][layer],warm)
            c.rect(x,yy,w,h+450,col,z)
            c.rect(x+w*.77,yy,w*.23,h+450,mix(col,(0,9,18),.33),z+.002)
            if rnd(i,88)>.5:c.rect(x+w*.3,yy-28,w*.44,28,col,z+.004)
            if rnd(i,89)>.75:c.line((x+w*.5,yy-28),(x+w*.5,yy-73),2.4,col,z+.005)
            step=26+layer*5
            for r in range(int(h/step)):
                for k in range(max(1,int(w/(step+3)))):
                    if rnd(i*111+r*17+k,layer+91)<.58:continue
                    xx=x+9+k*(step+3);y=yy+12+r*step
                    light=mix((47,74,93),(213,169,106),rnd(i+r,k))
                    c.rect(xx,y,6+layer*2,7+layer,light,z+.01)
    # Very distant roofline doesn't compete with the actual floor/contact plane.
    c.line((0,base+160),(1080,base+160),2,(65,94,111),-4.8)

def ground(c,cam,t=0,y=0,left=-3000,right=3000,theme='stone',depth=420):
    colors={'stone':((50,66,81),(81,103,117),(21,34,50)), 'wood':((92,63,47),(146,105,69),(35,35,41)), 'metal':((43,65,81),(104,132,145),(18,32,49)), 'warm':((92,76,68),(158,127,88),(37,43,56))}
    front,top,low=colors.get(theme,colors['stone'])
    a=cam.p((left,y));b=cam.p((right,y-depth))
    c.gradient(a[0],a[1],b[0]-a[0],b[1]-a[1],front,low,-1.6)
    c.wr(cam,left,y-9,right-left,9,top,-1.48)
    c.wr(cam,left,y-18,right-left,5,mix(top,(167,194,207),.35),-1.47)
    c.wr(cam,left,y-30,right-left,6,(17,30,46),-1.46)
    # Continuous perspective surface behind the action line.
    c.wpoly(cam,[(left,y),(right,y),(right+110,y+38),(left+110,y+38)],mix(top,front,.6),-1.72)
    step=110 if theme!='wood' else 52
    va=max(left,cam.cx-800/cam.scale);vb=min(right,cam.cx+800/cam.scale)
    for i in range(floor(va/step)-1,floor(vb/step)+2):
        x=i*step
        c.wl(cam,(x,y-26),(x,y-depth),1.1,(19,32,46),-1.45)
        c.wl(cam,(x+2,y-30),(x+2,y-depth),.6,mix(front,top,.32),-1.44)
        c.wl(cam,(x,y),(x+110,y+38),.8,mix(front,low,.5),-1.7)
        if theme=='metal':
            c.wd(cam,x+10,y-43,2.5,(142,158,163),-1.43,n=12)
    if depth>100:
        for j in range(1,int(depth/90)+1):c.wl(cam,(left,y-j*90),(right,y-j*90),1.3,(15,29,44),-1.4)

def rain(c,t,intensity=1,wind=.3,z=6):
    count=int(95*clamp(intensity,0,2))
    for i in range(count):
        speed=650+620*rnd(i,170);y=(rnd(i,171)*2050+t*speed)%2150-115
        x=(rnd(i,172)*1250+t*speed*wind)%1350-130
        length=20+48*rnd(i,173);col=mix((22,41,59),(120,155,180),.22+.32*rnd(i,174))
        c.line((x,y),(x+wind*length,y+length),.65+1.2*rnd(i,175),col,z+i*.00001)

def sparks(c,cam,origin,t,age,color=(255,193,97),count=22,z=5):
    if not 0<=age<1.25:return
    for i in range(count):
        a=pi*(.08+.84*rnd(i,209));v=80+170*rnd(i,210)
        dx=cos(a)*v*age;dy=sin(a)*v*age-190*age*age
        p=(origin[0]+dx,origin[1]+dy);q=(p[0]-cos(a)*7,p[1]-sin(a)*7+age*9)
        c.wl(cam,p,q,1.6*(1-age/1.25),mix(color,(76,67,65),age/1.25),z+i*.001)

def dust(c,cam,origin,age,amount=1,z=1):
    if not 0<=age<.75:return
    fade=1-age/.75
    for j in range(8):
        x=origin[0]+(rnd(j,231)-.5)*(30+90*age)*amount;y=origin[1]+age*(20+28*rnd(j,232))
        c.wd(cam,x,y,(4+18*age)*amount,mix((44,61,75),(151,165,171),fade*.38),z+j*.002,n=22)

def water(c,cam,t,y=-70,left=-3000,right=3000,warm=0,z=-2):
    sy=cam.p((0,y))[1]
    top=mix((27,62,84),(107,104,102),warm);bottom=mix((10,30,51),(27,52,68),warm)
    c.gradient(0,sy,1080,max(1,1920-sy),top,bottom,z)
    for i in range(95):
        yy=sy+10+rnd(i,251)*max(0,1910-sy);depth=clamp((yy-sy)/max(1,1920-sy))
        x=(rnd(i,252)*1300+t*(15+35*depth)-cam.cx*.1)%1350-130
        ln=(12+80*rnd(i,253))*(.3+depth)
        col=mix((38,85,111),(194,159,115),warm*.65)
        c.line((x,yy),(x+ln,yy+sin(t*2+i)*.7),.8+depth*2,col,z+.01+i*.00001)
    c.line((0,sy),(1080,sy),2.2,mix((87,134,161),(194,175,143),warm),z+.03)
