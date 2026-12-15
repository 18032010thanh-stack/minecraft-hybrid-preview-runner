"""GitHub Blender entrypoint, exact selected frames and reproducible receipt."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.common.native_contours import build_contours


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--video', required=True)
    p.add_argument('--frames', required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--save-blend', action='store_true')
    args = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.environ.get('GITHUB_ACTIONS') == 'true', 'Production render is GitHub-only'
    args.out.mkdir(parents=True, exist_ok=True)
    records = []
    for frame in [int(v) for v in args.frames.split(',')]:
        t0 = time.monotonic()
        data = ROOT / 'data' / 'drawn_vectors' / args.video / f'{frame:06d}.vmesh'
        if not data.exists():
            data = ROOT / 'data' / 'drawn_vectors' / args.video / f'{frame:06d}.json.gz'
        scene = build_contours(data)
        scene.frame_set(frame + 1)
        output = args.out / f'{args.video}_{frame:06d}.png'
        scene.render.filepath = str(output)
        bpy.ops.render.render(write_still=True)
        if args.save_blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(args.out / f'{args.video}_{frame:06d}.blend'))
        records.append({'video':args.video,'frame':frame,'seconds':time.monotonic()-t0,
                        'image_sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
                        'source_contours_sha256':hashlib.sha256(data.read_bytes()).hexdigest(),
                        'objects':len(scene.objects), 'size':[scene.render.resolution_x,scene.render.resolution_y]})
        (args.out / 'receipt.json').write_text(json.dumps({
            'blender':bpy.app.version_string,'github_sha':os.environ.get('GITHUB_SHA'),
            'run_id':os.environ.get('GITHUB_RUN_ID'),'status':'TECHNICAL_RENDER_ONLY_NOT_FINAL',
            'frames':records},indent=2))


if __name__ == '__main__':
    main()
