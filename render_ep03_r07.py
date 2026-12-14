"""R07 environment overlay only. Reuses approved R06 Blender and compositor.
Pose, sprite, rope geometry, camera scale, UI, timing and audio unmodified.
A constant 48px screen-space elevation moves the complete ground/actor scene.
"""
import math
import skia
import render_ep03 as locked
from render import paint,rgba,smooth
from rooftop_ep03_r07 import rooftop,line
R06=locked.Episode03
GROUND=1460.
class Episode07(R06):
    def background(self,winter):
        return rooftop(self,winter)
    def winter_surface(self,c,t):
        # Preserve source-time winter progression and ground contact; add
        # cool packed snow, subtle warm light spill, and sparse background
        # snow below the UI. Front snow remains exactly the R06 weather.
        q=smooth(38.,40.,t);top=round(72+83*q)
        p=skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([(0,1570),(0,1640)],
            [rgba((top,top+4,top+11)),rgba((35,42,52)),rgba((27,31,37))],[0,.39,1]))
        c.drawRect(skia.Rect.MakeLTRB(0,1570,1080,1640),p)
        for x in (108,972):
            self.radial(c,x,1570,126,(173,133,81),.17)
        line(c,[(0,1624),(1080,1624)],(121,130,140),1.3,.16)
        for i in range(64):
            u=(i*.61803398875+.31)%1;v=(i*.41421356237+.16)%1
            y=820+(v*734+(14+18*(i*.719%1))*(t-36.7))%734
            x=(u*1080+5*math.sin(t*.7+i*.91)+7*(t-36.7))%1080
            light=max(0.,1-abs(x-(106 if x<540 else 974))/160)
            c.drawCircle(x,y,.65+1.15*((i*.397)%1),paint((181,193,211),.19+.30*light))
def main():
    locked.SCENE_GROUND=GROUND;locked.Episode03=Episode07
    locked.main()
if __name__=="__main__":main()
