"""Editable, deterministic original V07 foley. No recordings, voices or music.

Python/numpy/scipy synthesise the source; FFmpeg measures and normalises it.
All cue positions are integer video frames. The only audio input is this
script's newly generated temporary PCM file. Visual rendering is never used.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import tempfile

import numpy as np
import scipy
from scipy import signal
from scipy.io import wavfile

ROOT=Path(__file__).resolve().parents[1]
SR=48000


def filtered_noise(rng,n,low,high):
    noise=rng.standard_normal(n)
    sos=signal.butter(2,(low,high),btype='bandpass',fs=SR,output='sos')
    return signal.sosfilt(sos,noise)


def envelope(t,attack=.002,release=.015,decay=None):
    duration=len(t)/SR
    attack_curve=np.clip(t/max(attack,1/SR),0,1)**2
    tail=np.clip((duration-t)/max(release,1/SR),0,1)**2
    return attack_curve*tail*(np.exp(-t/decay) if decay else 1)


def resonances(t,freqs,decays,weights,rng):
    sound=np.zeros_like(t)
    for frequency,decay,weight in zip(freqs,decays,weights):
        detune=rng.uniform(.975,1.025)
        sound+=weight*np.sin(2*math.pi*frequency*detune*t)*np.exp(-t/decay)
    return sound


def make_sound(kind,duration,rng):
    n=max(32,round(duration*SR));t=np.arange(n)/SR
    if kind in ('piston_clack','piston_soft'):
        soft=kind=='piston_soft'
        body=resonances(t,(82,173,421,1187),(.085,.055,.028,.014),(.65,.29,.15,.06),rng)
        strike=filtered_noise(rng,n,220,4200)*np.exp(-t/(.014 if soft else .007))
        sound=(body+(0.28 if soft else .64)*strike)*envelope(t,.0015,.015)
        # A quiet secondary wood/metal seating tick, not a sustained tone.
        delay=round((.026 if soft else .018)*SR)
        tick=filtered_noise(rng,n-delay,900,6000)*np.exp(-np.arange(n-delay)/SR/.009)
        sound[delay:]+=(.045 if soft else .12)*tick
    elif kind in ('piston_travel','piston_return'):
        friction=filtered_noise(rng,n,260,4400)
        irregular=.62+.25*np.sin(2*math.pi*37*t+.2*np.sin(2*math.pi*9*t))**2
        scrape=friction*irregular
        low=resonances(t,(68,147),(.14,.06),(.08,.035),rng)
        window=np.clip(np.sin(math.pi*np.arange(n)/max(1,n-1)),0,1)**.7
        sound=(.48*scrape+low)*window*envelope(t,.004,.012)
    elif kind=='lever_click':
        body=resonances(t,(236,617,1583),(.037,.020,.008),(.35,.18,.10),rng)
        snap=filtered_noise(rng,n,800,8500)*np.exp(-t/.006)
        sound=(body+.40*snap)*envelope(t,.0008,.012)
        delay=round(.034*SR)
        sound[delay:]+=.14*filtered_noise(rng,n-delay,500,3600)*np.exp(-np.arange(n-delay)/SR/.011)
    elif kind in ('cloth_scratch','cloth_move'):
        grain=filtered_noise(rng,n,600,5600)
        bursts=np.zeros(n)
        for center in np.linspace(.018,max(.02,duration-.025),3 if kind=='cloth_scratch' else 1):
            center+=rng.uniform(-.005,.005)
            bursts+=np.exp(-.5*((t-center)/(.012 if kind=='cloth_scratch' else duration*.24))**2)
        sound=.58*grain*bursts*envelope(t,.006,.018)
    elif kind in ('arm_swish','wing_flutter','paper_swish'):
        grain=filtered_noise(rng,n,200,3400)
        window=np.clip(np.sin(math.pi*np.arange(n)/max(1,n-1)),0,1)**1.4
        if kind=='wing_flutter':window*=.40+.60*np.sin(math.pi*9*t)**2
        sound=.52*grain*window*envelope(t,.004,.015)
    elif kind in ('step_floor','step_wood'):
        wood=kind=='step_wood'
        body=resonances(t,(140 if wood else 95,330,760),(.035,.022,.009),(.35,.16,.055),rng)
        grit=filtered_noise(rng,n,550,4200)*np.exp(-t/.012)
        sound=(body+.20*grit)*envelope(t,.001,.010)
    elif kind=='peck_wire':
        tick=resonances(t,(537,1379,3011),(.021,.011,.006),(.34,.16,.08),rng)
        snap=filtered_noise(rng,n,1400,9500)*np.exp(-t/.007)
        grains=np.zeros(n)
        for delay,gain in ((.026,.17),(.053,.09)):
            start=round(delay*SR)
            grains[start:]+=gain*filtered_noise(rng,n-start,700,5700)*np.exp(-np.arange(n-start)/SR/.011)
        sound=(tick+.48*snap+grains)*envelope(t,.001,.012)
    elif kind=='cartoon_cluck':
        # Two short rubbery/formant-like syllables, authored rather than a
        # chicken recording or a reference performer's voice.
        frequency=170+490*np.exp(-t/.028)
        phase=2*math.pi*np.cumsum(frequency)/SR
        voiced=np.sin(phase+1.05*np.sin(2*math.pi*64*t))
        syllables=np.exp(-.5*((t-.032)/.018)**2)+.58*np.exp(-.5*((t-.108)/.030)**2)
        breath=filtered_noise(rng,n,450,2300)
        sound=(.27*voiced+.50*breath)*syllables*envelope(t,.003,.015)
    elif kind=='relief_exhale':
        breath=filtered_noise(rng,n,180,2300)
        sound=.48*breath*np.clip(np.sin(math.pi*np.arange(n)/max(1,n-1)),0,1)**1.5*envelope(t,.055,.045)
    elif kind=='cloth_stretch':
        grain=filtered_noise(rng,n,350,2400)
        modulation=.5+.5*np.sin(2*math.pi*(22*t+26*t*t))**2
        sound=.36*grain*modulation*np.sin(math.pi*np.arange(n)/max(1,n-1))*envelope(t,.008,.018)
    else:raise ValueError('Unknown authored foley type: '+kind)
    sound=np.asarray(sound,dtype=np.float64)
    sound*=envelope(t,.001,.006)
    peak=np.max(np.abs(sound))
    if peak>1:sound/=peak
    return sound


def run(arguments):
    result=subprocess.run(arguments,capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr[-6000:])
    return result


def loudness(path,filters='loudnorm=I=-20:TP=-2:LRA=11:print_format=json'):
    text=run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af',filters,'-f','null','-']).stderr
    start=text.rfind('{');end=text.rfind('}')
    if start<0:raise RuntimeError('FFmpeg returned no loudness measurement')
    return json.loads(text[start:end+1])


def generate(cue_path,output,target_lufs=-20,seed=7007):
    plan=json.loads(Path(cue_path).read_text());fps=plan['fps'];duration=plan['duration_seconds']
    assert fps==30 and duration==22 and SR%fps==0
    samples=round(duration*SR);mix=np.zeros((samples,2),dtype=np.float64)
    rendered=[]
    for index,cue in enumerate(plan['events']):
        if cue['kind']=='silence_hold':continue
        start=int(cue['frame'])*(SR//fps)
        assert 0<=start<samples
        rng=np.random.default_rng(seed+index*104729)
        sound=make_sound(cue['kind'],cue['duration_seconds'],rng)*cue['level']
        stop=min(samples,start+len(sound));sound=sound[:stop-start]
        pan=max(-1,min(1,cue.get('pan',0)));angle=(pan+1)*math.pi/4
        mix[start:stop,0]+=sound*math.cos(angle)
        mix[start:stop,1]+=sound*math.sin(angle)
        rendered.append({**cue,'start_sample':start,'end_sample':stop,'source_peak':float(np.max(np.abs(sound)))})
    # Remove subsonic DC/rumble and use a gentle, deterministic bus saturation
    # before loudness measurement; intentional empty space remains empty.
    mix=signal.sosfilt(signal.butter(2,30,btype='highpass',fs=SR,output='sos'),mix,axis=0)
    mix=np.tanh(mix*1.12)/1.12
    for cue in plan['events']:
        if cue['kind']!='silence_hold':continue
        a=cue['frame']*(SR//fps);b=a+cue['duration_frames']*(SR//fps)
        fade=min(480,a,samples-b)
        mix[a-fade:a]*=np.linspace(1,0,fade)[:,None]
        mix[a:b]=0
        mix[b:b+fade]*=np.linspace(0,1,fade)[:,None]
    mix[:240]*=np.linspace(0,1,240)[:,None]
    mix[-960:]*=np.linspace(1,0,960)[:,None]
    assert np.isfinite(mix).all()
    output=Path(output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='v07_audio_dsp_',dir=output.parent) as temp:
        raw=Path(temp)/'authored_pcm_float.wav';wavfile.write(raw,SR,mix.astype(np.float32))
        initial=loudness(raw,f'loudnorm=I={target_lufs}:TP=-2:LRA=11:print_format=json')
        measured=':'.join(f'{key}={initial[value]}' for key,value in (
            ('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),
            ('measured_thresh','input_thresh'),('offset','target_offset')))
        norm=f'loudnorm=I={target_lufs}:TP=-2:LRA=11:{measured}:linear=true:print_format=json'
        result=run(['ffmpeg','-hide_banner','-nostats','-y','-i',str(raw),'-af',norm,
                    '-ar',str(SR),'-ac','2','-t','22','-c:a','pcm_s24le',str(output)])
        start=result.stderr.rfind('{');end=result.stderr.rfind('}')
        applied=json.loads(result.stderr[start:end+1])
    measured_final=loudness(output)
    stream=json.loads(run(['ffprobe','-v','error','-select_streams','a:0',
        '-show_entries','stream=codec_name,sample_rate,channels,bits_per_sample,duration_ts,time_base',
        '-of','json',str(output)]).stdout)['streams'][0]
    assert stream['codec_name']=='pcm_s24le' and stream['bits_per_sample']==24
    assert stream['duration_ts']==samples and stream['time_base']=='1/48000'
    rate,pcm=wavfile.read(output)
    assert rate==SR and len(pcm)==samples and pcm.shape==(samples,2)
    audio=pcm.astype(np.float64)/(2**31)
    peak=float(np.max(np.abs(audio)));rms=float(np.sqrt(np.mean(audio*audio)))
    assert 20*math.log10(max(peak,1e-15))<-1.8
    assert float(measured_final['input_tp'])<=-1.8
    assert abs(float(measured_final['input_i'])-target_lufs)<.6
    holds=[]
    for cue in plan['events']:
        if cue['kind']=='silence_hold':
            a=cue['frame']*(SR//fps)+480;b=(cue['frame']+cue['duration_frames'])*(SR//fps)-480
            value=float(np.sqrt(np.mean(audio[a:b]**2)))
            holds.append({'start_frame':cue['frame'],'duration_frames':cue['duration_frames'],
                          'interior_rms_dbfs':20*math.log10(max(value,1e-15))})
            assert value<1e-4
    report={'schema':'original07-authored-audio/1','status':'TECHNICAL_PASS_AWAITING_AUDITION_AND_PICTURE_SYNC_REVIEW',
            'file_name':output.name,'duration_seconds':len(pcm)/rate,'samples_per_channel':len(pcm),
            'fps':fps,'video_frames':660,'sample_rate':rate,'channels':2,'pcm_bits':24,
            'cue_count':len(rendered),'seed':seed,'target_lufs':target_lufs,
            'integrated_lufs':float(measured_final['input_i']),'true_peak_dbtp':float(measured_final['input_tp']),
            'loudness_range_lu':float(measured_final['input_lra']),'sample_peak_dbfs':20*math.log10(max(peak,1e-15)),
            'rms_dbfs':20*math.log10(max(rms,1e-15)),'dc_offset':audio.mean(axis=0).tolist(),
            'normalization_type':applied.get('normalization_type'),
            'tool_versions':{'numpy':np.__version__,'scipy':scipy.__version__,
                'ffmpeg':run(['ffmpeg','-version']).stdout.splitlines()[0]},
            'container_stream':stream,'cue_frame_alignment_samples':SR//fps,
            'silence_holds':holds,'source_recordings_used':False,'music_used':False,'dialogue_used':False,
            'subjectively_auditioned':False,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'size_bytes':output.stat().st_size,'cue_plan_sha256':hashlib.sha256(Path(cue_path).read_bytes()).hexdigest(),
            'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cues':rendered}
    output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='cues'},indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--cue-plan',type=Path,default=ROOT/'specs/original07_sound_cues.json')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--target-lufs',type=float,default=-20)
    parser.add_argument('--seed',type=int,default=7007)
    args=parser.parse_args()
    generate(args.cue_plan,args.out,args.target_lufs,args.seed)
