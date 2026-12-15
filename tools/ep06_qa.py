"""Independent geometry and source checks, including all atlas polygons."""
from src.ep06 import evaluate_frame,N_FRAMES,qa
from src.ep06_geometry import shapes
import json
report=qa()
polygons=0;rounding=0
for n in range(N_FRAMES):
    g=shapes(evaluate_frame(n));assert g
    for points,color,z in g:
        for x,y in points:
            assert -1e-7<=x<=1080+1e-7 and 1100-1e-7<=y<=1580+1e-7,(n,x,y)
            rounding+=not(0<=x<=1080 and 1100<=y<=1580)
    polygons+=len(g)
report.update(polygons=polygons,clipping_roundoff_vertices=rounding)
print(json.dumps(report,indent=2))
