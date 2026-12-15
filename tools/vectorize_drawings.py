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
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.common.vector_codec import write as write_vector_mesh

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
    shapes, vertices = [], 0
    counts = np.bincount(labels.ravel(), minlength=len(palette))
    # Larger regions first. Individual paths include directed hole contours.
    for idx in np.argsort(-counts):
        if counts[idx] == 0:
            continue
        mask = (labels == idx).astype(np.uint8)
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        loops, coordinates, triangles = [], [], []
        if hierarchy is None:
            continue
        hierarchy = hierarchy[0]
        for ci, contour in enumerate(contours):
            if hierarchy[ci][3] != -1:
                continue
            flat = contour.reshape(-1,2)
            outer = cv2.approxPolyDP(contour, epsilon, True).reshape(-1, 2)
            holes, child = [], hierarchy[ci][2]
            while child != -1:
                h = cv2.approxPolyDP(contours[child], epsilon, True).reshape(-1, 2)
                if len(h) >= 3:
                    holes.append(h)
                child = hierarchy[child][0]
            # Source contours run through boundary pixel centers. A half pixel
            # geometric expansion restores pixel cells and avoids white seams.
            if len(flat) == 1:
                geom = Point(flat[0]).buffer(.55, cap_style=3)
            elif len(outer) < 3 or abs(cv2.contourArea(contour)) < .8:
                geom = LineString(flat).buffer(.55, cap_style=3, join_style=2)
            else:
                geom = Polygon(outer, holes).buffer(.55, join_style=2, mitre_limit=2)
            polygons = [geom] if geom.geom_type == 'Polygon' else list(geom.geoms)
            for poly in polygons:
                if poly.is_empty or poly.area < .1:
                    continue
                rings = [np.asarray(poly.exterior.coords[:-1], np.float64)]
                rings += [np.asarray(r.coords[:-1], np.float64) for r in poly.interiors]
                xy = np.concatenate(rings)
                ends = np.cumsum([len(r) for r in rings], dtype=np.uint32)
                tri = mapbox_earcut.triangulate_float64(xy, ends).reshape(-1, 3)
                a,b,c = xy[tri[:,0]],xy[tri[:,1]],xy[tri[:,2]]
                triangle_area = np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])).sum()/2
                assert abs(triangle_area-poly.area) < max(1,poly.area*1e-6), 'Invalid triangulation area'
                offset = len(coordinates)
                coordinates.extend(np.round(xy, 3).tolist())
                triangles.extend((tri + offset).tolist())
                loops.extend(np.round(r, 3).tolist() for r in rings)
        if triangles:
            vertices += len(coordinates)
            shapes.append({"rgb": palette[idx].tolist(), "loops": loops,
                           "vertices": coordinates, "triangles": triangles})
    quant = palette[labels]
    err = np.abs(rgb.astype(np.float32) - quant.astype(np.float32))
    return {
        "schema": "native-drawing-contours/2",
        "size": [width, height], "shapes": shapes,
        "source_decoded_sha256": hashlib.sha256(rgb.tobytes()).hexdigest(),
        "settings": {"palette_colors": colors, "epsilon_pixels": epsilon,
                     "dither": False, "raster_planes": False,
                     "triangulation": "component-earcut-with-holes", "edge_expansion_pixels": .55},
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
    args = p.parse_args()
    wanted = set(map(int, args.frames.split(','))) if args.frames else None
    args.out.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(str(args.source))
    assert cap.isOpened(), args.source
    fps = cap.get(cv2.CAP_PROP_FPS)
    index, report, mapping = 0, [], []
    seen = {}
    start = time.monotonic()
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        if wanted is not None and index not in wanted:
            index += 1
            continue
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        src_hash = hashlib.sha256(rgb.tobytes()).hexdigest()
        if src_hash in seen:
            mapping.append({"frame": index, "drawing": seen[src_hash]})
            index += 1
            continue
        data = trace_frame(rgb, args.colors, args.epsilon)
        data["source_frame"] = index
        data["source_fps"] = fps
        name = f"{index:06d}.json.gz"
        payload = json.dumps(data, separators=(',', ':')).encode()
        with open(args.out / name, 'wb') as handle:
            handle.write(gzip.compress(payload, compresslevel=6, mtime=0))
        write_vector_mesh(args.out / f'{index:06d}.vmesh', data)
        seen[src_hash] = name
        mapping.append({"frame": index, "drawing": name})
        report.append({"frame": index, **data["diagnostics"],
                       "bytes": (args.out / name).stat().st_size})
        print(json.dumps(report[-1]), flush=True)
        index += 1
    cap.release()
    summary = {"fps": fps, "decoded_frames": index, "selected_frames": len(mapping),
               "unique_drawings": len(report), "elapsed_seconds": time.monotonic()-start,
               "mapping": mapping, "drawings": report, "status": "NOT_RENDERED_NOT_QA"}
    (args.out / "index.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k not in ('mapping','drawings')}))


if __name__ == '__main__':
    main()
