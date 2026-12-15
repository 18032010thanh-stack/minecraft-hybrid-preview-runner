"""Build representative native scenes without rendering any image.

Run with Blender --background --python this_file. Rendering remains exclusively
on GitHub; this catches branch/dependency errors before costly runner batches.
"""
import json,sys,time
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.standalone.production import build

CASES={5:[0,60,90,150,240,285,320,375,425,470,510,540,580,645,724],
       6:[0,27,100,115,150,180,225,242,275,320,365,402,430,470]}
r6='--r6' in sys.argv
if r6:CASES={5:[240,425,645],6:[180,402,0,300,450]}
report=[]
for video,frames in CASES.items():
    for frame in frames:
        start=time.monotonic()
        try:
            scene=build(video,frame/30,{'fps':30,'width':1080,'height':1920,'frame':frame})
            images=sorted({bpy.path.abspath(im.filepath)for im in bpy.data.images if im.filepath and im.users})
            missing=[p for p in images if not Path(p).is_file()]
            row={'video':video,'frame':frame,'status':'BUILT_NO_RENDER','seconds':round(time.monotonic()-start,3),'objects':len(scene.objects),'vertices':sum(len(o.data.vertices)for o in scene.objects if o.type=='MESH'),'missing_texture_assets':json.loads(scene.get('missing_texture_assets','[]')),'image_files':[str(Path(p).relative_to(ROOT))if Path(p).is_relative_to(ROOT)else p for p in images],'missing_external_dependencies':missing}
        except Exception as exc:
            row={'video':video,'frame':frame,'status':'BUILD_FAILED','error':repr(exc)}
        report.append(row);print(json.dumps(row),flush=True)
out=ROOT/'docs'/'r6_standalone_assets.json' if r6 else ROOT/'specs'/'video06'/'branch_build_validation.json'
out.write_text(json.dumps({'rendered':False,'blender':bpy.app.version_string,'cases':report,'required_image_files':sorted({p for r in report for p in r.get('image_files',[])}),'exceptions_note':'MISSING contains visual-identity gaps such as author painting/custom skin, not absent external files. Manual original pixel fallback note_block intentionally has no external dependency.'},indent=2))
if any(x['status']=='BUILD_FAILED'for x in report):raise RuntimeError('Native scene branch validation failed; see report')
