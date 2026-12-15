"""Measure true BT.709 palette colors on existing native VIDEO01 geometry.

Only palette RGB values and provenance hashes change. Geometry is preserved.
Source footage is a private analysis input, never a renderer dependency.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.common.reference_decode import rgb_frames


def recolor(rgb,data):
    h,w=rgb.shape[:2]
    labels=np.full((h,w),-1,np.int16)
    for index,shape in enumerate(data['shapes']):
        vertices=np.asarray(shape['vertices'],float)
        triangles=np.asarray(shape['triangles'],np.int32)
        if not len(triangles):continue
        points=np.rint(vertices[triangles]).astype(np.int32)
        cv2.fillPoly(labels,list(points),int(index))
    report=[]
    for index,shape in enumerate(data['shapes']):
        mask=(labels==index).astype(np.uint8)
        eroded=cv2.erode(mask,np.ones((3,3),np.uint8))
        if eroded.sum()>=20:mask=eroded
        if not mask.any():continue
        before=shape['rgb'];color=np.median(rgb[mask>0],axis=0).astype(int).tolist()
        shape['rgb']=color
        if before!=color:report.append({'shape':shape['name'],'old':before,'canonical709':color})
    data['source_decoded_sha256']=hashlib.sha256(rgb.tobytes()).hexdigest()
    data['color_decode']='FFmpeg explicit BT.709 limited YUV to full RGB'
    data['palette_measurement']='Median of canonical source samples within existing native region after one-pixel interior erosion when possible'
    return report


def recolor_cobble(rgb,path):
    d=json.loads(path.read_text());front=[];top=[]
    for j in range(16):
        row=[];row_top=[]
        for i in range(16):
            x=390+(i+.5)*300/16;y=1310+(j+.5)*300/16
            row.append(np.median(rgb[int(y-5):int(y+6),int(x-5):int(x+6)],axis=(0,1)).astype(int).tolist())
            xx=.5+(i+.5)/16;yy=-.5+(j+.5)/16;dep=yy+4
            x=540+1050*xx/dep;y=965+1050*1.15/dep
            row_top.append(np.median(rgb[int(y-1):int(y+2),int(x-2):int(x+3)],axis=(0,1)).astype(int).tolist())
        front.append(row);top.append(row_top)
    d['rgb_rows_top_to_bottom']=front;d['rgb_top_rows_front_to_back']=top
    d['source_decoded_sha256']=hashlib.sha256(rgb.tobytes()).hexdigest()
    d['color_decode']='FFmpeg explicit BT.709 limited YUV to full RGB'
    path.write_text(json.dumps(d,separators=(',',':')))


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);args=p.parse_args()
    base=ROOT/'src'/'drawn'/'data'/'video01';report=[]
    for f,rgb in rgb_frames(args.source,start=0,stop=269):
        path=base/f'{f:06d}.json.gz';d=json.loads(gzip.decompress(path.read_bytes()))
        changes=recolor(rgb,d)
        path.write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))
        if changes:report.append({'frame':f,'changes':changes})
        if f==94:recolor_cobble(rgb,base.parent/'cobble_reference_cells.json')
    out=ROOT/'specs'/'video01'/'CANONICAL_COLOR_REPORT.json'
    out.write_text(json.dumps({'status':'Canonical source median palette measured; geometry unchanged','frames_processed':269,'changed_frames':len(report),'changes':report},indent=2))
    print(json.dumps({'processed':269,'changed':len(report),'examples':[r for r in report if r['frame'] in [54,94,173,194,214,255]]}))

if __name__=='__main__':main()
