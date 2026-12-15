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
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Production render is GitHub-only'
    video=int(args.video.removeprefix('video'))
    assert 1 <= video <= 12
    if args.scope == 'original':
        assert 7 <= video <= 12
        module='src.ideas.original.scenes'
    else:
        assert video <= (6 if args.scope == 'replica' else 11)
        module='src.drawn.cushions_environment' if video == 1 else 'src.drawn.builders' if video <=4 else 'src.standalone.production' if video<=7 else 'src.ideas.scenes'
    builder=importlib.import_module(module)
    fps=60 if video==7 and args.scope == 'reference_study' else 30
    args.out.mkdir(parents=True,exist_ok=True)
    receipts=[]
    begun=time.time()
    for frame in map(int,args.frames.split(',')):
        start=time.monotonic()
        ctx={'frame':frame,'fps':fps,'width':1080,'height':1920}
        builder.build(video,frame/fps,ctx)
        built=time.monotonic()
        scene=bpy.context.scene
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
                         'build_seconds':built-start,'render_seconds':rendered-built,
                         'save_blend_seconds':saved-rendered,
                         'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                         'size':[scene.render.resolution_x,scene.render.resolution_y],
                         'engine':scene.render.engine,'samples_override':args.samples,
                         'image_sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
        temporary=args.out/'receipt.json.tmp'
        temporary.write_text(json.dumps({'status':'TECHNICAL_PREVIEW_NOT_FINAL','video':video,
            'scope':args.scope,'fps':fps,
            'run_id':os.environ.get('GITHUB_RUN_ID'),'github_sha':os.environ.get('GITHUB_SHA'),
            'blender':bpy.app.version_string,'started_at_unix':begun,'updated_at_unix':time.time(),
            'frames':receipts},indent=2)+'\n')
        os.replace(temporary,args.out/'receipt.json')

if __name__=='__main__':main()
