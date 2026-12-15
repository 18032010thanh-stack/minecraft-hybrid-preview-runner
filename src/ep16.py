"""EP16 THE WEIGHT: one original narrative, inherited EP01 stickman dimensions.
All motion in world pixels. Grounded gait and two-bone IK; no generated images.
"""
from math import sin,cos,pi,sqrt,hypot,floor,atan2,dist
from src.motion import HEAD_RADIUS,LINE_WIDTH,FULL_CHAINS,two_bone,clamp,smooth
FPS=60
N_FRAMES=1920
SUMMIT=4391.
GOAL_STORY=46.
# Physical time versus narrative time: no post-render speed-up.
TIME_MAP=((0.,0.),(1.3,2.8),(4.,8.),(7.,13.),(9.4,19.5),(11.8,23.),(12.7,26.3),(16.,30.),(20.,36.),(24.,42.),(27.5,46.),(32.,50.))
def story_time(t):
    for (a,x),(b,y) in zip(TIME_MAP,TIME_MAP[1:]):
        if t<=b:return x+(y-x)*(t-a)/(b-a)
    return 50.
def play_time(t):
    for (a,x),(b,y) in zip(TIME_MAP,TIME_MAP[1:]):
        if t<=y:return a+(b-a)*(t-x)/(y-x)
    return 32.
S=1.42
SCREEN_X=715.
SCREEN_GROUND=1350.
R=137.
STRIDE=132.
KNOTS=((0,0),(1.3,0),(2.5,180),(4,480),(7,1060),(8.5,1350),(9.4,1420),(11.8,920),(12.0,920),(12.7,950),(14,1170),(16,1550),(18,1920),(20,2420),(22,3030),(24,3660),(26,4210),(27.5,SUMMIT),(32.,SUMMIT))
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def v(a,l):return (cos(a)*l,sin(a)*l)
def mix(a,b,u):return a+(b-a)*u
def ease(a,b,t):return smooth(clamp((t-a)/(b-a)))
def slopes():
    d=[(b[1]-a[1])/(b[0]-a[0]) for a,b in zip(KNOTS,KNOTS[1:])]
    return [0.]+[2*a*b/(a+b) if a*b>0 else 0. for a,b in zip(d,d[1:])]+[0.]
M=slopes()
def progress(t):
    for i,((a,x),(b,y)) in enumerate(zip(KNOTS,KNOTS[1:])):
        if t<=b:
            u=clamp((t-a)/(b-a));dt=b-a
            return (2*u**3-3*u*u+1)*x+(u**3-2*u*u+u)*dt*M[i]+(-2*u**3+3*u*u)*y+(u**3-u*u)*dt*M[i+1]
    return KNOTS[-1][1]
def ground(x):
    q=clamp(x-3600.,0.,420.)
    return -.18*x if x<=3600 else -648.-.18*(q-q*q/840)
PRIZE_AT=(SUMMIT-200.,ground(SUMMIT-200.)-220.)
def grade(x):
    return -.18*(1-clamp((x-3600)/420))
def foot(root,k,stop):
    u=root/STRIDE+(0 if k=='l' else .5);i=floor(u);phase=u-i
    base=(i-(0 if k=='l' else .5)+.19)*STRIDE
    q=clamp((phase-.62)/.38);lift=35*sin(pi*q)**2
    x=base+STRIDE*smooth(q)
    # At the summit move into a stable symmetric stance only during the final settle.
    # Preserve the existing foot anchor while fully planted.
    return (x,ground(x)-11*sqrt(1+grade(x)**2)-lift),lift<1e-7
def stone(anchor):
    d=grade(anchor);q=sqrt(1+d*d)
    return anchor+R*d/q,ground(anchor)-R/q
def choose_elbow(a,b):
    # Continuous signed perpendicular: never choose an elbow by per-frame sort.
    dx,dy=b[0]-a[0],b[1]-a[1];d=hypot(dx,dy);ex,ey=dx/d,dy/d
    q=(77*77-78*78+d*d)/(2*d);h=sqrt(max(0.,77*77-q*q))
    return (a[0]+q*ex-h*ey,a[1]+q*ey+h*ex)
