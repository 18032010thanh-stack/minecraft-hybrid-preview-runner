"""Manually authored native strokes for the visible creator signature."""
import bpy
from mathutils import Vector

from .production import ink


GLYPHS={
 'G':(1.15,[[(.95,.18),(.72,.06),(.37,.12),(.12,.44),(.14,.83),(.47,1),(.94,.88),(1.03,.59),(.63,.60)]]),
 'a':(.58,[[(.47,.62),(.31,.55),(.12,.70),(.12,.92),(.28,.98),(.46,.78),(.51,.56),(.49,.98)]]),
 'r':(.52,[[(.05,.98),(.12,.59),(.20,.59),(.29,.71),(.42,.62),(.49,.68)]]),
 'e':(.58,[[(.11,.77),(.48,.71),(.42,.57),(.22,.59),(.10,.78),(.21,.96),(.49,.94)]]),
 't':(.51,[[(.30,.30),(.30,.87),(.36,.99),(.48,.94)],[(.05,.54),(.55,.54)]]),
 'T':(.83,[[(.08,.06),(.79,.06)],[(.45,.07),(.46,.96)]]),
 'h':(.59,[[(.12,.14),(.12,.98),(.20,.70),(.37,.60),(.48,.73),(.48,.98)]]),
 'C':(1.10,[[(.97,.18),(.76,.06),(.44,.14),(.17,.51),(.19,.82),(.47,1),(.85,.88)]]),
 'o':(.58,[[(.40,.56),(.19,.59),(.10,.79),(.20,.96),(.42,.94),(.51,.74),(.40,.56)]])
}


def signature(t):
    if 3.9<=t<7.233333 or 16.5<=t<17.766667:
        origin=(96,70);height=152;advance=80;stroke=18
    elif 1.8<=t<2.333333 or 10.166667<=t<11.5:
        origin=(155,245);height=77;advance=45;stroke=12
    else:return
    s=bpy.context.scene;cam=s.camera;vv=cam.data.view_frame(scene=s);depth=.65
    left,right=min(v.x for v in vv),max(v.x for v in vv)
    bottom,top=min(v.y for v in vv),max(v.y for v in vv)
    scale=depth/-vv[0].z;pixel=(right-left)*scale/1080
    cursor=origin[0]
    for index,char in enumerate('GarrettTheCarrot'):
        width,paths=GLYPHS[char]
        for sub,path in enumerate(paths):
            curve=bpy.data.curves.new(f'Signature_{index}_{sub}','CURVE');curve.dimensions='3D'
            curve.resolution_u=8;curve.bevel_depth=stroke*pixel/2;curve.bevel_resolution=4;curve.use_fill_caps=True
            sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(path)-1)
            for bp,(gx,gy) in zip(sp.bezier_points,path):
                px=cursor+gx*advance;py=origin[1]+gy*height
                bp.co=((left+px/1080*(right-left))*scale,(top-py/1920*(top-bottom))*scale,0)
                bp.handle_left_type='AUTO';bp.handle_right_type='AUTO'
            ob=bpy.data.objects.new(curve.name,curve);s.collection.objects.link(ob);ob.rotation_euler=cam.rotation_euler
            ob.location=cam.location+cam.rotation_euler.to_quaternion()@Vector((0,0,-depth));curve.materials.append(ink((25,18,7)))
        cursor+=width*advance
    s['signature_status']='Manual editable curve reconstruction; letter shapes require final similarity review'
