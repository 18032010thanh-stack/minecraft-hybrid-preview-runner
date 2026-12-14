"""R03 episode adapter; original EP01 renderer, font and assets unchanged."""
from __future__ import annotations
import hashlib
from pathlib import Path
import skia
import render as original
from src import ep02 as episode
from render import paint,smooth,clamp,RED,TEXT_WHITE

class EpisodeRenderer(original.Renderer):
    def _input_hash(self):
        h=hashlib.sha256(super()._input_hash().encode())
        for p in (Path(__file__),Path(episode.__file__)):
            h.update(p.read_bytes())
        return h.hexdigest()
    def headers(self,c,frame):
        super().headers(c,frame)
        t=frame["time"];day=frame["day"]
        if .24<=t<47.65:
            label={1:"MUSCLE-UP",30:"WIDE GRIP",100:"L-SIT",365:"L-SIT"}[day]
            if day==365 and t>=episode.CONFIG["transition"]["start"]:label="ONE ARM"
            self.text(c,label,900,527,26,tracking=3,max_width=290,color=(212,75,85),glow=4)
    def injury(self,c,frame):
        # EP01-style red drip marks; no separated limbs and no increasing gore.
        if frame["day"]<100:return
        t=frame["time"]
        one=frame["day"]==365 and t>=episode.CONFIG["transition"]["start"]
        grips=(970.,) if one else (830.,970.)
        intensity=.68 if frame["day"]==100 else .82
        for i in range(10):
            age=(t*(.9+i*.015)+i*.317)%1
            x=grips[i%len(grips)]+((i*13)%11-5)
            y=842+age*710
            c.drawLine(x,y,x-1,y+6+5*age,paint((143,19,36),(.25+.3*age)*intensity,3))
        c.drawOval(skia.Rect.MakeXYWH(850,1571,100,10),paint((133,17,31),intensity*.65))
    def actor(self,c,a,t,opacity=1.):
        # Exact EP01 body and symbolic red grip painter. Red only on planted
        # arm for one-arm skill; free arm remains white, intact.
        if a.get("technique")=="one_arm":
            super().actor(c,{**a,"strain":0.},t,opacity)
            p=a["points"];w,e,sh=p["wrist_r"],p["elbow_r"],p["shoulder_r"];s=a.get("strain",0.)
            c.drawPath(original.line_path([w,e,sh]),paint((150,18,34),opacity*s*.65,7))
            c.drawRoundRect(skia.Rect.MakeLTRB(w[0]-19,w[1]-10,w[0]+19,w[1]+10),3,3,paint((153,18,34),opacity*s))
            for k in range(3):
                dx=(k-1)*11
                c.drawLine(w[0]+dx,w[1]+5,w[0]+dx-2,w[1]+19+7*k,paint((146,20,37),opacity*s,3))
        else:super().actor(c,a,t,opacity)
        if a.get("bar_front",0)>.01:
            x=a["points"]["pelvis"][0]
            c.save();c.clipRect(skia.Rect.MakeLTRB(x-28,822,x+28,834))
            self.asset(c,"bar",(33,822,1047,1564),tint=(79,79,79),alpha=a["bar_front"]*opacity)
            c.restore()
    def captions(self,c,frame):
        t=frame["time"]
        for start,end,who,label in episode.CONFIG["captions"]:
            if not start<=t<end:continue
            alpha=min(smooth(start,start+.08,t),1-smooth(end-.10,end,t))
            if end>=episode.DURATION-1e-6:alpha=smooth(start,start+.10,t)
            if who=="global":
                self.text(c,label,540,326 if t<3 else 535,34 if t<3 else 46,tracking=4,max_width=860,
                          red_words=["YOU?"],alpha=alpha,glow=7,reveal=clamp((t-start)/.24))
            else:
                x=episode.CENTRES[who]
                # Active muscle-up apex is above bar; captions below the full
                # suspended silhouette, and above seated Motivation.
                y=1325 if who=="motivation" else 1285
                self.text(c,label,x,y,32,tracking=3,max_width=316,
                          red_words=["TOMORROW.","LUCKY.","LEVEL.","STANDARD.","GIVEN."],alpha=alpha,
                          glow=6,reveal=clamp((t-start)/.20))

def main():
    original.Renderer=EpisodeRenderer
    original.evaluate=episode.evaluate
    original.N_FRAMES=episode.N_FRAMES
    original.main()
if __name__=="__main__":main()
