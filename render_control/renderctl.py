#!/usr/bin/env python3
"""Portable content-addressed PNG rendering, planning and verified assembly.
Project commands are trusted code. No network, dispatch, or retries are implicit.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
from fractions import Fraction
from pathlib import Path
from PIL import Image

VERSION='renderctl/1'
ID=re.compile(r'^[A-Za-z0-9_-]+$')

def require(ok,msg):
    if not ok: raise ValueError(msg)

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()

def canonical(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,v):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=p.parent,delete=False) as f:
        json.dump(v,f,ensure_ascii=False,indent=2); f.write('\n'); tmp=Path(f.name)
    os.replace(tmp,p)

def within(root,rel):
    require(isinstance(rel,str) and not Path(rel).is_absolute() and '..' not in Path(rel).parts,'Unsafe relative path: '+str(rel))
    p=(root/rel).resolve(); require(p.is_relative_to(root),'Path escapes project'); return p

def files_for(root,patterns,memo):
    result={}
    for pat in patterns:
        within(root,pat)
        paths=sorted(root.glob(pat)); require(paths,'Dependency not found: '+pat)
        selected=[]
        for p in paths:
            if p.is_dir(): selected.extend(x for x in p.rglob('*') if x.is_file())
            elif p.is_file(): selected.append(p)
        require(selected,'Empty dependency: '+pat)
        for p in selected:
            name=p.relative_to(root).as_posix(); require(p.resolve().is_relative_to(root) and not p.is_symlink(),'External/symlink dependency: '+name)
            require(not any(x in ('.git','__pycache__') for x in p.relative_to(root).parts),'Do not hash mutable caches or .git')
            if name not in memo: memo[name]=sha(p)
            result[name]=memo[name]
    return dict(sorted(result.items()))

def freeze(manifest):
    manifest=Path(manifest).resolve(); root=manifest.parent; m=read(manifest)
    require(m.get('schema')==VERSION,'Unsupported manifest schema')
    require(m.get('authorized') is True,'Explicit current render authorization required')
    require(m.get('stage') in ('preview','motion','final'),'Explicit stage required')
    require(isinstance(m.get('runtime'),dict) and m['runtime'].get('kind') in ('blender','external'),'Explicit runtime identity required')
    require(m['runtime'].get('identity'),'Runtime version/build/driver identity required')
    if m['runtime']['kind']=='blender':
        r=m['runtime']; require(re.fullmatch('[0-9a-f]{64}',r.get('sha256','')) and r.get('url','').startswith('https://'),'Pin verified Blender archive')
        require(r.get('version'),'Pin Blender version')
    fps=Fraction(str(m['fps'])); require(fps>0,'Invalid FPS')
    w,h=m['size']; require(type(w) is int and type(h) is int and w>0 and h>0,'Invalid size')
    require(m.get('quality_identity') and isinstance(m.get('shared_dependencies'),list),'Explicit quality and dependency closure required')
    if m['stage']=='final': require(m.get('visual_gate') in ('approved','pass_with_minor') and m.get('gate_evidence'),'Final requires actual review evidence, not a technical PASS')
    memo={}; shared=files_for(root,m['shared_dependencies'],memo)
    if m.get('gate_evidence'): evidence=files_for(root,m['gate_evidence'],memo)
    else: evidence={}
    shots=[]; keys=set()
    for s in m['shots']:
        sid=s['id']; require(ID.fullmatch(sid) and sid not in keys,'Duplicate/unsafe shot id'); keys.add(sid)
        a,b=s['frames']; require(type(a) is int and type(b) is int and 0<=a<=b<=999999,'Invalid frame interval')
        command=s['command']; require(isinstance(command,list) and command and all(isinstance(x,str) for x in command),'Trusted argv list required')
        require(all(any('{'+k+'}' in x for x in command) for k in ('start','end','out')),'Command needs {start}, {end}, {out}')
        pattern=s.get('pattern','frame_%06d.png'); require(re.fullmatch(r'[A-Za-z0-9_-]*%0[1-6]d\.png',pattern),'Use explicit PNG naming pattern')
        deps={**shared,**files_for(root,s['dependencies'],memo)}; require(deps,'Empty render dependency closure')
        base={'runtime':m['runtime'],'quality_identity':m['quality_identity'],'size':m['size'],'fps':str(fps),'shot':sid,'deps':deps,'command':command,'pattern':pattern,'shot_settings':s.get('settings',{}),'controller_schema':VERSION}
        # No task id, batch, run id or timeline ordering in pixel identity. Changing a
        # local dependency invalidates only that shot; global dependencies invalidate all.
        mode=s.get('range_mode','whole'); require(mode in ('whole','independent'),'Invalid range mode'); base['range_mode']=mode
        if mode=='whole': base['whole_range']=[a,b]
        shots.append({'range_mode':mode,'id':sid,'start':a,'end':b,'command':command,'pattern':pattern,'deps':deps,'pixel_identity':canonical(base),'seconds_per_frame':float(s['seconds_per_frame']),'startup_seconds':float(s.get('startup_seconds',0))})
        require(shots[-1]['seconds_per_frame']>0 and shots[-1]['startup_seconds']>=0,'Invalid timing estimate')
    require(shots,'No shots')
    # Optional global timeline contract; legacy shot-local manifests still work.
    timeline=m.get('timeline')
    if timeline is not None:
        require(isinstance(timeline,list) and len(timeline)==2 and all(type(x) is int for x in timeline),'Timeline must be [first,last]')
        cursor=timeline[0]
        for shot in shots:
            require(shot['start']==cursor,'Global timeline gap, overlap or wrong shot order at '+shot['id'])
            cursor=shot['end']+1
        require(cursor==timeline[1]+1,'Timeline does not cover requested end frame')
    audio=None
    if m.get('audio'):
        ap=within(root,m['audio']); require(ap.is_file(),'Missing audio'); audio={'path':m['audio'],'sha256':sha(ap)}
    lock={'schema':VERSION,'manifest':manifest.name,'stage':m['stage'],'fps':str(fps),'size':m['size'],'runtime':m['runtime'],'shots':shots,'evidence':evidence,'audio':audio,'encoding':m.get('encoding',{'crf':16,'preset':'medium'}),'limits':m.get('limits',{})}
    if timeline is not None: lock['timeline']=timeline
    if 'qa_required_rounds' in m:
        rounds=m['qa_required_rounds']; require(type(rounds) is int and rounds>=1,'Invalid project QA round requirement'); lock['qa_required_rounds']=rounds
    lock['lock_id']=canonical(lock)
    return lock

def validate_lock(manifest,lock):
    require(freeze(manifest)==lock,'Frozen manifest/dependencies changed; replan')

def expected(lock):
    return [(s,f,canonical({'pixel_identity':s['pixel_identity'],'frame':f})) for s in lock['shots'] for f in range(s['start'],s['end']+1)]

def png_check(p,size):
    with Image.open(p) as im:
        require(im.format=='PNG' and list(im.size)==size,'Wrong PNG type/size: '+str(p)); im.verify()
    with Image.open(p) as im: im.load()

def cache_index(roots,lock):
    want={k:(s['id'],f) for s,f,k in expected(lock)}; found={}; bad=[]
    for root in roots:
        for rec in sorted(Path(root).rglob('*.frame.json')):
            try:
                r=read(rec); k=r['key']
                if k not in want: continue
                require(rec.name==k+'.frame.json','Receipt filename mismatch')
                require((r['shot'],r['frame'])==want[k] and r['size']==lock['size'],'Receipt identity mismatch')
                png=rec.parent/(k+'.png'); require(png.is_file() and not png.is_symlink() and png.stat().st_size==r['bytes'] and sha(png)==r['sha256'],'Frame digest mismatch')
                png_check(png,lock['size'])
            except (OSError,ValueError,KeyError,TypeError,SyntaxError,Image.DecompressionBombError) as e:
                bad.append({'receipt':str(rec),'reason':str(e)}); continue
            if k in found and found[k][0]!=r['sha256']: raise ValueError('Conflicting valid frame bytes for identity '+k)
            found[k]=(r['sha256'],png)
    return found,bad

def make_plan(lock,roots=()):
    found,bad=cache_index(roots,lock); limit=lock['limits']; runners=int(limit.get('runners',8)); max_batch=float(limit.get('batch_seconds',1200)); setup=float(limit.get('runner_setup_seconds',60)); cap=int(limit.get('matrix_cap',256))
    require(1<=runners<=256 and 1<=cap<=256 and max_batch>setup>=0,'Invalid runner budget')
    deadline=float(limit.get('job_timeout_seconds',7200)); require(deadline<=7200,'Portable workflow has a 7200-second job ceiling; adapt workflow and controller together'); reserve=float(limit.get('deadline_reserve_seconds',180))
    require(deadline>reserve>=0 and setup<deadline-reserve,'Invalid deadline budget')
    max_batch=min(max_batch,deadline-reserve)
    require(max_batch>setup,'No time left for rendering')
    chunks=[]
    for s in lock['shots']:
        a=None; prev=None; per=s['seconds_per_frame']; start=s['startup_seconds']; n=max(1,int((min(max_batch-setup,float(limit.get('chunk_timeout_seconds',3600)))-start)//per))
        def emit(a,b):
            seconds=start+(b-a+1)*per
            require(seconds<=float(limit.get('chunk_timeout_seconds',3600)),'Chunk exceeds renderer timeout; revise measured timeout or safely split: '+s['id'])
            require(seconds+setup<=deadline-reserve,'Chunk exceeds job deadline; bake/split stateful shot or change verified execution profile: '+s['id'])
            chunks.append({'shot':s['id'],'start':a,'end':b,'seconds':seconds})
        if s['range_mode']=='whole':
            keys=[canonical({'pixel_identity':s['pixel_identity'],'frame':f}) for f in range(s['start'],s['end']+1)]
            if not all(k in found for k in keys):
                for k in keys: found.pop(k,None)
                emit(s['start'],s['end'])
            continue
        for f in range(s['start'],s['end']+1):
            key=canonical({'pixel_identity':s['pixel_identity'],'frame':f})
            if key in found:
                if a is not None: emit(a,prev); a=None
                continue
            if a is None: a=f
            elif f-a>=n: emit(a,prev); a=f
            prev=f
        if a is not None: emit(a,prev)
    # Best-fit decreasing, bounded batch durations. Keep chunks independent.
    bins=[]
    for c in sorted(chunks,key=lambda x:(-x['seconds'],x['shot'],x['start'])):
        fits=[b for b in bins if b['seconds']+c['seconds']<=max_batch]
        if fits: b=max(fits,key=lambda b:b['seconds'])
        else: b={'id':f'b{len(bins)+1:03d}','seconds':setup,'chunks':[]}; bins.append(b)
        b['chunks'].append(c); b['seconds']+=c['seconds']
    require(len(bins)<=cap or limit.get('allow_waves') is True,'Matrix cap exceeded: increase batch_seconds or authorize explicit waves')
    bins.sort(key=lambda b:(-b['seconds'],b['id']))
    slots=[0.0]*runners
    for b in bins:
        i=min(range(runners),key=slots.__getitem__); slots[i]+=b['seconds']
    total=sum(s['end']-s['start']+1 for s in lock['shots'])
    result={'lock_id':lock['lock_id'],'total_frames':total,'reused_frames':len(found),'missing_frames':total-len(found),'invalid_receipts':bad,'batches':bins,'max_parallel':runners,'estimated_wall_seconds':max(slots),'estimated_runner_seconds':sum(b['seconds'] for b in bins),'reused_keys':sorted(found)}
    require(sum(c['end']-c['start']+1 for b in bins for c in b['chunks'])==result['missing_frames'],'Planner coverage mismatch')
    result['plan_id']=canonical(result)
    return result

def validate_plan(lock,plan):
    require(plan['lock_id']==lock['lock_id'],'Stale plan')
    require(plan['plan_id']==canonical({k:v for k,v in plan.items() if k!='plan_id'}),'Plan hash mismatch')
    want={(s['id'],f):k for s,f,k in expected(lock)}; reused=set(plan['reused_keys']); require(reused.issubset(want.values()),'Unknown reuse key')
    seen=set(); ids=set()
    for b in plan['batches']:
        require(ID.fullmatch(b['id']) and b['id'] not in ids,'Invalid batch id'); ids.add(b['id'])
        for c in b['chunks']:
            require(c['start']<=c['end'],'Reversed range')
            for f in range(c['start'],c['end']+1):
                k=want.get((c['shot'],f)); require(k and k not in seen and k not in reused,'Plan overlap/out-of-range'); seen.add(k)
    require(seen|reused==set(want.values()),'Incomplete plan coverage')

def canary_split(lock,plan):
    validate_plan(lock,plan)
    bins=plan['batches']
    if not bins: return None,[]
    preferred=lock['limits'].get('canary_shot')
    if preferred:
        require(preferred in {s['id'] for s in lock['shots']},'Unknown canary_shot')
    candidates=[b for b in bins if any(c['shot']==preferred for c in b['chunks'])] or bins
    selected=min(candidates,key=lambda b:(b['seconds'],b['id']))
    cap=int(lock['limits'].get('matrix_cap',256))
    return selected['id'],[b for b in bins if b['id']!=selected['id']][:max(0,cap-1)]

def run_batch(manifest,lock,plan,bid,out):
    overall=time.perf_counter()
    validate_lock(manifest,lock); validate_plan(lock,plan)
    validation_seconds=round(time.perf_counter()-overall,4)
    require(ID.fullmatch(bid),'Invalid batch id'); batches=[b for b in plan['batches'] if b['id']==bid]; require(len(batches)==1,'Unknown batch')
    root=Path(manifest).resolve().parent; out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True); shots={s['id']:s for s in lock['shots']}
    failures=[]; records=[]; started=time.perf_counter()
    # Use the runner's own clock, excluding queue time. Reserve time for
    # checking/committing partial frames and uploading artifacts.
    job_started=float(os.environ.get('RENDERCTL_JOB_STARTED_EPOCH',time.time()))
    deadline_at=job_started+float(lock['limits'].get('job_timeout_seconds',7200))-float(lock['limits'].get('deadline_reserve_seconds',180))
    for chunk in batches[0]['chunks']:
        s=shots[chunk['shot']]; a,b=chunk['start'],chunk['end']; require(s['start']<=a<=b<=s['end'],'Invalid batch range')
        remaining=deadline_at-time.time()
        if remaining<1:
            failures.append(f"{s['id']}:{a}-{b}: job deadline reserve reached before render")
            records.append({'shot':s['id'],'start':a,'end':b,'status':'DEFERRED_DEADLINE','verified_frames':0})
            continue
        with tempfile.TemporaryDirectory(prefix='renderctl-') as tmp:
            tmp=Path(tmp); replacements={'start':str(a),'end':str(b),'out':str(tmp),'root':str(root)}
            def substitute(arg):
                for k,v in replacements.items(): arg=arg.replace('{'+k+'}',v)
                return arg
            t=time.perf_counter(); rc=-1
            try:
                rc=subprocess.run([substitute(x) for x in s['command']],cwd=root,check=False,timeout=min(float(lock['limits'].get('chunk_timeout_seconds',3600)),remaining)).returncode
            except (OSError,subprocess.TimeoutExpired) as exc: failures.append(str(exc))
            render_seconds=time.perf_counter()-t; verify_start=time.perf_counter(); valid=0
            for f in range(a,b+1):
                p=tmp/(s['pattern']%f); k=canonical({'pixel_identity':s['pixel_identity'],'frame':f})
                try:
                    png_check(p,lock['size']); digest=sha(p); dest=out/(k+'.png')
                    if dest.exists(): require(sha(dest)==digest,'Conflicting existing frame')
                    else: shutil.copyfile(p,dest)
                    write(out/(k+'.frame.json'),{'key':k,'shot':s['id'],'frame':f,'size':lock['size'],'bytes':dest.stat().st_size,'sha256':digest,'visual_status':'NOT_REVIEWED'})
                    valid+=1
                except (OSError,ValueError) as e: failures.append(f"{s['id']}:{f}: {e}")
            records.append({'shot':s['id'],'start':a,'end':b,'returncode':rc,'wall_seconds':round(time.perf_counter()-t,4),'render_seconds':round(render_seconds,4),'frame_verify_seconds':round(time.perf_counter()-verify_start,4),'verified_frames':valid})
            if rc!=0: failures.append(f"{s['id']}:{a}-{b}: renderer exit {rc}")
    write(out/'batch_receipt.json',{'lock_id':lock['lock_id'],'batch':bid,'seconds':round(time.perf_counter()-started,4),'validation_seconds':validation_seconds,'total_local_seconds':round(time.perf_counter()-overall,4),'deadline_reserve_seconds':lock['limits'].get('deadline_reserve_seconds',180),'chunks':records,'failures':failures,'visual_status':'NOT_REVIEWED','run_id':os.environ.get('GITHUB_RUN_ID'),'run_attempt':os.environ.get('GITHUB_RUN_ATTEMPT')})
    return not failures

def assemble(manifest,lock,roots,out):
    validate_lock(manifest,lock); found,bad=cache_index(roots,lock); want=expected(lock); missing=[{'shot':s['id'],'frame':f,'key':k} for s,f,k in want if k not in found]; out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    write(out/'coverage.json',{'expected':len(want),'verified':len(want)-len(missing),'missing':missing,'invalid_receipts':bad,'visual_status':'NOT_REVIEWED'})
    (out/'final.mp4').unlink(missing_ok=True); (out/'final_acceptance.json').unlink(missing_ok=True)
    target=out/('final_candidate.mp4' if lock['stage']=='final' else 'proof.mp4'); target.unlink(missing_ok=True); (out/'delivery.json').unlink(missing_ok=True)
    if missing: return False
    fps=Fraction(lock['fps']); total=len(want); audio=lock['audio']; enc=lock['encoding']
    with tempfile.TemporaryDirectory(prefix='renderctl-assemble-') as d:
        d=Path(d)
        for i,(_,_,k) in enumerate(want):
            src=found[k][1]; dst=d/f'{i:06d}.png'
            try: os.link(src,dst)
            except OSError: shutil.copyfile(src,dst)
        args=['ffmpeg','-hide_banner','-loglevel','error','-xerror','-y','-framerate',str(fps),'-i',str(d/'%06d.png')]
        if audio:
            ap=within(Path(manifest).resolve().parent,audio['path']); require(sha(ap)==audio['sha256'],'Audio changed')
            args+=['-i',str(ap),'-map','0:v:0','-map','1:a:0','-c:a','aac','-ar','48000','-ac','2','-af',f'apad,atrim=duration={float(total/fps):.9f}']
        else: args+=['-an']
        args+=['-c:v','libx264','-pix_fmt','yuv420p','-crf',str(enc.get('crf',16)),'-preset',str(enc.get('preset','medium')),'-frames:v',str(total),'-movflags','+faststart',str(target)]
        try:
            subprocess.run(args,check=True)
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(target)])); v=next(s for s in probe['streams'] if s['codec_type']=='video'); require(int(v['nb_read_frames'])==total and Fraction(v['r_frame_rate'])==fps and [v['width'],v['height']]==lock['size'],'Final frame count/FPS/size mismatch')
            aud=[s for s in probe['streams'] if s['codec_type']=='audio']; require(len(aud)==int(bool(audio)),'Audio stream mismatch')
            if audio: require(abs(float(aud[0]['duration'])-float(total/fps))<=float(1/fps)+.025,'Audio duration mismatch')
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-i',str(target),'-f','null','-'],check=True)
        except Exception: target.unlink(missing_ok=True); raise
    write(out/'delivery.json',{'file':target.name,'sha256':sha(target),'frames':total,'fps':str(fps),'size':lock['size'],'audio':bool(audio),'decode':'PASS','visual_status':'NOT_REVIEWED','audio_status':'NOT_REVIEWED' if audio else 'NO_AUDIO','lock_id':lock['lock_id']}); return True

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='mode',required=True)
    for mode in ('freeze','plan','run','assemble'):
        q=sub.add_parser(mode); q.add_argument('--manifest',default='render-project.json'); q.add_argument('--lock',default='render-lock.json')
        if mode in ('plan','run'): q.add_argument('--plan',default='render-plan.json')
        if mode in ('plan','assemble'): q.add_argument('--cache',action='append',default=[])
        if mode=='plan':
            q.add_argument('--github-output',action='store_true'); q.add_argument('--canary-first',action='store_true')
        if mode=='run': q.add_argument('--batch',required=True); q.add_argument('--out',required=True)
        if mode=='assemble': q.add_argument('--out',required=True)
    a=p.parse_args()
    if a.mode=='freeze': lock=freeze(a.manifest); write(a.lock,lock); print(lock['lock_id']); return
    lock=read(a.lock)
    if a.mode=='plan':
        validate_lock(a.manifest,lock)
        plan=make_plan(lock,a.cache); validate_plan(lock,plan); write(a.plan,plan); print(json.dumps({k:v for k,v in plan.items() if k not in ('batches','reused_keys')},indent=2))
        if a.github_output:
            with open(os.environ['GITHUB_OUTPUT'],'a') as f:
                canary,batches=canary_split(lock,plan) if a.canary_first else (None,plan['batches'][:int(lock['limits'].get('matrix_cap',256))])
                f.write('matrix='+json.dumps({'include':[{'id':b['id']} for b in batches]},separators=(',',':'))+'\n'); f.write(f"count={len(batches)}\ntotal={len(plan['batches'])}\ndeferred={len(plan['batches'])-len(batches)-int(bool(canary))}\ncanary={canary or ''}\nparallel={plan['max_parallel']}\nruntime_kind={lock['runtime']['kind']}\n")
                f.write('runtime_sha='+str(lock['runtime'].get('sha256','external'))+'\n')
    elif a.mode=='run': sys.exit(0 if run_batch(a.manifest,lock,read(a.plan),a.batch,a.out) else 1)
    elif a.mode=='assemble': sys.exit(0 if assemble(a.manifest,lock,a.cache,a.out) else 1)

if __name__=='__main__': main()
