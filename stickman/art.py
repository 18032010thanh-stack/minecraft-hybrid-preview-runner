"""Native vector geometry primitives for Blender. No image assets or raster drawing.

Clipping, flat mesh and linear color concepts adapted from user-owned EP17.
World y points up; screen y points down. Stable absolute clocks only.
"""
from math import sin, cos, pi, hypot, floor
PI = pi
W, H = 1080, 1920

def clamp(x,a=0.0,b=1.0): return max(a,min(b,x))
def mix(a,b,u):
    if isinstance(a,(list,tuple)):
        return tuple(x+(y-x)*u for x,y in zip(a,b))
    return a+(b-a)*u
def lerp(a,b,u): return mix(a,b,u)
def ease(a,b,t):
    if b==a: return float(t>=b)
    u=clamp((t-a)/(b-a)); return u*u*(3-2*u)
def rnd(i,k=0): return .5+.5*sin(i*12.9898+k*4.141+sin(i*1.883+k)*3.43)
def rgb(c):
    color=tuple(clamp(float(v),0,255) for v in c[:3])
    return color+(clamp(float(c[3])),) if len(c)>3 else color

class Camera:
    def __init__(self,cx=0,cy=0,scale=2.0,sx=540,sy=1450):
        self.cx,self.cy,self.scale,self.sx,self.sy=cx,cy,scale,sx,sy
    def p(self,p): return (self.sx+(p[0]-self.cx)*self.scale,self.sy-(p[1]-self.cy)*self.scale)

class Canvas:
    def __init__(self):
        self.shapes=[];self.labels=[];self.meta={}
    def poly(self,points,color,z=0):
        if len(points)<3:return
        variable=isinstance(color[0],(list,tuple))
        if variable:
            if len(color)!=len(points): raise ValueError('Vertex color length mismatch')
            p=[(float(x),float(y),*rgb(c)) for (x,y),c in zip(points,color)]
        else:p=[(float(x),float(y)) for x,y in points]
        # Camera crop: clipping here avoids geometry from adjacent atlas tiles.
        if max(q[0] for q in p)<0 or min(q[0] for q in p)>W or max(q[1] for q in p)<0 or min(q[1] for q in p)>H:return
        for ax,b,sg in ((0,0,1),(0,W,-1),(1,0,1),(1,H,-1)):
            if not p:return
            if all((q[ax]-b)*sg>=0 for q in p):continue
            q=[];prev=p[-1];inside=(prev[ax]-b)*sg>=0
            for cur in p:
                now=(cur[ax]-b)*sg>=0
                if inside!=now:
                    u=(b-prev[ax])/(cur[ax]-prev[ax]);q.append(mix(prev,cur,u))
                if now:q.append(cur)
                prev,inside=cur,now
            p=q
        if len(p)>=3:
            self.shapes.append(([(q[0],q[1]) for q in p],[q[2:] for q in p] if variable else rgb(color),float(z)))
    def rect(self,x,y,w,h,color,z=0):
        if w>0 and h>0:self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color,z)
    def line(self,a,b,width,color,z=0):
        dx,dy=b[0]-a[0],b[1]-a[1];d=hypot(dx,dy)
        if d<1e-8:return
        x,y=-dy/d*width/2,dx/d*width/2
        self.poly([(a[0]+x,a[1]+y),(b[0]+x,b[1]+y),(b[0]-x,b[1]-y),(a[0]-x,a[1]-y)],color,z)
    def path(self,points,width,color,z=0,closed=False):
        if not points:return
        for a,b in zip(points,points[1:]):self.line(a,b,width,color,z)
        if closed and len(points)>2:self.line(points[-1],points[0],width,color,z)
        for x,y in points:self.disc(x,y,width/2,color,z+.00001,n=14)
    def disc(self,x,y,r,color,z=0,n=32):
        if r<=0:return
        if x+r<0 or x-r>W or y+r<0 or y-r>H:return
        self.poly([(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)],color,z)
    def ellipse(self,x,y,rx,ry,color,z=0,n=40):
        if rx<=0 or ry<=0:return
        self.poly([(x+rx*cos(i*2*pi/n),y+ry*sin(i*2*pi/n)) for i in range(n)],color,z)
    def gradient(self,x,y,w,h,top,bottom,z=-8):
        self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],[top,top,bottom,bottom],z)
    def glow(self,x,y,r,color,background=(8,18,32),strength=.4,z=-5,rings=12):
        # Native per-vertex opacity creates a smooth light pool over any backdrop.
        # Disjoint annuli avoid stacking multiple translucent surfaces per pixel.
        n=48
        for j in range(rings):
            r0=r*j/rings;r1=r*(j+1)/rings
            a0=strength*(1-j/rings)**2;a1=strength*(1-(j+1)/rings)**2
            for k in range(n):
                q0=k*2*pi/n;q1=(k+1)*2*pi/n
                p0=(x+r0*cos(q0),y+r0*sin(q0));p1=(x+r1*cos(q0),y+r1*sin(q0))
                p2=(x+r1*cos(q1),y+r1*sin(q1));p3=(x+r0*cos(q1),y+r0*sin(q1))
                cols=[(*color[:3],a0),(*color[:3],a1),(*color[:3],a1),(*color[:3],a0)]
                if j==0:self.poly([p0,p1,p2],cols[:3],z)
                else:self.poly([p0,p1,p2,p3],cols,z)
    def text(self,text,x,y,size=32,color=(240,245,250),align='CENTER',z=10):
        if text and 0<=x<=W and 0<=y<=H:
            self.labels.append({'text':str(text),'x':float(x),'y':float(y),'size':float(size),'color':rgb(color),'align':align,'z':float(z)})
    def wp(self,cam,points,width,color,z=0,closed=False):self.path([cam.p(p) for p in points],width*cam.scale,color,z,closed)
    def wl(self,cam,a,b,width,color,z=0):self.line(cam.p(a),cam.p(b),width*cam.scale,color,z)
    def wr(self,cam,x,y,w,h,color,z=0):
        p=cam.p((x,y+h));self.rect(*p,w*cam.scale,h*cam.scale,color,z)
    def wd(self,cam,x,y,r,color,z=0,n=32):self.disc(*cam.p((x,y)),r*cam.scale,color,z,n)
    def wpoly(self,cam,points,color,z=0):self.poly([cam.p(p) for p in points],color,z)

