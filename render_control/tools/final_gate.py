#!/usr/bin/env python3
"""Publish a technically verified candidate only after explicitly recorded review.
The tool verifies identity, not the truth of subjective review observations.
"""
import argparse, shutil, sys, subprocess, os, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1])); import renderctl as rc


def approve(lock, delivery_dir, review, min_rounds=None):
    d=Path(delivery_dir); receipt=rc.read(d/'delivery.json'); candidate=d/'final_candidate.mp4'
    rc.require(lock['stage']=='final' and receipt['lock_id']==lock['lock_id'] and receipt['decode']=='PASS','Not a verified final-stage candidate')
    digest=rc.sha(candidate); rc.require(receipt['file']==candidate.name and receipt['sha256']==digest,'Candidate digest mismatch')
    rc.require(review.get('lock_id')==lock['lock_id'] and review.get('video_sha256')==digest,'Review is not bound to this candidate')
    required=lock.get('qa_required_rounds',3)
    if min_rounds is not None: rc.require(min_rounds==required,'Cannot override frozen project QA policy')
    min_rounds=required
    rc.require(type(min_rounds) is int and min_rounds>=1,'Invalid QA round requirement')
    rc.require(type(review.get('required_rounds')) is int and review['required_rounds']==min_rounds,'Review policy differs from project requirement')
    rounds=review.get('rounds',[]); ids=set()
    for r in rounds:
        rid=r.get('id'); rc.require(isinstance(rid,str) and rid and rid not in ids,'Duplicate or missing QA round id'); ids.add(rid)
        rc.require(r.get('full_video_reviewed') is True and r.get('reviewer') and r.get('evidence'),'Missing actual full-video review record')
        rc.require(all(r.get(k)=='PASS' for k in ('visual','motion','whole_cut')),'Visual/motion/whole-cut review has unresolved failure')
        rc.require(r.get('audio')==('PASS' if receipt['audio'] else 'NO_AUDIO'),'Audio review incomplete')
    rc.require(len(ids)>=min_rounds and review.get('unresolved_blockers')==[],'Insufficient rounds or unresolved blockers')
    target=d/'final.mp4'; tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=d,prefix='.final-',delete=False) as f: tmp=Path(f.name)
        shutil.copyfile(candidate,tmp); rc.require(rc.sha(tmp)==digest,'Copy digest mismatch'); os.replace(tmp,target)
        rc.write(d/'final_acceptance.json',{'lock_id':lock['lock_id'],'sha256':digest,'review_record':review,'status':'REVIEW_RECORDED','notice':'Technical binding of supplied review. Subjective acceptance was recorded by reviewers, not inferred from rendering.'})
    finally:
        if tmp is not None: tmp.unlink(missing_ok=True)
    return target


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--lock',required=True); p.add_argument('--delivery',required=True); p.add_argument('--review',required=True); p.add_argument('--min-rounds',type=int); a=p.parse_args(); print(approve(rc.read(a.lock),a.delivery,rc.read(a.review),a.min_rounds))
