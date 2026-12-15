#!/usr/bin/env python3
"""Read-only, measured routing of ready batches across shared resource pools.
One coordinator consumes this plan. It does not reserve remote slots or dispatch jobs.
"""
import argparse, json, math, sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import renderctl as rc


def route(inventory, tasks, now=None):
    now=now or datetime.now(timezone.utc)
    observed=datetime.fromisoformat(inventory['observed_at'].replace('Z','+00:00'))
    age=(now-observed).total_seconds()
    rc.require(0<=age<=inventory.get('max_snapshot_age_seconds',300),'Stale/future capacity snapshot; refresh before dispatch')
    groups={}; pools={}; selected=[]; deferred=[]; seen=set()
    for group in inventory['capacity_groups']:
        gid=group['id']; rc.require(gid not in groups,'Duplicate capacity group')
        nums=[group[k] for k in ('limit','reserve','active','queued')]
        rc.require(all(type(n) is int and n>=0 for n in nums) and nums[0]>0,'Invalid group capacity')
        groups[gid]=max(0,nums[0]-sum(nums[1:]))
    for p in inventory['pools']:
        rc.require(p['id'] not in pools and p['capacity_group'] in groups,'Unknown/duplicate pool')
        rc.require(p['kind'] in ('github','cloud','kaggle'),'Unknown backend')
        rc.require(type(p['free_slots']) is int and p['free_slots']>=0,'Invalid free slots')
        pools[p['id']]=dict(p)
    active={(x['project'],x['lock_id'],x['batch']) for x in inventory.get('active_work',[])}
    # Dependencies must be explicitly ready. Priority first, then longest measured
    # work; do not start thousands of tiny jobs simply because agents are free.
    for t in sorted(tasks,key=lambda t:(-t.get('priority',0),-max([m.get('p75_seconds',0) for m in t.get('measurements',{}).values()] or [0]),t['project'],t['batch'])):
        ident=(t['project'],t['lock_id'],t['batch'])
        rc.require(ident not in seen,'Duplicate work item'); seen.add(ident)
        if ident in active:
            deferred.append({'project':t['project'],'batch':t['batch'],'reason':'ALREADY_ACTIVE'}); continue
        if t.get('authorized') is not True or t.get('ready') is not True:
            deferred.append({'project':t['project'],'batch':t['batch'],'reason':'NOT_AUTHORIZED_OR_READY'}); continue
        kind=t['kind']; rc.require(kind in ('render','analysis','prepare','assemble'),'Unknown task kind')
        candidates=[]
        for pid in t.get('allowed_pools',[]):
            p=pools.get(pid); m=t.get('measurements',{}).get(pid)
            if not p or not m or p.get('authorized') is not True or p.get('available') is not True: continue
            if not p['free_slots'] or not groups[p['capacity_group']]: continue
            if kind=='render' and p['kind']=='kaggle': continue
            if kind=='render' and (p.get('runtime_identity')!=t.get('runtime_identity') or not t.get('runtime_identity') or m.get('quality_pass') is not True): continue
            if kind=='render' and m.get('source_lock_id')!=t['lock_id']: continue
            if not m.get('evidence') or m.get('verified') is not True: continue
            # Measurements include setup, scene build, render, verify, transfer.
            # Use same unit / task scope for all competing pools.
            if m.get('scope_id')!=t.get('scope_id') or not t.get('scope_id'): continue
            fields=[m.get('p75_seconds'),m.get('peak_ram_gib'),m.get('peak_vram_gib',0),m.get('required_disk_gib',0),p.get('ram_gib'),p.get('vram_gib',0),p.get('disk_gib'),p.get('queue_p75_seconds',0)]
            if any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in fields) or fields[0]<=0: continue
            dur,ram,vram,disk,capram,capvram,capdisk,queue=fields
            if ram>capram*.85 or (vram and vram>capvram*.85) or disk>capdisk*.85: continue
            if dur>p.get('max_job_seconds',0)-p.get('reserve_seconds',0): continue
            candidates.append((dur+queue,pid,dur))
        if not candidates:
            deferred.append({'project':t['project'],'batch':t['batch'],'reason':'NO_VERIFIED_COMPATIBLE_FREE_POOL'}); continue
        finish,pid,dur=min(candidates); p=pools[pid]
        p['free_slots']-=1; groups[p['capacity_group']]-=1
        selected.append({'project':t['project'],'batch':t['batch'],'lock_id':t['lock_id'],'kind':kind,'pool':pid,'backend':p['kind'],'repository':p.get('repository'),'estimated_seconds':finish,'measured_p75_seconds':dur,'evidence':t['measurements'][pid]['evidence']})
    return {'mode':'READ_ONLY_ADMISSION_PROPOSAL','observed_at':inventory['observed_at'],'admit':selected,'defer':deferred,'remaining_group_slots':groups,'notice':'One coordinator only. Refresh and reserve externally before dispatch. No remote slot reservation or job dispatch performed.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--inventory',required=True); p.add_argument('--tasks',required=True); p.add_argument('--out',required=True); a=p.parse_args()
    rc.write(a.out,route(rc.read(a.inventory),rc.read(a.tasks))); print(a.out)
