"""EP02 Evolution: cumulative muscle-ups, four techniques, EP01 timing. Reuse R02 interpolation/IK/rep primitives."""
from __future__ import annotations
from math import sin, cos, pi, hypot, sqrt, dist, isfinite
from pathlib import Path
from bisect import bisect_right
import json
from . import motion as base

CONFIG=json.loads((Path(__file__).resolve().parents[1]/"data/ep02_timeline.json").read_text())
FPS=CONFIG["fps"]; N_FRAMES=CONFIG["frame_count"]; DURATION=N_FRAMES/FPS
CHAPTERS=CONFIG["chapters"]; CENTRES=base.CENTRES
BAR_Y=base.BAR_Y; UPPER_ARM=base.UPPER_ARM; LOWER_ARM=base.LOWER_ARM
s=base.smooth; ramp=base.ramp; mix=base.mix

def track(u, keys):
    if u<=keys[0][0]:return keys[0][1]
    if u>=keys[-1][0]:return keys[-1][1]
    # Monotone cubic with continuous velocity, including stationary endpoints.
    slopes=[(y-x)/(b-a) for (a,x),(b,y) in zip(keys,keys[1:])]
    m=[0.]
    for l,r in zip(slopes,slopes[1:]):
        m.append(2*l*r/(l+r) if l*r>0 else 0.)
    m.append(0.)
    for i,((a,x),(b,y)) in enumerate(zip(keys,keys[1:])):
        if a<=u<=b:
            q=(u-a)/(b-a); q2=q*q; q3=q2*q
            v=(2*q3-3*q2+1)*x+(q3-2*q2+q)*(b-a)*m[i]+(-2*q3+3*q2)*y+(q3-q2)*(b-a)*m[i+1]
            return min(max(x,y),max(min(x,y),v))
    raise AssertionError(u)

def elbow_projected(shoulder,hand,side,theta):
    """Continuous elbow branch, with a depth component during rollover.
    3D bone lengths stay exact; projected lengths naturally shorten."""
    sx,sy=shoulder; hx,hy=hand
    dx,dy=hx-sx,hy-sy; d=hypot(dx,dy)
    if not abs(UPPER_ARM-LOWER_ARM)<d<UPPER_ARM+LOWER_ARM:
        raise ValueError(("unreachable",shoulder,hand,d))
    ex,ey=dx/d,dy/d
    a=(UPPER_ARM**2-LOWER_ARM**2+d*d)/(2*d)
    h=sqrt(max(0,UPPER_ARM**2-a*a))
    direction=-1 if side=="l" else 1
    # A single branch rotates continuously from outward at hang to inward
    # at support. No min-x/max-x switch when crossing bar height.
    px,py=-ey*direction,ex*direction
    # During turnover the perpendicular projection changes direction.
    # Limit its inward component so the white elbow stays outside the torso.
    # Remaining bend lives in depth; both bone lengths remain exact.
    co=cos(theta)
    inward=-direction*h*px
    if inward>1e-9:
        co=min(co,max(0.,min(1.,(direction*a*ex-12.)/inward)))
    ez=h*sqrt(max(0.,1.-co*co))
    return (sx+a*ex+h*co*px,sy+a*ey+h*co*py),ez

def hang(name,t,lift=0,kick=0,strain=0,state="dead_hang"):
    # Exact EP01 low-hang proportions and leg silhouette as starting pose.
    original=base._hanging(name,.5,(0.,1.))
    p=dict(original["points"]); x=CENTRES[name]
    # Small purposeful asymmetry, without scaling the approved body.
    sway=sin(t*3.0)*1.1+kick*(3 if name=="obsession" else 1)
    for k,(xx,yy) in list(p.items()):
        if k.startswith(("wrist_","elbow_")):continue
        p[k]=(xx+sway,yy-lift)
    for side,sgn in (("l",-1),("r",1)):
        # Keep legs compact through turnover; restore EP01 silhouette at hang.
        kx,ky=p["knee_"+side]; ax,ay=p["ankle_"+side]
        p["knee_"+side]=(kx+sgn*6*kick,ky-20*kick)
        p["ankle_"+side]=(ax+sgn*12*kick,ay-33*kick)
    depth={}
    theta=.83*sin(pi*min(1,max(0,lift/276)))
    for side,sgn in (("l",-1),("r",1)):
        w=(x+sgn*70.,BAR_Y); p["wrist_"+side]=w
        el,z=elbow_projected(p["shoulder_"+side],w,side,theta)
        p["elbow_"+side]=el;depth[side]=z
    rec=base._record(name,state,p,True,True,strain)
    rec["elbow_depth"]=depth
    # Bar overlays the narrow torso/hip only during turnover and support.
    rec["bar_front"]=max(0,min(1,(lift-136)/30))
    rec["lift"]=lift
    return rec

