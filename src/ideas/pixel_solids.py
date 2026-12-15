"""Extrude observed Minecraft item pixels into native closed colored solids.

Only genuinely flat pixel-item source layers are accepted. Minecraft terrain,
blocks, and line-art characters must use their separate reconstruction paths.
"""
from pathlib import Path
from . import native as N
from ..common.vector_codec import read


def build_pixel_item(path,name=None,z=1.5,depth=.12):
    data=read(path)
    if data.get('native_prop_kind')!='MINECRAFT_PIXEL_ITEM':
        raise ValueError('Only a separately identified Minecraft pixel item may use sprite extrusion')
    width,height=data['size'];vertices=[];faces=[];materials=[];indices=[]
    for color_index,shape in enumerate(data['shapes']):
        xy=shape['vertices'];n=len(xy);offset=len(vertices)
        vertices.extend(((x+.5-width/2)/100,(height/2-y-.5)/100,z) for x,y in xy)
        vertices.extend(((x+.5-width/2)/100,(height/2-y-.5)/100,z-depth) for x,y in xy)
        edges={}
        for tri in shape['triangles']:
            a,b,c=tri;pa,pb,pc=xy[a],xy[b],xy[c]
            if (pb[0]-pa[0])*(pc[1]-pa[1])-(pb[1]-pa[1])*(pc[0]-pa[0])>0:b,c=c,b
            faces.append((offset+a,offset+b,offset+c));indices.append(color_index)
            faces.append((offset+n+c,offset+n+b,offset+n+a));indices.append(color_index)
            for e,f in ((a,b),(b,c),(c,a)):
                key=tuple(sorted((e,f)))
                if key in edges:edges[key]=None
                else:edges[key]=(e,f)
        for edge in edges.values():
            if edge is None:continue
            e,f=edge;faces.append((offset+f,offset+e,offset+n+e,offset+n+f));indices.append(color_index)
        materials.append(N.material(shape['rgb']))
    obj=N.mesh(name or Path(path).stem,vertices,faces,mats=materials,indices=indices)
    obj['geometry_type']='Closed native colored pixel-item extrusions, editable geometry and no raster plane'
    obj['provenance']='REFERENCE_DERIVED_RECONSTRUCTION'
    obj['reference_frame']=data['source_frame'];obj['native_prop_kind']='MINECRAFT_PIXEL_ITEM'
    obj['depth_assumption_world']=depth
    obj['depth_note']='Flat Minecraft item sprite observed in source; extrusion thickness inferred, hidden geometry not recoverable from single view'
    return obj
