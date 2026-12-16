"""Fetch the CC0 Poly Haven glTF dependencies used by Zero Subs."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ASSETS = (
    "wall_clock", "potted_plant_01", "metal_trash_can", "desk_lamp_arm_01",
    "classic_laptop", "binder_notebook", "cardboard_box_01",
    "wood_floor", "painted_plaster_wall",
)


def fetch(url, host, maximum):
    if (urlsplit(url).scheme, urlsplit(url).hostname) != ("https", host):
        raise ValueError(f"Unexpected asset host: {url}")
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "ZeroSubsPreview/1.0"})
            with urlopen(request, timeout=25) as response:
                if urlsplit(response.geturl()).hostname != host:
                    raise ValueError("Unexpected download redirect")
                contents = response.read(maximum+1)
            if len(contents) > maximum:
                raise ValueError("Asset exceeds download limit")
            return contents
        except OSError:
            if attempt == 2:
                raise


def download(root, name):
    info = json.loads(fetch(f"https://api.polyhaven.com/files/{name}", "api.polyhaven.com", 2_000_000))
    model = info["gltf"]["1k"]["gltf"]
    if name in ("wood_floor", "painted_plaster_wall"):
        files = {p: metadata["url"] for p,metadata in model["include"].items() if "_diff_" in p}
    else:
        files = {f"{name}_1k.gltf": model["url"]}
        files.update({p: metadata["url"] for p,metadata in model["include"].items()})
    for path,url in files.items():
        relative = PurePosixPath(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Invalid asset path: {path}")
        dest = root/name/relative
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(fetch(url, "dl.polyhaven.org", 16_000_000))
    print(f"Ready: {name}",flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda name: download(Path(sys.argv[1]),name),ASSETS))
