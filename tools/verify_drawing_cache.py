"""Verify prepared drawing geometry against the source; never render locally.

This resumes the existing reconstruction cache and produces a render input
manifest. It does not vectorize frames or certify visual/animation quality.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import resource
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common.reference_decode import rgb_frames


def verify(video, source):
    key, expected = video['key'], video['frames']
    folder = ROOT / 'data/drawn_vectors' / key
    records, errors = [], []
    started = time.monotonic()
    for frame, rgb in rgb_frames(source):
        if frame >= expected:
            errors.append({'frame': frame, 'error': 'extra_decoded_frame'})
            continue
        path = folder / f'{frame:06d}.vmesh'
        try:
            payload = path.read_bytes()
            raw = gzip.decompress(payload)  # Also checks the full gzip CRC.
            header = json.loads(raw.split(b'\n', 1)[0])
            decoded_sha = hashlib.sha256(rgb.tobytes()).hexdigest()
            checks = {
                'source_frame': header.get('source_frame') == frame,
                'source_fps': header.get('source_fps') == video['fps'],
                'size': header.get('size') == [1080, 1920],
                'source_hash': header.get('source_decoded_sha256') == decoded_sha,
                'color_policy': header.get('source_rgb_policy') == 'FFmpeg_explicit_BT709_limited_to_RGB_full',
                'schema': header.get('schema') == 'native-drawing-contours/2',
                'codec': header.get('codec') == 'vector-delta16/1',
                'native_geometry': header.get('settings', {}).get('raster_planes') is False,
                'reconstruction_version': header.get('settings', {}).get('reconstruction_version') == 4,
            }
            failed = [name for name, ok in checks.items() if not ok]
            if failed:
                errors.append({'frame': frame, 'error': 'header_mismatch', 'fields': failed})
            records.append({
                'frame': frame, 'sha256': hashlib.sha256(payload).hexdigest(),
                'source_decoded_sha256': decoded_sha, 'bytes': len(payload),
                'vertices': sum(s['nv'] for s in header['shapes']),
                'triangles': sum(s['nt'] for s in header['shapes']),
                'palette_mae_255': header.get('diagnostics', {}).get('palette_mae_255'),
                'checks_pass': not failed,
            })
        except (OSError, ValueError, KeyError, EOFError) as exc:
            errors.append({'frame': frame, 'error': type(exc).__name__, 'detail': str(exc)})
        if (frame + 1) % 50 == 0:
            print(json.dumps({'video': key, 'verified': frame + 1, 'expected': expected}), flush=True)
    if len(records) != expected:
        errors.append({'error': 'frame_count', 'actual': len(records), 'expected': expected})
    extra = [p.name for p in folder.glob('*.vmesh') if not p.stem.isdigit() or int(p.stem) >= expected]
    if extra:
        errors.append({'error': 'extra_geometry_files', 'files': extra})
    return {
        'video': key, 'source_name': source.name, 'fps': video['fps'],
        'expected_frames': expected, 'verified_frames': len(records),
        'total_bytes': sum(r['bytes'] for r in records), 'seconds': time.monotonic() - started,
        'status': 'INPUTS_VERIFIED_NOT_RENDERED_NOT_QA' if not errors else 'INPUT_VERIFICATION_FAILED',
        'frames': records, 'errors': errors,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--videos', default='video02,video03,video04')
    parser.add_argument('--out', type=Path, default=ROOT / 'private/drawn_cache_verified.json')
    args = parser.parse_args()
    selected = set(args.videos.split(','))
    project = json.loads((ROOT / 'project.json').read_text())
    videos = [v for v in project['videos'] if v['key'] in selected]
    if {v['key'] for v in videos} != selected:
        raise ValueError('Unknown requested video')
    started = time.monotonic()
    reports = []
    for video in videos:
        matches = list((ROOT.parent / 'upload').glob('*' + video['source_id'] + '*.mp4'))
        if len(matches) != 1:
            raise ValueError(f"Expected one source for {video['key']}, got {len(matches)}")
        reports.append(verify(video, matches[0]))
    report = {
        'schema': 'drawing-cache-verification/1',
        'created_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
        'purpose': 'Resume prepared native geometry without rebuilding; validate exact input frames and gzip integrity.',
        'elapsed_seconds': time.monotonic() - started,
        'process_peak_rss_kib': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        'credit_usage': None, 'videos': reports,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'out': str(args.out), 'elapsed_seconds': report['elapsed_seconds'],
                      'videos': [{k: v[k] for k in ('video', 'verified_frames', 'total_bytes', 'status', 'seconds', 'errors')} for v in reports]}), flush=True)
    if any(v['errors'] for v in reports):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
