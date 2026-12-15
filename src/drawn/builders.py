"""Per-frame native Blender drawing reconstruction.

PUBLIC CONTRACT: build(video_id: int, t: float, ctx: dict) -> Canvas.
ctx contains fps, width, height, frame (zero-based).  All temporal choices are
absolute; this module supports isolated failed-frame recovery on GitHub.

Status: authored reconstruction candidate, not approved final.  The private
reference specifications list exact source observations and outstanding QA.
"""
import math
import random
import bpy
from .vector import reset_scene,clamp,lerp,smoothstep,BLACK,WHITE
from .characters import person,buckle,ORANGE,BLUE
from .cars import front_background,front_interior,front_rim,shade,side,topdown

def _transform(c,start,sx=1,sy=1,tx=0,ty=0):
    root=bpy.data.objects.new('Authored_camera_transform',None)
    bpy.context.collection.objects.link(root)
    root.scale=(sx,sy,1);root.location=((sx-1)*540+tx,(1-sy)*960-ty,0)
    for o in c.objects[start:]:o.parent=root
    return root

def _glass(c,opacity=.12):
    c.polygon([(20,704),(1030,704),(1110,1157),(-30,1147)],(.5,.54,.55,opacity),name='transparent_windscreen_tint')
    c.polygon([(119,701),(250,701),(59,1128),(-17,1120)],(1,1,1,.10),name='windscreen_reflection')
    c.polygon([(326,702),(380,703),(233,1150),(178,1145)],(1,1,1,.06))

def sunshade_video(c,t):
    f=round(t*30)
    if 118<=f<172:
        q=(f-118)/30
        side(c,open_door=q>.15)
        if q<.17:
            person(c,503,844,74,BLUE,'shock','car',bunny=True)
        else:
            person(c,587,892,48,ORANGE,'neutral','car')
            c.shape([(611,1033),(629,912),(691,896),(741,950),(789,1471),(719,1510),(663,1363)],'#d9d9d9','#797d7a',15,name='shade_outside_car')
            if q<.57:
                x=lerp(530,435,(q-.17)/.40);y=lerp(1000,1480,(q-.17)/.40);r=lerp(90,292,(q-.17)/.40)
            else:x,y,r=465,1380,244
            expr='shock' if q<.8 else 'angry_tears'
            person(c,x,y,r,BLUE,expr,'head',bunny=True,angle=.1 if q<.6 else -.12)
            c.line([(x-r*.75,y+r*.55),(x-r*1.65,y+r*1.50)],BLACK,r*.12)
            c.line([(x+r*.80,y+r*.5),(x+r*1.50,y+r*.95)],BLACK,r*.12)
        return
    front_background(c,True);front_interior(c)
    if f>=172:
        q=(f-172)/30
        expression_b='anger' if q<1.02 else 'shock'
        expression_o='neutral'
        mode=0 if q<1.03 else 1
    else:
        expression_b='bunny' if t<.45 else 'neutral' if t<1.12 else 'anger' if t<2.1 else 'shock'
        expression_o='smile' if t<1.10 else 'anger' if t<1.9 else 'pain' if t<2.8 else 'neutral'
        mode=-1 if t<.73 else 0 if t<2.94 else 1
    bx,by=(266,988) if mode<1 else (206,1009)
    person(c,bx,by,100,BLUE,expression_b,'car',bunny=True,angle=.05 if mode<1 else -.4)
    person(c,840,930,124,ORANGE,expression_o,'car')
    if mode>=0:shade(c,mode)
    _glass(c,.14);front_rim(c)

