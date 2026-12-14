"""Whole-timeline supplemental R06 acceptance checks. Approximate virtual depth,
not a claim of physical 3D collision certification. Arm grip regions and the
intentional snag/release are visually reviewed separately.
"""
from math import hypot,dist
from src import ep03 as ep
from src.ep03_rope import curvature,grip_points,length
import json

def point_segment(x,y,a,b):
    ax,ay=a;bx,by=b;dx=bx-ax;dy=by-ay;den=dx*dx+dy*dy
    u=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/den)) if den else 0
    return hypot(x-ax-dx*u,y-ay-dy*u)

def audit():
    max_curve=0.;worst_frame=0;max_flat=0;floor_error=0.;sole_error=0.;grip_error=0.;min_clear=1e9
    held_frames=0;virtual_capsules_checked=0;collisions=[];minlen=1e9;maxlen=0.;days=set();marks={};drops=0
    for n in range(ep.N_FRAMES):
        f=ep.evaluate_frame(n);days.add(f['day']);assert not f['detached_arms']
        assert not any(a['hidden_limbs'] for a in f['actors'])
        markcount=len(f['blood_marks']);assert markcount>=marks.get(f['day'],0);marks[f['day']]=markcount
        drops+=int(bool(f['blood_drops']))
        for a in f['actors']:
            p=a['points'];r=a['rope'];pts=r['points']
            sole_error=max(sole_error,max(p['ankle_'+s][1]+a['line_width']/2-ep.FLOOR for s in ('l','r')))
            if not r['held'] or a['state']=='rope_snag':continue
            held_frames+=1
            c=curvature(pts)
            if c>max_curve:max_curve=c;worst_frame=n
            floor_error=max(floor_error,max(y for x,y,z in pts)-(ep.G-3.))
            g=grip_points(a);grip_error=max(grip_error,dist(pts[0][:2],g[0]),dist(pts[-1][:2],g[1]))
            ll=length(pts);minlen=min(minlen,ll);maxlen=max(maxlen,ll)
            run=0
            for x,y,z in pts:
                run=run+1 if y>=ep.G-3-.25 else 0;max_flat=max(max_flat,run)
            seg=[(j,k) for chain in a['chains'] for j,k in zip(chain,chain[1:]) if not (j.startswith(('shoulder','elbow','wrist')) and k.startswith(('elbow','wrist')))]
            for x,y,z in pts[10:-10]:
                # Each head and non-arm torso/leg stroke approximated by a
                # capsule at depth zero; allow deliberate grip/forearm overlap.
                if abs(z)>a['head_radius']+2.4:continue
                virtual_capsules_checked+=1
                d=hypot(hypot(x-p['head'][0],y-p['head'][1]),z)-a['head_radius']-2.4
                min_clear=min(min_clear,d)
                if d<-.02:collisions.append((n,a['name'],'head',d))
                for j,k in seg:
                    d=hypot(point_segment(x,y,p[j],p[k]),z)-a['line_width']/2-2.4
                    min_clear=min(min_clear,d)
                    if d<-.02:collisions.append((n,a['name'],j+'-'+k,d))
    assert days=={1,30,100,365}
    assert floor_error<1e-7 and sole_error<1e-7 and grip_error<1e-7,(floor_error,sole_error,grip_error)
    assert max_flat<=5 and max_curve<15,(max_flat,max_curve,worst_frame)
    assert not collisions,collisions[:20]
    assert drops>0 and marks[365]>0
    return dict(frames=ep.N_FRAMES,held_actor_frames=held_frames,virtual_capsule_samples=virtual_capsules_checked,
                head_torso_leg_capsule_intersections=len(collisions),min_virtual_capsule_clearance_px=min_clear,
                max_3d_sample_turn_deg=max_curve,worst_curvature_frame=worst_frame,max_floor_near_samples_in_a_row=max_flat,
                visible_sole_penetration_px=sole_error,rope_floor_excess_px=floor_error,grip_error_px=grip_error,
                rope_virtual_length_range_px=[minlen,maxlen],blood_visible_frames=drops,final_floor_marks=marks,
                limitations='Virtual-depth analytic curve; grip and forearms intentionally excluded from capsule test, snag and release separate visual gate; not full physical rope simulation.')
if __name__=='__main__':print(json.dumps(audit(),indent=2))
