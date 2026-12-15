"""Deterministic source-drawing reconstruction into editable closed contours.

No generative model and no raster image is used by the Blender renderer.
Use for genuinely drawn shots only. Minecraft environments must use 3D assets.
Contour data retains source cadence and is a reconstruction, not an author rig.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import time
import sys
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.common.vector_codec import write as write_vector_mesh
from src.common.reference_decode import rgb_frames, metadata

import cv2
import numpy as np
from PIL import Image
import mapbox_earcut
from shapely.geometry import Polygon, LineString, Point
from scipy.spatial import cKDTree


def trace_frame(rgb, colors=256, epsilon=0.35):
    height, width = rgb.shape[:2]
    # Median-cut without dithering preserves clean author color regions.
    pal = Image.fromarray(rgb).quantize(colors=colors, method=Image.Quantize.MEDIANCUT,
                                       dither=Image.Dither.NONE)
    palette = np.asarray(pal.getpalette(), dtype=np.uint8).reshape((-1, 3))[:colors]
    # Nearest lookup is exact; Pillow's reduced RGB lookup can map distinctive
    # blue/orange character colors to the wrong near-gray palette entries.
    special = Image.fromarray(rgb).quantize(colors=32, method=Image.Quantize.FASTOCTREE,
                                           dither=Image.Dither.NONE)
    protected = np.asarray(special.getpalette(), dtype=np.uint8).reshape((-1,3))[:32]
    palette = np.unique(np.concatenate([palette, protected]), axis=0)
    labels = cKDTree(palette).query(rgb.reshape(-1,3), workers=2)[1].reshape(height,width)
    # Trace the actual cell boundaries, not paths through boundary-pixel centers.
    # Every source sample belongs to exactly one closed region. Adjacent regions
    # share an edge, so native meshes need neither overlap nor expanding buffers.
    from rasterio.features import shapes as polygonize
    counts = np.bincount(labels.ravel(), minlength=len(palette))
    regions = {int(i): {"rgb": palette[i].tolist(), "loops": [],
                       "vertices": [], "triangles": []}
               for i in np.argsort(-counts) if counts[i]}
    areas = np.zeros(len(palette), dtype=np.float64)
    for feature, value in polygonize(labels.astype(np.int16), connectivity=4):
        idx = int(value)
        rings = [np.asarray(r[:-1], dtype=np.float64)-.5 for r in feature['coordinates']]
        xy = np.concatenate(rings)
        ends = np.cumsum([len(r) for r in rings], dtype=np.uint32)
        tri = mapbox_earcut.triangulate_float64(xy, ends).reshape(-1, 3)
        a,b,c = xy[tri[:,0]],xy[tri[:,1]],xy[tri[:,2]]
        area = np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])).sum()/2
        poly_area = abs(cv2.contourArea(rings[0].astype(np.float32)))
        poly_area -= sum(abs(cv2.contourArea(r.astype(np.float32))) for r in rings[1:])
        assert abs(area-poly_area) < .001, 'Invalid exact-region triangulation'
        areas[idx] += area
        region = regions[idx]
        offset = len(region['vertices'])
        region['vertices'].extend(xy.tolist())
        region['triangles'].extend((tri+offset).tolist())
        region['loops'].extend(r.tolist() for r in rings)
    assert np.array_equal(areas, counts), 'Native regions do not conserve source-cell coverage'
    shapes = list(regions.values())
    vertices = sum(len(s['vertices']) for s in shapes)
    quant = palette[labels]
    err = np.abs(rgb.astype(np.float32) - quant.astype(np.float32))
    return {
        "schema": "native-drawing-contours/2",
        "size": [width, height], "shapes": shapes,
        "source_decoded_sha256": hashlib.sha256(rgb.tobytes()).hexdigest(),
        "settings": {"palette_colors": colors, "epsilon_pixels": epsilon,
                     "dither": False, "raster_planes": False,
                     "triangulation": "exact-cell-boundary-earcut", "polygon_boundary": "pixel-cell-edges",
                     "edge_expansion_pixels": 0, "reconstruction_version": 4},
        "diagnostics": {"palette_mae_255": round(float(err.mean()), 5),
                        "vertices": vertices, "colors": len(shapes),
                        "loops": sum(len(s["loops"]) for s in shapes)}
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frames", help="Comma-separated zero-based frames; omitted=all")
    p.add_argument("--colors", type=int, default=256)
    p.add_argument("--epsilon", type=float, default=.35)
    p.add_argument("--resume", action="store_true", help="Reuse matching existing native geometry")
    p.add_argument("--compact-only", action="store_true", help="Keep the compact editable geometry without duplicate debug JSON")
    p.add_argument("--index-name", default="index.json")
    args = p.parse_args()
    wanted = set(map(int, args.frames.split(','))) if args.frames else None
    args.out.mkdir(parents=True, exist_ok=True)
    meta=metadata(args.source)
    rate_n,rate_d=map(int,meta['r_frame_rate'].split('/'))
    fps=rate_n/rate_d
    index, report, mapping = 0, [], []
    seen = {}
    start = time.monotonic()
    for index,rgb in rgb_frames(args.source):
        if wanted is not None and index not in wanted:
            index += 1
            continue
        src_hash = hashlib.sha256(rgb.tobytes()).hexdigest()
        compact = args.out / f'{index:06d}.vmesh'
        if args.resume and compact.exists():
            with gzip.open(compact, 'rb') as handle:
                existing = json.loads(handle.readline())
            settings = existing.get('settings', {})
            if (existing.get('source_decoded_sha256') == src_hash
                and settings.get('palette_colors') == args.colors
                and settings.get('epsilon_pixels') == args.epsilon
                and settings.get('reconstruction_version') == 4):
                seen[src_hash] = compact.name
                mapping.append({'frame': index, 'drawing': compact.name, 'reused': True})
                report.append({'frame':index,**existing.get('diagnostics',{}),'bytes':compact.stat().st_size,'reused':True})
                print(json.dumps(report[-1]), flush=True)
                index += 1
                continue
        if src_hash in seen:
            mapping.append({"frame": index, "drawing": seen[src_hash]})
            shutil.copyfile(args.out / seen[src_hash], compact)
            index += 1
            continue
        data = trace_frame(rgb, args.colors, args.epsilon)
        data["source_frame"] = index
        data["source_fps"] = fps
        data['source_rgb_policy']='FFmpeg_explicit_BT709_limited_to_RGB_full'
        name = compact.name
        if not args.compact_only:
            payload = json.dumps(data, separators=(',', ':')).encode()
            with open(args.out / f'{index:06d}.json.gz', 'wb') as handle:
                handle.write(gzip.compress(payload, compresslevel=6, mtime=0))
        write_vector_mesh(compact, data)
        seen[src_hash] = name
        mapping.append({"frame": index, "drawing": name})
        report.append({"frame": index, **data["diagnostics"],
                       "bytes": (args.out / name).stat().st_size})
        print(json.dumps(report[-1]), flush=True)
        index += 1
    summary = {"fps": fps, "decoded_frames": index, "selected_frames": len(mapping),
               "unique_drawings": len(report), "elapsed_seconds": time.monotonic()-start,
               "mapping": mapping, "drawings": report, "status": "NOT_RENDERED_NOT_QA"}
    (args.out / args.index_name).write_text(json.dumps(summary, indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k not in ('mapping','drawings')}))


if __name__ == '__main__':
    main()
