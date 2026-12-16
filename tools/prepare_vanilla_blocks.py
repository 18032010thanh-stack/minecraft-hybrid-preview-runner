"""Prepare the reference branch vanilla textures in runner-temporary storage."""
import os, pathlib, zipfile, io
from PIL import Image, ImageChops
root=pathlib.Path(os.environ["RUNNER_TEMP"])
dest=root/"vanilla-blocks"
dest.mkdir(exist_ok=True)
names="cobblestone dirt grass_block_side grass_block_side_overlay grass_block_top oak_log oak_log_top stone_bricks sand water_still oak_leaves".split()
with zipfile.ZipFile(root/"client.jar") as z:
    for name in names:
        (dest/(name+".png")).write_bytes(z.read("assets/minecraft/textures/block/"+name+".png"))
def read(name): return Image.open(dest/(name+".png")).convert("RGBA")
overlay=read("grass_block_side_overlay")
tinted=ImageChops.multiply(overlay.convert("RGB"), Image.new("RGB",overlay.size,(145,189,89))).convert("RGBA")
tinted.putalpha(overlay.getchannel("A"))
Image.alpha_composite(read("grass_block_side"),tinted).save(dest/"grass_block_side_composited.png")
water=read("water_still")
water.crop((0,0,water.width,water.width)).save(dest/"water_still_frame.png")
leaves=read("oak_leaves")
base=Image.new("RGBA",leaves.size,(45,45,45,255))
Image.alpha_composite(base,leaves).save(dest/"oak_leaves_opaque.png")
