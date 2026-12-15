#!/usr/bin/env python3
"""Report exact timeline coverage and separately recorded per-frame QA evidence."""
import argparse, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import renderctl as rc


def report(lock, roots, review=None):
    found,bad=rc.cache_index(roots,lock); want=rc.expected(lock); review=review or {}
    if review: rc.require(review.get('lock_id')==lock['lock_id'],'Review lock mismatch')
    records=review.get('frames',{}); rows=[]
    for i,(s,f,k) in enumerate(want):
        r=records.get(k,{}); valid=k in found
        bound=valid and r.get('sha256')==found[k][0]
        visual=bool(bound and r.get('visual')=='PASS' and r.get('visual_evidence'))
        motion=bool(bound and r.get('motion')=='PASS' and r.get('motion_evidence'))
        rows.append({'timeline_index':i,'source_frame':f,'shot':s['id'],'key':k,'native_verified':valid,'visual_review_recorded':visual,'motion_review_recorded':motion})
    n=len(rows); shots=[]
    for s in lock['shots']:
        sub=[r for r in rows if r['shot']==s['id']]; shots.append({'shot':s['id'],'expected':len(sub),'verified':sum(r['native_verified'] for r in sub),'visual':sum(r['visual_review_recorded'] for r in sub),'motion':sum(r['motion_review_recorded'] for r in sub),'missing_source_frames':[r['source_frame'] for r in sub if not r['native_verified']]})
    return {'lock_id':lock['lock_id'],'expected_frames':n,'duration_seconds':n/float(rc.Fraction(lock['fps'])),'source_timeline':lock.get('timeline'),'native_verified':sum(r['native_verified'] for r in rows),'visual_review_recorded':sum(r['visual_review_recorded'] for r in rows),'motion_review_recorded':sum(r['motion_review_recorded'] for r in rows),'complete_final_accepted':False,'shots':shots,'invalid_receipts':bad,'frames':rows,'note':'Recorded review is not independently verified by software. Full cut, audio and required QA rounds still need human/model review of actual media.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--lock',required=True); p.add_argument('--cache',action='append',default=[]); p.add_argument('--review'); p.add_argument('--out',required=True); a=p.parse_args(); rc.write(a.out,report(rc.read(a.lock),a.cache,rc.read(a.review) if a.review else None))
