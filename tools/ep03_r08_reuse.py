"""R08 lossless PNG reuse. Verify every reused R07 PNG against its full
assembly manifest and exact state-equivalence receipt before renumbering.
New render manifests must come from the current commit. Encode once.
"""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
from tools.frame_manifest import sha256,build_manifest
OLD='3c67bcbfe663e556ba54b00bd83f637b258d33d6'
NEW_START=1413;NEW_END=2286;N=2999;SHIFT=690
STATE_CODE='''from src import ep03 as e
import hashlib,json
for n in range(e.N_FRAMES):
 f=e.evaluate_frame(n);f.pop('output_time',None)
 print(hashlib.sha256(json.dumps(f,sort_keys=True,separators=(',',':')).encode()).hexdigest())'''
def state_check(old,out):
    import sys
    a=subprocess.check_output([sys.executable,'-c',STATE_CODE],cwd=old,text=True).splitlines()
    b=subprocess.check_output([sys.executable,'-c',STATE_CODE],cwd=Path.cwd(),text=True).splitlines()
    assert len(a)==2309 and len(b)==N
    pairs=[(n,n) for n in range(NEW_START)]+[(n,n-SHIFT) for n in range(NEW_END,N)]
    bad=[(n,m) for n,m in pairs if b[n]!=a[m]];assert not bad,bad[:20]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({'old_commit':OLD,'unchanged_states':len(pairs),'rerender_range':[NEW_START,NEW_END],'old_frames':2309,'new_frames':N},indent=2))
    print('STATE_LOCK_PASS',len(pairs))
def read_receipts(root,commit):
    records={}
    for f in sorted(root.rglob('manifest.json')):
        m=json.loads(f.read_text());assert m['git_sha']==commit,(f,m['git_sha'])
        assert (m['width'],m['height'],m['fps'])==(1080,1920,60)
        r=json.loads((f.parent/'blender_receipt.json').read_text())
        assert r['engine']=='CYCLES' and r['samples']==4 and r['blender']=='4.0.2'
        entries=m['frames'];assert [v['frame'] for v in entries]==list(range(m['first_frame'],m['last_frame']+1))
        for v in entries:
            n=v['frame'];p=(f.parent/v['file']).resolve();assert p.is_relative_to(f.parent.resolve())
            assert n not in records,(n,f)
            records[n]=(p,v,f)
    return records
def assemble(old,new,baseline,state,out,report):
    current=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    assert json.loads(state.read_text())['unchanged_states']==2126
    baseline=json.loads(baseline.read_text());assert baseline['git_sha']==OLD
    assert [v['frame'] for v in baseline['frames']]==list(range(2309))
    old_records=read_receipts(old,OLD);new_records=read_receipts(new,current)
    assert set(new_records)==set(range(NEW_START,NEW_END))
    out.mkdir(parents=True,exist_ok=True);assert not any(out.iterdir())
    records=[];chunks=[];last_key=None;group=[];directory=None
    def close():
        if not group:return
        m=build_manifest(directory,[v['frame'] for v in group]);
        for v,provenance in zip(m['frames'],group):
            assert v['sha256']==provenance['sha256'];v.update(source_git_sha=provenance['source_git_sha'],source_frame=provenance['source_frame'],source_run=provenance['source_run'])
        (directory/'manifest.json').write_text(json.dumps(m,indent=2))
        chunks.append({'first_frame':group[0]['frame'],'last_frame':group[-1]['frame'],'source':group[0]['source_manifest'],'source_git_sha':group[0]['source_git_sha']})
    for n in range(N):
        reuse=n<NEW_START or n>=NEW_END
        idx=n-SHIFT if n>=NEW_END else n
        p,v,manifest=(old_records[idx] if reuse else new_records[n])
        assert p.stat().st_size==v['bytes'] and sha256(p)==v['sha256'],(n,p)
        if reuse:assert v['sha256']==baseline['frames'][idx]['sha256'],(n,idx)
        key=(reuse,str(manifest))
        if key!=last_key:
            close();group=[];directory=out/f'chunk-{n:06d}';directory.mkdir();last_key=key
        dest=directory/f'{n:06d}.png';os.link(p,dest)
        row={'frame':n,'source_frame':idx,'source_git_sha':OLD if reuse else current,'source_run':49001314058 if reuse else int(os.environ['GITHUB_RUN_ID']),'source_manifest':str(manifest),'sha256':v['sha256'],'reused':reuse}
        records.append(row);group.append(row)
    close()
    (out/'selected_chunks.json').write_text(json.dumps(chunks,indent=2))
    result={'frame_count':N,'reused_frames':sum(v['reused'] for v in records),'new_frames':sum(not v['reused'] for v in records),'chunks':chunks,'frames':records}
    assert result['reused_frames']==2126 and result['new_frames']==873
    report.parent.mkdir(parents=True,exist_ok=True);report.write_text(json.dumps(result,indent=2));print('REUSE_PASS',result['reused_frames'],result['new_frames'],len(chunks))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--state-old',type=Path);p.add_argument('--state',type=Path,required=True);p.add_argument('--old',type=Path);p.add_argument('--new',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--output',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    if a.state_old:state_check(a.state_old,a.state)
    else:assemble(a.old,a.new,a.baseline,a.state,a.output,a.report)
