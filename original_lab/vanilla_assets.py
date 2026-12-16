"""Extract just the official texture subset on the runner; never publish raw assets."""
import os,zipfile,hashlib,sys
from pathlib import Path
jar=Path(sys.argv[1]); dest=Path(sys.argv[2]); expected='4c2bf9e253762186ec9d85a4583ace96caa2a82e'
assert hashlib.sha1(jar.read_bytes()).hexdigest()==expected,'Vanilla client hash mismatch'
files=['item/egg.png','item/carrot.png','item/bow.png','item/arrow.png','item/iron_sword.png','item/diamond_sword.png','block/crafting_table_top.png','block/crafting_table_front.png','block/crafting_table_side.png','block/oak_planks.png','block/heavy_core.png','block/cake_side.png','block/cake_top.png','block/glass.png','item/netherite_sword.png','item/bow_pulling_0.png','item/bow_pulling_1.png','item/bow_pulling_2.png','gui/sprites/hud/hotbar.png','gui/sprites/hud/heart/full.png','gui/sprites/hud/food_full.png']
with zipfile.ZipFile(jar) as z:
 for f in files:
  p=dest/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read('assets/minecraft/textures/'+f))

 for f in ['gui/sprites/hud/locator_bar_background.png']:
  name='assets/minecraft/textures/'+f
  if name in z.namelist():
   p=dest/f;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