def rep(name,t,lock,rise,hold,down,successful=True,amplitude=276.):
    start=lock-rise
    if t<lock:
        u=base.clamp((t-start)/rise)
        if successful:
            lift=track(u,((0,0),(.16,15),(.50,125),(.69,184),(.87,246),(1,276)))
        else:
            lift=track(u,((0,0),(.18,18),(.60,amplitude*.78),(.87,amplitude),(1,amplitude)))
        kick=sin(pi*u)**2
        state=("high_pull" if lift<139 else "turnover") if successful else "failed_pull"
    elif t<=lock+hold:
        lift=276. if successful else amplitude+2*sin((t-lock)*20)*sin(pi*base.clamp((t-lock)/max(hold,.001)))
        kick=0. if successful else .22
        state="top_support" if successful else "failed_transition"
    else:
        u=base.clamp((t-lock-hold)/down)
        lift=track(u,((0,276. if successful else amplitude),(.35,179. if successful else amplitude*.6),(.65,78. if successful else amplitude*.22),(1,0)))
        kick=sin(pi*u)*.42
        state="controlled_descent" if successful else "failed_descent"
    # Match endpoints: no residual knee kick at beginning/end of each rep.
    if not successful:
        if t<lock:kick*=.85
        elif t<=lock+hold:kick=.12*sin(pi*base.clamp((t-lock)/max(hold,.001)))
    strain=(.18+.50*min(1,lift/220)) if name=="obsession" else 0.
    if not successful and name=="obsession":strain=.25+.64*min(1,lift/160)
    return hang(name,t,lift,kick,strain,state)


# EP01 chapter timing, scene fades and cards are reused verbatim.
# The old EP02 script's goal, failed reps, defeat, and per-chapter reset are removed.
def advanced(rec,style,t):
    """Modify the approved R02 pose, preserving bone lengths and grip contacts."""
    if style=="standard":
        rec["technique"]=style
        return rec
    p=dict(rec["points"]);name=rec["name"];x=CENTRES[name]
    q=base.clamp(rec["lift"]/276.)
    depth=dict(rec.get("elbow_depth",{}))
    if style=="wide":
        # Wide grip is +32px/hand. A shorter vertical reach keeps both arms feasible.
        dy=(BAR_Y+128.*(1-q)-126.*q)-p["chest"][1]
        for k,(xx,yy) in list(p.items()):
            if not k.startswith(("wrist_","elbow_")):p[k]=(xx,yy+dy)
        for side,sign in (("l",-1.),("r",1.)):
            p["wrist_"+side]=(x+sign*102.,BAR_Y)
            p["elbow_"+side],depth[side]=elbow_projected(p["shoulder_"+side],p["wrist_"+side],side,.83*sin(pi*q))
        rec["bar_front"]=base.clamp((q-.50)/.12)
    elif style=="lsit":
        # Orthographic stylization of a 3/4 L-sit: straight legs extend toward
        # the left inside the lane. No scale change to the head, torso or limbs.
        low=base._hanging(name,.5,(0.,1.))["points"]
        for side,offset in (("l",-.09),("r",.09)):
            hp=p["hip_"+side]; ang=-1.27+offset+.025*sin(t*4)
            l1=dist(low["hip_"+side],low["knee_"+side])
            l2=dist(low["knee_"+side],low["ankle_"+side])
            vx,vy=sin(ang),cos(ang)
            p["knee_"+side]=(hp[0]+l1*vx,hp[1]+l1*vy)
            p["ankle_"+side]=(hp[0]+(l1+l2)*vx,hp[1]+(l1+l2)*vy)
    elif style=="one_arm":
        # Keep the right grip from EP01; the whole intact body shifts under it.
        for k,(xx,yy) in list(p.items()):
            if not k.startswith(("wrist_","elbow_")):p[k]=(xx+12.,yy)
        p["wrist_r"]=(x+70.,BAR_Y)
        p["elbow_r"],depth["r"]=elbow_projected(p["shoulder_r"],p["wrist_r"],"r",1.48*sin(pi*q)**.70)
        sx,sy=p["shoulder_l"]
        # Free arm bends outward as a counterbalance, not a hidden limb.
        p["wrist_l"]=(sx-65.-35*q,sy+113.-55*q)
        p["elbow_l"],depth["l"]=elbow_projected(p["shoulder_l"],p["wrist_l"],"l",0.)
    else:raise ValueError(style)
    r=base._record(name,style+"_"+rec["state"],p,style!="one_arm",True,rec["strain"])
    for side,key in (("l","left"),("r","right")):
        if r["contacts"][key]["active"]:r["contacts"][key]["target"]=p["wrist_"+side]
    r["elbow_depth"]=depth;r["lift"]=rec["lift"];r["bar_front"]=rec.get("bar_front",0.);r["technique"]=style
    return r

