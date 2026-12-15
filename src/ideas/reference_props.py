"""Native color-cell Minecraft reconstruction from observed reference grids.

No image texture or frame plane. Each block face and each sprite's extrusion is
editable Blender geometry. Observed/inferred provenance lives beside each model.
"""
import json
from pathlib import Path
from mathutils import Vector
from . import native as N

ASSETS=Path(__file__).resolve().parent/'assets'/'reference_models'

def load(name):return json.loads((ASSETS/name).read_text())

def cell_block(name,quad,cells,zvalues):
    A,B,C,D=[Vector(N.point(*p,z)) for p,z in zip(quad,zvalues)]
    vertices=[];faces=[];colors=[];indices=[];lookup={}
    for y,row in enumerate(cells):
        for x,col in enumerate(row):
            if col is None:continue
            uv=((x/16,y/16),((x+1)/16,y/16),((x+1)/16,(y+1)/16),(x/16,(y+1)/16))
            offset=len(vertices)
            vertices.extend(tuple(A*(1-u)*(1-v)+B*u*(1-v)+C*u*v+D*(1-u)*v) for u,v in uv)
            faces.append(tuple(range(offset,offset+4)))
            key=tuple(col)
            if key not in lookup:lookup[key]=len(colors);colors.append(col)
            indices.append(lookup[key])
    obj=N.mesh(name,vertices,faces,colors=colors,indices=indices)
    obj['geometry_type']='Native Minecraft block face made of 16x16 colored quads'
    obj['provenance']='REFERENCE_DERIVED_RECONSTRUCTION';return obj

def crafting_table(z=.5):
    data=load('crafting_table_f412.json');objects=[]
    for name,zs in [('top',(z,z-.12,z-.25,z-.13)),('left',(z-.13,z-.25,z-.6,z-.48)),('right',(z-.25,z-.12,z-.47,z-.6))]:
        face=data['faces'][name];obj=cell_block('CraftingTable_'+name,face['screen_corners'],face['cells'],zs)
        obj['inferred_hidden_cells']=len(face['inferred_hidden_cells']);objects.append(obj)
    return objects

def pixel_item(name,model_name,*,affine=None,z=1.8,thickness=.07):
    data=load(model_name);M=affine or data['reference_affine_center_mapping'];cells=data['cells']
    O=Vector(N.point(M[0][2],M[1][2],z));U=Vector((M[0][0]/100,-M[1][0]/100,0));V=Vector((M[0][1]/100,-M[1][1]/100,0));D=Vector((0,0,-thickness))
    vertices=[];faces=[];colors=[];indices=[];lookup={}
    def quad(points,color):
        offset=len(vertices);vertices.extend(tuple(p) for p in points);faces.append(tuple(range(offset,offset+4)))
        key=tuple(color)
        if key not in lookup:lookup[key]=len(colors);colors.append(color)
        indices.append(lookup[key])
    opaque={(x,y) for y,row in enumerate(cells) for x,c in enumerate(row) if c is not None}
    for x,y in sorted(opaque):
        a=O+U*(x-.5)+V*(y-.5);b=a+U;c=b+V;d=a+V;color=cells[y][x]
        quad((a,b,c,d),color);quad((d+D,c+D,b+D,a+D),color)
        for neighbor,edge in (((x,y-1),(a,b)),((x+1,y),(b,c)),((x,y+1),(c,d)),((x-1,y),(d,a))):
            if neighbor not in opaque:
                e,f=edge;quad((e,f,f+D,e+D),[round(v*.75) for v in color])
    obj=N.mesh(name,vertices,faces,colors=colors,indices=indices);obj['provenance']='REFERENCE_DERIVED_RECONSTRUCTION';obj['geometry_type']='Native extruded 16x16 Minecraft item sprite';return obj
