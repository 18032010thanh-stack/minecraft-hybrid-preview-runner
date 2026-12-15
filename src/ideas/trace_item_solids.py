"""Partition VIDEO11 flat Minecraft item layers before native solid extrusion.

Raw source images stay private and are never copied into renderer assets. This
preprocessor is for cakes, a pixel sword, bow, and arrow only, never MC worlds.
"""
import argparse,hashlib,json,sys,time
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from vectorize_drawings import trace_frame
from src.common.vector_codec import write
from src.ideas.reference_decode import rgb_frames

KEY=np.array([255,0,255],np.uint8)

def _component_mask(mask,fill=False,min_area=10,largest=False,dilate=0):
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask.astype(np.uint8),8)
    chosen=[i for i in range(1,n) if stats[i,cv2.CC_STAT_AREA]>=min_area]
    if largest and chosen:chosen=[max(chosen,key=lambda i:stats[i,cv2.CC_STAT_AREA])]
    result=np.isin(labels,chosen).astype(np.uint8)
    if fill:
        contours,_=cv2.findContours(result,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);result[:]=0;cv2.drawContours(result,contours,-1,1,cv2.FILLED)
    if dilate:result=cv2.dilate(result,np.ones((dilate*2+1,dilate*2+1),np.uint8))
    return result

def _item(rgb,roi,mode):
    x0,y0,x1,y1=roi;a=rgb[y0:y1,x0:x1].astype(int);hi,lo=a.max(2),a.min(2)
    if mode=='chocolate':candidate=(a[:,:,0]>a[:,:,1]+2)&(a[:,:,0]>a[:,:,2]+4)&(hi>8)&(a[:,:,0]<150)
    elif mode=='intro_chocolate':candidate=(a[:,:,0]>a[:,:,1]+2)&(a[:,:,0]>a[:,:,2]+4)&(hi>8)&(a[:,:,0]<105)
    elif mode=='carrot':candidate=(hi-lo>9)&(hi>40)
    elif mode=='sword':candidate=(hi-lo>4)&(hi>20)
    else:raise ValueError(mode)
    small=_component_mask(candidate,fill=True,min_area=10,largest=True,dilate=1)
    mask=np.zeros(rgb.shape[:2],np.uint8);mask[y0:y1,x0:x1]=small
    return mask

def partition(rgb,frame):
    h,w=rgb.shape[:2];items=[]
    if frame<71:
        mask=_item(rgb,(0,0,w,1650),'intro_chocolate')
        if mask.sum()>30:items.append(('chocolate_cake',mask,.10))
    elif frame<225:
        rois=[('chocolate_cake',(250,850,510,1110),'chocolate'),('carrot_cake',(735,870,990,1120),'carrot')] if frame<110 else [('chocolate_cake',(0,830,245,1095),'chocolate'),('carrot_cake',(150,830,475,1095),'carrot')]
        for name,roi,mode in rois:
            mask=_item(rgb,roi,mode)
            if mask.sum()>30:items.append((name,mask,.12 if frame<110 else .06))
    elif 645<=frame<677:
        mask=_item(rgb,(65,650,560,1510),'sword');items.append(('emerald_trimmed_sword',mask,.33))
    elif 677<=frame<771:
        a=rgb.astype(int);hi,lo=a.max(2),a.min(2)
        brown=(a[:,:,0]>a[:,:,1]+5)&(a[:,:,1]>a[:,:,2]+7)&(a[:,:,0]>30)&(a[:,:,0]<235)
        restricted=np.zeros((h,w),np.uint8);restricted[800:1360,400:870]=1;seed=_component_mask(brown&restricted, min_area=12)
        ys,xs=np.where(seed)
        if len(xs):
            x0,x1=max(0,int(xs.min())-15),min(w,int(xs.max())+16);y0,y1=max(0,int(ys.min())-15),min(h,int(ys.max())+16)
            box=np.zeros((h,w),bool);box[y0:y1,x0:x1]=True
            orange=(a[:,:,0]>232)&(a[:,:,1]>90)&(a[:,:,1]<195)&(a[:,:,2]<130)
            candidate=box&(hi>30)&(lo<238)&~orange
            mask=_component_mask(candidate,min_area=18,dilate=1);items.append(('bow',mask,.13))
        # A flying/fetched arrow is separately identified by its brown shaft at left.
        restricted[:]=0;restricted[800:1490,:400]=1;seed=_component_mask(brown&restricted,min_area=8)
        n,labels,stats,_=cv2.connectedComponentsWithStats(seed,8)
        for k in range(1,n):
            x,y,bw,bh,area=stats[k]
            if area<20:continue
            points=np.column_stack(np.where(labels==k)[::-1]).astype(np.float32)
            rect=cv2.minAreaRect(points);(cx,cy),(rw,rh),angle=rect
            if max(rw,rh)<25:continue
            padded=((cx,cy),(rw+22,rh+14),angle);poly=cv2.boxPoints(padded).astype(np.int32)
            box=np.zeros((h,w),np.uint8);cv2.fillPoly(box,[poly],1)
            # Avoid dog black/gray outline; keep item wood, gray shaft and feather edges.
            gray=(hi-lo<15)&(lo>135)&(hi<248)
            mask=_component_mask((brown|gray)&(box>0),min_area=5,dilate=1)
            if mask.sum()>30:items.append((f'arrow_{k}',mask,.07))
    else:raise ValueError(f'Frame {frame} is not classified as flat Minecraft item scene')
    return items

