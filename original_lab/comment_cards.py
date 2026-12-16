"""Original audience-card designs; sizing informed by reference measurement, no real usernames/avatars."""
from src.ideas import native as N
import math, bpy
INK=(20,22,25); GRAY=(104,106,108)
CARDS={
 ('Cake flavors','Two kinds of cake'):('crumbcraft','More cake flavors?',0),
 ('Egg versus glass','Can an egg break a window?'):('pebble_wisp','Would a thrown egg break glass?',1),
 ('Named animals','Find a named companion'):('maple_marker','Show named pets on the locator bar.',2),
 ('Chain flail','Heavy core + chain'):('forge_moth','Heavy core plus chain: a flail?',3),
 ('Milk armor?','A strange material'):('bucket_moon','What about milk armor?',4),
 ('Chocolate milk armor?','One more idea'):('cocoa_cub','Then how about chocolate milk armor?',5),
 ('Chocolate milk armor?','Really?'):('copper_cricket','Chocolate milk armor too, please.',6),
 ('Cushion fort','A soft shelter'):('pillow_spruce','Add cushions for building forts!',7),
 ('Weapon trims','A little extra color'):('jade_spark','What if weapons had trims?',8),
 ('Arrow retrieval','Can a trained companion fetch it?'):('trail_paws','Can wolves fetch arrows for you?',9),
 ('Carrot armor','An edible equipment experiment'):('root_rider','Carrot armor. Hear me out!',10),
}
PALETTES=[((145,72,48),(250,204,141)),((50,132,147),(206,240,240)),((62,111,66),(221,211,119)),((74,69,112),(247,177,73)),((92,142,180),(250,246,230)),((126,77,52),(245,203,160)),((185,100,62),(255,236,163)),((135,88,158),(232,213,246)),((39,102,90),(147,230,174)),((83,101,135),(237,238,244)),((193,105,42),(134,210,101))]
def avatar(i,x,y):
    bg,fg=PALETTES[i];N.ellipse('Avatar_bg',x,y,50,50,bg,z=.03,n=64)
    # Distinct graphic motifs: tiny original emblems, not sourced photographs or logos.
    typ=i%5
    if typ==0:
        N.rounded_box('Avatar_badge',x-24,y-18,48,37,8,fg,z=.08)
        N.ellipse('Avatar_eye',x-9,y-4,4,4,bg,z=.11);N.ellipse('Avatar_eye',x+9,y-4,4,4,bg,z=.11)
        N.line('Avatar_smile',[(x-8,y+7),(x,y+11),(x+8,y+7)],bg,3,.12)
    elif typ==1:
        N.polygon('Avatar_peak',[(x,y-28),(x+27,y+19),(x-27,y+19)],fg,.08)
        N.ellipse('Avatar_star',x+23,y-21,8,8,fg,z=.10)
    elif typ==2:
        N.polygon('Avatar_leaf',[(x-26,y+20),(x-8,y-28),(x+29,y-19),(x+16,y+12)],fg,.08)
        N.line('Avatar_vein',[(x-22,y+21),(x+11,y-13)],bg,4,.10)
    elif typ==3:
        N.polygon('Avatar_diamond',[(x,y-30),(x+29,y),(x,y+30),(x-29,y)],fg,.08)
        N.ellipse('Avatar_center',x,y,9,9,bg,z=.12)
    else:
        N.ellipse('Avatar_orbit',x,y,24,24,fg,z=.08);N.ellipse('Avatar_shadow',x+10,y-8,20,20,bg,z=.10)
        N.ellipse('Avatar_star',x+26,y-25,5,5,fg,z=.12)
def draw(title,sub):
    name,body,i=CARDS[(title,sub)]
    # 90% screen width and ~11% screen height, based on the visual layout study.
    N.rounded_box('AudienceCard',58,430,964,216,36,(255,255,255),INK,12,-.3)
    handle=N.text('AudienceHandle','@'+name,0,510,32,GRAY,z=.12)
    message=N.text('AudienceComment',body,0,567,35,INK,z=.12)
    bpy.context.view_layer.update()
    text_w=max(handle.dimensions.x,message.dimensions.x)*100
    assert text_w<=752, 'Comment card text overflow'
    left=540-(100+38+text_w)/2
    avatar(i,left+50,538)
    for ob,y in ((handle,510),(message,567)):ob.location=N.point(left+138,y,.12)
