"""Native Blender 2D production, Falling Bridge (35.6s / 2136 frames).
Only supplied Falling Bridge and previously verified EP01 native rig are used.
No reference images, video textures, QMS, raster-derived meshes or AI art.
Coordinates of the four heads/progress dots are sparse semantic observations.
R03: Madness rope rescue, close confrontation, and impact staging (19.0–27.4 s).
All bridge spans, plank pieces, rope, birds, guards, figures and barrier are native art.
"""
import bpy,math,sys,json,argparse,random,hashlib,bisect
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
for d in ('kay_calibration','kay_direction','kay_structured','kay_foundation','kay_machine'):sys.path.insert(0,str(ROOT/d))
from calibrated_run import CalibratedRig
from structured_rig import V,ray,rad,interp,smooth,empty,xy,attach
from native_motion_probe import poly,rect,disk,rgb
W,H,FPS,N=1080,378,60,2136
END=18240.;SPAN=380.;COUNT=48
NAMES=('MADNESS','OBSESSION','DISCIPLINE','MOTIVATION')
COLORS=('#A4E829','#F7343B','#387AFF','#FFC123')
RESULTS=('BATTERED','EXHAUSTED','INTACT','FELL')
D=(82.4,53.,48.,28.3,44.,43.,9.8,.57)
T,TH,SH,GAP,UP,FO,WIDTH,FAR=D;R=WIDTH/2
# Frame-zero through second 35: manually reviewed observations, not frame artwork.
HEAD_X=[
[686,744,753,751,751,751,751,751,751,751,751,751,751,751,752,589,580,712,741,407,550,791,710,770,535,531,468,664,684,664,653,654,657,649,657,650],
[699,771,778,776,776,776,624,559,565,572,764,759,759,760,758,579,547,765,760,762,760,757,759,761,762,759,758,740,517,523,480,474,704,673,674,676],
[683,711,714,715,717,718,720,722,721,722,639,729,723,725,634,619,837,796,722,723,724,723,722,719,719,718,716,716,714,705,568,527,501,522,676,655],
[693,759,762,756,753,755,755,753,755,756,752,926,962,956,946,927,830,581,510,540,540,540,540,540,540,540,540,540,540,540,540,540,540,540,540,540]]
HEAD_Y=[
[109,126,129,122,129,134,141,133,128,129,128,131,127,123,118,104,117,108,259,193,183,123,103,112,69,61,111,167,65,90,88,86,87,82,87,86],
[117,128,137,142,131,137,102,272,247,127,143,148,143,138,139,143,168,154,156,150,156,150,144,151,155,153,165,128,97,97,275,69,109,91,91,92],
[111,110,96,113,105,120,117,120,115,116,223,114,109,118,145,129,142,111,116,107,112,116,121,118,120,108,106,111,98,99,75,78,61,64,86,81],
[121,131,120,135,128,147,141,141,145,136,125,83,63,72,101,82,107,152,190,200,200,200,200,200,200,200,200,200,200,200,200,200,200,200,200,200]]
HEAD_R=[
[16.8,16,15.2,15,15,15,15,15,15,15,15,15,15,15,15,19,19,19,22,9.5,8.5,14,11,11,25,25,28,22,20,18.2,18.0,18.0,18.0,18.0,18.0,18.0],
[17.2,16,15,15,15,15,25,20,20,20,15,15,15,15,15,19,18,15,15,15,15,15,15,15,15,15,15,15,25,25,26,25,15,13,13,13],
[16.8,17.2,16.6,16.4,16.8,16.8,16.2,16.4,16.6,16.4,19.6,16.4,16,16.2,16.5,16.2,16.4,16.2,16.4,16,16.2,16.4,16.4,16.8,16.8,16.4,16.6,16.6,16.8,16.8,22.6,26,27.8,27.4,18.2,17.8],
[16.8,15.8,14.8,14.8,14.6,14.8,15,15,15,14.8,14.6,22.8,24,24,23,22,22,23,22,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15]]
DOTS=[
[116,166,216,266,316,366,416,466,516,565,616,666,716,765,815,865,915,961,956,952,1000,1013,1012,1014,1015,1016,1016,1015,1016,1016,1015,1016,1015,1016,1015,1016],
[103,163,224,285,345,406,467,486,486,487,513,543,573,602,632,662,691,721,752,781,810,840,870,900,930,960,989,1015,1015,1015,1015,1015,1015,1015,1015,1015],
[113,144,176,207,238,269,300,332,363,393,425,456,487,518,549,580,612,642,674,705,736,767,798,829,860,892,923,954,985,1015,1015,1015,1015,1015,1015,1015],
[114,170,226,279,324,366,404,436,463,488,511,531,548,564,578,587,594,596,596,596,596,596,596,596,596,596,596,596,596,596,596,596,596,596,596,596]]
SIDES=('near','far')
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def mix(a,b,u):return a+(b-a)*u
def win(t,a,b,c,d):return smooth((t-a)/max(.001,b-a))*smooth((d-t)/max(.001,d-c))
def linear(seq,t):
    t=clamp(t,0,len(seq)-1);j=min(int(t),len(seq)-2)
    return mix(seq[j],seq[j+1],t-j)
def keys(rows,t,j):
    if t<=rows[0][0]:return rows[0][j]
    if t>=rows[-1][0]:return rows[-1][j]
    return interp(rows,t,j)
def measure(seq,t):
    return keys([(i,v) for i,v in enumerate(seq)],t,1)
def dot(i,t):return linear(DOTS[i],t)
def path(i,t):return END*(dot(i,t)-64)/952.
def front(i,t):
    if i==0:return linear([84,116,147,176,207,239,270,299,330,362,396,486,578,669,753,835,898,945,951,979,1011,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016,1016],t)
    return min(1016.,83+30.5*t)
def post_height(j):return 4.5*math.sin(j*.81)+2.5*math.cos(j*.37)
def deck(x):
    if x>=END:return 0.
    j=math.floor(x/SPAN);u=x/SPAN-j
    return mix(post_height(j),post_height(j+1),u)-13.5*math.sin(math.pi*u)
def solve(a,b,l1,l2,sign):
    d=(b-a).length
    if d<.001:u=V(1,0)
    else:u=(b-a)/d
    q=clamp(d,abs(l1-l2)+.02,l1+l2-.02);b=a+u*q
    along=(l1*l1-l2*l2+q*q)/(2*q)
    k=a+u*along+V(-u.y,u.x)*(sign*math.sqrt(max(0,l1*l1-along*along)))
    return k,b
def make_pose(h,ta,ha,legs,arms,face=1):
    s=h+ray(rad(ta),T);hd=s+ray(rad(ha),GAP);p={'hip':h,'shoulder':s,'head':hd}
    for j,side in enumerate(SIDES):
        a,b=legs[j];k=h+ray(rad(a),TH);an=k+ray(rad(b),SH)
        c,d=arms[j];e=s+ray(rad(c),UP);w=e+ray(rad(d),FO)
        p[side+'_leg']=(h,k,an,an+V(face*8,0));p[side+'_arm']=(s,e,w)
    return p
