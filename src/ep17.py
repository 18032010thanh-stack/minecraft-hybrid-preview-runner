"""EP17 THE LAST LIGHT. Original story, 70 seconds, exact 60 fps.
Screen-space EP01 skeleton lengths. Fixed-world gait/ladder/beam contacts.
Seven editorial shots, no footage retiming or copied frames."""
from math import sin,cos,pi,sqrt,hypot,floor,dist,isfinite
from src.motion import HEAD_RADIUS,LINE_WIDTH,FULL_CHAINS,clamp,smooth
from src.ep16 import add,v,mix,ease
FPS=60
N_FRAMES=4200
CUTS=(0,6,18,28,39,50,63,70)
GAPS={1:((620,772),(1500,1670),(2550,2720)),4:((480,630),(1360,1510),(2260,2430))}
def lerp(a,b,u):return (mix(a[0],b[0],u),mix(a[1],b[1],u))
def ik(a,b,l1,l2,side):
    dx,dy=b[0]-a[0],b[1]-a[1];d=hypot(dx,dy)
    assert abs(l1-l2)+.0001<d<l1+l2-.0001,(a,b,d,l1,l2)
    ex,ey=dx/d,dy/d;q=(l1*l1-l2*l2+d*d)/(2*d);hh=sqrt(max(0.,l1*l1-q*q))*side
    return (a[0]+q*ex-hh*ey,a[1]+q*ey+hh*ex)
def bounded(a,b,limit=153.8):
    dx,dy=b[0]-a[0],b[1]-a[1];d=hypot(dx,dy)
    if d>limit:return (a[0]+dx*limit/d,a[1]+dy*limit/d)
    if d<2:return (a[0]+2,a[1])
    return b
def run_distance(s,fast=False):
    # Integral of a positive, nonconstant speed; distinct rhythms by shot.
    return (270 if fast else 248)*s+(34 if fast else 42)*sin(1.45*s)+17*sin(3.15*s)
def gap_arc(x,scene):
    height=0.;near=0.
    for a,b in GAPS.get(scene,()):
        c=(a+b)/2;u=clamp(1-abs(x-c)/225)
        height=max(height,(132 if scene==1 else 151)*sin(pi*u/2)**2)
        near=max(near,u)
    return height,near
def gait(x,scene,blend=1.):
    jump,near=gap_arc(x,scene);stride=158.;ph=x/stride
    hip=(x,-157-jump+blend*3.2*cos(4*pi*ph))
    targets={};contacts=[]
    for k,off in [('l',0.),('r',.5)]:
        u=ph+off;i=floor(u);q=u-i;base=(i-off+.24)*stride
        w=clamp((q-.50)/.50)
        ax=base+stride*smooth(w);lift=43*sin(pi*w)**2
        # Tuck during flight but retain the world-planted gait outside jump.
        tuck=sin(pi*min(1,near))**2*near
        ay=-11-lift-jump-23*tuck
        ax=mix(ax,x+(-39 if k=='l' else 43),.52*near)
        targets['ankle_'+k]=(ax,ay)
        if q<=.50 and jump<1e-8:contacts.append('ankle_'+k)
        targets['arm_'+k]=(sin(2*pi*(ph+off)),cos(2*pi*(ph+off)))
    return hip,targets,contacts,.37+.085*sin(2*pi*ph),jump
def walk_pose(root,s,scene,stand=0.):
    hip,t,c,lean,jump=gait(root,scene)
    if stand>0:
        hip=lerp(hip,(root,-166),stand);lean=mix(lean,.08,stand)
        for k,sg in [('l',-1),('r',1)]:
            t['ankle_'+k]=lerp(t['ankle_'+k],(root+sg*31,-11),stand)
            t['arm_'+k]=lerp(t['arm_'+k],(0.,0.),stand)
        if stand>.00001:c=[]
    return hip,t,c,lean,jump
