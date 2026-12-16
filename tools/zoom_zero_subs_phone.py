"""Build a short, readable push-in from the rendered full phone shot."""
import json
import subprocess
import sys
from pathlib import Path

work=Path(sys.argv[1])
x,y=json.loads((work/"phone_target.json").read_text(encoding="utf-8"))
source=work/"C_31.png"
# Ease the zoom in, then hold the close-up for the viewer to read.
ease="(1-cos(PI*min(on/21,1)))/2"
zoom=f"1+1.65*{ease}"
cx=f"(0.5+({x:.6f}-0.5)*{ease})*iw"
cy=f"(0.5+({y:.6f}-0.5)*{ease})*ih"
motion=(f"zoompan=z='{zoom}':x='{cx}-iw/zoom/2':y='{cy}-ih/zoom/2'"
        ":d=38:s=486x864:fps=24")
subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(source),"-vf",motion,
                "-c:v","libx264","-crf","17","-pix_fmt","yuv420p",
                "-movflags","+faststart",str(work/"C_PHONE_ZOOM_PREVIEW.mp4")],check=True)
subprocess.run(["ffmpeg","-loglevel","error","-y","-ss","1.15",
                "-i",str(work/"C_PHONE_ZOOM_PREVIEW.mp4"),"-frames:v","1",
                str(work/"C_31_ZOOM.png")],check=True)
(work/"phone_target.json").unlink()
