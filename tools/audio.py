#!/usr/bin/env python3
"""Original, deterministic stereo score and tactile Foley for the five films.

Every sample is synthesized here. No downloaded recording, reference soundtrack,
voice clone, model, or external music asset is used. Episode AUDIO events use the
same absolute seconds as the geometry evaluator. In EP05 every audible drum
strike comes from that event list; the score never invents additional strikes.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys
import wave

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SR = 48000
PROFILES = {
    "01": {"bpm": 94, "root": 50, "timbre": "string", "chords": [(0, 3, 7), (-2, 2, 5), (-5, 0, 3), (-7, -3, 0)], "motif": [0, 7, 3, 2, 0, 10, 7, 5], "quiet": [(10.9, 12.6), (23.2, 26.0)], "mood": "tense canal pulse opening into a warm shared resolution"},
    "02": {"bpm": 800/9, "root": 45, "timbre": "marimba", "chords": [(0, 3, 7), (-2, 2, 5), (-5, 0, 3), (-7, -3, 0)], "motif": [0, 3, 7, 10, 7, 5, 3, 2], "quiet": [(14.0, 18.0)], "mood": "off-balance water texture settling into a shared rowing pulse"},
    "03": {"bpm": 78, "root": 48, "timbre": "felt", "chords": [(0, 4, 7), (-3, 0, 4), (-7, -3, 0), (-5, -1, 2)], "motif": [0, 4, 7, 9, 7, 4, 2, 0], "quiet": [], "mood": "intimate workshop piano, space for disappointment, gentle renewal"},
    "04": {"bpm": 112, "root": 43, "timbre": "pluck", "chords": [(0, 3, 7), (-2, 2, 5), (-5, 0, 3), (-7, -3, 0)], "motif": [0, 7, 10, 7, 5, 3, 2, 0], "quiet": [], "mood": "light urban momentum, a deliberate pause, then a hopeful return"},
    "05": {"bpm": 96, "root": 50, "timbre": "felt", "chords": [(0, 3, 7), (-5, 0, 3), (-2, 2, 5), (0, 4, 7)], "motif": [0, 7, 3, 5, 7, 10, 9, 7], "quiet": [], "mood": "restrained harmonic support under synchronized authored street percussion"},
}


def midi(note: float) -> float:
    return 440.0 * 2.0 ** ((note - 69.0) / 12.0)


def lowpass(x: np.ndarray, width: int) -> np.ndarray:
    """A short moving-average colour filter; deterministic and O(n)."""
    width = max(1, int(width))
    if width <= 1:
        return x
    s = np.empty(len(x) + 1, dtype=np.float64)
    s[0] = 0.0
    np.cumsum(x, dtype=np.float64, out=s[1:])
    result = np.zeros_like(x, dtype=np.float32)
    result[width-1:] = (s[width:] - s[:-width]) / width
    return result


def envelope(t: np.ndarray, duration: float, attack: float, release: float, decay: float = 0.0) -> np.ndarray:
    e = np.minimum(1.0, t / max(attack, 1/SR))
    e *= np.minimum(1.0, np.maximum(0.0, duration-t) / max(release, 1/SR))
    if decay:
        e *= np.exp(-decay*t)
    return e


def note(pitch: float, duration: float, timbre: str, rng: np.random.Generator) -> np.ndarray:
    t = np.arange(max(1, round(duration*SR)), dtype=np.float32)/SR
    f = midi(pitch)
    if timbre == "pad":
        s = (.65*np.sin(2*np.pi*f*t) + .19*np.sin(2*np.pi*f*1.0011*t+.4)
             + .12*np.sin(2*np.pi*f*2*t+.6) + .045*np.sin(2*np.pi*f*3*t))
        e = envelope(t, duration, min(.42, duration/4), min(.7, duration/3))
    elif timbre == "felt":
        s = np.sin(2*np.pi*f*t)*np.exp(-1.3*t)
        s += .25*np.sin(2*np.pi*f*2.002*t)*np.exp(-3.8*t)
        s += .09*np.sin(2*np.pi*f*3.003*t)*np.exp(-6.0*t)
        s += .014*lowpass(rng.standard_normal(len(t)).astype(np.float32), 9)*np.exp(-25*t)
        e = envelope(t, duration, .005, min(.25, duration/3))
    elif timbre == "marimba":
        s = np.sin(2*np.pi*f*t)*np.exp(-4.0*t)
        s += .22*np.sin(2*np.pi*f*3.99*t)*np.exp(-10.0*t)
        s += .08*np.sin(2*np.pi*f*9.91*t)*np.exp(-22*t)
        e = envelope(t, duration, .002, min(.09, duration/3))
    elif timbre == "string":
        s = sum((.78/k**1.4)*np.sin(2*np.pi*f*k*t+.06*k)*np.exp(-(1.7+.5*k)*t) for k in range(1, 7))
        e = envelope(t, duration, .008, min(.2, duration/3))
    elif timbre == "bass":
        s = np.sin(2*np.pi*f*t) + .18*np.sin(2*np.pi*f*2*t) + .045*np.sin(2*np.pi*f*3*t)
        e = envelope(t, duration, .012, min(.17, duration/3), 1.6)
    else:
        s = np.sin(2*np.pi*f*t)*np.exp(-2.4*t)
        s += .28*np.sin(2*np.pi*f*2*t)*np.exp(-5.5*t)
        s += .11*np.sin(2*np.pi*f*4*t)*np.exp(-9*t)
        e = envelope(t, duration, .003, min(.16, duration/3))
    return np.asarray(s*e, dtype=np.float32)


def put(stereo: np.ndarray, signal: np.ndarray, time: float, gain: float = 1.0, pan: float = 0.0) -> None:
    start = round(float(time)*SR)
    offset = max(0, -start)
    start = max(0, start)
    count = min(len(signal)-offset, len(stereo)-start)
    if count <= 0:
        return
    angle = (max(-1., min(1., float(pan)))+1)*math.pi/4
    v = signal[offset:offset+count]*float(gain)
    stereo[start:start+count, 0] += v*math.cos(angle)
    stereo[start:start+count, 1] += v*math.sin(angle)


def foley(kind: str, rng: np.random.Generator, requested_duration: float | None = None, pitch: float = 0.) -> np.ndarray:
    k = kind.lower().replace("-", "_").replace(" ", "_")
    aliases = {"footstep":"step", "footsteps":"step", "wood_flex":"rope", "wood_crack":"crack", "stick_snap":"snap", "drum_hit":"tom", "drum":"tom", "hit":"tom", "rim_tap":"rim", "rimshot":"rim", "palm_hit":"palm", "hand_drum":"palm", "oar_entry":"oar", "oar_stroke":"oar", "tool_drop":"metal", "rope_pull":"rope", "scooter":"wheel", "tram":"train", "break":"crack", "pottery":"ceramic", "gold":"chime"}
    k = aliases.get(k, k)
    if "splash" in k: k="splash"
    elif "clap" in k: k="clap"
    elif "step" in k: k="step"
    elif "oar" in k: k="oar"
    elif "rope" in k: k="rope"
    elif "ceramic" in k or "clay" in k: k="ceramic"
    elif "metal" in k or "latch" in k: k="metal"
    elif "wood" in k: k="wood"
    durations = {"kick":.42,"snare":.28,"rim":.16,"palm":.29,"tom":.38,"hat":.08,"clap":.3,"applause":1.6,"wood":.26,"step":.2,"tap":.18,"metal":.8,"ceramic":.85,"splash":.65,"oar":.6,"rope":.6,"whoosh":.48,"cloth":.32,"crack":.24,"snap":.18,"bell":1.4,"chime":1.4,"rolling":.85,"wheel":.9,"brake":.38,"train":1.4,"wind":1.0,"rumble":1.2,"impact":.5}
    duration = max(.025, min(6.0, float(requested_duration or durations.get(k, .28))))
    t = np.arange(round(duration*SR), dtype=np.float32)/SR
    noise = rng.standard_normal(len(t)).astype(np.float32)
    pitch_ratio = 2**(float(pitch)/12)
    if k == "applause":
        s=np.zeros_like(t)
        for hit in np.arange(0,max(.01,duration-.2),.105):
            start=round((float(hit)+float(rng.uniform(0,.034)))*SR)
            clap=foley("clap",rng)*float(rng.uniform(.13,.28))
            count=min(len(clap),len(s)-start)
            if count>0:s[start:start+count]+=clap[:count]
    elif k == "kick":
        phase=2*np.pi*(45*t+55*.022*(1-np.exp(-t/.022)))
        s=np.sin(phase)*np.exp(-10*t)+.04*noise*np.exp(-130*t)
    elif k in ("snare", "clap"):
        band=lowpass(noise, 3)-lowpass(noise, 30)
        if k=="clap":
            e=sum(np.where(t>=q, np.exp(-np.maximum(0,t-q)*48), 0) for q in (0,.012,.024))
            s=.46*band*e
        else:
            s=.65*band*np.exp(-19*t)+.28*np.sin(2*np.pi*178*t)*np.exp(-24*t)
    elif k in ("tom", "palm"):
        base=(111 if k=="tom" else 135)*pitch_ratio
        s=np.sin(2*np.pi*(base*t+8*.035*(1-np.exp(-t/.035))))*np.exp(-12*t)
        s+=.3*np.sin(2*np.pi*base*1.61*t)*np.exp(-18*t)+.16*lowpass(noise,7)*np.exp(-70*t)
    elif k in ("rim", "wood", "tap", "step"):
        base={"rim":430,"wood":220,"tap":330,"step":135}[k]*pitch_ratio
        s=.66*np.sin(2*np.pi*base*t)*np.exp(-34*t)
        s+=.27*np.sin(2*np.pi*base*2.41*t)*np.exp(-47*t)
        s+=.26*(lowpass(noise,7) if k=="step" else noise)*np.exp(-85*t)
    elif k=="hat":
        s=(noise-lowpass(noise,5))*.24*np.exp(-65*t)
    elif k in ("metal", "ceramic", "bell", "chime"):
        base={"metal":660,"ceramic":890,"bell":1046.5,"chime":1318.51}[k]*pitch_ratio
        decay=7 if k in ("metal","ceramic") else 2.7
        ratios=(1,2.41,3.18,4.77) if k in ("metal","ceramic") else (1,2,3.001,4.002)
        s=sum((.65/(i+1)**1.6)*np.sin(2*np.pi*base*r*t)*np.exp(-(decay+i*2.4)*t) for i,r in enumerate(ratios))
        s+=.07*noise*np.exp(-130*t)
    elif k in ("crack","snap"):
        s=.65*(noise-lowpass(noise,8))*np.exp(-115*t)
        s+=.43*np.sin(2*np.pi*210*t)*np.exp(-39*t)
        s+=.22*np.sin(2*np.pi*507*t)*np.exp(-53*t)
    elif k in ("splash","oar"):
        e=(1-np.exp(-95*t))*np.exp(-(6 if k=="splash" else 8)*t)
        s=(lowpass(noise,5)*.75+lowpass(noise,32)*.7)*e
        s+=.12*np.sin(2*np.pi*(180*t+24*t*t))*np.exp(-20*t)
    elif k=="rope":
        e=np.sin(np.pi*np.minimum(1,t/duration))**.7
        s=(lowpass(noise,4)-lowpass(noise,20))*.35*e*(.65+.35*np.sin(2*np.pi*33*t)**2)
        s+=.1*np.sin(2*np.pi*(95*t+18*t*t))*e
    elif k in ("whoosh","cloth","brake"):
        e=np.sin(np.pi*np.minimum(1,t/duration))**1.4
        s=(lowpass(noise,6)-lowpass(noise,65))*.65*e
        if k=="brake":s+=.12*np.sin(2*np.pi*(320*t+420*t*t))*e
    elif k in ("rolling","wheel","train","wind","rumble"):
        e=envelope(t,duration,min(.1,duration/4),min(.3,duration/3))
        s=lowpass(noise,45)*1.3+.13*np.sin(2*np.pi*49*t)+.055*np.sin(2*np.pi*73*t)
        if k in ("rolling","wheel"):s*=.7+.3*np.sin(2*np.pi*13*t)**2
        s*=e
    else:
        phase=2*np.pi*(42*t+55*.04*(1-np.exp(-t/.04)))
        s=np.sin(phase)*np.exp(-11*t)+.55*lowpass(noise,6)*np.exp(-25*t)
    return np.asarray(s*envelope(t,duration,.0015,min(.04,duration/4)),dtype=np.float32)


def normalize_events(data: dict, duration: float) -> list[dict]:
    events=[]
    for raw in data.get("events", []):
        if isinstance(raw, dict):
            event=dict(raw)
            event["time"]=float(event.get("time",event.get("at",event.get("t",0))))
            event["type"]=str(event.get("type",event.get("kind","tap")))
        elif isinstance(raw,(list,tuple)) and len(raw)>=2:
            event={"time":float(raw[0]),"type":str(raw[1]),"strength":float(raw[2]) if len(raw)>2 else .7}
        else:
            raise ValueError(f"Invalid AUDIO event: {raw!r}")
        if not math.isfinite(event["time"]):raise ValueError("Non-finite audio time")
        if 0<=event["time"]<duration:
            event["strength"]=max(0.,min(1.5,float(event.get("strength",event.get("gain",.7)))))
            event["pan"]=max(-1.,min(1.,float(event.get("pan",0.))))
            events.append(event)
    return sorted(events,key=lambda e:(e["time"],e["type"]))


def quiet_windows(data: dict, profile: dict) -> list[tuple[float,float]]:
    windows=list(profile["quiet"])
    for raw in data.get("quiet",data.get("quiet_windows",[])):
        if isinstance(raw,dict):a,b=raw.get("start",raw.get("a")),raw.get("end",raw.get("b"))
        else:a,b=raw
        if float(b)>float(a):windows.append((float(a),float(b)))
    return windows


def compose(episode: str, duration: float, data: dict) -> tuple[np.ndarray,dict]:
    profile=PROFILES[episode]
    n=round(duration*SR)
    music=np.zeros((n,2),dtype=np.float32)
    effects=np.zeros((n,2),dtype=np.float32)
    rng=np.random.default_rng(515100+int(episode))
    beat=60/float(data.get("bpm",profile["bpm"]))
    bar=4*beat
    origin=20.0 if episode=="02" else 0.0
    root=profile["root"]
    # Hand-authored chord palette; inversions preserve a restrained, close voicing.
    for i,time in enumerate(np.arange(-.15,duration,bar*2)):
        chord=profile["chords"][i%4]
        if time>duration*.76:
            chord=(3,7,10) if episode=="05" else (0,4,7) if episode in ("01","04") else (0,3,7) if episode=="02" else (0,4,7)
        level=.034 if episode=="05" else .055
        for k,offset in enumerate(chord):
            put(music,note(root+12+offset,bar*2+.7,"pad",rng),float(time),level,(-.65,0,.65)[k])
    # An original, sparse eight-note phrase with rests and small velocity accents.
    for i,time in enumerate(np.arange(.7,duration-1,beat)):
        if i%8 in (3,6) or (episode=="03" and i%2):continue
        if episode=="05" and time<37.2:continue
        if episode=="02" and 12<time<20:continue
        motif=profile["motif"]
        pitch=root+24+motif[(i+(i//8)*2)%len(motif)]
        gain=(.09 if episode=="03" else .067)*(.8+.2*math.cos(i*1.31))
        if episode=="05":gain*=.42
        put(music,note(pitch,beat*1.7,profile["timbre"],rng),float(time),gain,.38*math.sin(i*.77))
    # Low bass and quiet percussion are the score, not scene Foley. EP05 excludes
    # this entire layer so that visible drum contacts own the complete rhythm.
    if episode!="05":
        start=origin if episode=="02" else .2
        for i,time in enumerate(np.arange(start,duration-1,beat)):
            phase=(time-origin)/max(bar*2,1e-6)
            chord=profile["chords"][math.floor(phase)%4]
            if i%2==0:
                put(music,note(root-12+chord[0],beat*1.45,"bass",rng),float(time),.086 if episode!="03" else .045)
            if episode in ("01","02","04") and (episode!="01" or time>6):
                put(music,foley("kick" if i%4==0 else "wood" if i%2 else "hat",rng),float(time),.047 if i%4==0 else .022,.22*math.sin(i))
            if episode=="04" and 3<time<12:
                put(music,foley("hat",rng),float(time+beat*.57),.016,.35)
    # Low-level original environmental bed, deliberately beneath the action.
    for channel in range(2):
        noise=rng.standard_normal(n).astype(np.float32)
        bed=lowpass(noise,22 if episode in ("01","02","03") else 110)
        slow=np.sin(np.arange(n,dtype=np.float32)/SR*(.47+channel*.06)+channel)**2
        effects[:,channel]+=bed*(.009+.007*slow)
    clock=np.arange(n,dtype=np.float32)/SR
    dynamics=.65+.35*np.minimum(1,np.maximum(0,(clock-duration*.48)/(duration*.32)))
    for raw in data.get("build",[]):
        if isinstance(raw,dict):a,b=float(raw["start"]),float(raw["end"])
        else:a,b=map(float,raw)
        if b<=a:raise ValueError("Invalid AUDIO build interval")
        u=np.minimum(1,np.maximum(0,(clock-a)/(b-a)))
        u=u*u*(3-2*u)
        window=np.minimum(1,np.maximum(0,(clock-a+.25)/.25))*np.minimum(1,np.maximum(0,(b+.5-clock)/.5))
        dynamics*=1+window*(-.18+.46*u)
    for a,b in quiet_windows(data,profile):
        enter=np.minimum(1,np.maximum(0,(clock-a)/.18))
        leave=np.minimum(1,np.maximum(0,(b-clock)/.18))
        dynamics*=1-.88*np.minimum(enter,leave)
    music*=dynamics[:,None]
    # A short, dark stereo room, using only this freshly synthesized score.
    dry=music.copy()
    for delay,gain in ((.071,.16),(.113,.11),(.179,.065)):
        shift=round(delay*SR)
        for channel in range(2):
            wet=lowpass(dry[:,1-channel],19)
            music[shift:,channel]+=wet[:-shift]*gain
    # Explicit story silence also cuts the reverb tail. Fade just outside the
    # interval so its exact interior contains no musical signal.
    silence_windows=[(float(a),float(b)) for a,b in data.get("silence_windows",[])]
    for a,b in silence_windows:
        enter=np.minimum(1,np.maximum(0,(clock-(a-.045))/.045))
        leave=np.minimum(1,np.maximum(0,((b+.06)-clock)/.06))
        music*=((1-np.minimum(enter,leave))[:,None])
    events=normalize_events(data,duration)
    for index,event in enumerate(events):
        erng=np.random.default_rng(701000+10000*int(episode)+index)
        sound=foley(event["type"],erng,event.get("duration"),float(event.get("pitch",0)))
        gain=.27*event["strength"]
        if episode=="05" and event["type"] in ("kick","snare","tom","palm","rim","hat","clap","drum","drum_hit"):
            gain*=1.35
        put(effects,sound,event["time"],gain,event["pan"])
        put(effects,sound,event["time"]+.039,gain*.055,-event["pan"])
    master=music+effects
    fade=np.minimum(1,clock/.06)*np.minimum(1,np.maximum(0,(duration-clock)/.45))
    master*=fade[:,None]
    # Fixed deterministic headroom; no clipping and no asserted LUFS target.
    rms=float(np.sqrt(np.mean(master.astype(np.float64)**2)))
    peak=float(np.max(np.abs(master)))
    target_peak=10**(-1.5/20)
    gain=min(2.2, .105/max(rms,1e-9), target_peak/max(peak,1e-9))
    master*=gain
    receipt={"episode":episode,"duration_seconds":duration,"sample_rate":SR,"channels":2,"samples_per_channel":n,"pcm_bits":16,"authorship":"Original programmatically authored composition and procedural Foley; no source soundtrack, recordings, voice model or third-party music.","score_mood":profile["mood"],"episode_mood":data.get("mood"),"event_count":len(events),"events":events,"silence_windows":silence_windows,"peak_dbfs":20*math.log10(max(float(np.max(np.abs(master))),1e-12)),"rms_dbfs":20*math.log10(max(float(np.sqrt(np.mean(master.astype(np.float64)**2))),1e-12)),"loudness_lufs":"not measured","drum_contacts_are_only_percussion_events":episode=="05","source_soundtrack_listened_to":False,"subjective_audio_review":"not performed: active model cannot perceive audio input"}
    return master,receipt


def generate(episode: str, out: Path, duration: float | None = None, events_json: Path | None = None) -> dict:
    episode=str(int(episode)).zfill(2)
    if episode not in PROFILES:raise ValueError("Episode must be 01 through 05")
    if events_json:
        data=json.loads(events_json.read_text())
        duration=float(duration or data.get("duration",40))
    else:
        module=importlib.import_module(f"stickman.ep{episode}")
        data=dict(module.AUDIO)
        duration=float(duration or module.DURATION)
    if not 0<float(duration)<=180:raise ValueError("Invalid score duration")
    samples,receipt=compose(episode,float(duration),data)
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    pcm=np.round(np.clip(samples,-1,1)*32767).astype("<i2")
    with wave.open(str(out),"wb") as wav:
        wav.setnchannels(2);wav.setsampwidth(2);wav.setframerate(SR);wav.writeframes(pcm.tobytes())
    receipt["wav_sha256"]=hashlib.sha256(out.read_bytes()).hexdigest()
    receipt["generator_sha256"]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out.with_suffix(".audio.json").write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+"\n")
    return receipt


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episode",required=True)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--duration",type=float)
    p.add_argument("--events-json",type=Path,help="Explicit authored event JSON, useful for an isolated score check.")
    a=p.parse_args()
    r=generate(a.episode,a.out,a.duration,a.events_json)
    print(json.dumps({k:r[k] for k in ("episode","duration_seconds","sample_rate","event_count","peak_dbfs","rms_dbfs","wav_sha256")}))


if __name__=="__main__":main()