def geometry(rgb,mask,frame,name,solid):
    ys,xs=np.where(mask)
    if solid and len(xs):
        x0,y0,x1,y1=max(0,int(xs.min())-1),max(0,int(ys.min())-1),min(rgb.shape[1],int(xs.max())+2),min(rgb.shape[0],int(ys.max())+2)
    else:x0,y0,x1,y1=0,0,rgb.shape[1],rgb.shape[0]
    working=rgb[y0:y1,x0:x1].copy();working[mask[y0:y1,x0:x1]==0]=KEY
    data=trace_frame(working,colors=256,epsilon=.35);data['shapes']=[s for s in data['shapes'] if s['rgb']!=KEY.tolist()]
    for shape in data['shapes']:
        shape['vertices']=[[x+x0,y+y0] for x,y in shape['vertices']]
        shape['loops']=[[[x+x0,y+y0] for x,y in loop] for loop in shape['loops']]
    data['size']=[rgb.shape[1],rgb.shape[0]]
    data['source_sampling_roi']=[x0,y0,x1,y1]
    data.update({'source_frame':frame,'source_fps':30,'video_id':11,'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'provenance':'REFERENCE_DERIVED_RECONSTRUCTION','native_prop_kind':'MINECRAFT_PIXEL_ITEM' if solid else None,'item_name':name})
    data['settings']['reconstruction_version']=5;data['settings']['source_color_decode']='FFmpeg explicit BT709 limited YUV to full RGB24'
    data['layer_policy']={'environment_excluded':False,'white_stage':frame>=71,'type':'native_pixel_item' if solid else 'isolated_native_drawing','outside_background_rgb':[255,255,255],'no_source_raster_plane':True,'pixel_item_depth_assumed':bool(solid)}
    return data

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--frames',required=True);a=p.parse_args();wanted=set()
    for part in a.frames.split(','):
        if ':' in part:
            start,end=map(int,part.split(':'));wanted.update(range(start,end))
        else:wanted.add(int(part))
    a.out.mkdir(parents=True,exist_ok=True)
    for frame,rgb in rgb_frames(a.source,min(wanted),max(wanted)+1):
        if frame not in wanted:continue
        begin=time.monotonic();items=partition(rgb,frame);union=np.zeros(rgb.shape[:2],np.uint8);descriptors=[]
        for name,mask,depth in items:
            union|=mask;data=geometry(rgb,mask,frame,name,True);path=a.out/f'{frame:06d}.{name}.vmesh';write(path,data);ys,xs=np.where(mask)
            descriptors.append({'name':name,'file':path.name,'depth_world':depth,'mask_pixels':int(mask.sum()),'bbox':[int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1] if len(xs) else None,'geometry':'native closed pixel-color solids','source_depth':'ASSUMED_NATIVE_ITEM_THICKNESS'})
        drawing=geometry(rgb,1-union,frame,'drawing',False);write(a.out/f'{frame:06d}.vmesh',drawing)
        doc={'video':11,'frame':frame,'items':descriptors,'drawn':f'{frame:06d}.vmesh','provenance':'REFERENCE_DERIVED_RECONSTRUCTION','mask_status':'CANARY_QA_PENDING','native_world_policy':'This extraction is forbidden for blocks/terrain/line-art props; only observed flat Minecraft pixel items','elapsed_seconds':time.monotonic()-begin}
        (a.out/f'{frame:06d}.items.json').write_text(json.dumps(doc,indent=2));print(json.dumps({'frame':frame,'items':[(x['name'],x['mask_pixels'],x['bbox']) for x in descriptors],'seconds':doc['elapsed_seconds']}),flush=True)
if __name__=='__main__':main()
