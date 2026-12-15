"""Measure visible Minecraft prop color cells into native model data.

User-supplied reference is decoded privately. Output contains editable 16-grid
model cells and observations, never source frames or Minecraft PNG textures.
No downloaded game asset is extracted. Hidden cells are explicitly uncertain.
"""
import argparse,hashlib,json,math
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import minimize
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
try:
    from .reference_decode import rgb_frames
except ImportError:
    from reference_decode import rgb_frames

def frame_at(path,n):
    return next(rgb for _,rgb in rgb_frames(path,start=n,stop=n+1))

def table(rgb):
    corners={
        'top':[(334,1046),(505,1129),(336,1213),(165,1129)],
        'left':[(165,1129),(336,1213),(335,1421),(165,1336)],
        'right':[(336,1213),(505,1129),(505,1338),(335,1421)]}
    output={}
    unit=np.array([[0,0],[16,0],[16,16],[0,16]],np.float32)
    for name,quad in corners.items():
        H=cv2.getPerspectiveTransform(unit,np.array(quad,np.float32));cells=[];confidence=[]
        for y in range(16):
            row=[];conf=[]
            for x in range(16):
                # Central samples avoid codec antialias at texel boundaries.
                pts=np.array([[[x+a,y+b] for a in np.linspace(.23,.77,5)] for b in np.linspace(.23,.77,5)],np.float32).reshape(-1,1,2)
                screen=cv2.perspectiveTransform(pts,H).reshape(-1,2)
                xs=np.rint(screen[:,0]).astype(int);ys=np.rint(screen[:,1]).astype(int)
                colors=rgb[ys,xs].astype(int)
                # Chain pixels are blue-gray; table pixels are brown or neutral gray.
                valid=~((colors[:,2]>colors[:,0]+3)&(colors[:,2]>colors[:,1]+1))
                if valid.sum()>=4:
                    row.append(np.median(colors[valid],axis=0).astype(int).tolist());conf.append(round(float(valid.mean()),2))
                else:row.append(None);conf.append(0)
            cells.append(row);confidence.append(conf)
        unresolved=[]
        for y in range(16):
            for x in range(16):
                if cells[y][x] is None:
                    candidates=[(15-x,y),(x,15-y),(15-x,15-y)]
                    replacement=next((cells[yy][xx] for xx,yy in candidates if cells[yy][xx] is not None),None)
                    if replacement is None:
                        yy,xx=min(((j,i) for j in range(16) for i in range(16) if cells[j][i] is not None),key=lambda p:(p[0]-y)**2+(p[1]-x)**2)
                        replacement=cells[yy][xx]
                    cells[y][x]=replacement;unresolved.append([x,y])
        output[name]={'screen_corners':quad,'cells':cells,'observed_sample_fraction':confidence,'inferred_hidden_cells':unresolved}
    return {'schema':'native-reference-block/1','name':'crafting_table','grid_size':16,'reference_video':11,'reference_frame':412,'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'source_color_decode':'FFmpeg explicit BT709 limited YUV to full RGB24','provenance':'REFERENCE_DERIVED_RECONSTRUCTION','license':'Not CC0 or MIT; user-provided reference reconstruction','method':'16x16 face grid inferred from manually inspected corners; visible texel center medians; chain occlusions excluded; hidden cells mirrored/nearest and recorded','light':'Source observed shading baked into cell colors','uncertainty':'Exact original source texture and 3D camera unavailable; hidden color cells are inferred and should remain occluded','faces':output,'status':'CONSTRUCTED_NATIVE_MODEL_NOT_RENDERED_NOT_QA'}

def fit_sprite(rgb,alpha_path,roi,name,guess):
    alpha=np.array(Image.open(alpha_path).convert('RGBA'))[:,:,3].astype(np.float32)/255
    x0,y0,x1,y1=roi;crop=rgb[y0:y1,x0:x1]
    if name=='chocolate_cake':mask=((crop[:,:,0].astype(int)>crop[:,:,1].astype(int)+7)&(crop[:,:,0].astype(int)>crop[:,:,2].astype(int)+12)&(crop.max(2)>20)).astype(np.uint8)
    else:mask=(((crop.max(2).astype(int)-crop.min(2).astype(int))>10)&(crop.max(2)>40)).astype(np.uint8)
    n,labels,stats,_=cv2.connectedComponentsWithStats(mask,8);mask=(labels==1+np.argmax(stats[1:,cv2.CC_STAT_AREA])).astype(np.uint8)
    contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);mask[:]=0;cv2.drawContours(mask,contours,-1,1,cv2.FILLED)
    # Fit native pixel sprite grid, not an arbitrary full-frame image patch.
    def matrix(p):
        cx,cy,sx,sy,angle=p;c,s=math.cos(angle),math.sin(angle)
        M=np.array([[sx*c,-sy*s,0],[sx*s,sy*c,0]],np.float32)
        M[:,2]=[cx-x0,cy-y0]-M[:,:2]@np.array([7.5,7.5]);return M
    def cost(p):
        if not (7<p[2]<18 and 7<p[3]<18):return 1e6
        pred=cv2.warpAffine(alpha,matrix(p),(x1-x0,y1-y0),flags=cv2.INTER_LINEAR)
        return float(np.abs(pred-mask).mean())
    result=minimize(cost,guess,method='Powell',options={'maxiter':160,'xtol':.005,'ftol':1e-6})
    M=matrix(result.x);M[:,2]+=[x0,y0]
    cells=[]
    for y in range(16):
        row=[]
        for x in range(16):
            if alpha[y,x]<.5:row.append(None);continue
            pts=np.array([[x+u,y+v,1] for u in (-.18,0,.18) for v in (-.18,0,.18)])@M.T
            xi=np.rint(pts[:,0]).astype(int);yi=np.rint(pts[:,1]).astype(int)
            row.append(np.median(rgb[yi,xi],axis=0).astype(int).tolist())
        cells.append(row)
    return {'schema':'native-reference-sprite/1','name':name,'grid_size':16,'cells':cells,'reference_affine_center_mapping':M.tolist(),'reference_video':11,'reference_frame':90,'source_decoded_sha256':hashlib.sha256(rgb.tobytes()).hexdigest(),'source_color_decode':'FFmpeg explicit BT709 limited YUV to full RGB24','provenance':'REFERENCE_DERIVED_RECONSTRUCTION','license':'Not CC0 or MIT; user-provided reconstructed colors with MIT Extended Foods topology candidate','source_topology':'https://github.com/thinkverse/extended-foods/tree/5919a04adf1cdcb8ba03ec3a6a76488a32c6d49c','alpha_match_cost':float(result.fun),'method':'Native 16x16 sprite cell grid fitted to observed silhouette, then central color measurements; render as extruded voxel-like item geometry','status':'CONSTRUCTED_NATIVE_MODEL_NOT_RENDERED_NOT_QA'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--sprites',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    data=table(frame_at(a.source,412));(a.out/'crafting_table_f412.json').write_text(json.dumps(data,separators=(',',':')));print(json.dumps({'model':'crafting_table','inferred_cells':{k:len(v['inferred_hidden_cells']) for k,v in data['faces'].items()}}))
    if a.sprites:
        rgb=frame_at(a.source,90);alpha=Path('/workspace/scratch/8314d0049dea/private/ideas_research/extended_foods/chocolate_cake.png')
        for name,roi,guess in [('chocolate_cake',(250,850,500,1100),(380,980,12.3,12.3,-.26)),('carrot_cake',(735,870,990,1110),(860,991,12.3,12.3,.35))]:
            data=fit_sprite(rgb,alpha,roi,name,guess);(a.out/(name+'_f90.json')).write_text(json.dumps(data,separators=(',',':')));print(json.dumps({'model':name,'cost':data['alpha_match_cost'],'affine':data['reference_affine_center_mapping']}))
if __name__=='__main__':main()
