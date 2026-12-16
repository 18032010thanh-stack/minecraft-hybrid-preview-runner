"""Render a frame range of the full Bridge Test preview on the Actions runner."""
import sys
from pathlib import Path
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.ideas.original.preview_bridge_red import FPS,RedBridge

output,start,end=sys.argv[sys.argv.index("--")+1:]
output=Path(output)
output.mkdir(parents=True,exist_ok=True)
production=RedBridge(360,640,FPS)
for frame in range(int(start),int(end)):
    production.scene.frame_set(frame+1)
    production.update(frame/FPS)
    production.scene.render.filepath=str(output/f"{frame:05}.png")
    bpy.ops.render.render(write_still=True)