def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    t=n/FPS;sc=next(i for i in range(7) if t<CUTS[i+1]);s=t-CUTS[sc];L=CUTS[sc+1]-CUTS[sc]
    core=None;held=False;power=ease(61.1,63.0,t);lever=0.;socket=(74.,-235.);contacts=[];targets={};jump=0.;stage='';scale=1.52
    if sc==0:
        root=-48+run_distance(max(0.,s-4.2))*.72
        moving=ease(4.0,4.7,s)
        hip,targets,contacts,lean,jump=walk_pose(root,s,0,1-moving)
        camx=max(0.,root-110.);camy=0.;screenx=500.;screeny=1330.;scale=1.66
        stage='PICKUP'
    elif sc in (1,4):
        root=run_distance(s,sc==4);hip,targets,contacts,lean,jump=gait(root,sc)
        camx=root+37;camy=-.20*jump;screenx=455.;screeny=1340.;scale=1.57 if sc==1 else 1.45
        stage='JUMP' if jump>8 else 'SPRINT'
    elif sc==2:
        root=-82.;d=133*s+24*sin(1.5*s)+8*sin(3.1*s)
        hip=(root+2*sin(2*pi*d/120),-d-156.);lean=.22
        for k,off in [('l',0.),('r',.5)]:
            u=d/120+off;i=floor(u);ph=u-i;w=clamp((ph-.64)/.36)
            handy=-120*(i-off)-300-120*smooth(w)
            footy=-120*(i-off)-120-120*smooth(w)
            # Both anchor levels are exact 60-unit ladder rungs.
            targets['wrist_'+k]=(0.+(-12 if k=='l' else 12),handy)
            targets['ankle_'+k]=(-4-25*sin(pi*w)**2,footy)
            if ph<=.64:contacts+=['wrist_'+k,'ankle_'+k]
        camx=-35;camy=-d;screenx=540.;screeny=1300.;scale=1.65;stage='LADDER'
    elif sc==3:
        root=177*s+34*sin(1.7*s)+10*sin(3.2*s);ph=root/140
        hip=(root,110+4*cos(2*pi*ph));lean=.12+.11*sin(2*pi*ph)
        for k,off in [('l',0.),('r',.5)]:
            u=ph+off;i=floor(u);q=u-i;w=clamp((q-.62)/.38)
            targets['wrist_'+k]=((i-off+.5)*140+140*smooth(w),-107+36*sin(pi*w)**2)
            targets['ankle_'+k]=(root+(-30 if k=='l' else 30)+40*sin(2*pi*u),hip[1]+135-17*cos(2*pi*u))
            if q<=.62:contacts.append('wrist_'+k)
        camx=root+12.;camy=0.;screenx=510.;screeny=980.;scale=1.6;stage='TRAVERSE'
    elif sc==5:
        # Smoothly approach the fixed console then plant feet and install the core.
        root=-1000+945*ease(0,4.1,s)
        hip,targets,contacts,lean,jump=walk_pose(root,s,5,ease(3.4,4.1,s))
        camx=min(0.,root+55);camy=0.;screenx=485.;screeny=1360.;scale=1.63;stage='INSTALL' if s>=4.1 else 'SPRINT'
        lever=ease(9.4,11.15,s)
    else:
        root=-50.;hip=(root,-166);lean=.06
        for k,sg in [('l',-1),('r',1)]:targets['ankle_'+k]=(root+sg*34,-11)
        camx=55+70*ease(0,3.4,s);camy=0.;screenx=480.;screeny=1410.;scale=mix(1.65,.98,ease(0,3.8,s));stage='RESTORE'
    chest=add(hip,(92*sin(lean),-92*cos(lean)));neck=add(chest,(12*sin(lean),-12*cos(lean)));head=add(neck,(8+8*sin(lean),-38))
    pts={'pelvis':hip,'chest':chest,'neck':neck,'head':head}
    waist=add(hip,(29,-15));pickup=(65.,-208.)
    for k,sg in [('l',-1),('r',1)]:
        hp=add(hip,(sg*6,0));sh=add(chest,(sg*7,0))
        an=targets['ankle_'+k]
        knee=ik(hp,an,84,84,-1)
        if 'wrist_'+k in targets:wr=targets['wrist_'+k]
        else:
            a,b=targets.get('arm_'+k,(0.,0.))
            wr=add(sh,(12+sg*9-72*a,104+18*b))
            if jump>0:wr=lerp(wr,add(sh,(70 if k=='r' else -65,35)),ease(0,90,jump))
            if k=='r' and sc==0:
                reach=ease(1.15,2.6,s);bring=ease(2.8,4.0,s)
                wr=lerp(wr,lerp(pickup,waist,bring),reach*(1-ease(4.0,4.7,s)))
                if s<2.6:core=pickup
                elif s<4.0:core=wr;held=True
            if k=='r' and sc==5:
                take=ease(4.1,5.3,s);insert=ease(5.4,8.3,s);release=ease(8.3,9.15,s)
                wr=lerp(wr,lerp(waist,socket,insert),take*(1-release))
                if 5.3<=s<8.3:core=wr;held=True
                elif s>=8.3:core=socket
                press=(74.,-174-51*lever)
                wr=lerp(wr,press,ease(8.9,9.4,s)*(1-ease(11.4,12.2,s)))
            if sc==6:
                raise_=ease(1.1,2.6,s)*(1-.38*ease(4.8,6.6,s))
                wr=lerp(wr,add(sh,(sg*86,-120 if k=='r' else -69)),raise_)
        wr=bounded(sh,wr)
        el=ik(sh,wr,77,78,(-1 if sc==2 else (1 if k=='r' else -1)) if sc in (2,3) else 1)
        pts.update({'hip_'+k:hp,'knee_'+k:knee,'ankle_'+k:an,'shoulder_'+k:sh,'elbow_'+k:el,'wrist_'+k:wr})
    if core is None:core=socket if sc==6 else waist
    if held:core=pts['wrist_r']
    if sc==0 and s<2.6:core=pickup
    if sc==5 and s>=8.3:core=socket
    if sc==6:core=None
    def project(p):return (screenx+(p[0]-camx)*scale,screeny+(p[1]-camy)*scale)
    return {'frame':n,'time':t,'scene':sc,'local':s,'state':stage,'root':root,'hip':hip,'camera':(camx,camy),'scale':scale,'project':project,'points':{k:project(p) for k,p in pts.items()},'world':pts,'contacts':contacts,'core':core,'held':held,'power':power,'lever':lever,'jump':jump,'screen':(screenx,screeny)}
