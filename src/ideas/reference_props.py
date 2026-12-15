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

def _table_axes():
    data=load('crafting_table_camera_calibration.json')
    O=Vector(data['origin_world']);U,V,H=[Vector(a) for a in data['axis_columns_world']]
    return O,U,V,H,data


def cell_block_world(name,corners,cells):
    A,B,C,D=map(Vector,corners);vertices=[];faces=[];colors=[];indices=[];lookup={}
    for y,row in enumerate(cells):
        for x,col in enumerate(row):
            if col is None:continue
            offset=len(vertices)
            for u,v in ((x/16,y/16),((x+1)/16,y/16),((x+1)/16,(y+1)/16),(x/16,(y+1)/16)):
                vertices.append(tuple(A*(1-u)*(1-v)+B*u*(1-v)+C*u*v+D*(1-u)*v))
            # Source face order follows UV. Reverse winding gives outward normals.
            faces.append((offset+3,offset+2,offset+1,offset))
            key=tuple(col)
            if key not in lookup:lookup[key]=len(colors);colors.append(col)
            indices.append(lookup[key])
    obj=N.mesh(name,vertices,faces,colors=colors,indices=indices)
    obj['geometry_type']='True equal-edge orthographic Minecraft cuboid,16x16 native colored cells'
    obj['provenance']='REFERENCE_DERIVED_RECONSTRUCTION';return obj


def crafting_table(z=None):
    data=load('crafting_table_f412.json');O,U,V,H,cal=_table_axes();objects=[]
    A,B,C,D=O,O+U,O+U+V,O+V
    for name,quad in [('top',(A,B,C,D)),('left',(D,C,C+H,D+H)),('right',(C,B,B+H,C+H))]:
        face=data['faces'][name];obj=cell_block_world('CraftingTable_'+name,quad,face['cells'])
        obj['inferred_hidden_cells']=len(face['inferred_hidden_cells'])
        obj['orthogonal_edges']=True;obj['equal_edges']=True;obj['max_reference_anchor_error_px']=cal['max_anchor_error_px'];objects.append(obj)
    return objects


def _plane_pixel(px,py,origin,u,v):
    # Solve orthographic screen constraints for a point on a real 3D plane.
    from mathutils import Matrix
    xy=Vector(((px-540)/100,(960-py)/100))
    ab=Matrix(((u.x,v.x),(u.y,v.y))).inverted()@(xy-Vector((origin.x,origin.y)))
    return origin+u*ab.x+v*ab.y


def chain_on_table(name,start,end,surface):
    O,U,V,H,cal=_table_axes();normal=-H.normalized();cross_width=cal['edge_length_world']*3/16
    lifted=normal*cross_width/2
    if surface=='top':a=_plane_pixel(*start,O+lifted,U,V);b=_plane_pixel(*end,O+lifted,U,V)
    elif surface=='floor':a=_plane_pixel(*start,O+H+lifted,U,V);b=_plane_pixel(*end,O+H+lifted,U,V)
    elif surface=='falling':a=_plane_pixel(*start,O+U,V,H);b=_plane_pixel(*end,O+H+lifted,U,V)
    else:raise ValueError(surface)
    axis=b-a;side=normal.cross(axis).normalized()*cross_width;cross=axis.normalized().cross(side).normalized()*cross_width
    result=[]
    for i,(width,crop) in enumerate(((side,(0,0,3,16)),(cross,(3,0,6,16)))):
        obj=N.textured_pixel_solid(name+str(i),'block/chain_inventory.png',a-width/2,width,axis,crop=crop,depth=tuple(axis.normalized().cross(width).normalized()*.006),shade=.91,tint=(142,148,181))
        obj['geometry_type']='Two orthogonal equal-width chain alpha solids, actual calibrated table/floor contact'
        obj['axis_dot_crosssection']=axis.normalized().dot(width.normalized())
        obj['source_depth_assumption']='Cross planes infer native Minecraft block chain shape; source single-view depth not observed';result.append(obj)
    return result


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