def idle(name,t,style="standard"):
    return advanced(hang(name,t),style,t)

def rep_pose(name,t,e):
    r=rep(name,t,e["lock"],e["rise"],e["hold"],e["down"])
    return advanced(r,e["style"],t)

def active_pose(name,t,ch,style="standard"):
    for e in ch["events"][name]:
        if e["lock"]-e["rise"]<=t<=e["lock"]+e["hold"]+e["down"]:
            return rep_pose(name,t,e)
    return idle(name,t,style)

def seat(t,phone=False):
    return base._seated(t,phone)

def blend_pose(a,b,t,start,end,state):
    r=base._blend(a,b,ramp(t,start,end),state)
    r["technique"]="standard"
    return r

def motivation(t,ch):
    if ch["day"]!=1:return seat(t,True)
    if t<4.25:return active_pose("motivation",t,ch)
    if t<4.95:return blend_pose(idle("motivation",4.25),base._rest("motivation",4.95,True),t,4.25,4.95,"release_land")
    if t<5.85:return blend_pose(base._rest("motivation",4.95,True),seat(5.85),t,4.95,5.85,"sit_down")
    return seat(t)

def discipline(t,ch):
    if ch["day"]==1:
        if 8.40<=t<8.90:return blend_pose(idle("discipline",8.4),base._rest("discipline",8.9,True),t,8.4,8.9,"release_land")
        if 8.90<=t<10.12:return base._rest("discipline",t,True)
        if 10.12<=t<10.49:return blend_pose(base._rest("discipline",10.12,True),idle("discipline",10.49),t,10.12,10.49,"jump_grab")
    return active_pose("discipline",t,ch)

def transfer(t):
    a=idle("obsession",CONFIG["transition"]["start"],"lsit")
    b=idle("obsession",CONFIG["transition"]["end"],"one_arm")
    r=blend_pose(a,b,t,CONFIG["transition"]["start"],CONFIG["transition"]["end"],"release_left_grip")
    p=r["points"]
    # The right wrist stays at the same target for the whole transfer.
    r["contacts"]["right"]={"active":True,"target":p["wrist_r"]}
    p["wrist_r"]=(CENTRES["obsession"]+70.,BAR_Y)
    p["elbow_r"],z=elbow_projected(p["shoulder_r"],p["wrist_r"],"r",0.)
    p["elbow_l"],zl=elbow_projected(p["shoulder_l"],p["wrist_l"],"l",0.)
    r["elbow_depth"]={"r":z,"l":zl};r["lift"]=0.;r["technique"]="one_arm";r["bar_front"]=0.
    return r

def obsession(t,ch):
    day=ch["day"]
    if day==365:
        a,b=CONFIG["transition"]["start"],CONFIG["transition"]["end"]
        if t<a:r=active_pose("obsession",t,ch,"lsit")
        elif t<b:r=transfer(t)
        else:r=active_pose("obsession",t,ch,"one_arm")
    else:r=active_pose("obsession",t,ch,{1:"standard",30:"wide",100:"lsit"}[day])
    # Symbolic red grip accents, calibrated to the accepted EP01.
    r["strain"]=(.45*ramp(t,3.33,4.49) if day==1 else .60 if day==30 else .90 if day==100 else .98)
    return r