def qa():
    maxbone=0.;maxstep=0.;maxdrift=0.;mingap=1000.;old=None;steps=0;poses={};foot_events=[];contact_error=0.
    for n in range(N_FRAMES):
        f=evaluate_frame(n);p=f['world'];sc=f['scene'];poses[f['state']]=poses.get(f['state'],0)+1
        for k in ('l','r'):
            for a,b,L in [('shoulder','elbow',77),('elbow','wrist',78),('hip','knee',84),('knee','ankle',84)]:
                maxbone=max(maxbone,abs(dist(p[a+'_'+k],p[b+'_'+k])-L))
            an=p['ankle_'+k]
            if sc in (0,1,4,5,6):
                assert an[1]<=-10.999,(n,'floor',an)
                for a,b in GAPS.get(sc,()):
                    if a<=an[0]<=b:mingap=min(mingap,-11-an[1])
            if sc==2:
                for name in ('wrist_'+k,'ankle_'+k):
                    if name in f['contacts']:contact_error=max(contact_error,abs(p[name][1]-round(p[name][1]/60)*60))
            if sc==3 and 'wrist_'+k in f['contacts']:contact_error=max(contact_error,abs(p['wrist_'+k][1]+107),abs(p['wrist_'+k][0]-round(p['wrist_'+k][0]/70)*70))
        for k,(x,y) in f['points'].items():
            assert isfinite(x+y) and 12<x<1068 and 340<y<1640,(n,k,x,y)
        if old and old['scene']==sc:
            maxstep=max(maxstep,max(dist(p0,old['points'][k]) for k,p0 in f['points'].items()))
            for k in f['contacts']:
                if k in old['contacts']:maxdrift=max(maxdrift,dist(p[k],old['world'][k]))
                else:
                    steps+=1
                    if k.startswith('ankle'):foot_events.append([n,k,sc])
        old=f
    assert maxbone<1e-7 and maxstep<50 and maxdrift<1e-6 and contact_error<1e-6 and mingap>12,(maxbone,maxstep,maxdrift,contact_error,mingap)
    for n in range(3564,3669):
        f=evaluate_frame(n);s=f['local']
        assert dist(f['world']['wrist_r'],(74.,-174-51*f['lever']))<1e-6,(n,'switch contact')
    assert evaluate_frame(0)['power']==0 and evaluate_frame(N_FRAMES-1)['power']==1
    return {'frames':N_FRAMES,'fps':FPS,'seconds':70,'scene_cuts':CUTS,'states':poses,'max_bone_error':maxbone,'max_screen_joint_step_excluding_cuts':maxstep,'max_planted_drift':maxdrift,'max_rung_error':contact_error,'minimum_gap_ankle_clearance':mingap,'contact_events':steps,'foot_events':foot_events,'scope':'analytic, does not prove aesthetics or every collision'}
if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
