"""Mux the exact approved EP01 AAC stream into the rendered EP02 visual.
Never commit the reference MP4/audio to a public repo. Review-only until cleared.
"""
import argparse,subprocess,json
from pathlib import Path
EXPECTED="SHA256=70f254363fa2d41d93c16e3b6c81399884996f65f96f98057e1cbaa18c40f97e"
def digest(p):
    return subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-map","0:a:0","-c","copy","-f","hash","-hash","sha256","-"],text=True).strip()
p=argparse.ArgumentParser();p.add_argument("--visual",type=Path,required=True);p.add_argument("--reference",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
assert digest(a.reference)==EXPECTED,"Wrong source audio"
subprocess.run(["ffmpeg","-v","error","-y","-i",str(a.visual),"-i",str(a.reference),"-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart",str(a.output)],check=True)
assert digest(a.output)==EXPECTED,"Audio packets changed"
print(json.dumps({"audio_packet_hash":EXPECTED,"rights":"UNVERIFIED_PRIVATE_REVIEW_ONLY","output":str(a.output)}))
