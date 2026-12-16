"""Stage a private Kaggle script from the same sources as the GitHub runner."""

import argparse
import base64
import io
import json
import re
import subprocess
import textwrap
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
CORE = (
    "runtime.json", "render_control/runtime/setup_blender.sh", "specs/original_preview_pair.json",
    "tools/render_original_previews.py", "tools/package_original_previews.py",
    "src/common/native_contours.py", "src/ideas/__init__.py", "src/ideas/native.py",
    "src/ideas/original/__init__.py", "src/ideas/original/contact_proof07.py",
    "src/ideas/original/motion.py", "src/ideas/original/rig.py",
    "src/ideas/original/preview_costumes.py",
    "src/ideas/original/preview_receipt.py", "src/ideas/original/preview_bridge.py",
    "assets/textureless/LICENSE.txt",
)
LAUNCHER = """\
import base64
import io
import os
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile

def main():
    # Only delivery files remain in Kaggle's saved output.
    root = Path('/tmp/codex-original-previews')
    output = Path('/kaggle/working')
    root.mkdir(exist_ok=False)
    if shutil.disk_usage(root).free < 4_000_000_000:
        raise RuntimeError('The runner has less than 4 GB of free disk space')
    with ZipFile(io.BytesIO(base64.b64decode(PAYLOAD))) as bundle:
        bundle.extractall(root)
    setup = subprocess.check_output(
        ['bash', '-c', 'if [[ $EUID == 0 ]] && ! command -v sudo >/dev/null; then '
         'sudo() { "$@"; }; export -f sudo; fi; bash render_control/runtime/setup_blender.sh runtime.json'],
        cwd=root, text=True).strip().splitlines()[-1]
    options = os.environ.copy()
    options.update(LIBGL_ALWAYS_SOFTWARE='1', LP_NUM_THREADS='2', OMP_NUM_THREADS='2')
    workers = []
    for video in ('A', 'B'):
        log = (root / f'{video}.log').open('w')
        process = subprocess.Popen(
            ['xvfb-run', '-a', f'{setup}/blender', '-b', '--factory-startup', '-t', '2',
             '--python-exit-code', '1', '--python', 'tools/render_original_previews.py',
             '--', video, str(root / 'raw')], cwd=root, env=options, stdout=log,
            stderr=subprocess.STDOUT)
        workers.append((video, process, log))
    failures = []
    for video, process, log in workers:
        status = process.wait()
        log.close()
        if status:
            print((root / f'{video}.log').read_text(encoding='utf-8', errors='replace')[-9500:])
            failures.append(video)
    if failures:
        raise RuntimeError(f'Blender failed for {failures}')
    subprocess.run(['python', 'tools/package_original_previews.py', str(root / 'raw'), str(output)],
                   cwd=root, check=True)
    (output / 'SOURCE_COMMIT.txt').write_text(COMMIT + '\\n', encoding='ascii')
    print('Both previews encoded. Human visual QA is pending.')

if __name__ == '__main__':
    main()
"""


def stage(owner, dest):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", owner):
        raise ValueError("Invalid Kaggle owner")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    spec = json.loads((ROOT/"specs/original_preview_pair.json").read_text(encoding="utf-8"))
    textures = spec["provenance"]["textureless"]["files"]
    prefix = "assets/textureless/assets/minecraft/textures/block/"
    stream = io.BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for path in (*CORE, *(prefix+file+".png" for file in textures)):
            archive.write(ROOT/path, path)
    payload = base64.b64encode(stream.getvalue()).decode("ascii")
    slug = "codex-minecraft-original-pair-previews"
    dest.mkdir(parents=True, exist_ok=True)
    metadata = {"id": f"{owner}/{slug}", "title": "Codex Minecraft Original Pair Previews",
                "code_file": "preview_job.py", "language": "python", "kernel_type": "script",
                "is_private": True, "enable_gpu": False, "enable_internet": True,
                "dataset_sources": [], "competition_sources": [], "kernel_sources": [], "model_sources": []}
    (dest/"kernel-metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    literals = "\n".join(f"    {line!r}" for line in textwrap.wrap(payload, width=110))
    (dest/"preview_job.py").write_text(f"COMMIT = {commit!r}\nPAYLOAD = (\n{literals}\n)\n"+LAUNCHER, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("owner")
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    stage(args.owner, args.dest)
