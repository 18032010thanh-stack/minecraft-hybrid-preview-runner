#!/usr/bin/env python3
"""Decode video and measure consecutive image differences in a chosen crop.
Analysis aid only; does not count actual authored drawings or detect poses.
"""
import argparse, csv, json, subprocess, time
from pathlib import Path


def analyze(video, out, crop=None, threshold=2.0):
    if not 0<=threshold<=255: raise ValueError('Threshold must be 0..255')
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    vf=[]
    if crop:
        w,h,x,y=crop
        if w<=0 or h<=0 or x<0 or y<0: raise ValueError('Invalid crop')
        vf.append(f'crop={w}:{h}:{x}:{y}')
    vf+=['scale=160:160:flags=area','format=gray']
    args=['ffmpeg','-v','error','-xerror','-i',str(video),'-map','0:v:0','-vf',','.join(vf),'-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-']
    t=time.perf_counter(); previous=None; n=0; changes=0
    with (out/'frame_differences.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['frame_zero_based','mean_absolute_luma_change','candidate_change'])
        proc=subprocess.Popen(args,stdout=subprocess.PIPE)
        try:
            while True:
                b=proc.stdout.read(160*160)
                if not b: break
                if len(b)!=160*160: raise ValueError('Truncated frame')
                d=None if previous is None else sum(abs(x-y) for x,y in zip(previous,b))/len(b)
                flag=d is not None and d>=threshold; changes+=int(flag); w.writerow([n,'' if d is None else round(d,5),int(flag)]); n+=1; previous=b
            if proc.wait()!=0 or n==0: raise ValueError('Video decode failed')
        finally:
            if proc.poll() is None: proc.kill(); proc.wait()
    summary={'status':'ANALYSIS_ONLY','decoded_frames':n,'candidate_change_boundaries':changes,'luma_threshold':threshold,'crop_w_h_x_y':crop,'elapsed_seconds':round(time.perf_counter()-t,3),'notice':'Camera movement, lighting, compression and occlusion affect this signal. Candidate holds and changes require aligned character masks and adjacent-frame visual review; not a count of drawings.'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--video',required=True); p.add_argument('--out',required=True); p.add_argument('--crop',nargs=4,type=int); p.add_argument('--threshold',type=float,default=2.0); a=p.parse_args(); print(json.dumps(analyze(a.video,a.out,a.crop,a.threshold),indent=2))
