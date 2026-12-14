"""Planar shapes, depth-sorted in Blender. Core identity uses the approved EP01 joints."""
from math import sin,cos,pi,hypot
WHITE=(242,242,242);ROPE=(177,181,186);ROPE_BACK=(118,123,130);RED=(153,22,38)
def shapes(frame):
    result=[]
    def poly(pts,c,z):result.append((pts,c,z))
    def disc(x,y,r,c,z,n=40):
        poly([(x+r*cos(2*pi*i/n),y+r*sin(2*pi*i/n)) for i in range(n)],c,z)
    def segment(a,b,width,c,z,cap=True):
        dx=b[0]-a[0];dy=b[1]-a[1];l=hypot(dx,dy);r=width/2
        if l<1e-7:return disc(a[0],a[1],r,c,z,16)
        xx=-dy/l*r;yy=dx/l*r
        poly([(a[0]+xx,a[1]+yy),(b[0]+xx,b[1]+yy),(b[0]-xx,b[1]-yy),(a[0]-xx,a[1]-yy)],c,z)
        if cap:disc(*a[:2],r,c,z+.00001,16);disc(*b[:2],r,c,z+.00001,16)
    def path(pts,width,c,z):
        for a,b in zip(pts,pts[1:]):segment(a,b,width,c,z,False)
        for p in pts:disc(*p[:2],width/2,c,z+.00001,16)
    # Floor shadow is kept in the original Skia background; these are the
    # actual planar animated meshes rendered by Blender.
    for mark in frame.get("blood_marks",[]):
        x,y,rad=mark["x"],mark["y"],mark["radius"]
        poly([(x+rad*cos(2*pi*i/20)*1.7,y+rad*sin(2*pi*i/20)*.48) for i in range(20)],(132,23,38),.07)
    for a in frame["actors"]:
        p=a["points"];rope=a["rope"];pts=rope["points"]
        for k,trail in enumerate(rope.get("trails",[])):
            reduced=trail[::2]
            color=(77,80,86) if k==0 else (45,48,54)
            for u,v in zip(reduced,reduced[1:]):
                segment(u,v,2.4 if k==0 else 1.5,color,.36 if (u[2]+v[2])*.5>=0 else .085,False)
        for i,(u,v) in enumerate(zip(pts,pts[1:])):
            front=(u[2]+v[2])*.5>=0 and rope["held"]
            z=.42 if front else .10
            segment(u,v,4.8,ROPE if front else ROPE_BACK,z,False)
            disc(*u[:2],2.4,ROPE if front else ROPE_BACK,z+.00001,16)
        disc(*pts[-1][:2],2.4,ROPE,.42,16)
        # Approved stroke and head shape. Joint round caps reproduce Skia's
        # round path ends; no new anatomical rig or realistic material.
        for chain in a["chains"]:path([p[k] for k in chain],a["line_width"],WHITE,.28)
        disc(*p["head"],a["head_radius"],WHITE,.30,72)
        # Small low-contrast physical handles remain connected to rope ends.
        handles=rope["handles"]
        if rope["held"]:
            wl=p["wrist_r"] if rope["mode"]=="one_arm" else p["wrist_l"]
            for h,w in zip(handles,(wl,p["wrist_r"])):
                segment((w[0],w[1]-5),h,8.4,(110,114,120),.51,True)
                segment((w[0],w[1]-5),w,3.0,(197,199,203),.515,True)
        else:
            for h in handles:segment((h[0]-5,h[1]-1),(h[0]+7,h[1]+1),7,(110,114,117),.18)
        if a.get("strain",0.)>.01 and a["name"]=="obsession":
            for side in ("l","r"):
                if "arm_"+side in a["hidden_limbs"]:continue
                w=p["wrist_"+side];el=p["elbow_"+side]
                # Flat symbolic red grip mark, no realistic wound details.
                strain=a["strain"]
                shoulder=p["shoulder_"+side]
                chain=[w,(w[0]+.62*(el[0]-w[0]),w[1]+.62*(el[1]-w[1]))] if frame["day"]!=1 else [w,(w[0]+.30*(el[0]-w[0]),w[1]+.30*(el[1]-w[1]))]
                path(chain,4.0+2.2*strain,(int(242-79*strain),int(242-212*strain),int(242-198*strain)),.56)
                disc(w[0],w[1],3.3+2.0*strain,(161,26,42),.57,24)
            if "arm_l" in a["hidden_limbs"]:
                disc(*p["shoulder_l"],7.5,(177,28,43),.56)
    # Contact particles emphasize the distinctly elevated power jump without
    # introducing an injury spectacle. Snow grains have short deterministic lives.
    if frame["day"]==365:
        for a in frame["actors"]:
            impact=a.get("impact",0.)
            if impact<=0:continue
            age=a.get("impact_age",0.)
            x=a["points"]["pelvis"][0]
            for k in range(9 if a["name"]=="obsession" else 5):
                sign=-1 if k%2 else 1
                v=32+12*(k%4)
                xx=x+sign*(15+age*v);yy=1569- (30+7*(k%3))*sin(pi*min(1.,age/.22))
                rad=(1.0+.45*(k%3))*impact
                if rad>.15:disc(xx,yy,rad,(142,150,160),.17,12)
    for d in frame.get("blood_drops",[]):
        x,y,rad=d["x"],d["y"],d["radius"]
        segment((x,y-d["length"]),(x,y),rad*1.65,(170,24,41),.62,True)
        disc(x,y,rad,(194,34,48),.63,16)
    for arm in frame["detached_arms"]:
        path(arm["points"],arm["line_width"],WHITE,.59)
        disc(*arm["cut_point"],7.5,(177,28,43),.60)
    return result
