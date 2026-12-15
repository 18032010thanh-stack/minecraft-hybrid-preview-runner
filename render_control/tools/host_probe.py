#!/usr/bin/env python3
"""Collect local execution capability. No installs, renders, or credential reads."""
import argparse, json, os, platform, shutil, subprocess, time
from pathlib import Path


def probe(path):
    def cmd(args):
        try: return subprocess.check_output(args,stderr=subprocess.DEVNULL,text=True,timeout=8).strip()
        except (OSError,subprocess.SubprocessError): return None
    ram=None; cpu_limit=None
    try:
        mem=dict((l.split(':',1)[0],l.split(':',1)[1].strip()) for l in Path('/proc/meminfo').read_text().splitlines() if ':' in l)
        ram=int(mem['MemAvailable'].split()[0])*1024
        cg=Path('/sys/fs/cgroup/memory.max'); cur=Path('/sys/fs/cgroup/memory.current')
        if cg.exists() and cur.exists() and cg.read_text().strip()!='max': ram=min(ram,max(0,int(cg.read_text())-int(cur.read_text())))
        q=Path('/sys/fs/cgroup/cpu.max')
        if q.exists():
            a,b=q.read_text().split(); cpu_limit=None if a=='max' else int(a)/int(b)
    except (OSError,ValueError,KeyError): pass
    cores=len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count()
    gpu=cmd(['nvidia-smi','--query-gpu=name,memory.total,memory.free,driver_version','--format=csv,noheader,nounits'])
    blender=cmd(['blender','--version'])
    return {'scope':'HOST_PROBE_NOT_RENDER_BENCHMARK','observed_epoch':time.time(),'os':platform.platform(),'cpu_visible':cores,'cpu_quota':cpu_limit,'available_ram_gib':None if ram is None else round(ram/2**30,3),'free_disk_gib':round(shutil.disk_usage(path).free/2**30,3),'gpu_report':gpu,'blender_version':blender.splitlines()[0] if blender else None,'ffmpeg_available':bool(shutil.which('ffmpeg')),'note':'A real matching native canary and measured peak memory are still required.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--path',default='.'); p.add_argument('--out',required=True); a=p.parse_args(); Path(a.out).write_text(json.dumps(probe(a.path),indent=2)+'\n')
