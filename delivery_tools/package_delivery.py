#!/usr/bin/env python3
"""Package verified completed films separately from editable source and evidence."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import zipfile

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--master',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--previews',type=Path,required=True)
    p.add_argument('--editable-map',type=Path,required=True)
    p.add_argument('--evidence-root',type=Path,required=True)
    p.add_argument('--prompt',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    index=json.loads((a.master/'MASTER_INDEX.json').read_text())
    assert index['episode_count']==5 and index['native_video_streams_unchanged'] is True
    films=sorted(index['episodes'],key=lambda x:x['episode'])
    assert [v['episode'] for v in films]==['01','02','03','04','05']
    exports=[]
    for film in films:
        src=a.master/film['filename'];assert sha(src)==film['sha256']
        v=film['validation'];assert (v['width'],v['height'],v['fps'],v['frames'])==(1080,1920,30,1200)
        assert v['decoded_video_frame_count_verified'] and film['native_video_stream_unchanged']
        assert film['final_aac_loudness']['true_peak_dbtp']<0
        dest=a.out/src.name;shutil.copyfile(src,dest);assert sha(dest)==film['sha256']
        exports.append(dest)
    previews=sorted(a.previews.glob('*.jpg'));assert len(previews)==6
    preview_receipt=json.loads((a.previews/'PREVIEW_EXPORT_RECEIPT.json').read_text())
    editable=json.loads(a.editable_map.read_text())
    assert set(editable)=={'01','02','03','04','05'}
    for episode,item in editable.items():
        path=Path(item['path']);assert path.is_file() and path.name==f'EP{episode}_EDITABLE.blend'
        assert sha(path)==item['sha256']
    assert 'PENDING' not in a.report.read_text(), 'Do not package an unfinished delivery report'
    report=a.out/a.report.name
    if a.report.resolve()!=report.resolve():shutil.copyfile(a.report,report)

    video_zip=a.out/'STICKMAN_5_FILMS_VIDEOS_AND_PREVIEWS.zip'
    with zipfile.ZipFile(video_zip,'w',compression=zipfile.ZIP_STORED) as archive:
        for path in exports:archive.write(path,path.name)
        for path in previews:archive.write(path,'previews/'+path.name)
    with zipfile.ZipFile(video_zip) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist())==11
        assert all(n.endswith(('.mp4','.jpg')) for n in archive.namelist())

    sources=[]
    for path in sorted(a.source.rglob('*')):
        if not path.is_file():continue
        relative=path.relative_to(a.source)
        if any(part in {'out','__pycache__','.git'} for part in relative.parts):continue
        if path.suffix in {'.pyc','.blend','.png','.jpg','.mp4','.wav','.zip'}:continue
        sources.append((path,'source/'+relative.as_posix()))
    for episode,item in sorted(editable.items()):
        sources.append((Path(item['path']),f'editable/EP{episode}_EDITABLE.blend'))
    for path in sorted(a.master.rglob('*')):
        historical_ep05=path.relative_to(a.master).as_posix()=='source_provenance/pre_alignment_ep05/EP05_KEEP_THE_BEAT_1080P30.mp4'
        if path.is_file() and (path.suffix in {'.json','.wav','.txt'} or historical_ep05):
            sources.append((path,'mastering/'+path.relative_to(a.master).as_posix()))
    for revision in ('r03_chunks','r04_chunks'):
        root=a.evidence_root/revision
        if not root.exists():continue
        for path in sorted(root.rglob('*.json')):
            sources.append((path,'native_evidence/'+revision+'/'+path.relative_to(root).as_posix()))
    sources += [(a.previews/'PREVIEW_EXPORT_RECEIPT.json','evidence/PREVIEW_EXPORT_RECEIPT.json'),
                (a.editable_map,'evidence/EDITABLE_FILE_MAP.json'),
                (a.prompt,'instructions/MASTER_PROMPT_STICKMAN_5_ORIGINAL_VIDEOS.txt'),
                (report,report.name)]
    names=[name for _,name in sources];assert len(names)==len(set(names))
    manifest={'scope':'five original completed films and editable recovery',
              'base_render_commit':index['context']['base_render_source_commit'],
              'base_render_run_id':index['context']['base_render_run_id'],
              'patch_render_commit':index['context']['patch_render_source_commit'],
              'patch_render_run_id':index['context']['patch_render_run_id'],
              'master_commit':index['context']['post_source_commit'],
              'master_run_id':index['context']['post_run_id'],
              'audio_alignment_commit':index['context'].get('alignment_source_commit'),
              'audio_alignment_run_id':index['context'].get('alignment_run_id'),
              'master_index_sha256':sha(a.master/'MASTER_INDEX.json'),
              'audio_alignment_proof':index.get('alignment_proof'),
              'files':[{'path':name,'bytes':path.stat().st_size,'sha256':sha(path)} for path,name in sources],
              'reference_media_included':False,'temporary_signed_urls_included':False,
              'native_png_recovery':'See source/qa/GITHUB_ARTIFACT_INVENTORY.json; source and editable scenes permit regeneration after artifact expiry.'}
    source_zip=a.out/'STICKMAN_5_FILMS_SOURCE_EDITABLE_RECOVERY.zip'
    with zipfile.ZipFile(source_zip,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for path,name in sources:archive.write(path,name)
        archive.writestr('SOURCE_MANIFEST.json',json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    with zipfile.ZipFile(source_zip) as archive:assert archive.testzip() is None
    public=[*exports,*previews,report,video_zip,source_zip]
    delivery={'video_count':5,'duration_seconds_per_video':40,'total_duration_seconds':200,
              'native_width':1080,'native_height':1920,'fps':30,'frames_per_video':1200,'total_frame_positions':6000,
              'production':index['context'],'subjective_audio_audition':False,
              'reference_quality_threshold_certified':False,
              'qa_scope':'Native imagery and dense motion samples; decoded full-frame integrity, audio timing/levels and containers. See the delivery report for explicit limitations.',
              'files':[{'filename':f.name,'bytes':f.stat().st_size,'sha256':sha(f)} for f in public]}
    write_json(a.out/'STICKMAN_5_FILMS_DELIVERY_MANIFEST.json',delivery)
    print(json.dumps({'video_count':5,'video_zip_bytes':video_zip.stat().st_size,'source_zip_bytes':source_zip.stat().st_size,'source_files':len(sources),'status':'PACKAGED_AND_CHECKSUM_VERIFIED'},indent=2),flush=True)

if __name__=='__main__':main()
