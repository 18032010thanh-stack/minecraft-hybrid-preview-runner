"""EP17 original industrial harbor, powered lighthouse and seven scene sets.
Native Blender planar mesh, no external images. EP01 silhouette identity."""
from math import sin,cos,pi,hypot,floor,exp
from src.motion import FULL_CHAINS,HEAD_RADIUS,LINE_WIDTH,clamp
from src.ep17 import GAPS
TOP=0;H=1920;W=1080
def mix(a,b,u):return tuple(x+(y-x)*u for x,y in zip(a,b))
def rnd(i,k=0):return .5+.5*sin(i*12.9898+k*4.141+sin(i*1.883+k)*3.43)
def shapes(f):
    out=[]
    def clip(p):
        for ax,b,sg in ((0,0,1),(0,W,-1),(1,0,1),(1,H,-1)):
            if not p:break
            q=[];a=p[-1];ia=(a[ax]-b)*sg>=0
            for z in p:
                iz=(z[ax]-b)*sg>=0
                if ia!=iz:
                    u=(b-a[ax])/(z[ax]-a[ax]);q.append(tuple(x+(y-x)*u for x,y in zip(a,z)))
                if iz:q.append(z)
                a=z;ia=iz
            p=q
        return p
    def rgb(c):return tuple(int(clamp(x,0,255)) for x in c)
    def poly(p,c,z):
        p=clip(p)
        if len(p)>=3:out.append((p,rgb(c),z))
    def rect(x,y,w,h,c,z):
        if w>0 and h>0:poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z)
    def disc(x,y,r,c,z,n=28):
        if r>0:poly([(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)],c,z)
    def line(a,b,w,c,z):
        dx=b[0]-a[0];dy=b[1]-a[1];d=hypot(dx,dy)
        if d<1e-8:return
        x=-dy/d*w/2;y=dx/d*w/2
        poly([(a[0]+x,a[1]+y),(b[0]+x,b[1]+y),(b[0]-x,b[1]-y),(a[0]-x,a[1]-y)],c,z)
    def path(pts,w,c,z):
        for a,b in zip(pts,pts[1:]):line(a,b,w,c,z)
        for x,y in pts:disc(x,y,w/2,c,z+.0001,16)
    t=f['time'];sc=f['scene'];s=f['local'];power=f['power'];pr=f['project'];S=f['scale'];cx,cy=f['camera']
    # Visible opening blackout is a local light failure, not a change to story power.
    if sc==0:power=max(power,.85*(1-ease0(s/.72)))
    def world_rect(x,y,w,h,c,z):
        a,b=pr((x,y));rect(a,b,w*S,h*S,c,z)
    def wl(a,b,w,c,z):line(pr(a),pr(b),w*S,c,z)
    def wp(p,w,c,z):path([pr(a) for a in p],w*S,c,z)
    def theme(a,b):return mix(a,b,power)
    # Gradient, broad layered glow and restrained haze; no random texture.
    for j in range(48):
        y=H*j/48;v=j/47
        c=mix((8,20,37),(54,86,107),min(1,v*1.35))
        if sc==4:c=mix((19,21,42),(76,69,100),min(1,v*1.4))
        c=theme(c,mix((20,42,69),(134,117,107),v))
        rect(0,y,W,H/48+1,c,-4+j*.00001)
    if sc in (0,5):
        # High industrial interior, glazed windows, recessed wall panels.
        rect(0,250,W,1090,theme((20,33,49),(45,58,69)),-3.7)
        for j in range(4):
            x=j*286-31-(cx*.08)%90
            rect(x,340,247,715,theme((34,57,75),(76,105,114)),-3.6)
            rect(x+14,355,219,685,theme((13,28,48),(47,71,91)),-3.59)
            for i in range(4):rect(x+20,405+i*135,207,3,(36,58,77),-3.58)
            rect(x+116,354,8,687,(41,67,81),-3.57)
            rect(x+22,363,31,664,theme((19,39,56),(60,84,100)),-3.56)
        rect(0,1060,W,260,theme((35,51,64),(69,83,82)),-3.5)
        for x in range(-100,1300,255):
            rect(x,1095,218,180,(25,41,54),-3.45)
            line((x+12,1110),(x+207,1110),3,(61,78,88),-3.44)
            for k in range(3):rect(x+22+k*17,1235,10,7,theme((69,49,42),(126,205,171)),-3.43)
        for x in (135,555,975):
            rect(x-40,252,80,16,(43,56,66),-3.41)
            rect(x-30,266,60,9,theme((83,65,46),(255,223,154)),-3.40)
        # Cable conduits and diagonal floor light spills.
        line((0,300),(1080,300),9,(44,60,73),-3.36)
        line((0,322),(1080,322),3,(88,109,119),-3.35)
    else:
        # Distant shoreline, varied building silhouettes and real window grids.
        for layer,(spacing,base,amp,par) in enumerate(((146,940,345,.065),(193,1090,480,.18),(259,1190,580,.34))):
            offset=cx*par;start=floor(offset/spacing)-2;z=-3.75+layer*.23
            for i in range(start,start+int(W/spacing)+6):
                x=i*spacing-offset;w=spacing*(.61+.28*rnd(i,layer));bh=100+amp*rnd(i,layer+11)
                y=base-bh+(-cy*.018 if sc==2 else 0)
                col=theme(mix((28,52,74),(11,28,46),layer/2),mix((62,83,105),(30,55,72),layer/2))
                if sc==4:col=mix(col,(48,43,67),.43)
                rect(x,y,w,bh+50,col,z)
                rect(x+w*.73,y,w*.27,bh+50,mix(col,(6,16,29),.35),z+.002)
                if rnd(i,8)>.52:rect(x+w*.34,y-49,w*.29,49,col,z+.003)
                if rnd(i,2)>.73:line((x+w*.53,y-49),(x+w*.53,y-87),3,col,z+.004)
                step=22+layer*7
                for k in range(int(bh/step)):
                    yy=y+14+k*step
                    for j in range(max(1,int(w/(step+5)))):
                        xx=x+12+j*(step+5)
                        if xx+9>x+w*.72:continue
                        on=clamp((power-(.13+.68*rnd(i*77+k*13+j,layer)))*5)
                        c=mix((29,49,66),(255,196+30*rnd(i+j,k),99),on)
                        if rnd(i*33+k,j+layer)>.88 and power<.1:c=(55,78,88)
                        rect(xx,yy,9+layer*2,8+layer,c,z+.008)
        # Sea line and animated specular dashes.
        rect(0,1190,W,730,theme((16,40,60),(37,69,88)),-2.92)
        for j in range(78):
            y=1200+680*rnd(j,19);q=(y-1200)/680
            x=(rnd(j,20)*1300+t*(7+10*q)-cx*.045)%1300-110
            length=18+100*q*rnd(j,21)
            line((x,y),(x+length,y),1.2+3*q,theme((36,69,86),(91,115,118)),-2.88+j*.00001)
        # Industrial cranes on far quay, silhouette and cross-braces.
        if sc in (1,2,3,4,6):
            for i in range(-1,4):
                x=i*480+95-(cx*.22)%480;y=750+100*rnd(i,6)
                c=theme((23,48,65),(56,76,88));z=-2.80
                line((x,y),(x,1190),12,c,z)
                line((x,y),(x+310,y-80),13,c,z)
                line((x,y-6),(x-87,y+95),8,c,z)
                line((x+155,y-40),(x+155,y+124),2,c,z)
                rect(x+125,y+120,60,12,c,z+.002)
    # Ground in world coordinates; gaps are genuine openings.
    left=cx+(0-f['screen'][0])/S-100;right=cx+(W-f['screen'][0])/S+100
    if sc in (0,1,4,5,6):
        gaps=GAPS.get(sc,());ranges=[];a=left
        for ga,gb in gaps:
            if gb<=left or ga>=right:continue
            if ga>a:ranges.append((a,min(ga,right)))
            a=max(a,gb)
        if a<right:ranges.append((a,right))
        for a,b in ranges:
            c=theme((36,52,64),(69,80,80));deck=theme((61,79,91),(127,124,98))
            world_rect(a,0,b-a,135,c,-.95)
            world_rect(a,0,b-a,12,deck,-.92)
            world_rect(a,17,b-a,25,theme((24,39,53),(51,65,72)),-.91)
            world_rect(a,135,b-a,400,theme((17,29,41),(39,51,58)),-.94)
            for j in range(floor(a/87),floor(b/87)+1):
                x=j*87
                if a+4<x<b-4:
                    wl((x,19),(x+22,130),3,theme((59,78,89),(110,115,106)),-.87)
                    world_rect(x+5,6,15,3,theme((84,104,115),(169,154,110)),-.86)
            if sc in (1,4,6):
                for x in (a,b):
                    world_rect(x-4,15,8,112,(86,105,115),-.85)
                for j in range(floor(a/96),floor(b/96)+1):
                    x=j*96
                    if a+10<x<b-10:
                        wl((x,0),(x,-82),5,theme((38,64,79),(86,112,120)),-.68)
                wl((a,-81),(b,-81),6,theme((45,78,94),(113,134,130)),-.70)
                wl((a,-45),(b,-45),3,theme((37,63,80),(83,110,115)),-.69)
        # Distinct cargo quay versus rooftop silhouettes, behind the running lane.
        if sc in (1,4):
            for j in range(floor(left/245)-1,floor(right/245)+2):
                x=j*245+44;hh=130+50*rnd(j,3)
                if any(ga-90<x<gb+60 for ga,gb in gaps):continue
                if sc==1:
                    c=mix((40,69,82),(62,75,83),rnd(j,9));world_rect(x,-hh,176,hh-16,c,-1.30)
                    world_rect(x,-hh,176,9,(74,104,112),-1.29)
                    for k in range(1,8):world_rect(x+k*20,-hh+13,3,hh-35,(26,49,64),-1.28)
                    world_rect(x+12,-hh+16,27,14,(101,126,127),-1.27)
                else:
                    c=(47,67,81);world_rect(x,-hh*.68,168,hh*.68-7,c,-1.30)
                    world_rect(x-5,-hh*.68-8,178,10,(82,102,110),-1.29)
                    for k in range(7):world_rect(x+12+k*19,-hh*.52,12,4,(19,43,61),-1.28)
                    wp([(x+40,-hh*.68),(x+40,-hh*.68-31),(x+103,-hh*.68-31)],7,(57,86,99),-1.27)
                    # Roof-specific satellite dishes and ducts, not cargo containers.
                    if j%2==0:
                        yy=-hh*.68-18;wl((x+115,yy),(x+115,yy-72),5,(92,107,128),-1.25)
                        poly([pr((x+115+45*cos(-2.78+k*.155),yy-78+29*sin(-2.78+k*.155))) for k in range(17)]+[pr((x+151,yy-72)),pr((x+75,yy-72))],(89,105,125),-1.24)
                        wl((x+115,yy-72),(x+143,yy-117),3,(142,148,156),-1.23)
                        disc(*pr((x+143,yy-117)),3*S,(196,196,178),-1.22,12)
    if sc==2:
        # Tall vertical steel structure. Rungs align exactly to contact coordinates.
        yy0=cy-900/S;yy1=cy+1100/S
        world_rect(-24,yy0,98,yy1-yy0,(38,62,79),-1.20)
        for x in (-23,72):wl((x,yy0),(x,yy1),11,(90,117,127),-.74)
        for j in range(floor(yy0/60)-1,floor(yy1/60)+2):
            y=j*60;wl((-25,y),(74,y),8,(126,151,157),-.71)
            disc(*pr((-22,y)),3.5*S,(207,216,205),-.70,12)
        for j in range(floor(yy0/220)-1,floor(yy1/220)+2):
            y=j*220
            wl((75,y),(190,y+220),10,(39,65,81),-1.18)
            wl((190,y),(75,y+220),10,(39,65,81),-1.17)
            wl((190,y),(190,y+220),14,(53,82,96),-1.15)
        for j in range(floor(yy0/360)-1,floor(yy1/360)+2):
            y=j*360;world_rect(75,y,220,20,(47,78,91),-1.05)
    if sc==3:
        # Broken bridge: overhead track and genuine suspended movement.
        world_rect(left,-177,right-left,40,(38,63,79),-.9)
        wl((left,-177),(right,-177),6,(105,137,145),-.85)
        for j in range(floor(left/70)-1,floor(right/70)+2):
            x=j*70
            wl((x,-137),(x,-107),10,(81,118,130),-.72)
            wl((x-13,-107),(x+13,-107),8,(169,190,191),-.70)
            if j%4==0:
                wl((x,-177),(x+140,-257),8,(42,70,87),-.92)
                wl((x+140,-257),(x+280,-177),8,(42,70,87),-.92)
        wl((left,-257),(right,-257),11,(43,74,91),-.93)
        for j in range(floor(left/530)-1,floor(right/530)+2):
            x=j*530;wl((x,-137),(x,430),17,(30,54,71),-1.35)
    if sc==0:
        # Core charging pedestal, broken power gauge.
        world_rect(30,-190,105,190,(45,68,79),-.45)
        world_rect(22,-197,121,13,(115,139,140),-.43)
        world_rect(38,-166,89,43,(19,41,59),-.42)
        for i in range(5):world_rect(46+i*15,-154,9,14,(156,80,56) if i==0 else (51,70,79),-.41)
        wp([(125,-130),(178,-130),(178,-8)],7,(42,59,68),-.49)
    if sc==5:
        # Receiver: physical socket and switch, visible as separate mechanisms.
        world_rect(70,-268,155,268,theme((43,68,81),(82,108,112)),-.47)
        world_rect(62,-278,169,14,(109,141,151),-.46)
        world_rect(90,-255,115,92,theme((18,43,57),(47,105,101)),-.44)
        x,y=pr((74,-235));disc(x,y,37*S,theme((16,39,53),(82,158,130)),-.39,48);disc(x,y,23*S,(16,29,38),-.38,48)
        for i in range(4):world_rect(106+20*i,-204,13,9,theme((76,57,46),(132,255,171)),-.40)
        wp([(145,-163),(145,-42),(205,-42),(205,0)],6,theme((53,79,91),(242,187,82)),-.38)
        ly=-174-51*f['lever'];wl((74,-174),(74,-225),12,(26,45,57),-.31)
        xx,yy=pr((74,ly));disc(xx,yy,14*S,theme((191,89,50),(252,208,109)),-.30)
    if sc==6:
        # Payoff: balcony, energized beacon and sweeping soft geometric rays.
        bx=790+45*ease0(s/4);by=570+65*ease0(s/4)
        poly([(bx-100,1370),(bx-65,by+100),(bx+65,by+100),(bx+100,1370)],(42,67,83),-1.20)
        rect(bx-91,by+63,182,24,(107,135,141),-1.17)
        rect(bx-71,by-45,142,112,(59,95,108),-1.15)
        rect(bx-60,by-34,120,90,(231,190,100),-1.14)
        for x in (bx-50,bx,bx+50):rect(x-4,by-45,8,110,(77,115,126),-1.13)
        poly([(bx-103,by-45),(bx,by-104),(bx+103,by-45)],(67,102,117),-1.12)
        ang=-.28+.18*sin(s*1.05);origin=(bx,by+7)
        for i,w in enumerate((.21,.13,.065)):
            c=mix((37,65,88),(225,193,111),(.13,.24,.43)[i])
            poly([origin,(bx-1150,by+1150*sin(ang-w)),(bx-1150,by+1150*sin(ang+w))],c,-1.22+i*.001)
        for i in range(8):
            yy=by+120+i*97;rect(bx-11,yy,22,38,(194,158,86),-1.10)
    # Energy cell: designed geometry, consistent scale and attachment.
    if f['core'] is not None:
        x,y=pr(f['core']);r=18*S
        for i in range(6,0,-1):disc(x,y,r*(1+i*.22),mix((30,52,62),(211,151,64),.09*(7-i)),-.08+i*.0002,40)
        poly([(x-r,y-r*.8),(x+r*.48,y-r),(x+r,y-r*.4),(x+r,y+r*.65),(x-r*.55,y+r),(x-r,y+r*.43)],(25,44,55),.39)
        rect(x-r*.67,y-r*.68,r*1.28,r*1.32,(244,186,75),.40)
        rect(x-r*.38,y-r*.49,r*.70,r*.95,(255,237,160),.41)
        line((x-r*.66,y+r*.28),(x+r*.6,y+r*.28),3*S,(123,83,48),.42)
    # Contact shadow and white EP01 skeleton, clear even in the dark sets.
    p=f['points'];lw=LINE_WIDTH*S
    if sc in (0,1,4,5,6):
        x,y=pr((f['root'],0))
        poly([(x+48*S*cos(i*pi/20),y+5*S*sin(i*pi/20)+3) for i in range(40)],(15,28,37),-.20)
    for i,chain in enumerate(FULL_CHAINS):path([p[k] for k in chain],lw+6,(9,21,34),.1+i*.0001)
    disc(*p['head'],HEAD_RADIUS*S+3,(9,21,34),.29,64)
    for i in (2,4):path([p[k] for k in FULL_CHAINS[i]],lw,(154,187,198),.16+i*.0001)
    for i in (0,1,3,5):path([p[k] for k in FULL_CHAINS[i]],lw,(244,247,244),.25+i*.0001)
    disc(*p['head'],HEAD_RADIUS*S,(247,247,237),.33,64)
    hx,hy=p['head'];rr=HEAD_RADIUS*S-1
    path([(hx+rr*cos(-1.5+i*.12),hy+rr*sin(-1.5+i*.12)) for i in range(13)],2.6,theme((185,216,225),(255,215,134)),.34)
    for k in ('l','r'):
        a=p['ankle_'+k];line(a,(a[0]+17*S,a[1]),13*S,(168,197,204) if k=='l' else (244,247,244),.28 if k=='l' else .35)
    if f['held'] and f['core'] is not None:
        x,y=pr(f['core']);disc(x,y,LINE_WIDTH*S*.42,(250,244,226),.44,24)
    # Speed-dependent moving flecks and rain at harbor, not a static overlay.
    if sc in (1,2,3,4):
        for i in range(68):
            speed=470+420*rnd(i,13);yy=(rnd(i,8)*2050+t*speed)%2050-70
            xx=(rnd(i,6)*1400+t*speed*.20+yy*.21-cx*.10)%1400-160
            length=17+34*rnd(i,15);line((xx-length*.26,yy-length),(xx,yy),1.4+rnd(i,11),(71,106,124),-.065+i*.00001)
        if sc in (1,4):
            x,y=pr((f['root'],0))
            for i in range(12):
                u=(t*2.4+i*.283)%1
                line((x-55-u*150,y-3-27*u),(x-42-u*150,y-5-27*u),1.6,(96,137,149),-.045)
    return out
def ease0(x):
    x=clamp(x);return x*x*(3-2*x)
