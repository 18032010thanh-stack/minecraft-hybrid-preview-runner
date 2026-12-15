#!/usr/bin/env python3
"""Summarize completed-job telemetry; elapsed unions are not additive agent time."""
import argparse, json, statistics, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import renderctl as rc


def stamp(s): return datetime.fromisoformat(s.replace('Z','+00:00')).timestamp() if s else None

def union(intervals):
    total=0; end=None
    for a,b in sorted(intervals):
        if end is None or a>end: total+=b-a; end=b
        elif b>end: total+=b-end; end=b
    return total

def summarize(snapshots):
    jobs={}; runs=set()
    for s in snapshots:
        r=(s['repository'],s['run_id'],s.get('run_attempt',1)); runs.add(r)
        for j in s['jobs']:
            key=(*r,j['id']); prev=jobs.get(key)
            if prev is None or stamp(s['observed_at'])>=prev[0]: jobs[key]=(stamp(s['observed_at']),j)
    queues=[]; execs=[]; qvalues=[]; missing=0; failed=0; success=0; steps={}; incomplete=0
    for _,j in jobs.values():
        a,b,c=[stamp(j.get(k)) for k in ('created_at','started_at','completed_at')]
        if j.get('status')!='completed': incomplete+=1; continue
        if j.get('conclusion')=='success': success+=1
        elif j.get('conclusion') not in ('skipped','neutral',None): failed+=1
        if a is not None and b is not None and b>=a: queues.append((a,b)); qvalues.append(b-a)
        else: missing+=1
        if b is not None and c is not None and c>=b: execs.append((b,c))
        for s in j.get('steps',[]):
            x,y=stamp(s.get('started_at')),stamp(s.get('completed_at'))
            if x is not None and y is not None and y>=x: steps[s['name']]=steps.get(s['name'],0)+y-x
    spans=queues+execs
    return {'run_attempts':len(runs),'unique_jobs':len(jobs),'success':success,'non_success_terminal':failed,'incomplete':incomplete,'queue_measured_jobs':len(qvalues),'queue_missing_jobs':missing,'queue_sum_seconds':sum(qvalues),'queue_median_seconds':statistics.median(qvalues) if qvalues else None,'queue_max_seconds':max(qvalues) if qvalues else None,'execution_sum_seconds':sum(b-a for a,b in execs),'queue_union_seconds':union(queues),'execution_union_seconds':union(execs),'observed_wall_span_seconds':max(b for a,b in spans)-min(a for a,b in spans) if spans else None,'step_sum_seconds':dict(sorted(steps.items(),key=lambda kv:-kv[1])),'notice':'Queue includes scheduling/matrix delays. Queue and execution unions can overlap. No inference of agent idle time, token cost or exclusive bottleneck.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('snapshots',nargs='+'); p.add_argument('--out',required=True); a=p.parse_args(); rc.write(a.out,summarize([rc.read(f) for f in a.snapshots]))
