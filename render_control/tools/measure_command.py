#!/usr/bin/env python3
"""Measure a trusted explicitly authorized argv, including elapsed time and sampled peak process-tree RSS.
Linux /proc sampling; short-lived memory peaks can be missed. No network or task dispatch.
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import renderctl as rc

def rss_tree(root):
    records={}
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        try:
            d=dict(l.split(':',1) for l in (p/'status').read_text().splitlines() if ':' in l)
            records[int(p.name)]=(int(d['PPid']),int(d.get('VmRSS','0 kB').split()[0]))
        except (OSError,ValueError,KeyError): pass
    ids={root}; changed=True
    while changed:
        before=len(ids);ids.update(pid for pid,(parent,rss) in records.items() if parent in ids);changed=len(ids)!=before
    return sum(records.get(pid,(0,0))[1] for pid in ids)

def measure(cmd, phase, timeout):
    start=time.perf_counter(); peak=0; status='COMPLETED'; rc.require(timeout>0 and cmd,'Explicit argv and positive timeout required')
    p=subprocess.Popen(cmd,start_new_session=True)
    try:
        while p.poll() is None:
            if sys.platform.startswith('linux'): peak=max(peak,rss_tree(p.pid))
            if time.perf_counter()-start>timeout:
                status='TIMEOUT'
                if os.name=='posix': os.killpg(p.pid,15)
                else: p.terminate()
                try: p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name=='posix': os.killpg(p.pid,9)
                    else: p.kill()
                    p.wait()
                break
            time.sleep(.2)
    finally:
        if p.poll() is None: p.kill();p.wait()
    return {'phase':phase,'status':status,'returncode':p.returncode,'wall_seconds':round(time.perf_counter()-start,4),'sampled_peak_rss_gib':round(peak/1024/1024,5) if sys.platform.startswith('linux') else None,'rss_sample_interval_seconds':.2,'note':'Process-tree sampled RSS may double-count shared memory and miss transient peaks. GPU memory and transfer/queue must be measured separately.'}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--authorize',action='store_true');p.add_argument('--phase',required=True);p.add_argument('--timeout',type=float,required=True);p.add_argument('--out',required=True);p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    if not a.authorize: p.error('Explicit authorization required')
    result=measure(a.command[1:] if a.command[:1]==['--'] else a.command,a.phase,a.timeout);rc.write(a.out,result);sys.exit(0 if result['status']=='COMPLETED' and result['returncode']==0 else 1)
