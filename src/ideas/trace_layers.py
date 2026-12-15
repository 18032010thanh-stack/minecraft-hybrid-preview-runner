"""Isolate user-provided *drawn* layers, then rebuild as native vector geometry.

This tool never treats Minecraft environments as drawings. White-stage hybrid
props are removed with explicitly specified shot masks. Matching 3D assets must
be added by scenes.py. Output is reference-derived, not CC0 or author rig data.
"""
import argparse,gzip,hashlib,json,sys,time
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from vectorize_drawings import trace_frame


def layer_frame(rgb, exclusions=(), polygon_exclusions=(), white_stage=True, palette=256):
    """Keep native colors and transparent background; no raster saved or rendered."""
    h,w=rgb.shape[:2]
    alpha=np.ones((h,w),np.uint8)
    if white_stage:
        # Outside white regions only. White head and card interiors stay opaque.
        candidates=((rgb.min(axis=2)>238)&((rgb.max(axis=2)-rgb.min(axis=2))<12)).astype(np.uint8)
        n,labels,stats,centers=cv2.connectedComponentsWithStats(candidates,8)
        boundary=np.unique(np.concatenate((labels[0],labels[-1],labels[:,0],labels[:,-1])))
        boundary=boundary[boundary!=0]
        alpha[np.isin(labels,boundary)]=0
    for x0,y0,x1,y1 in exclusions:alpha[max(0,y0):min(h,y1),max(0,x0):min(w,x1)]=0
    for p in polygon_exclusions:cv2.fillPoly(alpha,[np.asarray(p,np.int32)],0)
    transparent=np.array([255,0,255],np.uint8)
    working=rgb.copy();working[alpha==0]=transparent
    data=trace_frame(working,colors=palette,epsilon=.35)
    # Magenta remains an exact palette entry because of the large uniform area.
    data['shapes']=[s for s in data['shapes'] if s['rgb']!=transparent.tolist()]
    data['source_decoded_sha256']=hashlib.sha256(rgb.tobytes()).hexdigest()
    data['layer_policy']={'type':'isolated_native_drawing','outside_background_rgb':np.median(rgb[alpha==0],axis=0).astype(int).tolist() if (alpha==0).any() else [253,253,253],'white_stage':white_stage,'excluded_rectangles':list(exclusions),'excluded_polygons':list(polygon_exclusions),'source_images_public':False,'provenance':'user-reference-derived, redistribution not CC0'}
    data['diagnostics']['retained_pixel_fraction']=round(float(alpha.mean()),6)
    return data


def environment_hero_frame(rgb,roi=(480,850,915,1480),palette=256):
    """Reference foreground only; all environment pixels remain excluded."""
    h,w=rgb.shape[:2];x0,y0,x1,y1=roi
    dark=(rgb.max(axis=2)<50).astype(np.uint8);restriction=np.zeros((h,w),np.uint8);restriction[y0:y1,x0:x1]=1;dark*=restriction
    n,labels,stats,centers=cv2.connectedComponentsWithStats(dark,8)
    if n<2:raise ValueError('No black character silhouette in specified reference ROI')
    chosen=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);component=(labels==chosen).astype(np.uint8)
    contours,_=cv2.findContours(component,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    inside=np.zeros_like(component);cv2.drawContours(inside,contours,-1,1,cv2.FILLED)
    white=(rgb.min(axis=2)>210)&((rgb.max(axis=2)-rgb.min(axis=2))<30)
    orange=(rgb[:,:,0]>220)&(rgb[:,:,1]>95)&(rgb[:,:,1]<195)&(rgb[:,:,2]>20)&(rgb[:,:,2]<125)
    alpha=((inside>0)&((dark>0)|white|orange)).astype(np.uint8)
    # Include edge-antialias pixels directly adjacent to the black outline.
    edge=cv2.dilate(component,np.ones((3,3),np.uint8),iterations=1)>0
    alpha[edge]=1
    working=rgb.copy();working[alpha==0]=[255,0,255]
    data=trace_frame(working,colors=palette,epsilon=.35);data['shapes']=[shape for shape in data['shapes'] if shape['rgb']!=[255,0,255]]
    data['source_decoded_sha256']=hashlib.sha256(rgb.tobytes()).hexdigest()
    data['layer_policy']={'type':'isolated_native_drawing','white_stage':False,'environment_excluded':True,'roi':list(roi),'method':'largest connected black character outline; enclosed white head/orange torso; environment not vectorized','provenance':'user-reference-derived, not CC0'}
    data['diagnostics']['retained_pixel_fraction']=round(float(alpha.mean()),6)
    return data

# Exclusion zones are canary-specific until tracked against every frame.
CANARIES={
    (11,412):{'polygons':[[(163,1034),(513,1034),(513,1485),(163,1485)]]},
    (11,270):{'polygons':[[(118,910),(485,910),(485,1470),(118,1470)]]},
    (8,840):{'polygons':[[(118,1060),(720,1060),(720,1520),(118,1520)]]},
}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--video',type=int,required=True)
    parser.add_argument('--out',type=Path,required=True);parser.add_argument('--frames',required=True)
    parser.add_argument('--full-drawing',action='store_true');parser.add_argument('--environment-hero',action='store_true');parser.add_argument('--colors',type=int,default=256)
    args=parser.parse_args();wanted=set()
    for item in args.frames.split(','):
        if ':' in item:
            a,b=map(int,item.split(':'));wanted.update(range(a,b))
        else:wanted.add(int(item))
    args.out.mkdir(parents=True,exist_ok=True);cap=cv2.VideoCapture(str(args.source));assert cap.isOpened()
    start=time.monotonic();entries=[];n=0
    while True:
        ok,bgr=cap.read()
        if not ok:break
        if n in wanted:
            rgb=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB);spec=CANARIES.get((args.video,n),{})
            data=environment_hero_frame(rgb,palette=args.colors) if args.environment_hero else (trace_frame(rgb,colors=args.colors,epsilon=.35) if args.full_drawing else layer_frame(rgb,polygon_exclusions=spec.get('polygons',()),palette=args.colors))
            data['source_frame']=n;data['source_fps']=30;data['video_id']=args.video
            name=f'{n:06d}.json.gz';blob=gzip.compress(json.dumps(data,separators=(',',':')).encode(),compresslevel=6,mtime=0)
            (args.out/name).write_bytes(blob);entries.append({'frame':n,'drawing':name,'bytes':len(blob),'diagnostics':data['diagnostics']})
            print(json.dumps({'video':args.video,'frame':n,'bytes':len(blob)}),flush=True)
        n+=1
        if wanted and n>max(wanted):break
    cap.release()
    indexpath=args.out/'index.json'
    old=json.loads(indexpath.read_text()).get('mapping',[]) if indexpath.exists() else []
    byframe={entry['frame']:entry for entry in old}
    byframe.update({entry['frame']:entry for entry in entries});entries=[byframe[k] for k in sorted(byframe)]
    manifest={'video':args.video,'fps':30,'mapping':entries,'elapsed_seconds':time.monotonic()-start,'status':'CONSTRUCTED_NOT_RENDERED_NOT_QA','method':'native contour geometry, no raster planes','source':'user supplied','rights':'reference-derived; not CC0'}
    (args.out/'index.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
