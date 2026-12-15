"""Authored control contours for the observed round-headed 2D characters."""
import math
from .vector import BLACK, WHITE

ORANGE='#ffa044'
BLUE='#73a2ff'

def person(c,x,y,r=100,shirt=ORANGE,expression='smile',pose='standing',phase=0,bunny=False,angle=0,arms=None):
    """Draw the native curves for one character; head centre is the anchor.

    The film's circle-headed figures are drawn figures, never Minecraft meshes.
    Pose coordinates are explicit so per-shot replacements can be matched.
    """
    ca,sa=math.cos(angle),math.sin(angle)
    def tr(p):
        u,v=p;return(x+r*(u*ca-v*sa),y+r*(u*sa+v*ca))
    def line(p,w=.15,col=BLACK):return c.line([tr(q) for q in p],col,r*w)
    def poly(p,col,outline=BLACK,w=.13):return c.polygon([tr(q) for q in p],col,outline,r*w)
    def dot(u,v,rx,ry=None,col=BLACK):
        a,b=tr((u,v));return c.ellipse(a,b,r*rx,r*(rx if ry is None else ry),col,angle=angle)
    if pose not in ('head','bunny_head'):
        poly([(-.40,.80),(.38,.80),(.49,2.08),(-.49,2.06)],shirt)
        if pose=='seated':
            line([(-.44,1.95),(-.86,2.63)],.18);line([(.43,1.95),(1.53,2.22)],.18)
            line([(-.42,.97),(-.61,2.10)],.18);line([(.42,.95),(.77,1.89)],.18)
        elif pose=='car':
            line([(-.43,1.02),(-.64,1.96)],.18);line([(.41,1.02),(.69,1.89)],.18)
        elif pose=='phone':
            line([(-.44,1.03),(-.78,1.49),(-.20,1.28)],.15)
            line([(.43,1.08),(.35,1.55),(-.15,1.40)],.15)
            line([(-.35,2.04),(-.13,2.85),(.35,3.45)],.15)
            line([(.35,2.04),(.13,2.85),(-.4,3.45)],.15)
            poly([(-.68,1.04),(-.18,1.10),(.06,1.70),(-.48,1.61)],'#616464',BLACK,.08)
            poly([(-.56,1.15),(-.25,1.18),(-.10,1.52),(-.43,1.45)],'#999e9f',None)
        elif pose=='float':
            line([(-.43,1.02),(-1.25,1.12),(-1.5,.95)],.16)
            line([(.43,1.02),(1.14,1.0),(1.47,.71)],.16)
            line([(-.35,2.04),(-.45,3.19)],.16);line([(.35,2.04),(.67,3.04)],.16)
        elif pose=='fallen':
            line([(-.4,1.02),(-.8,1.55),(-.5,1.94)],.18)
            line([(.4,1.02),(.9,1.6),(.65,2)],.18)
            line([(-.35,2.04),(-.6,3.05)],.18);line([(.35,2.04),(.65,3.1)],.18)
        else:
            q=math.sin(phase)
            line([(-.35,2.04),(-.45-.32*q,2.8),(-.5-.5*q,3.8)],.15)
            line([(.35,2.04),(.45+.32*q,2.8),(.5+.5*q,3.8)],.15)
            line([(-.40,1.02),(-.65,1.7),(-.47+.16*q,2.15)],.15)
            line([(.40,1.02),(.85,1.7),(.40-.16*q,1.95)],.15)
        if arms:
            for a in arms:line(a,.17)
    if bunny:
        for xx,yy,rx,ry,aa in [(-.8,-1.01,.37,.68,-.55),(0,-1.39,.34,.70,.07),(.72,-1.03,.37,.65,.55)]:
            q=[]
            for i in range(50):
                t=2*math.pi*i/50;u=rx*math.cos(t);v=ry*math.sin(t)
                q.append(tr((xx+u*math.cos(aa)-v*math.sin(aa),yy+u*math.sin(aa)+v*math.cos(aa))))
            c.polygon(q,WHITE,BLACK,r*.14)
    contour=[tr((math.cos(i*math.tau/84),math.sin(i*math.tau/84))) for i in range(84)]
    c.polygon(contour,WHITE,BLACK,r*.20,name='white_face_black_ring')
    if expression=='smile':
        dot(-.31,.14,.17);dot(.32,.05,.17)
        line([(-.48,.31),(-.05,.32),(.44,.13)],.13)
    elif expression=='neutral':
        dot(-.31,.16,.15);dot(.31,.22,.15);line([(-.27,.61),(.14,.61)],.10)
    elif expression=='bunny':
        dot(-.35,.06,.12);dot(.34,.16,.12)
        line([(-.18,.30),(-.05,.25),(.04,.34),(.22,.35)],.08)
    elif expression in ('pain','cry'):
        line([(-.62,-.11),(-.25,.02),(-.17,-.11)],.13)
        line([(.22,-.06),(.26,.03),(.62,.07)],.13)
        line([(-.56,.43),(-.37,.34),(-.12,.45),(.32,.43),(.51,.49)],.12)
        if expression=='cry':
            line([(.63,.18),(.65,.37),(.50,.59),(.49,.84)],.075,'#79bfff')
            dot(.61,.18,.06,.04,'#79bfff')
    elif expression=='worry':
        dot(-.34,-.12,.20);dot(.32,.04,.20)
        dot(-.34,-.12,.065,col=WHITE);dot(.32,.04,.065,col=WHITE)
        line([(-.57,.49),(-.42,.40),(-.16,.48),(.27,.48),(.48,.54)],.11)
    elif expression=='anger':
        line([(-.63,-.45),(-.2,-.25)],.11);line([(.17,-.25),(.59,-.48)],.11)
        dot(-.35,.05,.14);dot(.34,.05,.14)
        poly([(-.40,.42),(.36,.40),(.42,.67),(-.40,.60)],WHITE,BLACK,.10)
    elif expression=='shock':
        dot(-.33,.05,.22);dot(.33,.05,.22)
        dot(-.33,.05,.13,col=WHITE);dot(.33,.05,.13,col=WHITE)
        dot(-.30,.06,.075);dot(.36,.06,.075)
        poly([(-.42,.45),(.34,.45),(.45,.72),(-.46,.74)],WHITE,BLACK,.09)
    elif expression=='bliss':
        line([(-.65,-.10),(-.34,-.17),(-.12,-.10)],.13)
        line([(.18,-.08),(.40,-.19),(.62,-.22)],.13)
        line([(-.66,-.55),(-.28,-.65),(.04,-.60),(.38,-.63)],.09)
    elif expression=='angry_tears':
        line([(-.62,-.58),(-.25,-.24)],.10);line([(.22,-.23),(.64,-.43)],.10)
        for xx in [-.36,.36]:
            dot(xx,.08,.25,.32);dot(xx,.01,.14,col=WHITE);dot(xx-.12,.24,.07,col=WHITE);dot(xx+.10,.23,.08,col=WHITE)
        poly([(-.44,.68),(-.26,.47),(.31,.50),(.41,.69),(0,.59)],WHITE,BLACK,.10)
        dot(-.70,.20,.08,.10,'#78c8ff');dot(.70,.31,.08,.10,'#78c8ff')
    return c