def _ui(c,t):
    c.rect(0,0,1080,1920,'#303030');c.rect(0,256,1080,1173,WHITE)
    c.rect(0,113,1080,61,'#2b2b2b');c.line([(0,114),(1080,114)],'#252525',3,smooth=False)
    x=13
    for name,w in [('Modify',144),('Text',100),('Commands',202),('Control',148),('Debug',137),('Window',159),('Help',92)]:
        c.text(name,x,70,33,'#c0c0c0');x+=w
    c.rect(0,1428,1037,14,'#bcbcbc');c.rect(0,1453,1080,108,'#2d2d2d')
    c.line([(0,1564),(1080,1564)],'#222222',3,smooth=False)
    for i in range(62):
        xx=i*25.4
        c.line([(xx,1583),(xx,1600 if i%5 else 1608)],'#222222',2,smooth=False)
        c.rect(xx,1625,23,37,'#303030',outline='#272727',width=1)
        if i%5==0:c.text(str(i+12),xx,1618,21,'#888888')
    c.text('1s',465,1582,23,'#858585')
    for xx in [292,420,775,824,889,950]:
        if xx in (292,775,824):pts=[(xx+13,1505),(xx,1517),(xx+13,1529)]
        else:pts=[(xx,1505),(xx+13,1517),(xx,1529)]
        c.line(pts,'#d2d2d2',5,smooth=False)
    c.rect(350,1506,20,23,'#ccc');c.rect(356,1512,7,7,'#333')
    c.ellipse(491,1517,13,13,'#ddd');c.ellipse(506,1517,12,12,'#bbb')
    c.rect(552,1507,25,24,'#bdbdbd');c.rect(559,1507,4,24,'#333')
    c.rect(674,1508,29,18,'#ddd');c.rect(680,1514,13,17,'#333')
    person(c,613,794,111,ORANGE,'smile','standing',arms=[[(.4,1.04),(1.21,1.45),(1.56,.88)]])
    if t>=.47:
        text='1' if t<.63 else '105' if t<1.0 else '105°'
        c.text(text,327,568,175,BLACK)
        if t<1.1:c.line([(327,409),(610,409),(610,602),(327,602)],BLACK,2,closed=True,smooth=False)
    move=smoothstep((t-1.60)/.63)
    bx=lerp(236,830,move);by=lerp(896,758,move)
    buckle(c,bx,by,.95,selected=t>=1.3)
    mx=lerp(355,859,move);my=lerp(790,827,move)
    c.polygon([(mx,my),(mx+8,my+50),(mx+20,my+37),(mx+31,my+58),(mx+40,my+52),(mx+27,my+32),(mx+43,my+30)],BLACK,name='authored_editor_cursor')
    if t>=2.9:
        alpha=smoothstep((t-2.9)/.066666667)
        c.rect(0,0,1080,1920,(1,1,1,alpha),name='white_transition')

def _burn_front(c,t):
    c.rect(0,0,1080,1920,'#bfd8fd')
    c.ellipse(948,116,59,59,'#fff')
    c.rect(0,415,1080,220,'#8faaae')
    c.rect(0,505,1080,76,'#b0c98e')
    start=len(c.objects)
    front_interior(c)
    expr='worry' if t<4.25 else 'cry'
    person(c,823,920,122,ORANGE,expr,'car')
    c.line([(874,1071),(983,1067),(1015,980)],'#722d2e',28)
    buckle(c,1006,942,.59,angle=-.1 if t<4.35 else -.45)
    c.ellipse(824,1174,128,103,'#555c5d','#282e2e',19)
    _glass(c,.13);front_rim(c)
    _transform(c,start,1.45,1.45,-680,-575)
    if t<3.7:
        c.rect(0,0,1080,1920,(1,1,1,1-clamp((t-2.94)/.76)),name='fade_from_white')

def seatbelt_video(c,t):
    if t<2.966666667:_ui(c,t);return
    if t<3.0:c.rect(0,0,1080,1920,WHITE);return
    if t<158/30:_burn_front(c,t);return
    local=t-158/30
    topdown(c,door=clamp((local-.15)/.48))
    if local>.64:
        if local<1.25:
            q=(local-.64)/.61
            x=lerp(598,456,q);y=lerp(1035,1050,q);angle=lerp(2.4,-.53,q)
            person(c,x,y,87,ORANGE,'pain','fallen',angle=angle)
        elif local<2.31:
            person(c,470,1035,85,ORANGE,'pain','fallen',angle=-.57)
            c.line([(585,1100),(630,1125)],'#9d252a',22)
        else:
            person(c,470,1035,85,ORANGE,'anger','fallen',angle=-.57)
            c.line([(558,1088),(599,1051),(650,1061)],BLACK,20)
            c.line([(632,1058),(653,1062)],'#9d252a',19)

