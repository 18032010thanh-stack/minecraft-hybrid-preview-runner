"""Recover only hand-drawn foreground regions as editable polygons.

This tool does not include any photographed or Minecraft background pixels. It
uses palette/connected-component selection, then writes closed vector contours.
The renderer never loads an original frame or a raster plate.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys

import cv2
import numpy as np
import mapbox_earcut
from shapely.geometry import Polygon


SOURCES = {
    5: 'YTSave.to_Shorts_Media_ViL06kxKAc4_More-like-cobblestone-pickaxe_001_1080p.mp4',
    6: 'YTSave.to_Shorts_Media_Y85K_v2bCq4_Minecraft-trees-be-like_001_1080p.mp4',
    7: 'YTSave.to_Shorts_Media_4PXVQ8pWIbw_The-coolest-Minecraft-server-ever_001_1080p.mp4',
}


def rois(video, time):
    # Broad exclusion windows drawn from inspected source shots. They separate
    # the author drawing layer from native Minecraft objects/windows/UI.
    if video == 5:
        if 2.333 <= time < 3.9 or 9.166 <= time < 10.166:
            return []
        if time < 1.8:
            return [(80, 470, 690, 1390)]
        if time < 2.333 or 10.166<=time<11.5:
            return [(0, 550, 1080, 1590)]
        if time < 7.233 or 16.5 <= time < 17.766:
            return [(135, 600, 400, 1245), (635, 610, 920, 1255)]
        if 7.233 <= time < 9.166 or 11.5 <= time < 13.6 or 15.266<=time<16.5 or 17.766<=time<18.566:
            return [(0, 470, 620, 1350), (570, 530, 1080, 1920)]
        if 13.6 <= time < 15.266 or 18.566 <= time < 20.1:
            return [(0, 0, 610, 1760), (570, 410, 1080, 1380)]
        return [(0, 400, 450, 1710), (385, 380, 800, 1420)]
    if video == 6:
        if time < .666 or time >= 15.2:
            return []
        for end,rect in [(2.3,(320,610,760,1170)),(3.633,(610,720,825,1100)),(4.066,(435,560,820,1375)),
                         (5.6,(565,580,1080,1600)),(6.966,(525,570,620,720)),(8.3,(70,420,690,1380)),
                         (10.133,(245,720,530,1275)),(11.466,(600,720,900,1310)),(12.933,(230,800,640,1210)),
                         (13.9,(450,400,770,840)),(15.2,(420,720,680,1310))]:
            if time<end:return [rect]
    if video==7:
        for end,rects in [
          (1.6,[(0,350,850,1660)]),(2.833333,[(100,350,1000,1800)]),
          (6.783333,[(620,570,1060,1370)]),(7.883333,[(250,420,540,810)]),
          (8.733333,[(850,880,1080,1450)]),(9.783333,[(780,460,1080,920)]),
          (15.55,[]),(16.75,[(590,440,800,700)]),(18.6,[(150,750,670,1470)]),
          (22.133333,[(300,630,1020,1520)]),(23.166667,[]),
          (25.75,[(0,620,700,1510)]),(29.1,[(480,600,1040,1490)]),(33,[])]:
            if time<end:return rects
    return []


def connected(mask, minimum=100):
    count, labels, stats, centroids = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    return [(idx, stats[idx], centroids[idx]) for idx in range(1, count) if stats[idx, 4] >= minimum], labels


def trace(rgb, video, frame, fps, background=None):
    h, w = rgb.shape[:2]
    rr, gg, bb = [rgb[:, :, n].astype(np.int16) for n in range(3)]
    allowed = np.zeros((h, w), np.uint8)
    for x0, y0, x1, y1 in rois(video, frame / fps):
        allowed[y0:y1, x0:x1] = 1
    white_min=247 if video==7 and (2.833333<=frame/fps<6.783333 or frame/fps>=16.75) else 220
    white = (rr > white_min) & (gg > white_min) & (bb > white_min) & ((np.maximum.reduce((rr, gg, bb))-np.minimum.reduce((rr, gg, bb))) < 25) & allowed.astype(bool)
    black = (np.maximum.reduce((rr, gg, bb)) < 11) & ((np.maximum.reduce((rr, gg, bb))-np.minimum.reduce((rr, gg, bb))) < 9) & allowed.astype(bool)
    orange = (rr > 225) & (gg > 90) & (gg < 190) & (bb > 30) & (bb < 140) & allowed.astype(bool)
    blue = (rr < 115) & (gg > 85) & (gg < 185) & (bb > 210) & allowed.astype(bool)
    # Large, approximately round white regions are the visible white faces.
    seeds = np.zeros((h,w), np.uint8)
    face_components, face_labels = connected(white, 200 if video==7 else 450 if video == 6 else 1200)
    accepted_faces = []
    for idx, stat, centroid in face_components:
        x,y,ww,hh,area = map(int, stat)
        clipped=(x<=1 or x+ww>=w-1)
        if ((.48 < ww/max(1,hh) < 2.1) or (clipped and .18<ww/max(1,hh)<3)) and .30 < area/max(1,ww*hh) < .97:
            seeds[face_labels == idx] = 1
            # White enclosed inside a black mouth is a disconnected component.
            # Recover it inside the convex face boundary while retaining the
            # transparent spaces between the body's limbs.
            pts=cv2.findNonZero((face_labels==idx).astype(np.uint8))
            hull=cv2.convexHull(pts);face_hull=np.zeros((h,w),np.uint8)
            cv2.fillConvexPoly(face_hull,hull,1)
            seeds[(face_hull>0)&white]=1
            accepted_faces.append([x,y,ww,hh,area])
    if video==7:
        # The later sticker poses have a continuous thick white external stroke.
        # Keep the matching stroke component as editable white regions too.
        for idx,stat,centroid in face_components:
            x,y,ww,hh,area=map(int,stat)
            if area>700 and any(x<f[0] and y<f[1] and x+ww>f[0]+f[2] and y+hh>f[1]+f[3] for f in accepted_faces):
                seeds[face_labels==idx]=1
    colors = orange | blue
    color_components, color_labels = connected(colors, 100 if video == 6 else 350)
    for idx, stat, centroid in color_components:
        x_fraction=.95 if video==7 else .35
        if any(abs(centroid[0]-(f[0]+f[2]/2)) < f[2] * x_fraction and f[1]+f[3]*.7 < centroid[1] < f[1]+f[3]*2.3 for f in accepted_faces):
            seeds[color_labels == idx] = 1
    # A continuous black silhouette surrounds the face and connects limbs. Keep
    # only that stroke component, not arbitrary black terrain pixels.
    seed_reach = cv2.dilate(seeds, np.ones((11,11),np.uint8))
    if video==5 and frame/fps>=22.8:
        seed_reach[1060:1280,525:765]=1
    black_components, black_labels = connected(black, 20)
    selection = seeds.copy()
    for idx, stat, centroid in black_components:
        region = black_labels == idx
        if np.any(seed_reach[region]):
            selection[region] = 1
    # Keep negative space between limbs. An external-contour fill would falsely
    # bridge legs whenever a source background edge touches the silhouette.
    solid = cv2.morphologyEx(selection, cv2.MORPH_CLOSE, np.ones((3,3),np.uint8))
    # Palette region shapes. A neutral very dark shape uses true author ink;
    # the remaining palette regions use their source median colors.
    shapes=[]
    masks=[('ink', solid, [0,0,0]), ('face', white & (solid > 0), [255,255,255]), ('orange', orange & (solid > 0), None), ('blue', blue & (solid > 0), None)]
    t=frame/fps
    if video==5 and (2.333<=t<3.9 or 9.166<=t<10.166):
        pureblack=np.max(rgb,axis=2)<25
        components,lab=connected(pureblack,5000)
        arm=np.zeros((h,w),np.uint8)
        for idx,stat,cent in components:
            x,y,ww,hh,area=stat
            if hh>60 and (x<8 or y<8):arm[lab==idx]=1
        masks.append(('UI_drawn_hand',arm,[0,0,0]))
    if video==5 and t>=22.8 and background is not None:
        # Neutral cartoon cobblestone regions are isolated from the stationary
        # colored room by difference against a pre-gag background. This does not
        # vectorize native Minecraft background texture.
        diff=np.max(np.abs(rgb.astype(np.int16)-background.astype(np.int16)),axis=2)
        mean=np.mean(rgb,axis=2);chroma=np.max(rgb,axis=2)-np.min(rgb,axis=2)
        gray=(chroma<14)&(mean>17)&(mean<205)&(diff>15)
        gray[:,:340]=False;gray[1400:]=False;gray[1120:,790:]=False
        comp,lab=connected(gray,80)
        stone=np.zeros((h,w),np.uint8)
        for idx,stat,cent in comp:
            x,y,ww,hh,area=stat
            if area>160 and ww>7 and hh>7:stone[lab==idx]=1
        stone=cv2.morphologyEx(stone,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
        # Preserve the source's drawn multitone stones as 18 editable gray
        # palette regions. None of these regions contains a raster texture.
        levels=np.clip(np.round(mean/12)*12,0,255).astype(np.uint8)
        for shade in range(12,217,12):
            mask=(stone>0)&(levels==shade)
            if np.any(mask):masks.append((f'drawn_cobble_{shade}',mask,[shade]*3))
    for name, mask, color in masks:
        if not np.any(mask):
            continue
        if color is None:
            color = np.median(rgb[mask.astype(bool)],axis=0).astype(int).tolist()
        cs, hierarchy = cv2.findContours(mask.astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE)
        loops=[];vertices=[];triangles=[]
        if hierarchy is None:continue
        hierarchy=hierarchy[0]
        for ci,contour in enumerate(cs):
            if hierarchy[ci][3] != -1:continue
            if abs(cv2.contourArea(contour)) < 1.5:
                continue
            points = cv2.approxPolyDP(contour,.55,True).reshape(-1,2)
            if len(points)<3:continue
            holes=[];child=hierarchy[ci][2]
            while child!=-1:
                hh=cv2.approxPolyDP(cs[child],.55,True).reshape(-1,2)
                if len(hh)>=3:holes.append(hh)
                child=hierarchy[child][0]
            geom=Polygon(points,holes).buffer(.55,join_style=2,mitre_limit=2)
            polygons=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
            for poly in polygons:
                if poly.is_empty or poly.area<.1:continue
                rings=[np.asarray(poly.exterior.coords[:-1],np.float64)]
                rings.extend(np.asarray(r.coords[:-1],np.float64) for r in poly.interiors)
                xy=np.concatenate(rings);ends=np.cumsum([len(r) for r in rings],dtype=np.uint32)
                tri=mapbox_earcut.triangulate_float64(xy,ends).reshape(-1,3)
                offset=len(vertices);vertices.extend(np.round(xy,3).tolist())
                triangles.extend((tri+offset).tolist());loops.extend(np.round(r,3).tolist() for r in rings)
        if triangles:
            shapes.append({'name':name,'rgb':color,'loops':loops,'vertices':vertices,'triangles':triangles})
    return {'schema':'native-drawing-foreground/2','size':[w,h], 'source_frame':frame,'source_fps':fps,
            'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'shapes':shapes,
            'faces':accepted_faces,'mask_pixels':int(solid.sum()), 'status':'NATIVE_CONTOURS_NOT_VISUALLY_QA',
            'raster_planes':False,'minecraft_background_included':False}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--video',type=int,required=True)
    ap.add_argument('--source',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--frames',default='150')
    args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    cap=cv2.VideoCapture(str(args.source))
    assert cap.isOpened()
    fps=cap.get(cv2.CAP_PROP_FPS)
    background=None
    if args.video==5:
        cap.set(cv2.CAP_PROP_POS_FRAMES,660);ok,bg=cap.read()
        if ok:background=cv2.cvtColor(bg,cv2.COLOR_BGR2RGB)
        cap.set(cv2.CAP_PROP_POS_FRAMES,0)
    frames=list(map(int,args.frames.split(','))) if args.frames!='all' else range(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
    report=[]
    last=-1
    for frame in frames:
        if frame != last+1:
            cap.set(cv2.CAP_PROP_POS_FRAMES,frame)
        ok,bgr=cap.read()
        assert ok,frame
        data=trace(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB),args.video,frame,fps,background)
        out=args.out/f'{frame:06d}.json.gz'
        out.write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
        report.append({'frame':frame,'faces':len(data['faces']),'mask_pixels':data['mask_pixels'],'shapes':len(data['shapes']),'bytes':out.stat().st_size})
        last=frame
    (args.out/'index.json').write_text(json.dumps({'fps':fps,'frames':report,'status':'NOT_RENDERED_NOT_QA'},indent=2))
    print(json.dumps(report))


if __name__=='__main__':
    main()
