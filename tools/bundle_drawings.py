"""Package selected editable native meshes; source raster media is never included."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--video',required=True)
    parser.add_argument('--frames',required=True)
    parser.add_argument('--name',required=True)
    args=parser.parse_args()
    frames=[int(f) for f in args.frames.split(',')]
    assert args.video in ('video02','video03','video04')
    folder=ROOT/'data/drawing_bundles'/args.video;folder.mkdir(parents=True,exist_ok=True)
    bundle=folder/(args.name+'.zip')
    index_file=folder/'index.json'
    index=json.loads(index_file.read_text()) if index_file.exists() else {'schema':'native-drawing-bundles/1','video':args.video,'frames':{}}
    with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_STORED) as archive:
        for frame in frames:
            source=ROOT/'data/drawn_vectors'/args.video/f'{frame:06d}.vmesh'
            payload=source.read_bytes()
            archive.writestr(source.name,payload)
            index['frames'][str(frame)]={'bundle':str(bundle.relative_to(ROOT)),
                'member':source.name,'sha256':hashlib.sha256(payload).hexdigest()}
    index_file.write_text(json.dumps(index,indent=2)+'\n')
    print(json.dumps({'bundle':str(bundle.relative_to(ROOT)),'bytes':bundle.stat().st_size,'frames':frames}))


if __name__=='__main__':main()
