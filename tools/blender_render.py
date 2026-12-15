"""Blender-only native atlas renderer. One Blender process per requested shard."""
import bpy,sys,os,json,time,math,importlib,hashlib
from pathlib import Path
from argparse import ArgumentParser
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
from blend_runtime import setup,fill_scene

def main():
    p=ArgumentParser();p.add_argument('--episode',required=True);p.add_argument('--frames',required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--atlas',type=int,default=4)
    p.add_argument('--samples',type=int,default=4);p.add_argument('--save-scene',action='store_true')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);episode=a.episode.zfill(2);ep=importlib.import_module('stickman.ep'+episode)
    frames=[int(n) for n in a.frames.split(',')];a.out.mkdir(parents=True,exist_ok=True)
    s=setup(a.samples);s.frame_start=1;s.frame_end=round(ep.DURATION*30);s['episode']=episode;s['title']=ep.TITLE
    s['render_origin']='GitHub Actions Blender native geometry';s['native_width']=1080;s['native_height']=1920
    s['source_commit']=os.environ.get('GITHUB_SHA','UNKNOWN');s['run_id']=os.environ.get('GITHUB_RUN_ID','UNKNOWN')
    if a.save_scene:
        fill_scene([ep.frame(frames[0]/30)])
        # A frame-zero scene may have no visible titles yet. Preserve the font
        # anyway so later timeline titles work when opened on another machine.
        packed_font=bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',check_existing=True)
        packed_font.use_fake_user=True
        for name in ['art','rig','world',f'ep{episode}']:
            text=bpy.data.texts.new(f'source/stickman/{name}.py');text.write((ROOT/'stickman'/f'{name}.py').read_text())
        runtime=bpy.data.texts.new('source/blend_runtime.py');runtime.write((ROOT/'tools'/'blend_runtime.py').read_text())
        boot=bpy.data.texts.new('NATIVE_TIMELINE.py');boot.use_module=True
        boot.write("# Enable trusted scripts to use the native procedural timeline.\nimport bpy\nnamespace={}\nexec(bpy.data.texts['source/blend_runtime.py'].as_string(),namespace)\nnamespace['install_embedded']('"+episode+"')\n")
        guide=bpy.data.texts.new('EDITING_GUIDE.txt');guide.write('Complete procedural planar Blender scene. No reference pixels or textures.\nEnable trusted scripts and run NATIVE_TIMELINE.py to scrub the full 30fps animation.\nEdit source/stickman/ep'+episode+'.py for direction, poses and timing; rig.py contains exact contact IK.\nThe visible geometry is native mesh and text, editable in Blender. This is not a conventional 3D armature.\nThe external source folder is the canonical editable production source.\n')
        s.frame_current=frames[0]+1
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str((a.out/f'EP{episode}_EDITABLE.blend').resolve()),compress=True)
    records=[];started=time.monotonic();batch_metrics=[]
    for k in range(0,len(frames),a.atlas):
        batch=frames[k:k+a.atlas];start=time.monotonic();canvases=[ep.frame(n/30) for n in batch]
        geometry=fill_scene(canvases);built=time.monotonic()
        fname=f'atlas_{k:05d}.png';s.render.filepath=str((a.out/fname).resolve())
        bpy.ops.render.render(write_still=True);rendered=time.monotonic()
        for i,n in enumerate(batch):records.append({'frame':n,'atlas':fname,'box':[i%geometry['cols']*1080,i//geometry['cols']*1920,(i%geometry['cols']+1)*1080,(i//geometry['cols']+1)*1920]})
        batch_metrics.append({'frames':batch,'build_s':built-start,'render_s':rendered-built,**geometry})
        print('NATIVE_BATCH_DONE',episode,k+len(batch),len(frames),round(rendered-started,3),flush=True)
        (a.out/'atlas.json').write_text(json.dumps({'episode':episode,'engine':s.render.engine,'blender':bpy.app.version_string,'samples':a.samples,'width':1080,'height':1920,'fps':30,'frames':records,'batch_metrics':batch_metrics,'elapsed_s':rendered-started,'source_commit':os.environ.get('GITHUB_SHA'),'run_id':os.environ.get('GITHUB_RUN_ID')},indent=2))
    print('NATIVE_SHARD_COMPLETE',episode,len(frames),time.monotonic()-started,flush=True)
if __name__=='__main__':main()

