"""Renderer for scene-specific Blender reconstruction; never accepts source plates."""
import argparse
import importlib
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import bpy
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--video', required=True)
    p.add_argument('--frames', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--save-blend',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Production render is GitHub-only'
    video=int(args.video.removeprefix('video'))
    module='src.drawn.cushions_environment' if video == 1 else 'src.drawn.builders' if video <=4 else 'src.standalone.production' if video<=7 else 'src.ideas.scenes'
    builder=importlib.import_module(module)
    fps=60 if video==7 else 30
    args.out.mkdir(parents=True,exist_ok=True)
    receipts=[]
    for frame in map(int,args.frames.split(',')):
        start=time.monotonic()
        ctx={'frame':frame,'fps':fps,'width':1080,'height':1920}
        builder.build(video,frame/fps,ctx)
        scene=bpy.context.scene
        scene.render.resolution_x=1080;scene.render.resolution_y=1920
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG'
        scene.render.image_settings.color_mode='RGBA'
        scene.frame_set(frame+1)
        output=args.out/f'{args.video}_{frame:06d}.png'
        scene.render.filepath=str(output)
        bpy.ops.render.render(write_still=True)
        if args.save_blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out/f'{args.video}_{frame:06d}.blend'))
        receipts.append({'frame':frame,'seconds':time.monotonic()-start,'objects':len(scene.objects),
                         'image_sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
        (args.out/'receipt.json').write_text(json.dumps({'status':'TECHNICAL_PREVIEW_NOT_FINAL','video':video,
            'run_id':os.environ.get('GITHUB_RUN_ID'),'github_sha':os.environ.get('GITHUB_SHA'),
            'blender':bpy.app.version_string,'frames':receipts},indent=2))

if __name__=='__main__':main()
