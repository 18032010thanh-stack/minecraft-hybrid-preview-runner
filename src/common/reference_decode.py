"""Reference RGB decode that honors declared BT.709 limited-range YUV.

OpenCV VideoCapture converted these supplied BT.709 sources using BT.601,
which visibly shifted saturated orange/green. Frames are analysis inputs only;
Blender receives geometry, never a source raster plane.
"""
import json,subprocess
from functools import lru_cache
import numpy as np

RGB601_TO_RGB709=np.array([[1.0864,-.072349,-.014051],[.096546,.845052,.058402],[-.014106,-.027694,1.0418]])

def migrate_palette_601_to709(rgb):
    a=np.asarray(rgb,float)
    return np.clip(np.rint(a@RGB601_TO_RGB709.T),0,255).astype(np.uint8).tolist()

@lru_cache(maxsize=32)
def metadata(path):
    d=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,color_space,color_range,r_frame_rate','-of','json',str(path)]))['streams'][0]
    if d.get('color_space')!='bt709' or d.get('color_range')!='tv':
        raise ValueError('Decode policy requires inspected source color metadata; got '+str(d))
    return d

def rgb_frames(path,start=0,stop=None,threads=1):
    m=metadata(path);w,h=m['width'],m['height'];a,b=map(int,m['r_frame_rate'].split('/'));fps=a/b
    cmd=['ffmpeg','-v','error','-threads',str(threads)]
    if start:cmd+=['-ss',f'{start/fps:.12f}']
    cmd+=['-i',str(path),'-an','-sn','-dn','-vf','scale=in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=pc','-threads',str(threads),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    nbytes=w*h*3;index=start
    try:
        while stop is None or index<stop:
            raw=p.stdout.read(nbytes)
            if not raw:break
            if len(raw)!=nbytes:raise ValueError(f'Partial decoded frame {index}: {len(raw)}/{nbytes}')
            yield index,np.frombuffer(raw,np.uint8).reshape(h,w,3)
            index+=1
    finally:
        p.stdout.close()
        if p.poll() is None:p.terminate()
        p.wait(timeout=30)

if __name__=='__main__':
    print(migrate_palette_601_to709([[74,240,53],[245,152,77]]))