def arm_target(sh,target):
    d=dist(sh,target)
    if d>=154.8:
        z=154.8/d;target=(sh[0]+(target[0]-sh[0])*z,sh[1]+(target[1]-sh[1])*z)
    if d<1.01:target=(sh[0]+1.01,sh[1])
    return target
def evaluate_frame(n):
    assert 0<=n<N_FRAMES
    pt=n/FPS;t=story_time(pt);anchor=progress(pt);cx,cy=stone(anchor)
    grip=ease(1.65,2.8,t)*(1-ease(46.25,47.5,t))
    retreat=ease(46.2,48.1,t)
    setback=ease(19.1,20.3,t)*(1-ease(23.2,24.7,t))
    fatigue=ease(22.6,23.8,t)*(1-ease(26.15,28.0,t))
    drive=ease(27.4,38.0,t)*(1-ease(44.0,46.2,t))
    root=anchor-mix(397,355-28*(1+grade(anchor)/.18),ease(0.10,2.8,t))+34*retreat
    breath=sin(2*pi*pt/1.75);step=sin(2*pi*root/STRIDE)
    # Hip sits low while bracing; head leads the uphill push.
    hip=(root,ground(root)-146+grip*(2+8*setback+6*fatigue-3*drive)+2.3*step+1.1*breath)
    theta=pi/2+grip*(.79+.095*drive-.14*setback+.06*fatigue+.045*step)
    chest=add(hip,v(theta,-92));neck=add(chest,v(theta,-12))
    head=add(neck,v(-pi/2+.12+.28*grip+.15*fatigue-.24*retreat,38))
    points={'pelvis':hip,'chest':chest,'neck':neck,'head':head}
    contacts=[];hands=[]
    for k,sign in [('l',-1),('r',1)]:
        hp=add(hip,(sign*6,0));sh=add(chest,(sign*7,0))
        an,planted=foot(root,k,retreat)
        if planted:contacts.append('ankle_'+k)
        knee=two_bone(hp,an,'r',84,84)
        wy=cy+(-30 if k=='l' else 15);wx=cx-sqrt((R+LINE_WIDTH/2)**2-(wy-cy)**2)
        hand=(wx,wy)
        swing=sin(2*pi*(root/STRIDE+(0 if k=='l' else .5)))
        relaxed=add(sh,(17+30*swing*(1-retreat),124-14*abs(swing)*(1-retreat)))
        # The right hand takes the unlocked cup by its stem and lifts it.
        if k=='r' and t>=46.25:
            lift=ease(47.50,49.10,t)
            raised=add(sh,(62.,-135.))
            relaxed=(mix(PRIZE_AT[0],raised[0],lift),mix(PRIZE_AT[1],raised[1],lift))
        wr=(mix(relaxed[0],hand[0],grip),mix(relaxed[1],hand[1],grip))
        if grip<1-1e-8:wr=arm_target(sh,wr)
        else:hands.append('wrist_'+k)
        el=choose_elbow(sh,wr)
        points.update({'hip_'+k:hp,'knee_'+k:knee,'ankle_'+k:an,'shoulder_'+k:sh,'elbow_'+k:el,'wrist_'+k:wr})
    # Smooth follow camera; pan with world-space movement, preserve head/foot clearance.
    camx=cx+7*sin(t*.23)+18*retreat
    camy=ground(anchor)
    def project(p):return (SCREEN_X+(p[0]-camx)*S,SCREEN_GROUND+(p[1]-camy)*S)
    screen={k:project(p) for k,p in points.items()}
    angle=anchor*sqrt(1+.18*.18)/R
    if anchor>3600:angle=(3600*sqrt(1+.18*.18)+(anchor-3600)*1.004)/R
    state='APPROACH' if t<2.8 else 'PUSH' if t<19.5 else 'SETBACK' if t<23 else 'RECOVER' if t<26.3 else 'ASCEND' if t<46 else 'SUMMIT'
    return {'frame':n,'time':t,'play_time':pt,'anchor':anchor,'camera':(camx,camy),'project':project,'stone_world':(cx,cy),'stone':project((cx,cy)),'rotation':angle,'points':screen,'world':points,'contacts':contacts,'hands':hands,'grip':grip,'state':state,'hero_root':root,'strain':grip*(.5+.25*drive+.25*fatigue),'dawn':ease(25,46,t),'reward_unlocked':ease(46.00,46.40,t),'reward_held':t>=47.5,'prize_world':points['wrist_r'] if t>=47.5 else PRIZE_AT}
