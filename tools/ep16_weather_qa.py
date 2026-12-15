from src.ep16 import evaluate_frame,N_FRAMES,qa as motion_qa
from src.ep16_weather import qa as weather_qa
from src.ep16_geometry import shapes
from math import isfinite
import json
motion=motion_qa();weather=weather_qa();count=0;minimum=100000;maximum=0
for n in range(0,N_FRAMES,10):
    g=shapes(evaluate_frame(n));minimum=min(minimum,len(g));maximum=max(maximum,len(g))
    for p,c,z in g:
        assert len(p)>=3 and isfinite(z)
        assert all(isfinite(x) and isfinite(y) and -1e-6<=x<=1080+1e-6 and -1e-6<=y<=1920+1e-6 for x,y in p),(n,p)
        cc=c if isinstance(c[0],(tuple,list)) else [c]
        if isinstance(c[0],(tuple,list)):assert len(cc)==len(p)
        assert all(len(k)==3 and all(0<=v<=255 for v in k) for k in cc)
    count+=len(g)
print(json.dumps({'motion':motion,'weather':weather,'geometry_samples':300,'polygons_checked':count,'min_polygons':minimum,'max_polygons':maximum},indent=2))
