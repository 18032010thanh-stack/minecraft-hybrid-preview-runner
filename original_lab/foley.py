"""Original stereo sound design; no reference soundtrack or raw game audio."""
import math,random,wave,struct
from pathlib import Path
rate=48000;dur=1006/30; rng=random.Random(44);n=round(rate*dur);out=[0.0]*n
def cue(t,length,freq,amp,kind='tone'):
 start=int(t*rate);count=int(length*rate)
 for j in range(count):
  if start+j>=n:break
  u=j/rate;env=min(1,u/.008)*((1-u/length)**2); phase=math.tau*(freq*u-90*u*u)
  sig=(rng.uniform(-1,1)*.65+math.sin(phase)*.35) if kind=='hit' else math.sin(phase)*.72+math.sin(phase*1.98)*.28
  out[start+j]+=sig*env*amp
# Soft original rhythmic bed: no imitation of source music.
for t in range(0,68):
 cue(t*.49,.40,[196,246,294,220][t%4],.075)
for f in [12,35,72,110,225,310,384,476,495,515,595,645,677,771,803,902,954]:
 cue(f/30,.22,660,.29)
for f in [95,160,197,269,282,315,344,360,374,396,416,436,445,610,627,651,695,708,727,741,757,832,855,875]:
 cue(f/30,.18,220,.18,'hit')
for f in [296,297,299,301]:cue(f/30,.28,1500,.22,'hit')
for f in [410,425,441]:cue(f/30,.17,850,.24,'hit')
for f in [520,902,970]:cue(f/30,.51,180,.34,'hit')
p=Path(__file__).parent/'foley.wav'
with wave.open(str(p),'wb') as f:
 f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate)
 f.writeframes(b''.join(struct.pack('<hh',int(max(-.94,min(.94,v))*32767),int(max(-.94,min(.94,v*.96))*32767)) for v in out))