def translate(p,d):
    return {k:tuple(v+d for v in value) if isinstance(value,tuple) else value+d for k,value in p.items()}
def grounded(p,floor):
    pts=[(p['hip'],R),(p['shoulder'],R),(p['head'],20)]
    for side in SIDES:pts.extend((a,R) for a in p[side+'_leg'][:3]+p[side+'_arm'])
    dy=floor-min(a.y-r for a,r in pts)
    return translate(p,V(0,dy))
def aim_arm(p,side,target,sign=-1):
    s=p['shoulder'];e,w=solve(s,target,UP,FO,sign);p[side+'_arm']=(s,e,w)
def angle(a,b):return math.degrees(math.atan2(b.y-a.y,b.x-a.x))
def amix(a,b,u):return a+((b-a+180)%360-180)*u
def pose_blend(a,b,u):
    u=clamp(u);h=mix(a['hip'],b['hip'],u)
    ta=amix(angle(a['hip'],a['shoulder']),angle(b['hip'],b['shoulder']),u)
    ha=amix(angle(a['shoulder'],a['head']),angle(b['shoulder'],b['head']),u)
    def chain(k):return tuple(amix(angle(a[k][j],a[k][j+1]),angle(b[k][j],b[k][j+1]),u) for j in range(2))
    return make_pose(h,ta,ha,[chain(s+'_leg') for s in SIDES],[chain(s+'_arm') for s in SIDES])
def standing(x,lean=0.,face=1.,floor=0.,gesture=0.):
    h=V(x,0);ta=90-lean*face
    legs=((-72,-103),(-110,-72)) if face>0 else ((-108,-77),(-70,-108))
    arms=((-103,-86+gesture),(-75,-102))
    return grounded(make_pose(h,ta,90-lean*.2*face,legs,arms,face),floor)
def gait(i,t,x=None,walk=False,carry=False):
    if x is None:x=path(i,t)
    stride=(240,232,216,222)[i] if not walk else 135.
    phase=x/stride+(0.12,.39,.23,.61)[i];st=.38 if not walk else .63
    height=(79,74,83,82)[i]
    lean=(21,32,14,16)[i]
    if i==1 and t>9.2:lean=40;height=70
    if i==3 and t>7:lean+=min(25,(t-7)*2.7);height-=min(12,(t-7)*1.4)
    if walk:height=91;lean=7
    ft=[]
    for off in (0.,.5):
        a=phase+off;k=math.floor(a);f=a-k;anchor=(k-off+st/2-(0.12,.39,.23,.61)[i])*stride
        if f<st:xx=anchor;yy=deck(xx)+R
        else:
            u=(f-st)/(1-st);xx=anchor+stride*smooth(u);yy=deck(xx)+R+(44 if not walk else 16)*math.sin(math.pi*u)**2
        ft.append(V(xx,yy))
    reach=TH+SH-.4
    hmax=min(p.y+math.sqrt(max(.01,reach**2-(p.x-x)**2)) for p in ft)
    yy=min(deck(x)+height+2.5*math.sin(4*math.pi*phase),hmax)
    h=V(x,yy);s=h+ray(rad(90-lean),T);hd=s+ray(rad(90-lean*.25),GAP)
    p={'hip':h,'shoulder':s,'head':hd}
    for j,side in enumerate(SIDES):
        k,a=solve(h,ft[j],TH,SH,1);off=clamp((a.x-x)/(stride*.23),-1,1)
        ua=-90-62*off*(.55 if walk else 1);fa=ua+(72 if not walk else 33)+12*math.sin(phase*math.tau)
        e=s+ray(rad(ua),UP);w=e+ray(rad(fa),FO)
        p[side+'_leg']=(h,k,a,a+V(8,0));p[side+'_arm']=(s,e,w)
    if carry:aim_arm(p,'near',h+V(-14,22),-1)
    return p
# All special poses are semantic angle/root keys, not raster contours.
# rows: t, torso, head, near thigh/shin, far thigh/shin, near upper/fore, far upper/fore
TRIP=[(6.05,55,76,-63,-100,-120,-55,-28,22,-120,-44),(6.35,27,45,-122,-42,-155,-70,-24,-62,-37,-45),(6.78,8,14,170,-167,-154,179,-31,-24,-140,-30),(7.2,9,29,176,-168,-163,170,-19,2,-118,-36),(8.05,13,36,165,-152,-146,161,-62,-15,-105,-21),(8.5,34,57,-146,-62,-107,-74,-72,-18,-99,-35),(8.9,68,82,-66,-118,-111,-82,-115,-45,-74,-30),(9.25,59,80,-70,-101,-112,-64,-102,-24,-65,10)]
PICK=[(9.62,75,86,-73,-105,-112,-62,-105,-25,-68,8),(9.88,45,66,-34,-112,-142,-51,-107,-28,-62,10),(10.03,17,43,-154,-45,-116,-64,-61,-100,-37,-15),(10.21,31,54,-126,-67,-89,-101,-100,-65,-46,-12),(10.43,63,80,-65,-119,-115,-65,-104,-78,-70,6),(10.65,76,86,-71,-98,-118,-58,-107,-78,-76,6)]
def table_pose(rows,t,x,floor):
    a=[keys(rows,t,j) for j in range(1,11)]
    return grounded(make_pose(V(x,0),a[0],a[1],[(a[2],a[3]),(a[4],a[5])],[(a[6],a[7]),(a[8],a[9])]),floor)
def fall_pose(x,y,t,ta):
    v=math.sin(t*13);return make_pose(V(x,y),ta,ta+14,[(-143+24*v,-46-20*v),(-82-32*v,-143+18*v)],[(22+28*v,64),(-112+20*v,-20)],1)
MAD_DROP=[(17.25,END-1080,80,66),(17.7,END-1120,32,37),(18.1,END-1100,18,10),(18.55,END-1000,-30,8),(19.0,END-900,-105,16),(19.35,END-650,-170,27),(19.75,END-112,-330,73),(20.05,END-56,-455,86)]
CLIMB=[(20.05,END-56,-455),(20.5,END-48,-402),(21.0,END-51,-355),(21.5,END-46,-303),(22.0,END-50,-252),(22.5,END-46,-195),(22.8,END-43,-143),(23.0,END-39,-101),(23.18,END-29,-57),(23.36,END+17,36),(23.48,END+73,92)]
# Sparse visual zoom knots from the supplied reference comparison, not raster geometry.
RESCUE_ZOOM=[(19.0,9.5),(19.5,9.0),(20.0,9.5),(20.25,12.0),(20.55,25.0),(21.0,22.5),(21.5,18.5),(22.0,18.0),(22.5,17.5),(23.0,17.0),(23.48,17.0),(23.8,22.2)]
def rescue_rope_x(y):return END-5+3.0*math.sin(y/68.)+1.4*math.sin(y/23.)
def climb(t):
    x=keys(CLIMB,t,1);y=keys(CLIMB,t,2);h=V(x,y)
    p=make_pose(h,84,87,[(-65,-115),(-122,-44)],[(82,66),(58,85)])
    crest=smooth((t-23.0)/.29)
    for j,side in enumerate(SIDES):
        # Opposed grip and foot phases; arm/leg chains retain their exact native lengths.
        a=math.sin((t-20.05)*math.tau*1.7+j*math.pi)
        yy=min(4.,y+120+19*a)
        target=mix(V(rescue_rope_x(yy),yy),V(END+12+10*j,7),crest)
        aim_arm(p,side,target,-1 if j==0 else 1)
        yy=y-65+19*a
        toe=mix(V(rescue_rope_x(yy)-8,yy),V(END+18+18*j,5),crest)
        k,an=solve(h,toe,TH,SH,1)
        p[side+'_leg']=(h,k,an,an+V(8,0))
    return p