def _leaf(c,x,y,r=40,angle=0,col='#b98e55'):
    p=[(-1,.1),(-.64,-.13),(-.95,-.64),(-.27,-.48),(-.16,-1),(.13,-.55),(.68,-.83),(.51,-.24),(1,-.03),(.49,.24),(.67,.81),(.15,.45),(-.03,.96),(-.27,.45),(-.76,.66),(-.61,.25)]
    ca,sa=math.cos(angle),math.sin(angle)
    p=[(x+r*(u*ca-v*sa),y+r*(u*sa+v*ca)) for u,v in p]
    c.shape(p,col,None,0,name='autumn_leaf')
    c.line([(x-r*.30,y+r*.35),(x,y),(x+r*.30,y-r*.36)],'#936a36',r*.20)

def _hedge(c,poly,seed=1):
    c.polygon(poly,'#496b2e','#35551f',10)
    rng=random.Random(seed)
    # Region is deliberately native geometry, with repeated authored leaf marks.
    xmin=min(p[0] for p in poly);xmax=max(p[0] for p in poly);ymin=min(p[1] for p in poly);ymax=max(p[1] for p in poly)
    for i in range(175):
        x=rng.uniform(xmin,xmax);y=rng.uniform(ymin,ymax)
        # point-in-polygon before placing foliage contour
        inside=False;j=len(poly)-1
        for k in range(len(poly)):
            a,b=poly[k],poly[j]
            if ((a[1]>y)!=(b[1]>y)) and (x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]):inside=not inside
            j=k
        if inside:
            a=rng.random()*math.tau;u=math.cos(a)*21;v=math.sin(a)*21
            c.line([(x-u,y-v),(x-v*.4,y+u*.4),(x+u,y+v),(x+v*.4,y-u*.4)],'#37571f',7,closed=True)

def _overhead_path(c,t,ascend=False):
    c.rect(0,0,1080,1920,'#b4c5a1')
    _hedge(c,[(0,0),(1080,0),(1080,272),(700,443),(329,620),(0,861)],2)
    c.polygon([(-210,1504),(1240,482),(1250,850),(-60,1791)],'#c9ccca','#555956',9)
    for q in range(7):
        x=-140+q*247;y=1663-q*168
        c.line([(x,y),(x-175,y-300)],'#555956',9,smooth=False)
    for i in range(65):
        x=(i*229)%1080;y=(i*113)%1920
        # Grass marks outside sidewalk
        if y<1070-x*.65 or y>1500-x*.65:
            c.line([(x,y),(x+10,y-18),(x+20,y-6),(x+29,y-28),(x+38,y-9)],'#9aaf7c',10)
    # Upper-left tree, with brown late-autumn foliage.
    c.shape([(-45,505),(159,325),(188,-60),(297,-55),(270,153),(471,137),(616,22),(641,58),(483,194),(254,244),(146,420),(0,607)],'#836655','#5c463d',10,name='tree_branch')
    for i in range(18):_leaf(c,100+(i*87)%555,15+(i*61)%330,45+(i%4)*9,i*.77)
    c.shape([(1090,1356),(875,1310),(711,1337),(556,1248),(500,1269),(671,1382),(842,1380),(1026,1490),(1100,1687)],'#76503a','#3f2418',12,name='foreground_branch')
    for i in range(17):_leaf(c,530+(i*121)%590,1230+(i*81)%570,76+(i%4)*13,i*.87,'#a77b43')
    for x,y in [(190,972),(329,1031),(141,1491),(875,1220),(511,1641),(283,1810)]:_leaf(c,x,y,31,.2)
    c.text('GarethTheCarrot',434,1142,41,'#afb5b1',name='source_credit_authored_lettering')

