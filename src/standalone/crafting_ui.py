"""Editable native pixel geometry for the two crafting-grid close-ups."""
import math

import bpy
from mathutils import Vector

from .production import ink,texture


def polygon(name,points,material,depth=.6):
    s=bpy.context.scene;c=s.camera;vv=c.data.view_frame(scene=s)
    left,right=min(p.x for p in vv),max(p.x for p in vv)
    bottom,top=min(p.y for p in vv),max(p.y for p in vv)
    ratio=depth/-vv[0].z
    vertices=[((left+x/1080*(right-left))*ratio,(top-y/1920*(top-bottom))*ratio,0) for x,y in points]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vertices,[],[tuple(range(len(points)))]);mesh.update()
    mesh.materials.append(material)
    ob=bpy.data.objects.new(name,mesh);s.collection.objects.link(ob);ob.rotation_euler=c.rotation_euler
    ob.location=c.location+c.rotation_euler.to_quaternion()@Vector((0,0,-depth))
    uv=mesh.uv_layers.new(name='IconUV')
    coords=[(0,1),(1,1),(1,0),(0,0)]
    for li,co in zip(mesh.polygons[0].loop_indices,coords):uv.data[li].uv=co
    return ob


def rect(x,y,w,h,color,depth=.6,name='UIPixel'):
    return polygon(name,[(x,y),(x+w,y),(x+w,y+h),(x,y+h)],ink(color),depth)


FONT={
 'C':['01110','10001','10000','10000','10000','10001','01110'],
 'r':['00000','00000','10110','11001','10000','10000','10000'],
 'a':['00000','00000','01110','00001','01111','10001','01111'],
 'f':['00110','01001','01000','11100','01000','01000','01000'],
 't':['01000','01000','11110','01000','01000','01001','00110'],
 'i':['00100','00000','01100','00100','00100','00100','01110'],
 'n':['00000','00000','11110','10001','10001','10001','10001'],
 'g':['00000','01111','10001','10001','01111','00001','01110'],
 'I':['111','010','010','010','010','010','111'],
 'v':['00000','00000','10001','10001','10001','01010','00100'],
 'e':['00000','00000','01110','10001','11111','10000','01111'],
 'o':['00000','00000','01110','10001','10001','10001','01110'],
 'y':['00000','00000','10001','10001','01111','00001','01110'],
}


def label(text,x,y,p=15.5):
    cursor=x
    for char in text:
        glyph=FONT[char]
        for row,line in enumerate(glyph):
            for col,v in enumerate(line):
                if v=='1':rect(cursor+col*p,y+row*p,p,p,(62,62,62),.59)
        cursor+=(len(glyph[0])+1)*p


def slot(x,y,size):
    rect(x,y,size,size,(55,55,55),.595)
    rect(x+14,y+14,size-14,size-14,(255,255,255),.594)
    rect(x+14,y+14,size-30,size-30,(139,139,139),.593)


def isocube(cx,cy,width,texname):
    hw=width/2;dh=width*.28;vh=width*.58
    polygon('BlockIconTop',[(cx,cy-dh),(cx+hw,cy),(cx,cy+dh),(cx-hw,cy)],texture(texname,1.1),.57)
    polygon('BlockIconLeft',[(cx-hw,cy),(cx,cy+dh),(cx,cy+dh+vh),(cx-hw,cy+vh)],texture(texname,.76),.569)
    polygon('BlockIconRight',[(cx,cy+dh),(cx+hw,cy),(cx+hw,cy+vh),(cx,cy+dh+vh)],texture(texname,.56),.568)


def stick(cx,cy,scale=14):
    # The item icon is a diagonal sequence of square pixels with dark rim.
    for n in range(12):
        x=cx+(n-5.5)*scale;y=cy-(n-5.5)*scale
        rect(x-scale*.6,y-scale*.6,scale*1.7,scale*1.7,(56,40,13),.568)
    for n in range(12):
        x=cx+(n-5.5)*scale;y=cy-(n-5.5)*scale
        rect(x,y,scale*.82,scale*.82,(131,95,33),.566)


def crafting_ui(t):
    first=t<4
    # The first insert pushes in on its latter frames, second remains a wider
    # crop. Exact layout is native geometry, not a screenshot plane.
    if first:
        x,y,cell=92,742,302
        panel_top=487
    else:
        x,y,cell=170,741,261
        panel_top=521
    rect(0,panel_top-13,1080,1920-panel_top+13,(0,0,0),.61)
    rect(0,panel_top,1080,1920-panel_top,(255,255,255),.608)
    rect(0,panel_top+30,1080,1920-panel_top,(198,198,198),.606)
    label('Crafting',x-8,panel_top+83,16 if first else 14)
    for row in range(3):
        for col in range(3):slot(x+col*cell,y+row*cell,cell)
    label('Inventory',x-159,y+3*cell+35,16 if first else 14)
    for row in range(2):
        for col in range(6):slot(x-2*cell+col*cell,y+3*cell+220+row*cell,cell)
    for row in (1,2):stick(x+cell*1.5,y+cell*(row+.52),cell/20)
    tex='stone' if first else 'mossy_cobblestone'
    # Stone recipe contains all three cubes. Mossy cubes are inserted in order.
    count=3 if first else min(3,max(1,int((t-9.166667)/.24)+1))
    for col in range(count):isocube(x+cell*(col+.5),y+cell*.30,cell*.74,tex)
    # A small clipped recipe book on the left and clipped arrow on the right.
    rect(-70,y+cell*1.05,160,250,(0,0,0),.59)
    rect(-55,y+cell*1.10,128,215,(255,255,255),.588)
    polygon('RecipeBook',[(-35,y+cell*1.15),(40,y+cell*1.34),(-35,y+cell*1.55),(-70,y+cell*1.33)],ink((58,148,49)),.58)
    rect(1057,y+cell*1.41,75,45,(145,145,145),.59)
    bpy.context.scene['crafting_ui_status']='Native pixel/block reconstruction, layout pending source comparison'
