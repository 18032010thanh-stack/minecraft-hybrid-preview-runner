"""Private supplied music mux, original procedural contact SFX. No public music upload."""
import argparse,subprocess,hashlib,json
import numpy as np
from src.ep04 import *
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('music',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sr=48000;N=sr*50
raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(a.music),'-t','50','-ac','2','-ar',str(sr),'-f','f32le','-']);music=np.frombuffer(raw,dtype=np.float32).reshape(-1,2).copy();assert len(music)==N
music*=.76/max(1.,float(np.max(np.abs(music))));fade=np.minimum(1,np.arange(N)/(sr*.035))*np.minimum(1,np.arange(N)[::-1]/(sr*.18));music*=fade[:,None]
fx=np.zeros((N,2),np.float32);rng=np.random.default_rng(365);events=[];prev={}
for n in range(N_FRAMES):
 f=evaluate_frame(n)
 for actor in f['actors']:
  name=actor['name'];con=set(actor['contacts']);state=actor['state'];key=(name,f['day']);old=prev.get(key,con)
  if 'wrist_r' in con and 'wrist_r' not in old and name=='obsession':
   tt=np.arange(int(sr*.10))/sr;sig=(.12*np.sin(2*np.pi*91*tt)+.055*rng.normal(size=len(tt)))*np.exp(-tt*48);i=round(n/60*sr);L=min(len(sig),N-i);fx[i:i+L,0]+=.40*sig[:L];fx[i:i+L,1]+=.85*sig[:L];events.append(n)
  prev[key]=con
mix=music+fx;peak=float(np.max(np.abs(mix)));mix*=min(1.,.95/max(peak,1e-10));a.out.parent.mkdir(parents=True,exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ac','2','-ar',str(sr),'-i','-','-c:a','pcm_s16le',str(a.out)],input=mix.astype(np.float32).tobytes(),check=True)
print(json.dumps({'music_sha256':hashlib.sha256(a.music.read_bytes()).hexdigest(),'audio_sha256':hashlib.sha256(a.out.read_bytes()).hexdigest(),'duration':50,'sample_rate':sr,'sample_frames':N,'peak':float(np.max(np.abs(mix))),'rms':float(np.sqrt(np.mean(mix*mix))),'contact_sfx_events':events,'music_permission':'not verified; private review only'},indent=2))