def _leaf_close(c,t,second=False):
    c.rect(0,0,1080,1920,'#a3c3ff')
    c.shape([(554,183),(580,135),(633,147),(675,112),(727,133),(804,119),(860,169),(917,160),(984,123),(1087,158),(1110,301),(1017,364),(848,353),(720,378),(573,363),(472,365),(457,320),(513,308),(518,254)],'#d1e1ff','#668ed1',8,name='cloud')
    for x,y in [(95,680),(336,644),(740,688),(995,650)]:
        c.polygon([(x-86,y),(x,y-62),(x+86,y),(x+75,y+105),(x-68,y+105)],'#91afe0')
    c.rect(0,705,1080,80,'#bfc0b9',outline='#737771',width=8)
    for x in [0,425,758,1060]:c.rect(x,692,91,40,'#c9cbc4',outline='#737771',width=7)
    _hedge(c,[(0,768),(1080,759),(1080,936),(0,934)],6)
    c.shape([(90,919),(73,501),(43,195),(-90,129),(-77,-10),(126,117),(202,8),(251,-40),(235,152),(501,25),(534,37),(384,172),(265,243),(245,488),(208,927)],'#846653','#644b3d',11,name='tree_trunk')
    for i in range(10):_leaf(c,100+(i*167)%710,20+(i*73)%186,33+(i%3)*7,i)
    c.polygon([(0,934),(1080,934),(1090,1445),(-20,1445)],'#b8bbb8')
    c.polygon([(0,1445),(1080,1445),(1080,1599),(0,1599)],'#858b86')
    c.line([(0,1086),(382,934)],'#555a56',12,smooth=False)
    c.line([(980,944),(1080,990)],'#555a56',12,smooth=False)
    c.line([(45,1449),(571,939)],'#555a56',22,smooth=False)
    c.line([(29,1448),(1080,1448)],'#555a56',22,smooth=False)
    # A curled dry leaf is an explicitly modelled multi-surface native drawing.
    # It is intentionally tagged unresolved: the source leaf is photographic.
    c.ellipse(560,1147,231,41,'#9d9e95')
    press=clamp((t-(.38 if not second else .22))/.34)
    pts=[(291,1150),(314,1031),(359,971),(468,842),(584,825),(659,855),(741,838),(763,927),(799,953),(779,1019),(803,1089),(730,1137),(653,1120),(621,1163),(547,1133),(476,1158),(442,1127),(362,1147)]
    cy=1140;pts=[(x,cy+(y-cy)*(1-.73*press)) for x,y in pts]
    c.polygon(pts,'#c59a65','#a87a45',3,name='curled_dry_leaf_surface')
    for j in range(15):
        u=j/14;x=315+u*463;y=1140+(875-1140)*math.sin(u*math.pi)*(1-.73*press)
        c.line([(338+u*425,1144),(x,y)],'#946638',2.5)
        c.line([(340+u*421,1147),(x+12,y+18)],'#e0b57b',1.3)
    c.line([(279,1171),(441,1109),(628,1024+(1140-1024)*press),(768,958+(1140-958)*press)],'#895d32',5)
    if t>.12:
        q=clamp((t-.12)/.47);fy=lerp(360,1120,smoothstep(q));fx=lerp(920,660,q)
        c.line([(1015,-110),(fx,fy-110),(fx-150,fy-34)],BLACK,202)
    if t>.53:
        for j in range(7):
            q=t-.53;xx=395+(j*79)%438+(j-3)*30*q;yy=1063+((j*83)%220)-220*q+180*q*q
            _leaf(c,xx,yy,12+(j%3)*5,j)
    c.shape([(-60,1624),(41,1279),(84,1456),(185,1574),(261,1484),(343,1619),(480,1451),(584,1573),(721,1608),(820,1479),(858,1325),(901,1456),(1010,1620),(1093,1451),(1111,1971),(-50,1961)],'#b7c8a0',None,0,name='foreground_grass')

def _spark(c,x,y,r=35):
    c.polygon([(x,y-r),(x+r*.25,y-r*.25),(x+r,y),(x+r*.25,y+r*.25),(x,y+r),(x-r*.25,y+r*.25),(x-r,y),(x-r*.25,y-r*.25)],'#ffe49a')
    c.polygon([(x,y-r*.5),(x+r*.13,y-r*.13),(x+r*.5,y),(x+r*.13,y+r*.13),(x,y+r*.5),(x-r*.13,y+r*.13),(x-r*.5,y),(x-r*.13,y-r*.13)],'#fff8d4')

