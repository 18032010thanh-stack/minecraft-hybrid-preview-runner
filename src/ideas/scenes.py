"""Blender scene entry point for Ideas 08–11.

build(video_id,t,ctx) matches the production dispatcher API. The supplied source
contains real native mesh props, a layered native drawing loader, and a first
hybrid fidelity canary. It never silently promotes a scaffold to final.
"""
import gzip,json,math
from pathlib import Path
import bpy
from . import native as N

HERE=Path(__file__).resolve().parent


def add_contours(path,z=2):
    if str(path).endswith('.vmesh'):
        from ..common.vector_codec import read
        data=read(path)
    else:
        with gzip.open(path,'rt') as f:data=json.load(f)
    if data['schema']!='native-drawing-contours/2':
        raise ValueError('Ideas layered reconstruction requires triangulated v2 geometry')
    width,height=data['size'];vertices=[];faces=[];materials=[];indices=[]
    exact=data.get('settings',{}).get('polygon_boundary')=='pixel-cell-edges'
    if exact and bpy.context.scene.render.engine=='BLENDER_WORKBENCH':bpy.context.scene.display.render_aa='OFF'
    for number,shape in enumerate(data['shapes']):
        offset=len(vertices)
        vertices.extend(((x+.5-width/2)/100,(height/2-y-.5)/100,z+(0 if exact else number*.001)) for x,y in shape['vertices'])
        faces.extend(tuple(offset+i for i in face) for face in shape['triangles'])
        indices.extend([number]*len(shape['triangles']))
        materials.append(N.material(shape['rgb']))
    obj=N.mesh('IdeasNativeDrawing',vertices,faces,mats=materials,indices=indices)
    obj['method']='triangulated native vectors, reference-derived isolated drawn layer'
    bg=data.get('layer_policy',{}).get('outside_background_rgb',[253,253,253])
    if not data.get('layer_policy',{}).get('environment_excluded',False):N.polygon('DrawingBackground',[(0,0),(1080,0),(1080,1920),(0,1920)],bg,z=-10)
    return data


def _table_chain():
    from .reference_props import chain_on_table
    chain_on_table('TopChain',(247,1124),(447,1091),'top')
    chain_on_table('FallingChain',(359,1212),(408,1422),'falling')
    chain_on_table('GroundChain',(185,1398),(378,1458),'floor')


def build(video_id:int,t:float,ctx:dict):
    frame=int(ctx.get('frame',round(t*30)))
    item_index=HERE/'item_canaries'/f'video{video_id:02d}'/f'{frame:06d}.items.json'
    native_items=json.loads(item_index.read_text()) if video_id==11 and item_index.exists() else None
    from ..common.native_contours import reset_scene
    scene=reset_scene(ctx.get('width',1080),ctx.get('height',1920),ctx.get('fps',30))
    drawing_only=video_id==11 and (310<=frame<384 or 476<=frame<645 or 771<=frame<1006)
    scene.render.engine='BLENDER_WORKBENCH' if drawing_only or native_items else 'BLENDER_EEVEE_NEXT'
    if video_id==9 and frame==915:
        from .sift_world import build_pond_world,project_drawing_to_camera
        build_pond_world(t)
        drawing_path=HERE/'canary_data'/'video09'/'000915.vmesh'
        add_contours(drawing_path if drawing_path.exists() else drawing_path.with_name('000915.json.gz'),z=2)
        project_drawing_to_camera(bpy.data.objects['IdeasNativeDrawing'])
        scene['production_status']='NATIVE_SIFT_CANDIDATE_NOT_APPROVED'
        scene['reference_video_id']=9;scene['reference_frame_zero_based']=915
        return scene
    contours=(item_index.parent/native_items['drawn']) if native_items else ctx.get('contour_path')
    if contours:
        add_contours(contours,z=2)
    elif any((HERE/'canary_data'/f'video{video_id:02d}'/f'{frame:06d}.{ext}').exists() for ext in ['vmesh','json.gz']):
        candidate=next(HERE/'canary_data'/f'video{video_id:02d}'/f'{frame:06d}.{ext}' for ext in ['vmesh','json.gz'] if (HERE/'canary_data'/f'video{video_id:02d}'/f'{frame:06d}.{ext}').exists())
        if not candidate.exists():raise FileNotFoundError('Run trace_layers.py for the canary first')
        add_contours(candidate,z=2)
    else:
        raise RuntimeError(f'Ideas {video_id} frame {frame} has no approved drawing layer. Do not substitute a generic figure.')
    if native_items:
        from .pixel_solids import build_pixel_item
        for item in native_items['items']:
            build_pixel_item(item_index.parent/item['file'],name=item['name'],depth=item['depth_world'])
    elif video_id==11 and frame==90:
        from .reference_props import pixel_item
        pixel_item('ChocolateCake','chocolate_cake_f90.json');pixel_item('CarrotCake','carrot_cake_f90.json')
    elif video_id==11 and 384<=frame<476:
        from .reference_props import crafting_table
        crafting_table();_table_chain()
    elif video_id==11 and 225<=frame<310:
        # Wood block visible through / below the breakable glass.
        N.cuboid('OakPlank',(294,1141),(178,85),(-155,90),(0,211),z=.1)
        if frame<285:N.glass_block()
    elif video_id==8 and 800<=frame<938:
        N.bed()
    scene['reference_video_id']=video_id;scene['reference_frame_zero_based']=frame
    scene['production_status']='CONSTRUCTED_CANDIDATE_NOT_APPROVED'
    scene['unresolved']='MC texture matching and tracked prop motion; see shot manifest'
    return scene
