"""Small actual-render probe used exclusively by GitHub Actions."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from render import Production,SHOTS
out=Path('qa_samples');out.mkdir(exist_ok=True)
for shot,frame in [('intro',21),('cake',105),('glass',285),('tag',363),('flail',420),('milk',510),('fort',615),('trim',660),('wolf',750),('carrot',840),('outro',985)]:
 p=Production(shot);p.update(frame);p.scene.render.filepath=str(out/f'{shot}_{frame:04d}.png')
 import bpy
 bpy.ops.render.render(write_still=True)
 print('QA_SAMPLE',shot,frame,flush=True)