def leaves_video(c,t):
    f=round(t*30)
    if 47<=f<85:_leaf_close(c,t-47/30);return
    if 131<=f<161:_leaf_close(c,t-131/30,True);return
    _overhead_path(c,t)
    if f<47:
        # Walk on held drawing poses: animation at 15 fps on a 30 fps film.
        phase=math.floor(t*15)/15*8
        person(c,602,640,87,BLUE,'neutral','phone',phase=phase)
        person(c,714,821,92,ORANGE,'smile','standing',phase=phase)
        return
    if f<131:
        local=t-85/30
        person(c,210,913,89,BLUE,'neutral' if local<.54 else 'worry','standing')
        person(c,868,783,220,ORANGE,'bliss','float',angle=-1.5)
        c.polygon([(499,-10),(998,-10),(1023,1103),(696,1537),(213,1441)],(1,.94,.68,.32),name='orange_character_sunbeam')
        c.ellipse(590,1301,265,367,(1,.94,.74,.26))
        for x,y in [(478,678),(811,526),(992,666),(899,1094),(557,1162)]:_spark(c,x,y,47)
    else:
        local=t-161/30
        person(c,425,875-110*local,85,BLUE,'bliss','float',angle=-1.5)
        person(c,806,435-75*local,88,ORANGE,'bliss','float',angle=.5)
        c.polygon([(54,0),(339,0),(576,1220),(277,1240)],(1,.94,.72,.30),name='blue_character_sunbeam')
        c.polygon([(751,0),(1080,0),(885,811),(645,767)],(1,.94,.72,.30),name='orange_character_sunbeam')
        for x,y in [(400,719),(572,942),(782,616),(662,300),(896,176)]:_spark(c,x,y,35)

def cushions_overlay(c,t):
    """Draw only the hand-drawn characters; Minecraft comes from the 3D agent.

    Caller must create the environment and camera, then use these camera-space
    elements as an independent layer.  This function never fabricates a flat
    Minecraft background, since the source is truly 3D.
    """
    f=round(t*30)
    if f<67:
        if t<.35:return
        r=lerp(14,35,clamp(t/2.23));x=lerp(389,213,clamp(t/2.23));y=lerp(1001,972,clamp(t/2.23))
        person(c,x,y,r,BLUE,'smile','seated')
    elif f<134:
        person(c,540,985,117,BLUE,'smile','seated')
    elif f<161:
        q=(f-134)/27;person(c,lerp(140,-80,q),907,87,BLUE,'smile','seated')
    elif f<187:
        if 165<f<180:person(c,lerp(-75,1170,(f-165)/15),635,12,BLUE,'smile','seated')
    elif f<214:
        if f>199:person(c,598,858,72,ORANGE,'neutral','standing')
        else:person(c,610,871,31,ORANGE,'neutral','head')
    elif f<242:
        q=(f-214)/28;r=15+q**4*170
        person(c,580,870,r,BLUE,'smile','seated')
    else:
        if f<255:person(c,601,858,76,ORANGE,'worry' if f>250 else 'neutral','standing')
        else:person(c,285,1030,119,BLUE,'smile','seated')

def build(video_id:int,t:float,ctx:dict=None):
    ctx=ctx or {};c=reset_scene(ctx)
    if video_id==1:
        bpy.context.scene.render.film_transparent=True
        cushions_overlay(c,t)
    elif video_id==2:leaves_video(c,t)
    elif video_id==3:seatbelt_video(c,t)
    elif video_id==4:sunshade_video(c,t)
    else:raise ValueError('Drawn builder owns video IDs 1–4 only')
    bpy.context.scene.frame_set(ctx.get('frame',round(t*30))+1)
    bpy.context.scene['reconstruction_status']='candidate_not_final_approved'
    bpy.context.scene['video_id']=video_id
    bpy.context.scene['reference_timestamp_seconds']=float(t)
    bpy.context.scene['native_vector_objects']=len(c.objects)
    return c

if __name__=='__main__':
    import sys,argparse
    p=argparse.ArgumentParser();p.add_argument('--video',type=int,required=True);p.add_argument('--time',type=float,default=0);p.add_argument('--save',required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    build(args.video,args.time,{})
    bpy.ops.wm.save_as_mainfile(filepath=args.save)
