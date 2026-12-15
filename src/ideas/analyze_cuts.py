"""Numerical cut candidates, not visual inspection or fidelity approval."""
import cv2,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
UPLOAD=ROOT.parent/'upload'
SOURCES={8:'mrNZOCI0kIc',9:'pm-X3LmerF4',10:'YNmNtWJgPx8',11:'i5BoHOrms6Y'}
for video,tag in SOURCES.items():
    source=next(UPLOAD.glob('*'+tag+'*.mp4'))
    cap=cv2.VideoCapture(str(source))
    index=0; previous=None; results=[]; white=[]
    while True:
        ok,frame=cap.read()
        if not ok: break
        small=cv2.resize(frame,(108,192)).astype(np.int16)
        if previous is not None:
            delta=np.abs(small-previous).mean()/255
            if delta>.075: results.append({'frame':index,'time':round(index/30,6),'mean_rgb_difference':round(float(delta),4)})
        if index%30==0:
            white.append({'frame':index,'white_fraction':round(float(np.all(small>242,axis=2).mean()),4)})
        previous=small; index+=1
    cap.release()
    out=ROOT/'specs'/f'video{video:02d}'/'numeric_boundaries.json'
    out.write_text(json.dumps({'decoded_frames':index,'method':'frame RGB difference at 108x192; candidate only','candidates':results,'white_fraction_per_second':white},indent=2))
    print(json.dumps({'video':video,'frames':index,'cut_candidates':results}),flush=True)
