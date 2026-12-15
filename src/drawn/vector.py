"""Small, explicit Blender-native vector drawing toolkit.

Design coordinates are pixels in a 1080 x 1920 portrait canvas, origin top left.
Every polygon is a native Blender mesh and every stroke is a Bezier curve.
No raster images, image textures, reference frames, external assets or AI imagery
are read by this module.  Scene evaluation is deterministic at any timestamp.
"""
import math
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

BLACK = '#000000'
WHITE = '#ffffff'

def rgba(value):
    if isinstance(value, str):
        v = value.lstrip('#')
        if len(v) == 3:
            v = ''.join(ch * 2 for ch in v)
        value = tuple(int(v[i:i+2], 16) / 255 for i in (0, 2, 4))
    if len(value) == 3:
        value = (*value, 1.0)
    def linear(x):
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(linear(x) for x in value[:3]) + (value[3],)

class Canvas:
    def __init__(self, width=1080, height=1920, prefix='Drawing'):
        self.width, self.height, self.prefix = width, height, prefix
        self.counter = 0
        self.z = 0
        self.materials = {}
        self.objects = []

    def _point(self, xy, z):
        return (xy[0] - self.width / 2, self.height / 2 - xy[1], z)

    def material(self, color):
        key = str(color)
        if key in self.materials:
            return self.materials[key]
        m = bpy.data.materials.new('Ink_' + key)
        m.diffuse_color = rgba(color)
        m.use_nodes = True
        nodes = m.node_tree.nodes
        nodes.clear()
        out = nodes.new('ShaderNodeOutputMaterial')
        e = nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = rgba(color)
        e.inputs['Strength'].default_value = 1
        if rgba(color)[3] < 1:
            transparent=nodes.new('ShaderNodeBsdfTransparent')
            mix=nodes.new('ShaderNodeMixShader')
            mix.inputs[0].default_value=rgba(color)[3]
            m.node_tree.links.new(transparent.outputs[0],mix.inputs[1])
            m.node_tree.links.new(e.outputs[0],mix.inputs[2])
            m.node_tree.links.new(mix.outputs[0],out.inputs['Surface'])
            if hasattr(m,'surface_render_method'):m.surface_render_method='DITHERED'
        else:
            m.node_tree.links.new(e.outputs[0], out.inputs['Surface'])
        self.materials[key] = m
        return m

    def _layer(self, z):
        if z is not None:
            return z
        self.z += .05
        return self.z

    def _link(self, data, color, name):
        self.counter += 1
        o = bpy.data.objects.new(f'{self.prefix}_{self.counter:04d}_{name}', data)
        bpy.context.collection.objects.link(o)
        data.materials.append(self.material(color))
        self.objects.append(o)
        return o

    def polygon(self, pts, color=WHITE, outline=None, width=8, z=None, name='fill'):
        z = self._layer(z)
        verts = [Vector(self._point(p,z)) for p in pts]
        triangles = tessellate_polygon([verts])
        idx = {tuple(v): i for i, v in enumerate(verts)}
        faces = [tuple(v if isinstance(v,int) else idx[tuple(v)] for v in tri) for tri in triangles]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        o = self._link(mesh, color, name)
        if outline:
            self.line(pts, outline, width, closed=True, smooth=False, z=z+.001, name=name+'_outline')
        return o

    def rect(self,x,y,w,h,color,z=None,outline=None,width=8,name='rectangle'):
        return self.polygon([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],color,outline,width,z,name)

    def line(self, pts, color=BLACK, width=10, closed=False, smooth=True, z=None, name='stroke', caps=True):
        z = self._layer(z)
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions = '3D'
        cu.resolution_u = 12
        cu.bevel_depth = width / 2
        cu.bevel_resolution = 3
        sp = cu.splines.new('BEZIER' if smooth else 'POLY')
        if smooth:
            sp.bezier_points.add(len(pts)-1)
            for p,xy in zip(sp.bezier_points,pts):
                p.co = self._point(xy,0)
                p.handle_left_type = p.handle_right_type = 'AUTO'
        else:
            sp.points.add(len(pts)-1)
            for p,xy in zip(sp.points,pts):
                p.co = (*self._point(xy,0),1)
        sp.use_cyclic_u = closed
        o = self._link(cu,color,name)
        # Flatten bevel in depth: later fill layers must correctly occlude an
        # earlier stroke, rather than collide with a cylindrical stroke volume.
        o.location.z=z
        o.scale.z=.0001
        if caps and not closed:
            for xy in [pts[0],pts[-1]]:
                self.ellipse(*xy,width/2,width/2,color,z=z,name=name+'_round_cap')
        return o

    def ellipse(self,cx,cy,rx,ry=None,color=WHITE,outline=None,width=8,z=None,name='ellipse',angle=0):
        ry = rx if ry is None else ry
        ca,sa = math.cos(angle),math.sin(angle)
        pts=[]
        for i in range(72):
            a=2*math.pi*i/72; x=rx*math.cos(a);y=ry*math.sin(a)
            pts.append((cx+x*ca-y*sa,cy+x*sa+y*ca))
        return self.polygon(pts,color,outline,width,z,name)

    def shape(self,pts,color,outline=BLACK,width=8,name='shape'):
        """Fill a sampled Catmull-Rom closed contour with a smooth black edge."""
        p = []
        for i in range(len(pts)):
            a,b,c,d=(pts[(i+j)%len(pts)] for j in (-1,0,1,2))
            for k in range(8):
                t=k/8;tt=t*t;ttt=tt*t
                p.append(tuple(.5*((2*b[q])+(-a[q]+c[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*tt+(-a[q]+3*b[q]-3*c[q]+d[q])*ttt) for q in (0,1)))
        return self.polygon(p,color,outline,width,name=name)

    def text(self,body,x,y,size=40,color=BLACK,align='LEFT',name='lettering'):
        z=self._layer(None)
        cu=bpy.data.curves.new(name,'FONT');cu.body=body;cu.size=size;cu.align_x=align
        o=self._link(cu,color,name);o.location=self._point((x,y),z)
        return o

    def camera(self):
        cu=bpy.data.cameras.new('DrawingCamera');o=bpy.data.objects.new('DrawingCamera',cu)
        bpy.context.collection.objects.link(o);o.location=(0,0,2000);cu.type='ORTHO';cu.ortho_scale=self.height
        cu.clip_end=5000;bpy.context.scene.camera=o
        return o

def reset_scene(ctx=None):
    ctx=ctx or {}
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    for collection in (bpy.data.meshes,bpy.data.curves,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
        for data in list(collection):
            if data.users==0:collection.remove(data)
    s=bpy.context.scene;s.render.engine='BLENDER_EEVEE_NEXT'
    s.render.resolution_x=ctx.get('width',1080);s.render.resolution_y=ctx.get('height',1920)
    s.render.resolution_percentage=100;s.render.fps=ctx.get('fps',30)
    s.render.image_settings.file_format='PNG';s.render.film_transparent=False
    s.world.color=(1,1,1)
    s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
    s.render.image_settings.color_mode='RGBA'
    c=Canvas();c.camera();return c

def clamp(v,a=0,b=1):return max(a,min(b,v))

def lerp(a,b,t):return a+(b-a)*clamp(t)

def smoothstep(t):
    t=clamp(t);return t*t*(3-2*t)