def qa():
    from math import dist
    maxbone=maxstep=maxground=maxcontact=maxdrift=0.;minclear=1e9;minseg=1e9;last=None;states=set();grips=0;steps=0
    for n in range(N_FRAMES):
        f=evaluate_frame(n);p=f['world'];s=f['points'];cx,cy=f['stone_world'];states.add(f['state'])
        assert f['contacts'],(n,'no planted foot')
        for k in ('l','r'):
            for a,b,L in [('shoulder','elbow',77),('elbow','wrist',78),('hip','knee',84),('knee','ankle',84)]:
                maxbone=max(maxbone,abs(dist(p[a+'_'+k],p[b+'_'+k])-L))
        for k,(x,y) in p.items():
            maxground=max(maxground,y+11-ground(x))
            if k in ('head','chest','pelvis','neck') or k.startswith(('hip','knee','ankle','shoulder')):
                rr=HEAD_RADIUS if k=='head' else LINE_WIDTH/2
                minclear=min(minclear,hypot(x-cx,y-cy)-R-rr)
            assert 20<s[k][0]<1060 and 710<s[k][1]<1680,(n,k,s[k])
        for chain in FULL_CHAINS:
            for a,b in zip(chain,chain[1:]):
                ax,ay=p[a];bx,by=p[b];dx,dy=bx-ax,by-ay;den=dx*dx+dy*dy
                u=clamp(((cx-ax)*dx+(cy-ay)*dy)/den) if den else 0
                minseg=min(minseg,hypot(cx-ax-u*dx,cy-ay-u*dy)-R-LINE_WIDTH/2)
        if n==N_FRAMES-1:assert len(f['contacts'])==2
        for k in f['hands']:
            maxcontact=max(maxcontact,abs(dist(p[k],(cx,cy))-(R+LINE_WIDTH/2)));grips+=1
        if last:
            maxstep=max(maxstep,max(dist(s[k],last['points'][k]) for k in p))
            for k in f['contacts']:
                if k in last['contacts']:maxdrift=max(maxdrift,dist(p[k],last['world'][k]))
                else:steps+=1
        last=f
    assert maxbone<1e-7 and maxcontact<1e-6 and maxdrift<1e-6 and maxground<1e-6,(maxbone,maxcontact,maxdrift,maxground)
    assert minclear>=-1e-6 and minseg>=-1e-6 and maxstep<45,(minclear,minseg,maxstep)
    assert dist(evaluate_frame(int(play_time(47.5)*FPS)+1)['world']['wrist_r'],PRIZE_AT)<.1
    assert evaluate_frame(N_FRAMES-1)['reward_held'] and evaluate_frame(N_FRAMES-1)['prize_world'][1]<PRIZE_AT[1]-100
    assert states=={'APPROACH','PUSH','SETBACK','RECOVER','ASCEND','SUMMIT'}
    assert progress(9.4)>progress(11.8) and progress(27.5)==SUMMIT
    return {'frames':N_FRAMES,'max_bone_error':maxbone,'max_hand_contact_error':maxcontact,'max_planted_foot_drift':maxdrift,'max_ground_penetration':maxground,'min_body_stone_clearance':minclear,'min_segment_stone_clearance':minseg,'max_visible_joint_step':maxstep,'gripped_hand_frames':grips,'foot_contact_events':steps,'states':sorted(states),'scope':'analytic QA; visual and listening approval required'}
if __name__=='__main__':
    import json
    print(json.dumps(qa(),indent=2))
