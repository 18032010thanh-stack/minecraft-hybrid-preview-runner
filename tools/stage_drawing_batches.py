"""Stage selected, already verified vector inputs without copying the full cache.

The manifest supplies Git paths and index deltas. It never writes a live bundle
index or pushes a commit. Delete only this task's staged copies after verified
publication; leave the prepared geometry and prior render outputs intact.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    content = path.read_bytes()
    return hashlib.sha256(content).hexdigest(), hashlib.sha1(b'blob ' + str(len(content)).encode() + b'\0' + content).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--video', required=True, choices=['video02', 'video03', 'video04'])
    p.add_argument('--start', type=int, required=True)
    p.add_argument('--stop', type=int, required=True, help='Exclusive frame bound')
    p.add_argument('--stage', type=Path, required=True)
    p.add_argument('--max-bytes', type=int, default=10000000)
    p.add_argument('--max-frames', type=int, default=16)
    p.add_argument('--verification', type=Path, default=ROOT/'private/drawn_cache_verified.json')
    p.add_argument('--skip', default='', help='Comma separated verified frame numbers to reuse from prior renders')
    args = p.parse_args()
    if args.start < 0 or args.stop <= args.start or args.max_bytes < 100000 or args.max_frames < 1:
        raise ValueError('Invalid bounds')
    check = json.loads(args.verification.read_text())
    verified = next(v for v in check['videos'] if v['video'] == args.video)
    if verified['errors'] or verified['status'] != 'INPUTS_VERIFIED_NOT_RENDERED_NOT_QA':
        raise ValueError('Cache has not passed input verification')
    if args.stop > verified['expected_frames']:
        raise ValueError('Frame range exceeds verified video')
    skip = set(map(int, filter(None, args.skip.split(','))))
    records = {r['frame']:r for r in verified['frames']}
    frames = [f for f in range(args.start, args.stop) if f not in skip]
    groups, current, size = [], [], 0
    for f in frames:
        needed = records[f]['bytes'] + 120
        if needed > args.max_bytes:
            raise ValueError(f'Frame {f} exceeds requested bundle size')
        if current and (size + needed > args.max_bytes or len(current) >= args.max_frames):
            groups.append(current); current, size = [], 0
        current.append(f); size += needed
    if current:
        groups.append(current)
    started = time.monotonic()
    bundles, delta = [], {}
    for group in groups:
        t0 = time.monotonic()
        rel = Path('data/drawing_bundles') / args.video / f'bt709_{group[0]:06d}_{group[-1]:06d}.zip'
        dest = args.stage / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        pending = dest.with_suffix('.pending')
        with zipfile.ZipFile(pending, 'w', compression=zipfile.ZIP_STORED) as z:
            for f in group:
                source = ROOT / 'data/drawn_vectors' / args.video / f'{f:06d}.vmesh'
                payload = source.read_bytes()
                sha = hashlib.sha256(payload).hexdigest()
                if sha != records[f]['sha256']:
                    raise ValueError(f'Input cache changed since verification: {f}')
                info = zipfile.ZipInfo(source.name, date_time=(1980,1,1,0,0,0))
                info.compress_type = zipfile.ZIP_STORED
                info.external_attr = 0o644 << 16
                z.writestr(info, payload)
                delta[str(f)] = {'bundle': str(rel), 'member': source.name, 'sha256': sha}
        pending.replace(dest)
        with zipfile.ZipFile(dest) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f'Bundle CRC failed: {dest}:{bad}')
        sha, git_sha = digest(dest)
        bundles.append({'path': str(rel), 'local_path': str(dest.resolve()), 'frames': group,
                        'bytes': dest.stat().st_size, 'sha256': sha, 'git_blob_sha1': git_sha,
                        'stage_seconds': time.monotonic() - t0})
        print(json.dumps(bundles[-1]), flush=True)
    manifest = {
        'schema': 'native-drawing-stage/1', 'video': args.video,
        'created_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'elapsed_seconds': time.monotonic() - started,
        'status': 'STAGED_FOR_GITHUB_NOT_RENDERED_NOT_QA',
        'source_frames': frames, 'reused_render_frames': sorted(skip.intersection(range(args.start,args.stop))),
        'bundle_count': len(bundles), 'bytes': sum(b['bytes'] for b in bundles),
        'bundles': bundles, 'index_delta': delta,
        'render_tasks': [{'video':args.video, 'renderer':'vectors', 'frames':','.join(map(str,g)),
                          'save_blend':False} for g in groups],
    }
    path = args.stage / f'{args.video}_{args.start:06d}_{args.stop-1:06d}_manifest.json'
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'manifest': str(path.resolve()), 'frames': len(frames),
                      'bundles':len(bundles), 'bytes':manifest['bytes'], 'seconds':manifest['elapsed_seconds']}))


if __name__ == '__main__':
    main()
