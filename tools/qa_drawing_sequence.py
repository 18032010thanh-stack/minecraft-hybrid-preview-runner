"""Measure actual rendered drawing-video frames against the reference.

This tool decodes existing videos; it does not render or reconstruct images.
Numerical agreement is an evidence item, never an automatic artistic pass.
"""
import argparse
import datetime as dt
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.common.reference_decode import rgb_frames


def probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=index,codec_type,codec_name,width,height,r_frame_rate,color_space,color_range,pix_fmt,start_time,duration,sample_rate,channels:format=duration',
        '-of', 'json', str(path)]))


def candidate_frames(path, stream):
    w, h = stream['width'], stream['height']
    space, value_range = stream.get('color_space'), stream.get('color_range')
    cmd = ['ffmpeg', '-v', 'error', '-threads', '1', '-i', str(path), '-an', '-sn', '-dn']
    if space == 'bt709' and value_range == 'tv':
        cmd += ['-vf', 'scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=pc']
    elif space == 'gbr' and value_range == 'pc':
        pass  # The GitHub lossless segment stores RGB directly.
    else:
        raise ValueError(f'Unverified output color metadata: {space}/{value_range}')
    cmd += ['-threads', '1', '-fps_mode', 'passthrough', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    size, index = w*h*3, 0
    try:
        while True:
            payload = process.stdout.read(size)
            if not payload:
                break
            if len(payload) != size:
                raise ValueError(f'Partial output frame {index}')
            yield index, np.frombuffer(payload, np.uint8).reshape(h,w,3)
            index += 1
        process.wait(timeout=30)
        error = process.stderr.read().decode(errors='replace')
        if process.returncode:
            raise ValueError(f'Output decode failed: {error[:2000]}')
    finally:
        process.stdout.close()
        process.stderr.close()
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=30)


def packet_audio_sha(path):
    result = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0',
                             '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', 'pipe:1'],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else None


def file_sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--video', required=True, choices=['video02','video03','video04'])
    p.add_argument('--candidate', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--source-start', type=int, default=0)
    p.add_argument('--expected-frames', type=int)
    p.add_argument('--audio-required', action='store_true')
    args = p.parse_args()
    project = json.loads((ROOT/'project.json').read_text())
    spec = next(v for v in project['videos'] if v['key']==args.video)
    source = next((ROOT.parent/'upload').glob('*'+spec['source_id']+'*.mp4'))
    expected = args.expected_frames if args.expected_frames is not None else spec['frames']
    if args.source_start < 0 or expected < 1 or args.source_start + expected > spec['frames']:
        raise ValueError('Invalid requested source frame interval')
    output_meta = probe(args.candidate)
    output_video = next(s for s in output_meta['streams'] if s['codec_type']=='video')
    rate_num, rate_den = map(int, output_video['r_frame_rate'].split('/'))
    if [output_video['width'],output_video['height']] != [1080,1920] or rate_num/rate_den != spec['fps']:
        raise ValueError('Candidate geometry or cadence differs from source')
    t0 = time.monotonic()
    rows, mismatches, previous_error = [], [], None
    reference = rgb_frames(source, start=args.source_start, stop=args.source_start+expected)
    candidate = candidate_frames(args.candidate, output_video)
    try:
        for pair in itertools.zip_longest(reference, candidate):
            src, dst = pair
            if src is None or dst is None:
                mismatches.append({'source_frame': src[0] if src else None, 'output_frame': dst[0] if dst else None})
                continue
            f, a = src
            out_f, b = dst
            if f != out_f + args.source_start:
                raise ValueError('Frame index shifted')
            signed = b.astype(np.int16) - a.astype(np.int16)
            err = np.abs(signed)
            record = {'source_frame':f, 'output_frame':out_f,
                      'mae_255':round(float(err.mean()),6),
                      'fraction_pixel_error_over25':round(float(np.mean(err.max(axis=2)>25)),9),
                      'temporal_residual_mae_255': None if previous_error is None else round(float(np.abs(signed-previous_error).mean()),6)}
            rows.append(record)
            previous_error = signed
            if len(rows)%50==0:
                print(json.dumps({'video':args.video,'compared_frames':len(rows),'expected':expected}),flush=True)
    finally:
        reference.close(); candidate.close()
    output_audio = [s for s in output_meta['streams'] if s['codec_type']=='audio']
    source_audio_sha = packet_audio_sha(source) if output_audio else None
    candidate_audio_sha = packet_audio_sha(args.candidate) if output_audio else None
    full_sequence = args.source_start == 0 and expected == spec['frames']
    technical = len(rows)==expected and not mismatches and (not args.audio_required or len(output_audio)==1)
    report = {
        'schema':'native-drawing-sequence-qa/1',
        'created_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'video':args.video, 'source_name':source.name,
        'candidate_path':str(args.candidate.resolve()), 'candidate_sha256':file_sha(args.candidate),
        'candidate_bytes':args.candidate.stat().st_size,
        'fps':spec['fps'], 'source_start':args.source_start, 'expected_frames':expected,
        'compared_frames':len(rows), 'is_full_sequence':full_sequence,
        'technical_frame_decode_pass':technical, 'frame_count_mismatches':mismatches,
        'output_metadata':output_meta,
        'mean_mae_255':sum(r['mae_255'] for r in rows)/max(1,len(rows)),
        'max_mae_frame':max(rows,key=lambda r:r['mae_255']) if rows else None,
        'mean_temporal_residual_mae_255':sum(r['temporal_residual_mae_255'] or 0 for r in rows)/max(1,len(rows)-1),
        'audio':{'streams':output_audio,'source_packet_hash':source_audio_sha,
                 'candidate_packet_hash':candidate_audio_sha,
                 'packets_identical':source_audio_sha==candidate_audio_sha if source_audio_sha and candidate_audio_sha else None},
        'status':'MEASURED_FULL_VIDEO_REQUIRES_COMPREHENSIVE_REVIEW' if full_sequence else 'MEASURED_SEGMENT_NOT_FINAL',
        'interpretation':'Pixel metrics measure agreement, not an artistic quality percentage or rig validation. Audio packet identity establishes preserved track bytes, not subjective mix quality.',
        'elapsed_seconds':time.monotonic()-t0,'credit_usage':None,'frames':rows,
    }
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('video','compared_frames','technical_frame_decode_pass','mean_mae_255','mean_temporal_residual_mae_255','status','elapsed_seconds')}),flush=True)
    if not technical:
        raise SystemExit(1)


if __name__=='__main__':
    main()