END_KEYS=[
[(23.18,END+12),(23.5,END+75),(23.9,END+148),(25.7,END+148),(26.2,END+166),(26.6,END+175),(27.1,END+187),(27.45,END+199),(27.70,END+210),(28.2,END+285),(28.55,END+350),(29.35,END+407),(35.6,END+407)],
[(26.8,END-250),(27.25,END+5),(27.9,END+210),(28.9,END+210),(29.4,END+235),(30.1,END+265),(30.6,END+340),(31.2,END+570),(32.3,END+790),(35.6,END+790)],
[(28.7,END-220),(29.2,END+35),(29.9,END+155),(32.8,END+155),(33.25,END+155),(33.8,END+257),(34.65,END+414),(35.6,END+414)]]
CONTACTS=[(23.9,25.7,26.2,27.15),(27.9,28.9,29.4,30.6),(29.9,31.1,31.5,33.25)]
def end_pose_r03(i,t):
    x=keys(END_KEYS[i],t,1);a,b,c,d=CONTACTS[i]
    p=standing(x,lean=(7,13,2)[i],floor=deck(x))
    # Match the relaxed asymmetric stance, not two identical triangular legs.
    if i in (0,2) and t>=(29.35 if i==0 else 34.65):
        p=grounded(make_pose(V(x,0),87 if i==0 else 93,90,[(-48,-129),(-84,-96)],[(-111,-65),(-92,-87)]),0)
        if i==2:aim_arm(p,'near',p['hip']+V(-12,16),-1)
        return p
    if t<a:
        return gait(i,t,x,walk=True,carry=i==2)
    if t<d:
        if i<2:
            wave=math.sin((t-c)*math.tau*2.7)
            force=win(t,b,c,d-.15,d)
            p=standing(x,lean=8+26*force,floor=0)
            aim_arm(p,'near',V(END+(223 if i==0 else 310)+9*wave,144+36*force),-1)
            aim_arm(p,'far',p['shoulder']+V(40+24*wave*force,-25+20*force),1)
            if i==0:
                # Keep the blocking pause separate from the short, decisive lunge.
                attack=win(t,25.72,26.35,26.80,27.13)
                wind=win(t,25.65,25.98,26.14,26.44)
                q=standing(x,lean=5+23*attack,floor=0)
                hand=mix(q['shoulder']+V(-9-22*wind,-58+26*wind),V(END+226,154),attack)
                aim_arm(q,'near',hand,-1)
                aim_arm(q,'far',q['shoulder']+V(12,-46),1)
                p=pose_blend(p,q,win(t,23.9,24.16,27.0,27.15))
        else:
            give=win(t,31.0,31.7,33.0,33.25)
            aim_arm(p,'near',mix(p['hip']+V(-10,22),V(END+213,135),give),-1)
            aim_arm(p,'far',p['shoulder']+V(30,-51),1)
        return p
    if i==0 and 27.70<=t<=28.55:
        u=(t-27.70)/.85
        j=grounded(make_pose(V(x,0),80,87,[(-60,-140),(-142,-69)],[(-111,-54),(-78,-95)]),0)
        j=translate(j,V(0,146*math.sin(math.pi*u)))
        return pose_blend(gait(i,t,x,walk=True),j,smooth(min(u,1-u)/.16))
    if x<END+(400 if i in (0,2) else 755):
        return gait(i,t,x,walk=True,carry=i==2)
    if i==1: p=standing(x,lean=22,floor=0)
    return p
# R04: semantic joint-angle knots inspected from frames 1530--1680.
# t, torso, head, near thigh/shin, far thigh/shin, near upper/fore, far upper/fore
KICK_ACT=[
 (25.30,101,98,-119,-120,-52,-88,-50,30,-96,-65),
 (25.50,102,98,-118,-122,-51,-86,-46,32,-100,45),
 (25.83,103,100,-120,-117,-49,-89,-49,32,-105,60),
 (26.00,104,101,-119,-118,-51,-87,-45,30,-105,60),
 (26.17,105,100,-116,-111,-57,-92,-50,42,-147,82),
 (26.33,94,94,-108,-93,-76,-97,-140,32,-66,-96),
 (26.50,90,91,-99,-88,-79,-96,-92,-77,-104,-65),
 (26.60,68,76,155,-165,-103,-87,-62,-119,-78,-108),
 (26.73,63,72,157,-163,-112,-83,-60,-120,-76,-108),
 (27.00,64,75,153,-166,-106,-87,-62,-116,-77,-104),
 (27.17,68,79,150,-171,-105,-89,-66,-115,-84,-100),
 (27.33,79,85,-144,179,-101,-89,-73,-111,-92,-95),
 (27.50,90,89,-116,-127,-66,-88,-102,-62,-85,-104),
 (27.67,88,89,-118,-124,-55,-93,-103,-30,-85,-108),
 (27.83,85,88,-116,-120,-54,-94,-104,-20,-88,-105),
 (28.20,80,87,-60,-140,-142,-69,-111,-54,-78,-95)]
KICK_X=[(25.3,0),(25.9,12),(26.18,15),(26.36,26),(26.5,38),(26.65,31),(27.17,31),(27.5,15),(27.8,0),(28.2,0)]
# Independent camera targets observed in the source; zoom expands during impact.
KICK_CAM=[(25.30,523,67,27),(25.50,512,62,27),(25.667,508,70,30),
 (25.833,494,88,34),(26.,482,110,36),(26.167,482,130,38),
 (26.333,510,130,38),(26.50,562,126,38),(26.667,682,144,38),
 (26.833,680,138,38),(27.,670,148,38),(27.167,662,154,38),
 (27.333,644,134,38),(27.50,640,90,36),(27.667,682,44,30),
 (27.833,700,52,25),(28.,692,62,24),(28.20,649,66,24)]
def kick_blend(t):return win(t,25.30,25.50,27.90,28.20)
def end_pose(i,t):
    p=end_pose_r03(i,t)
    if i!=0 or not 25.30<=t<=28.20:return p
    x=keys(END_KEYS[0],t,1)+keys(KICK_X,t,1)
    q=table_pose(KICK_ACT,t,x,0.)
    return pose_blend(p,q,kick_blend(t))