def buckle(c,x,y,scale=1,angle=0,selected=False):
    ca,sa=math.cos(angle),math.sin(angle)
    def tr(p):
        u,v=p;return (x+scale*(u*ca-v*sa),y+scale*(u*sa+v*ca))
    def poly(p,col,outline=None,w=2):return c.polygon([tr(q) for q in p],col,outline,w*scale)
    poly([(-25,-115),(18,-115),(28,-87),(25,-52),(17,-11),(19,58),(-28,60),(-36,43),(-36,15),(-28,-26),(-22,-67)],'#7d7e85','#686a72',3)
    c.line([tr(q) for q in [(-6,-114),(0,-73),(-8,-28),(-9,17)]],'#585b66',4*scale)
    poly([(-43,14),(33,14),(36,22),(36,39),(31,44),(-42,44)],'#485071')
    poly([(-19,44),(20,44),(11,83),(-13,83)],'#a8aaa9')
    poly([(-12,70),(9,70),(7,88),(-15,88)],'#919391')
    poly([(-6,74),(3,74),(2,82),(-8,82)],WHITE)
    if selected:
        c.line([tr(q) for q in [(-70,-126),(66,-126),(66,98),(-70,98)]],'#888888',1,closed=True,smooth=False)
        for u in [-70,-2,66]:
            for v in [-126,98]:
                q=tr((u,v));c.rect(q[0]-7,q[1]-7,14,14,BLACK)
        for u in [-70,66]:
            q=tr((u,-14));c.rect(q[0]-7,q[1]-7,14,14,BLACK)

