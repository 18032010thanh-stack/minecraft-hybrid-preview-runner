"""Private runner-only source audio. Downloads only selected hashed sounds, never uploads raw audio."""
import json,urllib.request,hashlib,subprocess,sys,math,wave,struct,random
from pathlib import Path
from array import array
URL='https://piston-meta.mojang.com/v1/packages/297a2969e557f1baeaec6ba5dd45c847606e0905/36.json'
INDEX_HASH='297a2969e557f1baeaec6ba5dd45c847606e0905'
root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
target=Path(sys.argv[2]);receipt=Path(sys.argv[3])
def fetch(url,sha):
    with urllib.request.urlopen(url,timeout=60) as r:b=r.read()
    if hashlib.sha1(b).hexdigest()!=sha:raise ValueError('Asset SHA1 mismatch')
    return b
idx=json.loads(fetch(URL,INDEX_HASH))['objects']
# Metadata paths validated against supplied game sounds.json. Actual index is verified on runner.
cues=[
 (285,'random/bow',.55),(296,'random/glass1',.84),
 (317,'mob/horse/soft1',.43),(326,'mob/horse/soft2',.43),(340,'mob/horse/soft3',.43),(361,'mob/horse/soft4',.43),(372,'mob/horse/soft5',.43),
 (404,'block/chain/step1',.45),(419,'block/chain/step2',.55),(440,'block/chain/step3',.45),
 (602,'dig/cloth1',.42),(612,'step/cloth2',.40),
 (697,'random/bow',.65),(711,'mob/wolf/step1',.35),(723,'mob/wolf/step2',.35),(733,'random/pop',.48),(742,'mob/wolf/step3',.35),(752,'mob/wolf/step4',.35),(765,'random/pop',.48)
]
rate=48000;n=round(1006*rate/30);out=array('f',[0])*n
rows=[]
for frame,name,gain in cues:
 key='minecraft/sounds/'+name+'.ogg'
 if key not in idx:raise KeyError('Missing pinned sound '+key)
 sha=idx[key]['hash'];p=root/(sha+'.ogg')
 if not p.exists():p.write_bytes(fetch('https://resources.download.minecraft.net/'+sha[:2]+'/'+sha,sha))
 b=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-ac','1','-ar',str(rate),'-']);v=array('f');v.frombytes(b)
 base=round(frame*rate/30)
 for i,a in enumerate(v[:min(n-base,rate*3)]):out[base+i]+=a*gain
 rows.append({'frame':frame,'sound':key,'sha1':sha,'gain':gain})
# Original quiet rhythmic bed, independent of reference soundtrack.
for beat in range(68):
 base=int(beat*.49*rate)
 for j in range(min(n-base,int(.36*rate))):
  t=j/rate;out[base+j]+=.035*math.sin(math.tau*[196,246,294,220][beat%4]*t)*min(1,t/.01)*(1-t/.36)**2
# Original restrained transition cues, not a reconstruction of source music.
for frame in [12,35,72,110,225,310,384,476,495,515,595,645,677,771,803,902,954]:
 base=round(frame*rate/30)
 for j in range(min(n-base,int(.19*rate))):
  t=j/rate;out[base+j]+=.11*math.sin(math.tau*(640*t-130*t*t))*min(1,t/.008)*(1-t/.19)**2
peak=max(abs(v) for v in out);scale=min(1,.82/max(peak,1e-8))
with wave.open(str(target),'wb') as f:
 f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate)
 f.writeframes(b''.join(struct.pack('<hh',int(v*32767*scale),int(v*32767*scale)) for v in out))
receipt.write_text(json.dumps({'index_sha1':INDEX_HASH,'cues':rows,'duration_s':n/rate,'peak':peak*scale,'note':'Contains original cue tones plus selected official sound files; no raw sound archive published.'},indent=2))