def character(i,t):
    x=path(i,t)
    if i==0:
        if 17.25<=t<20.05:
            p=fall_pose(keys(MAD_DROP,t,1),keys(MAD_DROP,t,2),t,keys(MAD_DROP,t,3))
            return pose_blend(gait(0,t),p,smooth((t-17.25)/.3))
        if 20.05<=t<23.48:
            p=climb(t)
            if t<20.23:p=pose_blend(fall_pose(END-56,-455,t,86),p,smooth((t-20.05)/.18))
            if t>23.18:p=pose_blend(p,end_pose(0,t),smooth((t-23.18)/.3))
            return p
        if t>=23.48:return end_pose(0,t)
    if i==1:
        if 6.05<=t<=9.25:
            p=table_pose(TRIP,t,x,deck(x))
            if t<6.25:p=pose_blend(gait(i,t),p,smooth((t-6.05)/.2))
            if t>9.03:p=pose_blend(p,gait(i,t),smooth((t-9.03)/.22))
            return p
        if t>=26.8:return end_pose(i,t)
    if i==2:
        if 9.62<=t<=10.65:
            p=table_pose(PICK,t,x,deck(x));g=win(t,9.78,10.06,10.22,10.6)
            aim_arm(p,'near',mix(p['near_arm'][2],V(path(2,10.08)+18,deck(path(2,10.08))+32),g),-1)
            if t<9.82:p=pose_blend(gait(i,t),p,smooth((t-9.62)/.2))
            if t>10.42:p=pose_blend(p,gait(i,t,carry=True),smooth((t-10.42)/.23))
            return p
        if t>=28.7:return end_pose(i,t)
    if i==3 and t>=16.45:
        x=path(3,16.8)
        p=standing(x,lean=28,floor=deck(x));aim_arm(p,'near',p['shoulder']+V(22,-58),-1)
        if t<17.15:return pose_blend(gait(i,t),p,smooth((t-16.45)/.7))
        if t<17.7:return p
        q=t-17.7;return fall_pose(x-75*q,76-455*q*q,t,88-45*smooth(q/.8))
    p=gait(i,t,carry=i==2 and t>=10.25)
    bird=win(t,14.05,14.55,16.3,17.15) if i!=2 else win(t,13.8,14.4,15.5,16.2)
    if bird>0:
        sh=p['shoulder'];hd=p['head'];f=bird*(.7+.3*math.sin(t*17+i))
        aim_arm(p,'near',mix(p['near_arm'][2],hd+V(24*math.sin(t*11),24),f),-1)
        if i in (0,3):aim_arm(p,'far',mix(p['far_arm'][2],hd+V(-31,15),bird*.85),1)
    return p
def guard_pose_r03(i,t):
    x=END+(232. if i in (0,2) else 323.);p=standing(x,face=-1,lean=-2.,floor=0)
    if i==0 and t>=26.78:
        # Guard is knocked away from the platform and falls out of view, rather than remaining under the gate.
        q=t-26.78
        return fall_pose(x-365*q,78+320*q-440*q*q,t,98+130*smooth(q/.9))
    if i==3:return p
    a,b,c,d=CONTACTS[i]
    if a-.15<=t<d:
        aim_arm(p,'near',V(END+(158 if i in (0,2) else 246),205 if i<2 else 136),1)
        if i==0:
            old=p['near_arm'][2]
            aim_arm(p,'near',mix(old,V(END+174,151),win(t,23.75,24.05,26.60,26.77)),1)
        if i<2 and t>=b:
            aim_arm(p,'far',p['shoulder']+V(-35,8+40*math.sin(t*15)),1)
    if i<2:
        start=(26.6,30.15)[i];u=smooth((t-start)/.55)
        if u>0:
            f=grounded(make_pose(V(x+90*u,0),90-85*u,90-60*u,[(-93-75*u,-84-75*u),(-72-82*u,-110-62*u)],[(-120+30*u,-155),(-60+72*u,-120)],-1),0)
            p=pose_blend(p,f,u)
    if i==2 and t>=33.0:aim_arm(p,'near',p['shoulder']+V(-25,48*win(t,32.9,33.2,33.65,34.1)),1)
    return p
def guard_pose(i,t):
    old=guard_pose_r03(i,t)
    if i!=0 or not 25.30<=t<=28.20:return old
    # Hold the blocking pose, then shift to the actor's left during the turn.
    ax=keys([(25.3,232),(26.0,226),(26.17,224),(26.333,201),
             (26.50,148),(26.60,106),(26.78,103),(27.0,84),
             (27.333,33),(27.5,-30),(27.83,-140),(28.2,-310)],t,1)
    fall=smooth((t-26.75)/.80)
    twist=smooth((t-26.13)/.39)
    q=grounded(make_pose(V(END+ax,0),90+55*fall,90+28*fall,
           [(-106+22*fall,-78-55*fall),(-69-75*fall,-112+54*fall)],
           [(-120+95*twist+60*fall,-170+205*twist),(-75-35*fall,-96+125*fall)],-1),0)
    if t<26.53:
        h=end_pose(0,t)
        aim_arm(q,'near',h['shoulder']+V(2,-7),1)
    # Contact point is tied to the actual fixed-length foot chain.
    if 26.53<=t<=27.18:
        foot=end_pose(0,t)['near_leg'][2]
        target=foot+V(-5,5)
        q=translate(q,(target-q['hip'])*win(t,26.53,26.64,26.89,27.18))
    if t>=26.78:
        dt=t-26.78
        q=translate(q,V(-125*dt,105*dt-340*dt*dt))
    return pose_blend(old,q,kick_blend(t))
def cfg(height):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    s=bpy.context.scene;s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=W;s.render.resolution_y=height;s.render.resolution_percentage=100
    s.render.fps=FPS;s.render.fps_base=1;s.frame_start=1;s.frame_end=N
    sh=s.display.shading;sh.light='FLAT';sh.color_type='VERTEX';sh.show_shadows=False;sh.show_cavity=False;sh.show_object_outline=False;sh.show_specular_highlight=False;sh.background_type='WORLD'
    s.display.render_aa='8';s.world.color=(0,0,0);s.view_settings.view_transform='Raw';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
    c=bpy.data.cameras.new('Lane_ortho');cam=bpy.data.objects.new(c.name,c);s.collection.objects.link(cam);c.type='ORTHO';c.ortho_scale=W;c.clip_end=1000;cam.location=(W/2,height/2,500);s.camera=cam
    return s
