"""Lossless native-frame transport. This does not create or replace Blender renders."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--folder', type=Path, required=True)
    p.add_argument('--video', required=True)
    p.add_argument('--fps', type=int, default=30)
    p.add_argument('--prune', action='store_true')
    a = p.parse_args()
    receipt = json.loads((a.folder/'receipt.json').read_text())
    frames = sorted(int(x['frame']) for x in receipt['frames'])
    assert frames and frames == list(range(frames[0], frames[-1]+1)), 'Contiguous scope required'
    for x in receipt['frames']:
        f = a.folder/f"{a.video}_{x['frame']:06d}.png"
        assert hashlib.sha256(f.read_bytes()).hexdigest() == x['image_sha256']
    output = a.folder/f'{a.video}_{frames[0]:06d}_{frames[-1]:06d}_RGB_LOSSLESS.mkv'
    t0 = time.monotonic()
    subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-framerate',str(a.fps),
        '-start_number',str(frames[0]),'-i',str(a.folder/f'{a.video}_%06d.png'),
        '-frames:v',str(len(frames)),'-an','-c:v','libx264rgb','-crf','0',
        '-preset','fast','-pix_fmt','rgb24','-color_range','pc','-colorspace','rgb',
        '-color_primaries','bt709','-color_trc','iec61966-2-1',str(output)],check=True)
    probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
        '-select_streams','v:0','-show_streams','-of','json',str(output)]))['streams'][0]
    assert int(probe['nb_read_frames']) == len(frames)
    assert [probe['width'],probe['height']] == [1080,1920]
    assert probe['r_frame_rate'] == f'{a.fps}/1'
    # Verify decoded RGB against native PNG RGB before removing any intermediate.
    png_hashes = subprocess.check_output(['ffmpeg','-v','error','-framerate',str(a.fps),
        '-start_number',str(frames[0]),'-i',str(a.folder/f'{a.video}_%06d.png'),
        '-frames:v',str(len(frames)),'-pix_fmt','rgb24','-f','framemd5','-'])
    vid_hashes = subprocess.check_output(['ffmpeg','-v','error','-i',str(output),
        '-pix_fmt','rgb24','-f','framemd5','-'])
    hashes = lambda b: [l.split(b',')[-1].strip() for l in b.splitlines() if l and not l.startswith(b'#')]
    assert hashes(png_hashes) == hashes(vid_hashes), 'Lossless transport mismatch'
    retained = sorted(set([frames[0],frames[-1],frames[len(frames)//2]]))
    meta = {'schema':'native-lossless-segment/1','video':a.video,'first_frame':frames[0],
        'last_frame':frames[-1],'frames':len(frames),'fps':a.fps,'file':output.name,
        'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'bytes':output.stat().st_size,
        'encoding_and_verification_seconds':time.monotonic()-t0,
        'rgb_frame_hash_verified':True,'retained_png_frames':retained,
        'github_sha':receipt['github_sha'],'run_id':receipt['run_id'],'final':False}
    (a.folder/'segment.json').write_text(json.dumps(meta,indent=2)+'\n')
    if a.prune:
        for frame in frames:
            if frame not in retained:
                (a.folder/f'{a.video}_{frame:06d}.png').unlink()
    print(json.dumps(meta))


if __name__ == '__main__':
    main()
