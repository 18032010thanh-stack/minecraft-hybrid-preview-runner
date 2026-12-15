"""Resolve immutable, checksum-verified native geometry bundles."""
import hashlib
import json
import os
from pathlib import Path
import zipfile


def entry(root, video, frame):
    index = Path(root)/'data/drawing_bundles'/video/'index.json'
    if index.exists():
        return json.loads(index.read_text())['frames'].get(str(frame))
    return None


def available(root, video, frame):
    private_root = os.environ.get('MINECRAFT_PRIVATE_INPUT')
    if private_root and (Path(private_root)/'data/drawn_vectors'/video/f'{frame:06d}.vmesh').is_file():
        return True
    item = entry(root,video,frame)
    if item:
        return (Path(root)/item['bundle']).is_file()
    return any((Path(root)/'data/drawn_vectors'/video/f'{frame:06d}{ext}').is_file()
               for ext in ('.vmesh','.json.gz'))


def resolve(root, video, frame):
    private_root = os.environ.get('MINECRAFT_PRIVATE_INPUT')
    if private_root:
        candidate = Path(private_root)/'data/drawn_vectors'/video/f'{frame:06d}.vmesh'
        if candidate.is_file():
            return candidate
    root = Path(root)
    item = entry(root,video,frame)
    if item:
        assert item['member'] == f'{frame:06d}.vmesh'
        bundle = (root/item['bundle']).resolve()
        assert bundle.is_relative_to((root/'data/drawing_bundles').resolve())
        dest = root/'cache/drawn_vectors'/video/item['member']
        if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == item['sha256']:
            return dest
        with zipfile.ZipFile(bundle) as archive:
            payload = archive.read(item['member'])
        assert hashlib.sha256(payload).hexdigest() == item['sha256'], 'Geometry checksum mismatch'
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(payload)
        return dest
    for ext in ('.vmesh','.json.gz'):
        path=root/'data/drawn_vectors'/video/f'{frame:06d}{ext}'
        if path.exists():return path
    raise FileNotFoundError(f'No native geometry for {video} frame {frame}')
