"""Verify each matched full-resolution pair; no image generation."""
import hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
a=Path("out/park_preview/original");b=Path("out/park_preview/new")
records=[]
for p in sorted(b.glob("[0-9]*.png")):
    x=np.array(Image.open(a/p.name).convert("RGB"));y=np.array(Image.open(p).convert("RGB"))
    assert x.shape==y.shape==(1920,1080,3)
    d=np.any(x!=y,axis=2);ys,xs=np.where(d)
    assert len(xs)>0
    # Exact original UI, actor poses, bar, upper gradient and lower floor.
    # Only the exact branding box can differ above the environment.
    upper=d[:1000].copy()
    assert upper[105:150,395:685].any(),("missing wordmark",p.name)
    upper[105:150,395:685]=False
    assert not upper.any(), ("unexpected upper change",p.name)
    assert not d[1583:].any(), ("unexpected floor change",p.name)
    records.append({"frame":int(p.stem),"unchanged_fraction":round(float(1-d.mean()),6),"changed_bbox":[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())],"original_sha256":hashlib.sha256((a/p.name).read_bytes()).hexdigest(),"new_sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
assert len(records)==4
Path("out/park_preview/qa.json").write_text(json.dumps(records,indent=2))
print(json.dumps(records,indent=2))
