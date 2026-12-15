"""Validate one bounded, authorized scope; this does not certify creative QA."""
import json
import os
from pathlib import Path, PurePosixPath
import re


def validate(request, project, root=None):
    root = Path(root) if root is not None else Path(__file__).resolve().parents[1]
    assert request['authorized'] is True
    assert project['required_final_videos'] == 12
    assert 1 <= len(request['tasks']) <= 32
    assert 1 <= request['maximum_parallel_jobs'] <= 8
    assert 0 < request['estimated_new_artifact_bytes'] <= request['max_new_artifact_bytes'] <= 800_000_000
    tasks = []
    used = set()
    for task in request['tasks']:
        assert re.fullmatch(r'[a-z0-9-]{1,50}', task['task_id'])
        assert task['task_id'] not in used
        used.add(task['task_id'])
        number = int(task['video'].removeprefix('video'))
        assert 1 <= number <= 12 and task['video'] == f'video{number:02d}'
        assert task['scope'] in ('replica', 'original')
        assert (task['scope']=='replica') == (number<=6)
        assert task['renderer'] in ('vectors', 'native')
        assert task['input_mode'] in ('private_ephemeral','public_sources')
        if task['input_mode'] == 'private_ephemeral':
            # Refuse the unstaged R7 request before allocating any render worker.
            name = task.get('staged_manifest')
            assert isinstance(name, str) and name, 'Private input must be staged before dispatch'
            relative = PurePosixPath(name)
            assert not relative.is_absolute() and '..' not in relative.parts
            assert relative.as_posix() == name and relative.parts[:2] == ('control', 'staged_inputs')
            assert relative.suffix == '.json'
            path = (root / name).resolve()
            assert path.is_relative_to((root / 'control' / 'staged_inputs').resolve())
            assert path.is_file() and path.stat().st_size <= 131072, 'Pinned staged descriptor missing'
            staged = json.loads(path.read_text())
            assert staged.get('format') == 'minecraft-private-input-staged-v1'
            assert staged.get('repository') == 'lufyffq/T-m-t-i-nguy-n-x-n'
            assert staged.get('branch') == 'minecraft-hybrid-11-20261215'
            assert task['task_id'] in staged.get('task_ids', []), 'Task absent from staged allowlist'
            assert 0 < staged.get('ciphertext_bytes', 0) <= 600000000
            assert staged.get('chunks'), 'No staged ciphertext chunks'
        else:
            assert not task.get('staged_manifest'), 'Public task cannot reference private staged input'
        assert isinstance(task['save_blend'], bool)
        assert 1 <= task.get('samples',64) <= 1024
        if 'solid_face_culling' in task:
            assert task['solid_face_culling'] in ('on', 'off')
            assert task['video'] == 'video06' and task['scope'] == 'replica' and task['renderer'] == 'native'
            assert task.get('samples') == 64, 'Matched culling benchmark requires explicit 64 samples'
        frames = [int(v) for v in task['frames'].split(',')]
        assert 1 <= len(frames) <= 180 and frames == sorted(set(frames)) and min(frames)>=0
        if number <= 6:
            assert max(frames) < project['videos'][number-1]['frames']
        if task['renderer'] == 'vectors':
            assert task['input_mode'] == 'private_ephemeral' and number in (2,3,4)
        tasks.append(task)
    return tasks


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    request = json.loads((root/'render_request.json').read_text())
    tasks = validate(request,json.loads((root/'project.json').read_text()))
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        print('matrix='+json.dumps({'include':tasks},separators=(',',':')),file=f)
        print('parallel='+str(request['maximum_parallel_jobs']),file=f)
    print(json.dumps({'tasks':len(tasks),'requested_frames':sum(len(t['frames'].split(',')) for t in tasks),'finals':0,'required_finals':12}))
