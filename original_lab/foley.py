"""Deterministic authored sound effects, not extracted from the reference."""
import wave, math, random, struct
from pathlib import Path
rate=24000; dur=1006/30; rng=random.Random(44); out=[0.0]*round(rate*dur)
def effect(t,length,freq,amp,kind='tone'):
    start=int(t*rate); n=int(length*rate)
    for i in range(n):
        if start+i>=len(out):break
        u=i/rate; decay=(1-u/length)**2
        signal=(rng.uniform(-1,1)*.52+math.sin(2*math.pi*freq*u)*.48) if kind=='hit' else math.sin(2*math.pi*(freq*u-90*u*u))
        out[start+i]+=signal*amp*min(1,u/.008)*decay
for t in [0.23,1.08,2.0,8.0,10.333,12.8,16.5,19.8,21.5,22.6,27.5,31.8]:effect(t,.19,620,.20)
for t in [3.2,4.3,5.6,6.8,7.4]:effect(t,.13,220,.13,'hit')
for t in [9.13,9.52]:effect(t,.32,920,.27,'hit')
for t in [10.8,11.4,12.2]:effect(t,.18,780,.14)
for t in [13.52,14.01,14.55,15.1,15.6]:effect(t,.15,200,.22,'hit')
for t in [17.0,17.4,18.05,18.6]:effect(t,.15,430,.18)
for t in [19.9,20.05,20.2,20.35,20.5,20.65]:effect(t,.19,150,.21,'hit')
for t in [21.93,23.35,24.5,25.9,26.8,28.5,29.3,30.1]:effect(t,.21,520,.17)
effect(32.0,.8,170,.25,'hit')
p=Path(__file__).parent/'foley.wav'
with wave.open(str(p),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(b''.join(struct.pack('<h',int(max(-.94,min(.94,v))*32767)) for v in out))
