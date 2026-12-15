"""Fit actual equal-edge orthographic Minecraft cuboids to observed anchors."""
import json
from pathlib import Path
import numpy as np

def fit_cube(origin=(334,1046),u=(171,83),v=(-169,83),down=(0,208),z_origin=-3):
    observed=np.array([[u[0],v[0],down[0]],[-u[1],-v[1],-down[1]]],float)/100
    a,s,b=np.linalg.svd(observed,full_matrices=False)
    rows=a@b
    rotation=np.vstack((rows,np.cross(rows[0],rows[1])))
    edge=float(s.mean());axes=rotation*edge
    # Columns are three mutually perpendicular equal-length true 3D edges.
    measured={'A':(334,1046),'B':(505,1129),'C':(336,1213),'D':(165,1129),'B_down':(505,1338),'C_down':(335,1421),'D_down':(165,1336)}
    uvh={'A':(0,0,0),'B':(1,0,0),'C':(1,1,0),'D':(0,1,0),'B_down':(1,0,1),'C_down':(1,1,1),'D_down':(0,1,1)}
    reproj={}
    for name,coeff in uvh.items():
        d=axes@np.array(coeff);pred=np.array([origin[0]+d[0]*100,origin[1]-d[1]*100]);reproj[name]={'observed_px':list(measured[name]),'predicted_px':pred.tolist(),'distance_px':float(np.linalg.norm(pred-np.array(measured[name])))}
    return {'schema':'orthographic-cube-calibration/1','reference_video':11,'reference_frame':412,'provenance':'REFERENCE_DERIVED_RECONSTRUCTION','method':'Nearest scaled orthonormal 2x3 projected camera basis by SVD; third row is cross product. Unitcube edge lengths constrained equal; all 3D axes orthogonal. Fixed orthographic scene camera (0,0,50).','origin_world':[(origin[0]-540)/100,(960-origin[1])/100,z_origin],'axis_columns_world':axes.T.tolist(),'edge_length_world':edge,'dot_products':(axes.T@axes).tolist(),'anchor_reprojection':reproj,'max_anchor_error_px':max(v['distance_px'] for v in reproj.values()),'status':'CALIBRATED_BUILD_NOT_GITHUB_RENDERED','limitations':'Reference corners are manually measured to about1–2px. Exact original camera/mesh unavailable. Applies only to static crafting-table shot; no transferable lighting inference.'}

if __name__=='__main__':
    data=fit_cube();out=Path(__file__).resolve().parent/'assets'/'reference_models'/'crafting_table_camera_calibration.json';out.write_text(json.dumps(data,indent=2));print(json.dumps({'edge':data['edge_length_world'],'max_anchor_error_px':data['max_anchor_error_px'],'dot_products':data['dot_products']}))