def mesh(name,pts,faces,cols,z=0,parent=None):
    m=bpy.data.meshes.new(name);m.from_pydata([(float(x),float(y),0.) for x,y in pts],[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);o.parent=parent;o.location.z=z
    a=m.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT')
    cc=[rgb(cols)]*len(pts) if isinstance(cols,str) else [rgb(c) if isinstance(c,str) else c for c in cols]
    a.data.foreach_set('color',[x for c in cc for x in c]);m.color_attributes.active_color=a;o['structured_2d_art']=True
    return o
def shape(name,pts,color,z,parent=None):return mesh(name,pts,[tuple(range(len(pts)))],color,z,parent)
def box(name,x,y,w,h,c,z,parent=None):
    return shape(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c,z,parent)
def seg(name,a,b,width,c,z,parent=None):
    a=V(*a);b=V(*b);d=b-a
    if d.length<.001:d=V(.001,0)
    q=V(-d.y,d.x).normalized()*width/2
    return shape(name,[a+q,b+q,b-q,a-q],c,z,parent)
def line(name,pts,width,c,z,parent=None):
    # One persistent native mesh per rope; no mesh rebuild during animation.
    v=[];f=[]
    for aa,bb in zip(pts,pts[1:]):
        a=V(*aa);b=V(*bb);d=b-a
        if d.length<.001:continue
        q=V(-d.y,d.x).normalized()*width/2;k=len(v);v.extend([a+q,b+q,b-q,a-q]);f.append((k,k+1,k+2,k+3))
    return mesh(name,v,f,c,z,parent)
def circle(name,x,y,r,c,z,parent=None,n=40):
    return shape(name,[(x+r*math.cos(j*math.tau/n),y+r*math.sin(j*math.tau/n)) for j in range(n)],c,z,parent)
def gradient(name,w,h,bottom,top,z,parent=None):
    return mesh(name,[(0,0),(w,0),(w,h),(0,h)],[(0,1,2,3)],[bottom,bottom,top,top],z,parent)
def glow(name,r,inner,outer,z,parent=None):
    n=64;rs=(.001,.18,.44,.72,1.);colors=[];pts=[];faces=[]
    a=rgb(inner);b=rgb(outer)
    for j,r0 in enumerate(rs):
        f=(0,.17,.57,.86,1)[j];c=tuple(mix(a[k],b[k],f) for k in range(4))
        for i in range(n):
            t=i*math.tau/n;pts.append((r*r0*math.cos(t),r*r0*math.sin(t)));colors.append(c)
    faces.extend((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(4) for i in range(n));faces.append(tuple(range(n)))
    return mesh(name,pts,faces,colors,z,parent)
def label(name,body,x,y,h,c,z=30,align='LEFT',maxw=None):
    cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.align_x=align;cu.space_line=.94
    for fontpath in ('/usr/share/fonts/truetype/lato/Lato-Black.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if Path(fontpath).exists():cu.font=bpy.data.fonts.load(fontpath,check_existing=True);break
    ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.location=(x,y,z);ob.color=rgb(c)
    bpy.context.view_layer.update();k=h/max(.001,ob.dimensions.y)
    if maxw:k=min(k,maxw/max(.001,ob.dimensions.x))
    ob.scale=(k,k,k);return ob
def as_vertex_colors():
    for ob in list(bpy.data.objects):
        if ob.type=='FONT':
            bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target='MESH')
        if ob.type=='MESH' and not ob.data.color_attributes.active_color:
            a=ob.data.color_attributes.new(name='Display_RGB',type='FLOAT_COLOR',domain='POINT');a.data.foreach_set('color',list(ob.color)*len(ob.data.vertices));ob.data.color_attributes.active_color=a
def key(o,prop,j,n):o.keyframe_insert(prop,index=j,frame=n+1)
def loc(o,x,y,n):o.location.x=x;o.location.y=y;key(o,'location',0,n);key(o,'location',1,n)
def rot(o,a,n):o.rotation_euler.z=a;key(o,'rotation_euler',2,n)
def scale(o,x,y,n):o.scale.x=x;o.scale.y=y;key(o,'scale',0,n);key(o,'scale',1,n)
def vis(o,show,n):o.hide_render=not show;o.keyframe_insert('hide_render',frame=n+1)
def visible_group(o,show,n):
    vis(o,show,n)
    for c in o.children:visible_group(c,show,n)
def background():
    gradient('night_canyon',W,H,'#07070F','#12172D',0)
    rng=random.Random(661)
    for layer,c,base in [(0,'#12172A',H-86),(1,'#101527',H-131),(2,'#0E1323',H-164)]:
        pts=[(-240,base)]+[(j*145-200,base+rng.randint(-38,32)) for j in range(12)]+[(1400,-10),(-240,-10)]
        shape('distant_rock_layer_'+str(layer),pts,c,.05+layer*.03)
    for j in range(8):
        x=rng.uniform(0,W);y=rng.uniform(H*.55,H-10);circle('distant_dust_'+str(j),x,y,rng.uniform(.6,1.1),'#34394B',.16,n=10)
def bridge(i,world):
    rng=random.Random(114+i);spans=[];debris=[]
    for j in range(COUNT):
        right=(j+1)*SPAN;left=j*SPAN;y0=deck(right)
        root=empty('SPAN_%03d_right_hinge'%j,world,(right,y0,0));root['world_span_index']=j;root['semantic']='bridge deck / two hand ropes / suspenders / post'
        def y(x):return deck(right+x)-y0
        # Distinct planks, beveled top face and end grain. Every board is a persistent object.
        for k in range(12):
            xx=-SPAN+k*SPAN/12;ww=SPAN/12-2
            a=(xx,y(xx));b=(xx+ww,y(xx+ww))
            seg('plank_%03d_%02d_side'%(j,k),a,b,10,'#493321',2.8,root)
            seg('plank_%03d_%02d_face'%(j,k),(a[0],a[1]+3.2),(b[0],b[1]+3.2),5.8,['#795538','#896245','#6F4C34'][rng.randrange(3)],2.9,root)
            seg('plank_grain_%03d_%02d'%(j,k),(xx+3,y(xx)+4),(xx+ww*.7,y(xx+ww*.7)+4),.7,'#AC8153',3.0,root)
            circle('fastener_%03d_%02d'%(j,k),xx+4,y(xx)+1.5,1.5,'#35251A',3.05,root,n=10)
        rail=[(-SPAN+SPAN*k/12,y(-SPAN+SPAN*k/12)+133) for k in range(13)]
        lower=[(x,q-178) for x,q in rail]
        line('rope_upper_dark_%03d'%j,rail,3.4,'#302D28',2.0,root)
        line('rope_upper_lit_%03d'%j,[(x,q-8) for x,q in rail],2.3,'#9B8B68',2.1,root)
        line('rope_lower_%03d'%j,lower,3.,'#6F654E',1.95,root)
        for k in range(1,6):
            xx=-SPAN+k*SPAN/6
            seg('suspender_%03d_%02d'%(j,k),(xx,y(xx)-45),(xx,y(xx)+131),.85,'#64594A',2.15,root)
        box('post_outline_%03d'%j,-6,-4,15,150,'#3D2B24',3.3,root)
        box('post_wood_%03d'%j,-4,-3,9,149,'#79583D',3.35,root)
        box('post_lit_%03d'%j,-3,0,2.3,145,'#A27B51',3.4,root)
        circle('post_cap_%03d'%j,0,143,5.5,'#846044',3.45,root)
        # Root failure is tied to measured progress front, not an arbitrary looping effect.
        crossing=64+952*(left+SPAN*.24)/END
        lo=-1.4;hi=36.0
        if crossing<=front(i,0):tb=-.5-(front(i,0)-crossing)/32
        else:
            for _ in range(24):
                m=(lo+hi)/2
                if front(i,max(0,m))<crossing:lo=m
                else:hi=m
            tb=(lo+hi)/2
        if j==COUNT-1 and i==0:tb=19.15
        root['break_time_seconds']=tb;spans.append((root,right,y0,tb,j))
        # Small wooden fragments fly from the failed left joint.
        for k in range(3):
            o=empty('FRAGMENT_%03d_%02d'%(j,k),world,(left+25+k*13,y(left-right)+y0,0))
            box('splinter',-rng.uniform(3,7),-2,rng.uniform(7,13),4,'#76563C',4,o)
            debris.append((o,left+25+k*13,deck(left),tb+.10+k*.04,(-1)**k*(25+25*k),80+30*k))
    return spans,debris
def animate_bridge(i,spans,debris):
    for o,right,y,tb,j in spans:
        hang=(i==0 and j==COUNT-1)
        times={0,N-1}
        for tt in (tb-.02,tb,tb+.25,tb+.55,tb+.85,tb+1.2,tb+1.7,tb+2.5,20.68,21.0,21.5,22.0,22.5,23.42,23.8,24.5):
            if 0<=tt<35.6:times.add(round(tt*FPS))
        for n in sorted(times):
            t=n/FPS;q=max(0,t-tb);turn=rad(88*smooth(q/.95))
            if hang:
                # The final wooden span detaches and drops away, leaving the anchored rope.
                drop=max(0,t-20.68);dy=-410*drop*drop;turn+=rad(18)*smooth(drop/.7)
            else:
                drop=max(0,q-.84);dy=-410*drop*drop;turn+=rad(18)*smooth(drop/.6)
            loc(o,right-(68*drop if hang else 0),y+dy,n);rot(o,turn,n)
    for o,x,y,tb,vx,vy in debris:
        ns={0,N-1}
        for dt in (0,.1,.3,.6,1.1,1.4):
            n=round((tb+dt)*FPS)
            if 0<=n<N:ns.add(n)
        for n in sorted(ns):
            q=n/FPS-tb;d=max(0,q)
            loc(o,x+vx*d,y+vy*d-470*d*d,n);rot(o,d*4.2+vx*.01,n);visible_group(o,0<=q<1.4,n)
def platform(world,i):
    rng=random.Random(901)
    pts=[(END,0),(END+2200,0),(END+2200,-1400),(END-20,-1400),(END-14,-800),(END+4,-560),(END-10,-400),(END+3,-230),(END,-100)]
    shape('far_cliff_solid',pts,'#20212B',1.2,world)
    box('platform_lip',END,0,2200,6,'#45464C',3,world)
    line('cliff_highlight',[(END,-1400),(END-14,-800),(END+4,-560),(END-10,-400),(END+3,-230),(END,-100),(END,0)],2,'#4D4D58',1.6,world)
    for j in range(16):
        x=END+rng.randrange(40,1500);y=-rng.randrange(25,500)
        seg('rock_fissure_'+str(j),(x,y),(x+rng.randrange(18,90),y+rng.randrange(-15,5)),1.3,'#181923',1.5,world)
    gx=END+(302 if i in (0,2) else 557);gh=110 if i in (0,2) else 141;arm=126 if i in (0,2) else 172
    box('barrier_post',gx-6,0,12,gh+3,'#50515C',3.1,world)
    box('barrier_post_shadow',gx+2,0,4,gh+3,'#33343F',3.15,world)
    gate=empty('CTL_barrier_hinge',world,(gx,gh,0))
    box('barrier_arm_dark',-arm,-7,arm,14,'#20222B',7,gate)
    for j in range(8):box('barrier_stripe_'+str(j),-arm+2+j*(arm-4)/8,-5,(arm-4)/8,10,'#ECE9E7' if j%2 else '#C52B39',7.1,gate)
    circle('barrier_pivot',0,0,7,'#30333D',7.2,gate)
    lx=END+(352 if i in (0,2) else 700);lh=182 if i in (0,2) else 266
    box('lamp_pole',lx-4,0,8,lh+4,'#42424A',3,world)
    lamp=glow('warm_lamp_radial',95,'#645037','#121526',.8,world);lamp.location.x=lx;lamp.location.y=lh
    circle('lamp_bulb',lx,lh,5.5,'#FFE5A4',4,world)
    bx=END+(435 if i in (0,2) else 795);sh=115 if i in (0,2) else 175
    box('sensor_post',bx-5,0,10,sh,'#3B3B46',3,world);circle('sensor_red',bx,sh,6.3,'#F44846',4,world)
    return gate
def guard_hat(rig):
    cap=empty('GUARD_cap',rig.head,(0,0,0));cap.rotation_euler.z=-math.pi/2
    shape('uniform_cap_crown',[(-26,23),(-17,32),(13,34),(27,26),(24,19),(-23,19)],'#4A5265',12,cap)
    box('uniform_cap_band',-23,13,46,7,'#242A37',12.1,cap)
    shape('uniform_cap_visor',[(-29,13),(24,13),(18,8),(-23,8)],'#202531',12.2,cap)
    circle('uniform_cap_badge',-6,24,4.2,'#E0C675',12.3,cap)
def make_bag(world):
    bag=empty('CTL_bag',world,(0,0,0))
    shape('pouch_outline',[(-15,-19),(15,-19),(20,4),(12,17),(-10,17),(-19,4)],'#715C40',8,bag)
    shape('pouch_canvas',[(-12,-16),(12,-16),(17,3),(10,14),(-8,14),(-16,3)],'#BBA179',8.05,bag)
    box('pouch_tie',-9,12,18,5,'#846D50',8.1,bag)
    box('pouch_handle',-5,17,10,6,'#D6BE91',8.15,bag)
    circle('pouch_badge',0,-2,6,'#F2DCA6',8.2,bag)
    return bag
def birds(world,i):
    out=[]
    for j in range(10):
        root=empty('BIRD_%02d_body'%j,world,(0,0,0));col=['#B8BEC9','#D4D7DE','#8E98AA'][j%3]
        shape('bird_body',[(-11,-2),(-4,3),(8,2),(14,0),(5,-3),(-5,-4)],col,12,root)
        left=empty('BIRD_%02d_wingA'%j,root,(-3,0,0));right=empty('BIRD_%02d_wingB'%j,root,(2,0,0))
        shape('wingA',[(-1,0),(-14,13),(-27,8),(-21,4),(-12,1),(0,-2)],col,12.1,left)
        shape('wingB',[(0,0),(10,13),(24,16),(17,7),(6,1),(0,-2)],'#CDD0D6',12.15,right)
        out.append((root,left,right))
    return out
def bird_pose(birds0,p,i,t,n):
    start=(14.25,14.25,13.7,13.9)[i]
    for j,(root,l,r) in enumerate(birds0):
        age=t-start-j*.075;alive=0<=age<2.85
        first=math.ceil((start+j*.075)*FPS);last=math.ceil((start+j*.075+2.85)*FPS)
        if not alive and n not in (0,first-1,last,N-1):continue
        if not alive:
            loc(root,-20000,-20000,n);continue
        u=clamp(age/2.85);h=p['head']
        x=h.x+mix(420,-260,u)+44*math.sin(age*5+j*1.7);y=h.y+110+48*math.sin(age*3.2+j*1.2)-85*math.exp(-((age-1.0)/.38)**2)
        loc(root,x,y,n);scale(root,.55+(j%4)*.14,.55+(j%4)*.14,n)
        rot(root,-.22+math.sin(age*4+j)*.16,n);f=rad(40)*math.sin(age*math.tau*5+j);rot(l,f,n);rot(r,-f,n)

def dialogue(i):
    return [
[(16.55,17.4,"I've had enough."),(20.65,21.65,"Worth it."),(23.85,25.85,"You're not allowed\nthrough yet.")],
[(7.45,8.75,"GET UP."),(14.45,15.45,"I'm not stopping."),(27.88,28.8,"You're not allowed\nthrough yet."),(28.88,29.45,"MOVE.")],
[(3.5,4.65,"Keep the pace."),(10.72,11.7,"Just in case."),(29.85,32.05,"You're not allowed\nthrough yet."),(33.05,33.65,"Go ahead.")],
[(.65,2.5,"This is easy!"),(13.6,14.8,"Get off me!"),(14.9,16.15,"I need a break...")]][i]
def ui(i):
    color=COLORS[i]
    # Screen fixed rank/runner color and measured progress; frame stays 1080x378.
    box('lane_upper_caption_back',0,H-45,W,45,'#101223',21)
    circle('lane_color_dot',24,H-27,7.5,color,23)
    label('lane_name',NAMES[i],44,H-39,28,color,24)
    suffix=label('result_label',' - '+RESULTS[i],286 if i==2 else 272,H-36,18,'#D2D0CA',24)
    vis(suffix,False,0);vis(suffix,False,2080);vis(suffix,True,2081)
    box('lower_separator',0,0,W,1.5,color,22)
    box('progress_baseline',64,14,952,4,'#35323C',22)
    bar=box('collapse_progress',0,14,1,4,'#FF6335',23);bar.location.x=64
    circle('finish_flag_tip',1018,20,2,'#E0DFDD',23)
    seg('finish_flag_pole',(1018,10),(1018,26),1.8,'#F0EFEE',23)
    shape('finish_flag',[(1018,26),(1030,22),(1018,19)],'#EEEEEC',23)
    d=circle('runner_progress_dot',0,0,4.9,color,25);d.location.y=16
    hot=box('collapse_front_tick',-2,-6,4,12,'#FFD2AB',24);hot.location.y=16
    boxes=[]
    for j,(a,b,msg) in enumerate(dialogue(i)):
        height=(56 if '\n' in msg else 32) if i in (0,2) and a>=23 else (34 if '\n' in msg else 20)
        if i==0 and 20.6<a<21.0:height=28
        ob=label('dialogue_%02d'%j,msg,0,0,height,'#F1EFEB',32,maxw=420)
        vis(ob,False,0);vis(ob,True,round(a*FPS));vis(ob,False,min(N-1,round(b*FPS)))
        boxes.append((a,b,ob))
    return bar,d,hot,boxes
def lane(i,out,first=0,last=N-1):
    s=cfg(H);background();world=empty('WORLD_lane_%d'%i)
    spans,debris=bridge(i,world);animate_bridge(i,spans,debris);gate=platform(world,i)
    if i==0:
        # A single persistent native rope is anchored to the cliff edge.
        pts=[(rescue_rope_x(-k*8),-k*8) for k in range(91)]
        rope=line('RESCUE_anchored_rope_shadow',pts,3.3,'#302B28',4.0,world)
        rope_lit=line('RESCUE_anchored_rope_lit',pts,1.5,'#A99A7C',4.1,world)
        for ob in (rope,rope_lit):
            vis(ob,False,0);vis(ob,False,1151);vis(ob,True,1152);vis(ob,True,1407);vis(ob,False,1408)
    rig=CalibratedRig(NAMES[i],COLORS[i],{'scale':1.,'dimensions':D},V(0,0));rig.root.parent=world
    guard=CalibratedRig('GUARD','#A5A9B2',{'scale':1.,'dimensions':D},V(0,0));guard.root.parent=world;guard_hat(guard)
    # Keep injury signifiers abstract, as in the supplied stick figure video.
    mark=empty('head_injury_symbol',rig.head,(0,0,0));mark.rotation_euler.z=-math.pi/2
    shape('abstract_red_mark',[(5,16),(15,13),(15,5),(9,2),(5,5),(2,11)],'#A92D3B',11.5,mark)
    hurt=(15.9,6.45,100.,100.)[i]
    visible_group(mark,False,0)
    if hurt<35.6:visible_group(mark,True,round(hurt*FPS))
    halo=glow('character_soft_glow',79,('#263321','#3A202C','#1B2B50','#3D3120')[i],'#101424',.22,world)
    bag=make_bag(world) if i==2 else None
    flock=birds(world,i);bar,d,hot,messages=ui(i)
    rings=[]
    if i<2:
        for j in range(3):
            ob=empty('IMPACT_ring_%d'%j,world,(END+280,135,0))
            pts=[(math.cos(k*math.tau/64)*50,math.sin(k*math.tau/64)*36) for k in range(65)]
            line('impact_arc',pts,2.4,'#CBCED8',16,ob)
            rings.append(ob)
    if i==0:
        # Short screen-space native lines behind the two actors; no image effects.
        for j in range(15):
            a=math.tau*j/15+0.13;dx,dy=math.cos(a),math.sin(a)
            inner=108+16*(j%3);outer=170+26*(j%4)
            streak=seg('IMPACT_speedline_%02d'%j,(584+dx*inner,185+dy*inner*.54),(584+dx*outer,185+dy*outer*.54),1.6+(j%2)*.7,'#495061',.38)
            vis(streak,False,0);vis(streak,False,1529);vis(streak,True,1530);vis(streak,True,1643);vis(streak,False,1644)
    flash=box('impact_flash',0,0,W,H,'#B8B8C0',19)
    vis(flash,False,0)
    impact_times=(26.17,26.82,27.02) if i==0 else (29.77,30.06) if i==1 else ()
    for tt in impact_times:
        vis(flash,True,round(tt*FPS));vis(flash,False,round(tt*FPS)+2)
    samples=[]
    for n in range(N):
        t=n/FPS;p=character(i,t);gp=guard_pose(i,t)
        for side in SIDES:
            for key0,lengths in [(side+'_leg',(TH,SH)),(side+'_arm',(UP,FO))]:
                q=p[key0]
                assert all(abs((q[j+1]-q[j]).length-lengths[j])<.025 for j in range(2)),(i,n,key0)
        # All controllers store actual editable joint animation; no frame-dependent meshes.
        rig.bake_pose(p,n+1)
        guard_start=(22.9,26.5,28.3,35.6)[i]
        if n==0 or n==max(0,round(guard_start*FPS)-1) or t>=guard_start:guard.bake_pose(gp,n+1)
        sx=measure(HEAD_X[i],t);sy=measure(HEAD_Y[i],t);sc=clamp(measure(HEAD_R[i],t)/20.,.41,1.39)
        if i==0 and 19.0<=t<=23.8:
            sc=mix(sc,clamp(keys(RESCUE_ZOOM,t,1)/20.,.41,1.39),win(t,19.0,19.25,23.48,23.8))
        if i==0 and 25.30<=t<=28.20:
            z=kick_blend(t)
            sx=mix(sx,keys(KICK_CAM,t,1),z);sy=mix(sy,keys(KICK_CAM,t,2),z)
            sc=mix(sc,clamp(keys(KICK_CAM,t,3)/20.,.41,1.90),z)
        if i==3 and t>18.7:
            # When Motivation falls the camera follows the surviving deck/collapse front.
            cx=min(END+290,END*(front(i,t)-64)/952.+550);cy=93;sc=.70
        else:
            cx=p['head'].x-(sx-W/2)/sc;cy=p['head'].y-(H/2-sy)/sc
        loc(world,W/2-cx*sc,H/2-cy*sc,n);scale(world,sc,sc,n)
        loc(halo,p['head'].x,(p['head'].y+p['shoulder'].y)*.5,n)
        if i==3 and t>19.2:loc(rig.root,-30000,-30000,n)
        if bag:
            if t<10.08:pos=V(path(2,10.08)+18,deck(path(2,10.08))+19)
            else:pos=p['near_arm'][2]-V(0,20)
            loc(bag,pos.x,pos.y,n);rot(bag,.11*math.sin(t*13)*win(t,10.1,10.5,29.5,30),n)
        theta=rad(78)*smooth((t-33.15)/.5) if i==2 else rad(65)*smooth((t-30.1)/.55) if i==1 else rad(78)*smooth((t-28.45)/.45) if i==0 else 0.
        rot(gate,theta,n)
        if i==0:scale(gate,1-.62*smooth((t-28.45)/.45),1,n)
        bird_pose(flock,p,i,t,n)
        bar.scale.x=max(.001,front(i,t)-64);key(bar,'scale',0,n);loc(d,dot(i,t),16,n);loc(hot,front(i,t),16,n)
        for a,b,ob in messages:
            if a-.1<=t<=b+.1:
                x=clamp(sx+38 if 'allowed' in ob.data.body else sx-65,85,720)
                y=clamp(H-sy+28,75,H-64);loc(ob,x,y,n)
        for j,o in enumerate(rings):
            center=(26.17,26.36,26.78)[j] if i==0 else 29.7+j*.19
            age=t-center
            duration=.48 if i==0 else .37
            u=clamp(age/duration);v=.22+u*3.6
            if i==0:
                cp=end_pose(0,center)
                hit=cp['near_arm'][2] if j<2 else cp['near_leg'][2]
                loc(o,hit.x,hit.y,n)
            else:loc(o,END+282+15*j,134+10*j,n)
            scale(o,v,v,n);rot(o,age*7+j*.4,n)
            if not 0<=age<duration:loc(o,-20000,-20000,n)
        if n%60==0:samples.append({'frame':n,'head_world':[float(p['head'].x),float(p['head'].y)],'camera_screen_target':[sx,sy,sc],'collapse':front(i,t),'dot':dot(i,t)})
    for r in (rig,guard):
        for k,o in r.ctl.items():
            if o.animation_data and o.animation_data.action:o.animation_data.action.name='ACT_'+r.name+'_'+k+'_FALLING_BRIDGE'
    as_vertex_colors()
    assert not any(im.source in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    assert all(all(abs(v.co.z)<1e-6 for v in o.data.vertices) for o in bpy.data.objects if o.type=='MESH')
    s.frame_set(1);bpy.context.view_layer.update()
    blend=out/'lane.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend));s=bpy.context.scene
    # Reopen and verify structural joint lengths at representative action boundaries.
    maxlen=0.
    for n in (0,350,420,540,600,900,1040,1200,1380,1500,1620,1800,1980,2135):
        s.frame_set(n+1);bpy.context.view_layer.update();sc=bpy.data.objects['WORLD_lane_%d'%i].scale.x
        for name in (NAMES[i],'GUARD'):
            pre='CTL_'+name+'_'
            for side in SIDES:
                for a,b,L in [('thigh','knee',TH),('knee','ankle',SH),('upper','elbow',UP),('elbow','wrist',FO)]:
                    # Motivation root is hidden offscreen after its fall; still fixed in world space.
                    maxlen=max(maxlen,abs((xy(pre+side+'_'+a)-xy(pre+side+'_'+b)).length/sc-L))
    assert maxlen<.15,maxlen
    rec={'reference':'user provided Falling Bridge','lane':i,'name':NAMES[i],'frames':N,'fps':FPS,'resolution':[W,H],
         'blend_sha256':hashlib.sha256(blend.read_bytes()).hexdigest(),'objects':len(bpy.data.objects),'first':first,'last':last,
         'planar_only':True,'no_reference_images':True,'max_sampled_limb_length_error_world':maxlen,'samples':samples}
    (out/'receipt.json').write_text(json.dumps(rec,indent=2))
    risk=[0,240,360,420,600,900,1020,1080,1200,1320,1440,1560,1620,1680,1800,1920,2040,2100,2135]
    frames=out/'frames';frames.mkdir(exist_ok=True)
    risk={n for n in risk if first<=n<=last}|{first,last}
    for n in sorted(risk)+[j for j in range(first,last+1) if j not in risk]:
        s.frame_set(n+1);s.render.filepath=str(frames/f'{n:06d}.png');bpy.ops.render.render(write_still=True)
        if n%60==0:print('LANE',i,'FRAME',n,flush=True)
def titles(out):
    s=cfg(246);gradient('title_background',W,246,'#12101B','#08080F',0)
    label('title_white','WHO ESCAPES THE',W/2,126,57,'#F2F1EE',3,'CENTER',1000)
    label('title_orange','COLLAPSING BRIDGE?',W/2,47,64,'#FF992F',3,'CENTER',1020)
    as_vertex_colors();s.render.filepath=str(out/'header.png');bpy.ops.render.render(write_still=True)
    s=cfg(246);gradient('end_title_background',W,246,'#12101B','#08080F',0)
    label('question_white','WHICH ONE ARE',489,86,58,'#F1F1EE',3,'CENTER',730)
    label('question_orange','YOU?',847,86,58,'#FF992F',3,'CENTER',260)
    as_vertex_colors();s.render.filepath=str(out/'header_end.png');bpy.ops.render.render(write_still=True)
    s=cfg(162);gradient('footer_background',W,162,'#030303','#08070D',0)
    as_vertex_colors();s.render.filepath=str(out/'footer.png');bpy.ops.render.render(write_still=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--lane',type=int,required=True);ap.add_argument('--out',required=True);ap.add_argument('--first',type=int,default=0);ap.add_argument('--last',type=int,default=N-1)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.edit.keyframe_new_interpolation_type='LINEAR'
    assert 0<=a.first<=a.last<N
    if a.lane==0 and a.first==0:titles(out)
    lane(a.lane,out,a.first,a.last)
if __name__=='__main__':main()
