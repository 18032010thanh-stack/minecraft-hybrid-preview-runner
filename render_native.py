"""Renderer for scene-specific Blender reconstruction; never accepts source plates."""
import argparse
import importlib
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import resource

import bpy
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--video', required=True)
    p.add_argument('--frames', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--save-blend',action='store_true')
    p.add_argument('--scope', choices=('replica','original','reference_study'), default='replica')
    p.add_argument('--samples', type=int)
    p.add_argument('--solid-face-culling', choices=('on','off'),
                   help='Explicit video06 comparison only; requires --samples 64')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Production render is GitHub-only'
    video=int(args.video.removeprefix('video'))
    assert 1 <= video <= 12
    from tools.native_culling_mode import validate_culling_mode, culling_override
    validate_culling_mode(args.solid_face_culling,video,args.scope,args.samples)
    if args.scope == 'original':
        assert 7 <= video <= 12
        module='src.ideas.original.scenes'
    else:
        assert video <= (6 if args.scope == 'replica' else 11)
        module='src.drawn.cushions_environment' if video == 1 else 'src.drawn.builders' if video <=4 else 'src.standalone.production' if video<=7 else 'src.ideas.scenes'
    frames=list(map(int,args.frames.split(',')))
    native_inputs=None
    if args.scope != 'original' and video in (1,5,6):
        from tools.native_input_overlay import prepare_native_inputs, validate_built_scene
        native_inputs=prepare_native_inputs(ROOT,os.environ.get('MINECRAFT_PRIVATE_INPUT'),video,frames)
        # Fix the existing loader's search root to the checked CC0 dependency
        # set; unrelated installed resource packs cannot change these frames.
        production=importlib.import_module('src.standalone.production')
        production.TEXTURE_ROOTS=[ROOT/'assets/textureless/assets/minecraft/textures/block']
        foregrounds={item['frame']:item for item in native_inputs['foregrounds']}
    builder=importlib.import_module(module)
    comparison_trees=importlib.import_module('src.standalone.trees') if args.solid_face_culling else None
    fps=60 if video==7 and args.scope == 'reference_study' else 30
    args.out.mkdir(parents=True,exist_ok=True)
    receipts=[]
    begun=time.time()
    for frame in frames:
        start=time.monotonic()
        ctx={'frame':frame,'fps':fps,'width':1080,'height':1920}
        with culling_override(comparison_trees,args.solid_face_culling):
            builder.build(video,frame/fps,ctx)
        built=time.monotonic()
        scene=bpy.context.scene
        appearance_gaps=validate_built_scene(scene,video,foregrounds[frame]) if native_inputs else []
        culling_metrics={field:int(scene.get(field,0)) for field in
                         ('solid_faces_before','solid_faces_culled','solid_faces_kept',
                          'leaf_faces_culled','leaf_faces_kept')} if video==6 and args.scope=='replica' else None
        if args.samples is not None:
            assert 1 <= args.samples <= 1024
            if scene.render.engine == 'BLENDER_EEVEE_NEXT':
                scene.eevee.taa_render_samples=args.samples
            elif scene.render.engine == 'CYCLES':
                scene.cycles.samples=args.samples
        scene.render.resolution_x=1080;scene.render.resolution_y=1920
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGBA'
        scene.frame_set(frame+1)
        output=args.out/f'{args.video}_{frame:06d}.png'
        scene.render.filepath=str(output)
        bpy.ops.render.render(write_still=True)
        rendered=time.monotonic()
        # One editable checkpoint per batch, as in render_vectors.py.
        if args.save_blend and not receipts:
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out/f'{args.video}_{frame:06d}.blend'), compress=True)
        saved=time.monotonic()
        receipts.append({'frame':frame,'seconds':saved-start,'objects':len(scene.objects),
                         'vertices':sum(len(obj.data.vertices) for obj in scene.objects if obj.type=='MESH'),
                         'build_seconds':built-start,'render_seconds':rendered-built,
                         'save_blend_seconds':saved-rendered,
                         'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                         'size':[scene.render.resolution_x,scene.render.resolution_y],
                         'engine':scene.render.engine,'samples_override':args.samples,
                         'native_foreground':foregrounds[frame] if native_inputs else None,
                         'known_appearance_gaps':appearance_gaps,
                         'voxel_culling':culling_metrics,
                         'image_sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
        temporary=args.out/'receipt.json.tmp'
        temporary.write_text(json.dumps({'status':'TECHNICAL_PREVIEW_NOT_FINAL','video':video,
            'scope':args.scope,'fps':fps,
            'solid_face_culling':args.solid_face_culling,
            'native_input_preflight':native_inputs,
            'run_id':os.environ.get('GITHUB_RUN_ID'),'github_sha':os.environ.get('GITHUB_SHA'),
            'blender':bpy.app.version_string,'started_at_unix':begun,'updated_at_unix':time.time(),
            'frames':receipts},indent=2)+'\n')
        os.replace(temporary,args.out/'receipt.json')

if __name__=='__main__':main()
