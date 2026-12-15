"""Isolate VIDEO01 drawing controls; never vectorize Minecraft imagery.

Uses the shared foreground reconstruction implementation, with shot-specific
exclusion windows and scale-dependent connected-component thresholds.  Pixels
are read privately for measurements; output consists of native polygon rings
and triangles only. Source footage is not published or used by Blender.
"""
import argparse
import gzip
import json
from pathlib import Path
import sys
import importlib.util
import hashlib

import cv2
import numpy as np
from shapely.geometry import Polygon
import mapbox_earcut

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('shared_foreground_trace',ROOT/'src'/'standalone'/'trace_foreground.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)


def roi(frame):
    if frame<10:return []
    if frame<67:return [(50,850,660,1200)]
    if frame<134:return [(360,800,840,1340)]
    if frame<161:return [(0,750,1080,1430)]
    if frame<187:return [(0,600,1080,1250)]
    if frame<214:return [(470,740,715,1245)]
    if frame<242:return [(380,680,780,1390)]
    if frame<256:return [(460,720,733,1270)]
    return [(80,780,630,1440),(500,800,760,1270)]


def triangulate(mask):
    contours,hierarchy=cv2.findContours(mask.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
    vertices=[];triangles=[];loops=[]
    if hierarchy is None:return vertices,triangles,loops
    hierarchy=hierarchy[0]
    for ci,contour in enumerate(contours):
        if hierarchy[ci][3]!=-1 or cv2.contourArea(contour)<.8:continue
        outer=cv2.approxPolyDP(contour,.4,True).reshape(-1,2)
        if len(outer)<3:continue
        holes=[];child=hierarchy[ci][2]
        while child!=-1:
            h=cv2.approxPolyDP(contours[child],.4,True).reshape(-1,2)
            if len(h)>=3:holes.append(h)
            child=hierarchy[child][0]
        geom=Polygon(outer,holes).buffer(.45,join_style=2,mitre_limit=2)
        polys=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
        for poly in polys:
            if poly.is_empty or poly.area<.1:continue
            rings=[np.asarray(poly.exterior.coords[:-1],np.float64)]+[np.asarray(r.coords[:-1],np.float64) for r in poly.interiors]
            xy=np.concatenate(rings);ends=np.cumsum([len(r) for r in rings],dtype=np.uint32)
            tri=mapbox_earcut.triangulate_float64(xy,ends).reshape(-1,3)
            offset=len(vertices);vertices.extend(np.round(xy,3).tolist());triangles.extend((tri+offset).tolist());loops.extend(np.round(r,3).tolist() for r in rings)
    return vertices,triangles,loops


def trace(rgb,f,fps):
    h,w=rgb.shape[:2];r,g,b=[rgb[:,:,i].astype(np.int16) for i in range(3)]
    allowed=np.zeros((h,w),np.uint8)
    for x0,y0,x1,y1 in roi(f):allowed[y0:y1,x0:x1]=1
    distant=134<=f<187 or 214<=f<223 or f==255
    white=(np.minimum.reduce((r,g,b))>(175 if distant else 225))&(np.maximum.reduce((r,g,b))-np.minimum.reduce((r,g,b))<22)&(allowed>0)
    black=(np.maximum.reduce((r,g,b))<(110 if distant else 45))&(np.maximum.reduce((r,g,b))-np.minimum.reduce((r,g,b))<22)&(allowed>0)
    blue=(b>180)&(b>r+50)&(b>g+25)&(g>70)&(g<195)&(allowed>0)
    orange=(r>215)&(g>85)&(g<190)&(b<145)&(allowed>0)
    if not (187<=f<214 or 242<=f<256):orange[:]=False
    if 187<=f<214 or 242<=f<256:blue[:]=False
    seeds=np.zeros((h,w),np.uint8);accepted=[]
    components,labels=shared.connected(white,8 if f<67 or 161<=f<242 else 80)
    for idx,stat,centroid in components:
        x,y,ww,hh,area=map(int,stat)
        if not (.42<ww/max(1,hh)<2.1 and .35<area/max(1,ww*hh)<.96):continue
        region=(labels==idx).astype(np.uint8)
        ring=(cv2.dilate(region,np.ones((7,7),np.uint8))>0)&(region==0)
        # Real line-art faces have a continuous black outline; white clouds and
        # sunlit stone in the Minecraft world do not. This rejects false faces.
        if np.count_nonzero(black&ring)<max(3,np.count_nonzero(ring)*(.035 if distant else .15)):continue
        seeds[labels==idx]=1;accepted.append([x,y,ww,hh,area])
    colors=blue|orange
    components,labels=shared.connected(colors,5)
    for idx,stat,centroid in components:
        if any(abs(centroid[0]-(a[0]+a[2]/2))<a[2]*.8 and a[1]+a[3]*.7<centroid[1]<a[1]+a[3]*2.2 for a in accepted):seeds[labels==idx]=1
    selection=seeds.copy();reach=cv2.dilate(seeds,np.ones((9,9),np.uint8))
    components,labels=shared.connected(black,4)
    for idx,stat,centroid in components:
        region=labels==idx
        if np.any(reach[region]):selection[region]=1
    contours,_=cv2.findContours(selection,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    solid=np.zeros_like(selection)
    for contour in contours:
        if cv2.contourArea(contour)>5:cv2.drawContours(solid,[contour],0,1,-1)
    solid=cv2.morphologyEx(solid,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    shapes=[]
    for name,mask,col in [('ink',solid,[0,0,0]),('face',white&(solid>0),[255,255,255]),('blue',blue&(solid>0),None),('orange',orange&(solid>0),None)]:
        if not np.any(mask):continue
        if col is None:col=np.median(rgb[mask.astype(bool)],axis=0).astype(int).tolist()
        vv,tt,ll=triangulate(mask)
        if tt:shapes.append({'name':name,'rgb':col,'vertices':vv,'triangles':tt,'loops':ll})
    return {'schema':'native-drawing-foreground/2','size':[w,h],'source_frame':f,'source_fps':fps,'shapes':shapes,'faces':accepted,'mask_pixels':int(solid.sum()),'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'raster_planes':False,'minecraft_background_included':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,default=ROOT/'src'/'drawn'/'data'/'video01')
    p.add_argument('--frames',default='0,72,94,120,194,208,225,250,264')
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    cap=cv2.VideoCapture(str(args.source));assert cap.isOpened()
    fps=cap.get(cv2.CAP_PROP_FPS)
    selected=list(range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))) if args.frames=='all' else list(map(int,args.frames.split(',')))
    report=[]
    for f in selected:
        cap.set(cv2.CAP_PROP_POS_FRAMES,f);ok,bgr=cap.read();assert ok,f
        d=trace(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB),f,fps)
        d['video_id']=1;d['source_kind']='drawn_foreground_only';d['exclusion_rois']=roi(f)
        d['status']='ISOLATED_NATIVE_VECTOR_CANDIDATE_NOT_FINAL_QA'
        name=f'{f:06d}.json.gz';(args.out/name).write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))
        report.append({'frame':f,'faces':d['faces'],'mask_pixels':d['mask_pixels'],'shapes':len(d['shapes']),'drawing':name})
    cap.release()
    (args.out/'index.json').write_text(json.dumps({'video':1,'fps':fps,'frames':report,'minecraft_background_included':False},indent=2))
    print(json.dumps(report))

if __name__=='__main__':main()
