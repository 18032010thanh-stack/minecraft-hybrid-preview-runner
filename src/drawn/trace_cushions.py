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
from src.common.reference_decode import rgb_frames,metadata
spec=importlib.util.spec_from_file_location('shared_foreground_trace',ROOT/'src'/'standalone'/'trace_foreground.py')
shared=importlib.util.module_from_spec(spec);spec.loader.exec_module(shared)


def roi(frame):
    if frame<10:return []
    if frame<53:return [(50,850,660,1200)]
    if frame<55:return [(100,650,750,1400)]
    if frame==55:return [(350,350,1080,1650)]
    if frame<67:return []
    if frame<134:return [(360,800,840,1340)]
    if frame<144:return []
    if frame<161:return [(0,750,1080,1430)]
    # This cut has no rider until frame173; horizontal cloud highlights must
    # never become drawing geometry.  These narrow windows follow the visible
    # seated pose, which advances one cushion on each two-frame hold.
    if frame<173:return []
    if frame<175:return [(935,820,1045,900)]
    if frame<177:return [(690,820,790,900)]
    if frame<179:return [(440,820,540,900)]
    if frame<181:return [(180,820,290,900)]
    if frame<183:return [(0,820,46,900)]
    if frame<187:return []
    if frame<214:return [(470,740,715,1245)]
    if frame<242:return [(380,680,780,1390)]
    if frame<255:return [(460,720,733,1270)]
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
    side=173<=f<183
    incoming=214<=f<223
    white_min=125 if side else 235 if incoming else 175 if distant else 225
    black_max=95 if side else 180 if incoming else 110 if distant else 45
    white=(np.minimum.reduce((r,g,b))>white_min)&(np.maximum.reduce((r,g,b))-np.minimum.reduce((r,g,b))<22)&(allowed>0)
    black=(np.maximum.reduce((r,g,b))<black_max)&(np.maximum.reduce((r,g,b))-np.minimum.reduce((r,g,b))<22)&(allowed>0)
    if side:
        # Gray drawing fill otherwise joins the pale neutral cloud behind the
        # head.  The inspected source head bounds disambiguate this tiny pose.
        centers={173:994,174:1002,175:740,176:748,177:488,178:496,179:242,180:250,181:-8,182:0}
        yy,xx=np.ogrid[:h,:w]
        head=((xx-centers[f])/28.)**2+((yy-850.)/25.)**2<=1
        white &= head
    blue=(b>180)&(b>r+50)&(b>g+25)&(g>70)&(g<195)&(allowed>0)
    if side:blue=(b>105)&(b>r+28)&(b>g+25)&(g>55)&(g<125)&(allowed>0)
    if incoming:blue=(b>170)&(b>r+25)&(b>g+12)&(g>100)&(g<230)&(allowed>0)
    orange=(r>215)&(g>85)&(g<190)&(b<145)&(allowed>0)
    if not (187<=f<214 or 242<=f<256):orange[:]=False
    if 187<=f<214 or 242<=f<255:blue[:]=False
    seeds=np.zeros((h,w),np.uint8);accepted=[]
    components,labels=shared.connected(white,8 if f<67 or 161<=f<242 else 80)
    for idx,stat,centroid in components:
        x,y,ww,hh,area=map(int,stat)
        if not ((.15 if f in (181,182) else .42)<ww/max(1,hh)<2.1 and .35<area/max(1,ww*hh)<.96):continue
        region=(labels==idx).astype(np.uint8)
        ring=(cv2.dilate(region,np.ones((7,7),np.uint8))>0)&(region==0)
        # Real line-art faces have a continuous black outline; white clouds and
        # sunlit stone in the Minecraft world do not. This rejects false faces.
        if np.count_nonzero(black&ring)<max(3,np.count_nonzero(ring)*(.035 if distant else .15)):continue
        seeds[labels==idx]=1;accepted.append([x,y,ww,hh,area])
    if incoming:
        local=np.zeros((h,w),np.uint8)
        for x,y,ww,hh,area in accepted:
            local[max(0,y-5):min(h,int(y+hh*1.73)),max(0,int(x-ww*.42)):min(w,int(x+ww*1.42))]=1
        black &= local.astype(bool)
        blue &= local.astype(bool)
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
    face_col=None if side else [255,255,255]
    ink_col=None if incoming else [0,0,0]
    masks=[('ink',solid,ink_col),('face',white&(solid>0),face_col),('blue',blue&(solid>0),None),('orange',orange&(solid>0),None)]
    # Preserve the shaded drawing head in the low shoreline shot.  Six gray
    # regions are editable contour geometry; no environment pixels are used.
    if side:
        face=white&(solid>0);gray=np.mean(rgb,axis=2)
        masks=[('ink',solid,[0,0,0]),('blue',blue&(solid>0),None)]
        for level in range(120,256,24):
            masks.append((f'face_shade_{level}',face&(gray>=level)&(gray<level+24),None))
    for name,mask,col in masks:
        if not np.any(mask):continue
        if col is None:
            samples=rgb[(black if name=='ink' else mask.astype(bool))]
            col=np.median(samples,axis=0).astype(int).tolist()
        vv,tt,ll=triangulate(mask)
        if tt:shapes.append({'name':name,'rgb':col,'vertices':vv,'triangles':tt,'loops':ll})
    return {'schema':'native-drawing-foreground/2','size':[w,h],'source_frame':f,'source_fps':fps,'shapes':shapes,'faces':accepted,'mask_pixels':int(solid.sum()),'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'raster_planes':False,'minecraft_background_included':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
    p.add_argument('--out',type=Path,default=ROOT/'src'/'drawn'/'data'/'video01')
    p.add_argument('--frames',default='0,72,94,120,194,208,225,250,264')
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    info=metadata(str(args.source));a,b=map(int,info['r_frame_rate'].split('/'));fps=a/b
    selected=list(range(269)) if args.frames=='all' else sorted(set(map(int,args.frames.split(','))))
    wanted=set(selected)
    report=[]
    for f,rgb in rgb_frames(args.source,start=selected[0],stop=selected[-1]+1):
        if f not in wanted:continue
        d=trace(rgb,f,fps)
        d['video_id']=1;d['source_kind']='drawn_foreground_only';d['exclusion_rois']=roi(f)
        d['color_decode']='FFmpeg explicit BT.709 limited YUV to full RGB'
        d['status']='ISOLATED_NATIVE_VECTOR_CANDIDATE_NOT_FINAL_QA'
        name=f'{f:06d}.json.gz';(args.out/name).write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),mtime=0))
        report.append({'frame':f,'faces':d['faces'],'mask_pixels':d['mask_pixels'],'shapes':len(d['shapes']),'drawing':name})
    old={}
    index_path=args.out/'index.json'
    if index_path.exists():
        old={v['frame']:v for v in json.loads(index_path.read_text()).get('frames',[])}
    old.update({v['frame']:v for v in report})
    index_path.write_text(json.dumps({'video':1,'fps':fps,'frames':[old[k] for k in sorted(old)],'minecraft_background_included':False},indent=2))
    print(json.dumps(report))

if __name__=='__main__':main()
