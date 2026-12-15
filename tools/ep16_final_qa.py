"""Compare native production to approved R08 active portrait, not black bars.
Pixel checks complement, rather than replace, visual review.
"""
import argparse,json,subprocess,hashlib
from pathlib import Path
from fractions import Fraction
from PIL import Image,ImageDraw
import numpy as np
N=1920;W=405;H=720
REF_SHA="822c09e14aaeb2aeb2234f1ff88c55fb4aac5b91a99661c5b69e2c73113f5b36"
PROOF=[45,240,590,810,1140,1440,1649,1760,1919]
def raw_video(path,vf):
    return subprocess.Popen(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-an','-filter_threads','1','-vf',vf,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
def read(p):
    data=p.stdout.read(W*H*3)
    assert len(data)==W*H*3,('truncated video',len(data))
    return Image.frombytes('RGB',(W,H),data)
def finish(p):
    assert not p.stdout.read(1),'extra frames'
    assert p.wait()==0,'ffmpeg decode failed'
def stream_info(path):
    q=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries','stream=width,height,time_base,r_frame_rate,avg_frame_rate,nb_frames,duration:frame=best_effort_timestamp','-of','json',str(path)]))
    v=q['streams'][0];pts=[int(f['best_effort_timestamp']) for f in q['frames']]
    assert [v['width'],v['height']]==[1080,1920]
    assert Fraction(v['r_frame_rate'])==Fraction(v['avg_frame_rate'])==60
    assert len(pts)==N and int(v['nb_frames'])==N and pts[0]==0
    assert all((b-a)*Fraction(v['time_base'])==Fraction(1,60) for a,b in zip(pts,pts[1:]))
    assert abs(float(v['duration'])-32)<.001
def sheet(pairs,path):
    n=len(pairs);cols=min(4,n);rows=(n+cols-1)//cols
    tw,th=158,281
    canvas=Image.new('RGB',(cols*2*tw,rows*(th+25)),(20,24,31));d=ImageDraw.Draw(canvas)
    for i,(n,old,new,error) in enumerate(pairs):
        x=(i%cols)*tw*2;y=(i//cols)*(th+25)
        d.text((x+4,y+4),f'{n/60:.2f}s  Ref / Native  {error:.2f}',fill='white')
        canvas.paste(old.resize((tw,th),Image.Resampling.LANCZOS),(x,y+25))
        canvas.paste(new.resize((tw,th),Image.Resampling.LANCZOS),(x+tw,y+25))
    canvas.save(path,quality=94)
def run():
    p=argparse.ArgumentParser();p.add_argument('--ref',type=Path,required=True);p.add_argument('--proof',type=Path);p.add_argument('--video',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert (a.proof is None)!=(a.video is None)
    assert hashlib.sha256(a.ref.read_bytes()).hexdigest()==REF_SHA
    a.out.mkdir(parents=True,exist_ok=True)
    ref=raw_video(a.ref,'format=rgb24,crop=405:720:77:0:exact=1')
    if a.video:
        stream_info(a.video);final=raw_video(a.video,'scale=405:720:flags=area,format=rgb24')
        wanted=set(range(N));samples=set(PROOF+[0,119,120,599,600,959,960,1559,1560,1649,1650])
    else:
        wanted=set(PROOF);samples=wanted
    errors=[];pairs=[];seams=[]
    prev_ref=prev_new=None
    for n in range(N):
        old=read(ref)
        if n not in wanted:continue
        if a.video:new=read(final)
        else:
            with Image.open(a.proof/f'{n:06d}.png') as im:
                assert im.size==(1080,1920);new=im.convert('RGB').resize((W,H),Image.Resampling.BOX)
        x=np.asarray(old,dtype=np.int16);y=np.asarray(new,dtype=np.int16)
        error=float(np.mean(np.abs(x-y)));errors.append({'frame':n,'mae':error})
        if n in samples:pairs.append((n,old,new,error))
        if a.video and n and n%120==0:
            od=float(np.mean(np.abs(x-prev_ref)));nd=float(np.mean(np.abs(y-prev_new)))
            seams.append({'frame':n,'reference_change':od,'native_change':nd,'delta':abs(nd-od)})
        prev_ref,prev_new=x,y
    finish(ref)
    if a.video:finish(final)
    mean=float(np.mean([x['mae'] for x in errors]));peak=max(errors,key=lambda x:x['mae'])
    qa={'comparison_frames':len(errors),'mean_rgb_mae':mean,'worst':peak,'seams':seams,'native_size':[1080,1920],'fps':60,'expected_frames':N,'mode':'full' if a.video else 'proof','pixel_metric_scope':'downscaled RGB against exact approved compressed preview; different rasterization expected','passed':mean<7.0 and peak['mae']<13.0 and all(s['delta']<8.0 for s in seams)}
    (a.out/'COMPARE_QA.json').write_text(json.dumps(qa,indent=2))
    sheet(pairs,a.out/'COMPARE.jpg')
    print(json.dumps(qa,indent=2))
    assert qa['passed'],qa
if __name__=='__main__':run()
