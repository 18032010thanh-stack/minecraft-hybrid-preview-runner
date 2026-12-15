"""Refresh only authored drawing colors from canonical BT.709 reference RGB.

Contours and triangle indices remain byte-for-byte equivalent after parsing.
Only orange/blue semantic fills are sampled, eroded away from boundaries; the
Minecraft image background never becomes render data.
"""
import argparse,gzip,json,sys
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.common.reference_decode import rgb_frames

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--data',type=Path,required=True)
    args=ap.parse_args()
    indices=sorted(int(p.stem.split('.')[0])for p in args.data.glob('*.json.gz'))
    wanted=set(indices);report=[]
    for frame,rgb in rgb_frames(args.source,start=min(indices),stop=max(indices)+1):
        if frame not in wanted:continue
        path=args.data/f'{frame:06d}.json.gz'
        data=json.loads(gzip.decompress(path.read_bytes()))
        changed=[]
        for shape in data['shapes']:
            if shape['name']not in ('orange','blue'):continue
            mask=np.zeros(rgb.shape[:2],np.uint8)
            cv2.fillPoly(mask,[np.rint(r).astype(np.int32)for r in shape['loops']],1)
            mask=cv2.erode(mask,np.ones((5,5),np.uint8))
            sample=rgb[mask>0]
            if not len(sample):continue
            color=np.median(sample,axis=0).astype(int).tolist()
            changed.append({'semantic':shape['name'],'before':shape['rgb'],'after':color,'samples':len(sample)})
            shape['rgb']=color
        data['palette_decode']='ffmpeg BT.709 limited YUV to full RGB; semantic median, contour geometry preserved'
        tmp=path.with_suffix('.gz.tmp')
        tmp.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0));tmp.replace(path)
        report.append({'frame':frame,'changes':changed})
    (args.data/'palette_migration.json').write_text(json.dumps({'method':'canonical semantic interior median','frames':report},indent=2))
    print(json.dumps({'frames':len(report),'status':'CANONICAL_PALETTE_NOT_VISUAL_APPROVAL'}))

if __name__=='__main__':main()
