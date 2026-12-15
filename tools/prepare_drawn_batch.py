"""Prepare exact native drawing regions incrementally; no image rendering here."""
import concurrent.futures
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.vectorize_drawings import trace_frame
from src.common.vector_codec import write
import cv2


def prepare(task):
    key, source, frame = task
    dest = ROOT / 'data/drawn_vectors' / key / f'{frame:06d}.vmesh'
    dest.parent.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(source)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, bgr = cap.read()
    fps = cap.get(cv2.CAP_PROP_FPS)
    cap.release()
    assert ok, (key, frame)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    source_hash = hashlib.sha256(rgb.tobytes()).hexdigest()
    if dest.exists():
        with gzip.open(dest, 'rb') as handle:
            header = json.loads(handle.readline())
        if (header.get('settings', {}).get('reconstruction_version') == 4
            and header.get('source_decoded_sha256') == source_hash):
            return {'video':key, 'frame':frame, 'bytes':dest.stat().st_size,
                    'reused':True, **header.get('diagnostics',{})}
    start = time.monotonic()
    data = trace_frame(rgb)
    data.update(source_frame=frame, source_fps=fps)
    temporary = dest.with_suffix('.pending')
    write(temporary, data)
    temporary.replace(dest)
    return {'video':key, 'frame':frame, 'bytes':dest.stat().st_size,
            'reused':False, 'seconds':time.monotonic()-start, **data['diagnostics']}


def main():
    project = json.loads((ROOT/'project.json').read_text())
    selected = [v for v in project['videos'] if v['id'] in (2,3,4)]
    tasks = []
    priority = {'video02':[0,47,86,133,170], 'video03':[0,90,158],
                'video04':list(range(108,132))+[0,120,180]}
    for video in selected:
        source = next((ROOT.parent/'upload').glob('*'+video['source_id']+'*.mp4'))
        order = list(dict.fromkeys(priority[video['key']]+list(range(video['frames']))))
        tasks += [(video['key'],str(source),frame) for frame in order]
    # Interleave videos so early canaries become available before complete cuts.
    tasks.sort(key=lambda t: (0 if t[2] in priority[t[0]] else 1, t[2], t[0]))
    records, errors = [], []
    start = time.monotonic()
    log = ROOT/'private/drawn_preparation.jsonl'
    with log.open('a') as handle, concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(prepare, task):task for task in tasks}
        for future in concurrent.futures.as_completed(futures):
            try:
                record=future.result();records.append(record)
                handle.write(json.dumps(record)+'\n');handle.flush()
                if len(records)%10==0 or record['frame'] in priority[record['video']]:
                    print(json.dumps({'prepared':len(records),'total':len(tasks),**record}),flush=True)
            except Exception as exc:
                errors.append({'task':futures[future],'error':str(exc)})
                print(json.dumps(errors[-1]),flush=True)
    for video in selected:
        subset=sorted((r for r in records if r['video']==video['key']),key=lambda r:r['frame'])
        index={'video':video['key'],'expected_frames':video['frames'],'prepared_frames':len(subset),
               'fps':video['fps'],'status':'NATIVE_GEOMETRY_PREPARED_NOT_FINAL',
               'elapsed_seconds':time.monotonic()-start,'frames':subset,
               'errors':[e for e in errors if e['task'][0]==video['key']]}
        (ROOT/'data/drawn_vectors'/video['key']/'production_index.json').write_text(json.dumps(index,indent=2))
    print(json.dumps({'complete':len(records),'errors':errors,'seconds':time.monotonic()-start}),flush=True)
    if errors:raise SystemExit(1)


if __name__=='__main__':
    main()
