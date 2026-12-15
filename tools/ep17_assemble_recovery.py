"""Assemble original EP17 preview from 3360 new frames plus 840 proven native canary frames."""
import json,os,subprocess
from pathlib import Path
from fractions import Fraction
recovery=os.environ['RUN_ID'];run='49566310569';proof=49565355039;root=Path('inputs');files=[];frames=[];shards=[]
ranges=[[0,120],[120,240],[240,450],[450,570],[570,855],[855,1140],[1140,1260],[1260,1530],[1530,1800],[1800,1920],[1920,2190],[2190,2460],[2460,2580],[2580,2840],[2840,3100],[3100,3360],[3360,3480],[3480,3780],[3780,3900],[3900,4200]]
reuse=set([120,450,1140,1800,2460,3360,3780])
for a,b in ranges:
    use=a in reuse;p=root/(f'ep17-canary-{proof}-s{a}' if use else (f'ep17-r02-recovery-{recovery}-s240' if a==240 else f'ep17-r02-preview-{run}-s{a}'))
    m=json.loads((p/'manifest.json').read_text());r=json.loads((p/'receipt.json').read_text())
    assert [m['width'],m['height'],m['fps']]==[560,720,60]
    assert [x['frame'] for x in m['frames']]==list(range(a,b))
    assert r['engine']=='CYCLES' and r['samples']==4 and [r['width'],r['height']]==[405,720]
    v=p/f'EP17_s{a}.mp4';s=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',str(v)]))['streams'][0]
    assert int(s['nb_frames'])==b-a and Fraction(s['r_frame_rate'])==60 and [s['width'],s['height']]==[560,720]
    files.append(v);frames+=m['frames'];shards.append({'start':a,'end':b,'reused':use,'source_run':proof if use else (int(recovery) if a==240 else int(run)),'native_render_s':r['elapsed_s'],'blender':r['blender']})
assert [f['frame'] for f in frames]==list(range(4200))
assert sum(x['end']-x['start'] for x in shards if x['reused'])==840
out=Path('out/review');out.mkdir(parents=True,exist_ok=True)
Path('list.txt').write_text(''.join("file '"+str(p.resolve())+"'\n" for p in files))
(out/'SOURCE_MANIFEST.json').write_text(json.dumps({'source_commit':'7930ed1827ba420443e004462ff016e3092ea122','frames':frames,'shards':shards,'width':560,'height':720,'fps':60,'duration':70},indent=2))
video=out/'WILLFORGE_EP17_R02_VISUAL_560x720.mp4'
subprocess.run(['ffmpeg','-v','error','-xerror','-f','concat','-safe','0','-i','list.txt','-c','copy','-movflags','+faststart',str(video)],check=True)
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-f','null','-'],check=True)
q=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-show_frames','-show_entries','stream=width,height,time_base,r_frame_rate,avg_frame_rate,nb_frames,duration:frame=best_effort_timestamp','-of','json',str(video)]))
v=q['streams'][0];pts=[int(f['best_effort_timestamp']) for f in q['frames']]
assert [v['width'],v['height']]==[560,720] and Fraction(v['r_frame_rate'])==Fraction(v['avg_frame_rate'])==60
assert len(pts)==4200 and pts[0]==0 and all((b-a)*Fraction(v['time_base'])==Fraction(1,60) for a,b in zip(pts,pts[1:]))
assert abs(float(v['duration'])-70)<.001
(out/'EP17_VIDEO_QA.json').write_text(json.dumps({'frames':4200,'fps':60,'size':[560,720],'seconds':70,'decoded_all':True,'exact_cfr':True,'shards':len(shards),'seams':len(shards)-1,'reused_canary_frames':840,'new_frames':3360,'engine':'Blender Cycles','preview_only':True},indent=2))
