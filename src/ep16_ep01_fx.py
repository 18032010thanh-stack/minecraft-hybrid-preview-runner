"""R08 uses EP01's actual brush code and measured style, not the R07 red stripe.
Origin: robot-seed-animation-farm commit 977616a38a01e57d0a6fff349aad7917e3c59589.
render.py blob f432a9ccc8a4149dd6a6164994e8e83928fb4fbf, actor() and injury().
All background, character, rock and weather geometry are native Blender renders.
This is the same original Skia soft-stroke/alpha compositor for the localized red
effect; adapt wrist and falling-drop origins to the moving hero, no source pixels.
"""
import math
import numpy as np
import skia
from PIL import Image
from render import paint,line_path,WHITE
from src.ep16 import S,LINE_WIDTH,evaluate_frame,ground,ease
def strength(f):
    t=f['time']
    return f['grip']*ease(25.1,31.0,t)*(1-ease(45.85,46.25,t))
def apply(im,f):
    strain=strength(f)
    if strain<=.01:return im
    p=f['points'];s=skia.Surface(im.width,im.height);c=s.getCanvas()
    c.drawImage(skia.Image.fromarray(np.asarray(im.convert('RGBA')),colorType=skia.ColorType.kRGBA_8888_ColorType),0,0)
    c.save();c.scale(im.width/1080,im.height/1920)
    # Exact EP01 original halo and red chain color, width and blur. Retain
    # the white arm core, adapt brush scale to EP16 camera zoom.
    for side in ('l','r'):
        chain=[p['wrist_'+side],p['elbow_'+side],p['shoulder_'+side]]
        c.drawPath(line_path(chain),paint((150,18,34),strain*.64,32*S,12*S))
    for side in ('l','r'):
        chain=[p['wrist_'+side],p['elbow_'+side],p['shoulder_'+side]]
        c.drawPath(line_path(chain),paint(WHITE,1.,LINE_WIDTH*S))
    for side in ('l','r'):
        wrist,elbow,shoulder=[p[k+'_'+side] for k in ('wrist','elbow','shoulder')]
        offset=(3 if side=='r' else -3)*S
        chain=[(wrist[0]+offset,wrist[1]+3*S),(elbow[0]+offset,elbow[1]),(shoulder[0]+offset,shoulder[1])]
        c.drawPath(line_path(chain),paint((153,22,38),strain,7*S))
        c.drawRoundRect(skia.Rect.MakeLTRB(wrist[0]-19*S,wrist[1]-10*S,wrist[0]+19*S,wrist[1]+10*S),3*S,3*S,paint((153,18,34),strain))
        for k in range(3):
            dx=(k-1)*11*S
            c.drawLine(wrist[0]+dx,wrist[1]+5*S,wrist[0]+dx-2*S,wrist[1]+(19+7*k)*S,paint((146,20,37),strain,3*S))
    # EP01 injury() age/color/opacity brush, translated to moving wrist
    # history and actual sloping ground instead of fixed x=900/bar y=842.
    for i in range(16):
        age=((f['play_time']*(.9+i*.015)+i*.317)%1)
        old=evaluate_frame(max(0,f['frame']-round(age*28)))
        if strength(old)<=.01:continue
        wx,wy=old['world']['wrist_'+('r' if i%2 else 'l')]
        wx+=math.sin(i*6.32)*7
        wy+=age*210
        gx,gy=f['project']((wx,ground(wx)))
        x,y=f['project']((wx,wy))
        if y<gy:
            c.drawLine(x,y,x-S,y+(6+8*age)*S,paint((143,19,36),strain*(.35+.4*age),3*S))
        elif y<gy+35*S:
            # Small slope-contact marks rather than a stationary pool.
            c.drawOval(skia.Rect.MakeXYWH(gx-7*S,gy,14*S,3*S),paint((133,17,31),strain*.86*(1-(y-gy)/(35*S))))
    c.restore()
    return Image.fromarray(s.makeImageSnapshot().toarray(colorType=skia.ColorType.kRGBA_8888_ColorType)).convert('RGB')
