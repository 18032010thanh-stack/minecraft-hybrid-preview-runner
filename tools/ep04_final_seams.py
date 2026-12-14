"""R06 final acceptance: all global frame identities, CFR, and 17 chunk joins.
No frame interpolation, per-chunk encodes, or changes to approved animation.
"""
import argparse,json,subprocess
from pathlib import Path
from fractions import Fraction
from math import dist
from PIL import Image,ImageDraw
import numpy as np
from src import ep04
from tools.frame_manifest import discover_frames
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--frames',type=Path,required=True);p.add_argument('--video',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    paths=discover_frames(a.frames)
    n=ep04.N_FRAMES;assert sorted(paths)==list(range(n))
    chunks=json.loads((a.frames/'selected_chunks.json').read_text())
    assert chunks[0]["first_frame"]==0 and chunks[-1]["last_frame"]==n-1
    assert all(a["last_frame"]+1==b["first_frame"] for a,b in zip(chunks,chunks[1:]))
    boundaries=[c["first_frame"] for c in chunks[1:]]
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries','stream=time_base,avg_frame_rate,width,height:frame=best_effort_timestamp','-of','json',str(a.video)]))
    stream=probe['streams'][0];tb=Fraction(stream['time_base'])
    ts=[int(x['best_effort_timestamp']) for x in probe['frames']]
    assert len(ts)==n and ts[0]==0
    assert Fraction(stream['avg_frame_rate'])==60 and (stream['width'],stream['height'])==(1080,1920)
    assert all((v-u)*tb==Fraction(1,60) for u,v in zip(ts,ts[1:])), 'non-CFR presentation timestamps'
    # Full-timeline proxy comparison: source vs decoded output, and every seam
    # compared with the natural neighboring motion. Report outliers, not
    # arbitrary motion speed thresholds. Black/fade duplicate frames allowed.
    W,H=108,192
    raw=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(a.video),'-map','0:v:0','-vf',f'scale={W}:{H}:flags=area,format=gray','-f','rawvideo','-'])
    assert len(raw)==n*W*H
    enc=np.frombuffer(raw,dtype=np.uint8).reshape(n,H,W)
    source=np.empty_like(enc)
    for k in range(n):
        with Image.open(paths[k]) as im:source[k]=np.asarray(im.convert('L').resize((W,H),Image.Resampling.BOX))
    s=source.astype(np.int16);d=enc.astype(np.int16)
    errors=np.abs(s-d).mean(axis=(1,2))
    sd=np.abs(np.diff(s,axis=0)).mean(axis=(1,2))
    dd=np.abs(np.diff(d,axis=0)).mean(axis=(1,2))
    assert float(errors.max())<8.,float(errors.max())
    seams=[];sheet=Image.new('RGB',(6*180,len(boundaries)*340),(17,19,23));draw=ImageDraw.Draw(sheet)
    for row,k in enumerate(boundaries):
        before,after=ep04.evaluate_frame(k-1),ep04.evaluate_frame(k)
        # Exact re-evaluation after unrelated frame ensures no chunk restart.
        ep04.evaluate_frame(n-1-k)
        assert before==ep04.evaluate_frame(k-1) and after==ep04.evaluate_frame(k)
        bm={x['name']:x for x in before['actors']}; am={x['name']:x for x in after['actors']}
        joint=max(dist(bm[k]['points'][j],am[k]['points'][j]) for k in bm.keys() & am.keys() for j in bm[k]['points'])
        source_delta=float(sd[k-1]);decoded_delta=float(dd[k-1])
        local=float(max(sd[max(0,k-5):min(n-1,k+4)]))
        # A duplicated decoded frame is not acceptable if source genuinely moved.
        assert not (source_delta>.15 and decoded_delta<.0001),('unexpected repeat',k)
        seams.append(dict(frame=k,time_seconds=k/60,source_delta=source_delta,decoded_delta=decoded_delta,local_source_max=local,max_pose_joint_delta_px=joint,scene_before=before['day'],scene_after=after['day'],proxy_error=float(max(errors[k-2:k+2]))))
        for col,i in enumerate(range(k-3,k+3)):
            with Image.open(paths[i]) as im:
                im=im.convert('RGB');im.thumbnail((180,320));sheet.paste(im,(col*180,row*340))
            draw.text((col*180+5,row*340+322),str(i)+(' | JOIN' if i==k else ''),fill='white')
    sheet.save(a.output/'SEAM_REVIEW.jpg',quality=91)
    report=dict(frame_count=n,fps=60,duration_seconds=n/60,first_pts=ts[0],last_pts=ts[-1],time_base=str(tb),cfr_exact=True,chunks=len(chunks),seams=seams,proxy_mean_error=float(errors.mean()),proxy_max_error=float(errors.max()),duplicate_visible_source_to_decode=0,source_duplicate_transitions=int(np.sum(sd==0)),decoded_duplicate_transitions=int(np.sum(dd==0)),limitations='Proxy downsample comparison and exact timestamps verify assembly, not subjective motion perception. Intentional held/faded frames may be equal.')
    (a.output/'SEAM_QA.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='seams'}))
if __name__=='__main__':main()
