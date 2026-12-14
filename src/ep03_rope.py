"""EP03 shared continuous 2.5D rope projection, no pointwise floor clamp.
Analytic arc with softly bounded ground contact and virtual depth, not a
rigid-body rope simulation. All dimensions use the EP01 pixel-space rig.
"""
from math import sin, cos, pi, hypot, sqrt, acos, dist

N=81

def mix(a,b,u):return a+(b-a)*u

def soft_min(a,b,k=8.):
    h=max(0.,k-abs(a-b))/k
    return min(a,b)-h*h*k*.25

def grip_points(actor):
    p=actor['points'];q=actor.get('cross',0.)
    offset=mix(-6.,6.,q)
    return ((p['wrist_l'][0]+offset,p['wrist_l'][1]+7.),
            (p['wrist_r'][0]-offset,p['wrist_r'][1]+7.))

def curve(actor,angle=None,floor=1570.):
    l,r=grip_points(actor);q=actor.get('cross',0.)
    ang=actor['phase'] if angle is None else angle
    # Half ellipse in a continuously rotating plane. Endpoints fixed at grip
    # tips. Signed outward flare changes continuously as hands cross.
    radius=248.;bow=mix(19.,-75.,q)
    rest=actor.get("rest",0.)
    # Inertia from the phase produces a small continuous lateral swing.
    sway=4.0*sin(ang-.33)
    pts=[];cap=1e9
    for i in range(N):
        u=i/(N-1);s=sin(pi*u);v=(1-cos(pi*u))*.5
        x=mix(l[0],r[0],v)-bow*sin(2*pi*u)+sway*s*s
        y=mix(l[1],r[1],v)
        if 0<i<N-1:cap=min(cap,(floor-3.0-y)/s)
        pts.append((x,y,s,u))
    projected=soft_min(radius*cos(ang),cap)
    out=[]
    for x,y,s,u in pts:
        # Only the global arc amplitude is constrained. No flattened rows,
        # no individual vertex snap, and identical end geometry at 2pi.
        floor_bend=max(0.,radius*cos(ang)-projected)
        z=(radius*sin(ang)+85*rest)*s+(q*10+105*sin(pi*q)+mix(.70,.24,rest)*floor_bend)*sin(2*pi*u)*s
        out.append((x,y+projected*s,z))
    out[0]=(*l,0.);out[-1]=(*r,0.)
    return out

def coiled(x,floor):
    # Open flattened spiral; separate endpoints, both on court.
    out=[]
    for i in range(N):
        u=i/(N-1);a=.35+2*pi*1.45*u;rad=32-12*u
        out.append((x+rad*cos(a),floor-1.5+2.5*sin(a),-10.))
    return out

def curvature(points):
    # Turning angle in virtual depth, not singular flattened projection.
    peak=0.
    for a,b,c in zip(points,points[1:],points[2:]):
        ab=tuple(y-x for x,y in zip(a,b));bc=tuple(y-x for x,y in zip(b,c))
        n=sqrt(sum(x*x for x in ab)*sum(x*x for x in bc))
        if n>1e-10:peak=max(peak,acos(max(-1.,min(1.,sum(x*y for x,y in zip(ab,bc))/n))))
    return peak*180/pi

def length(points):return sum(dist(a,b) for a,b in zip(points,points[1:]))
