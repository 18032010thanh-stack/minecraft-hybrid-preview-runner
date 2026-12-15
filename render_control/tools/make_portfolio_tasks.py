#!/usr/bin/env python3
"""Convert a validated render plan to portfolio task records without dispatch."""
import argparse, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import renderctl as rc


def make_tasks(project,lock,plan,measurements,pools,priority=0,authorized=False,ready=False):
    rc.validate_plan(lock,plan)
    runtime=rc.canonical(lock['runtime'])
    rows=[]
    for b in plan['batches']:
        scope=rc.canonical({'lock_id':lock['lock_id'],'chunks':b['chunks']})
        rows.append({'project':project,'batch':b['id'],'lock_id':lock['lock_id'],'scope_id':scope,'kind':'render','runtime_identity':runtime,'priority':priority,'authorized':authorized,'ready':ready,'allowed_pools':pools,'measurements':measurements.get(b['id'],{}),'estimated_native_seconds':b['seconds'],'chunks':b['chunks']})
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',required=True);p.add_argument('--manifest',default='render-project.json');p.add_argument('--lock',default='render-lock.json');p.add_argument('--plan',default='render-plan.json');p.add_argument('--measurements');p.add_argument('--pool',action='append',required=True);p.add_argument('--priority',type=int,default=0);p.add_argument('--authorize',action='store_true');p.add_argument('--ready',action='store_true');p.add_argument('--out',required=True);a=p.parse_args()
    lock=rc.read(a.lock);rc.validate_lock(a.manifest,lock);rows=make_tasks(a.project,lock,rc.read(a.plan),rc.read(a.measurements) if a.measurements else {},a.pool,a.priority,a.authorize,a.ready);rc.write(a.out,rows)