def evaluate(t):
    if not isfinite(t):raise ValueError(t)
    t=base.clamp(float(t),0.,DURATION)
    day=base.chapter(t);ch=next(c for c in CHAPTERS if c["day"]==day)
    counts={n:ch["bases"][i]+bisect_right([e["lock"] for e in ch["events"][n]],t+1e-9) for i,n in enumerate(CENTRES)}
    actors=[motivation(t,ch),discipline(t,ch),obsession(t,ch)]
    for a in actors:a["counter"]=counts[a["name"]];a["day"]=day
    return {"time":t,"day":day,"scene_alpha":base._scene_alpha(t,day),"cards":base._cards(t),
            "counters":counts,"actors":actors,"detached_arms":[],"weather":"rain" if day==100 else "snow" if day==365 else "none"}

def evaluate_frame(n):
    if not isinstance(n,int) or not 0<=n<N_FRAMES:raise ValueError(n)
    return evaluate(n/FPS)

def numeric_checks():
    max_contact=0.;max_bone=0.;max_step=0.;states=set();previous=None;events=0;step_peaks=[]
    for n in range(N_FRAMES):
        f=evaluate_frame(n)
        for a in f["actors"]:
            p=a["points"];states.add(a["state"])
            assert a["line_width"]==base.LINE_WIDTH and a["head_radius"]==base.HEAD_RADIUS
            assert set(p)==set(base.POINT_NAMES) and all(isfinite(v) for pair in p.values() for v in pair)
            assert not a.get("hidden_limbs") and len(a["chains"])==len(base.FULL_CHAINS)
            for side,key in (("l","left"),("r","right")):
                if a["contacts"][key]["active"]:
                    w,e,sh=p["wrist_"+side],p["elbow_"+side],p["shoulder_"+side]
                    z=a.get("elbow_depth",{}).get(side,0.)
                    max_contact=max(max_contact,dist(w,a["contacts"][key]["target"]))
                    max_bone=max(max_bone,abs(hypot(dist(e,sh),z)-UPPER_ARM),abs(hypot(dist(e,w),z)-LOWER_ARM))
            if a.get("technique")=="lsit":
                assert p["ankle_l"][0]<p["hip_l"][0]-135, (n,a["name"])
            if a.get("technique")=="one_arm" and a["state"]!="release_left_grip":
                assert a["contacts"]["right"]["active"] and not a["contacts"]["left"]["active"]
        if previous and f["day"]==previous["day"]:
            for a,b in zip(previous["actors"],f["actors"]):
                assert b["counter"]>=a["counter"]
                if min(f["scene_alpha"],previous["scene_alpha"])>.9:
                    for k in base.POINT_NAMES:
                        step=dist(a["points"][k],b["points"][k])
                        max_step=max(max_step,step)
                        if step>54.:step_peaks.append((round(step,3),n,a["name"],k,a["state"],b["state"]))
        previous=f
    for ch in CHAPTERS:
        for name,es in ch["events"].items():
            last=-1.
            for k,e in enumerate(es,1):
                t=e["lock"]
                assert t-e["rise"]>=last-1e-7,(name,ch["day"],e,last)
                last=t+e["hold"]+e["down"]
                f=evaluate(t);a=next(a for a in f["actors"] if a["name"]==name)
                assert a["state"].endswith("top_support") and a["lift"]>=275.9,(name,t,a["state"])
                assert f["counters"][name]==ch["bases"][list(CENTRES).index(name)]+k
                assert evaluate(t-1e-4)["counters"][name]==f["counters"][name]-1
                events+=1
    assert evaluate_frame(N_FRAMES-1)["counters"]==CONFIG["ending"],evaluate_frame(N_FRAMES-1)["counters"]
    assert max_contact<1e-7 and max_bone<1e-6,(max_contact,max_bone)
    assert max_step<60.,sorted(step_peaks,reverse=True)[:12]
    for n in (0,47,1020,1562,2376,2436,2964,2998):
        f=evaluate_frame(n);evaluate_frame(2998-n);assert f==evaluate_frame(n)
    return {"frames_checked":N_FRAMES,"visible_lockouts":events,"max_active_contact_error_px":max_contact,"max_3d_arm_length_error_px":max_bone,"max_visible_frame_step_px":max_step,"states":sorted(states),"ending":CONFIG["ending"],"visual_status":"separate visual review required"}

if __name__=="__main__":
    print(json.dumps(numeric_checks(),indent=2))
