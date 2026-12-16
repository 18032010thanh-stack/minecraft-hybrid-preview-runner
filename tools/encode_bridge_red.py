"""Encode a Bridge Test preview range with English captions and verified vanilla SFX."""
import hashlib
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

FPS=12
SOUNDS={
    "sand_place":"fbb8115856475678b59b9c923a17bb3c1c685629",
    "sand_land":"6831f2025b403ae7b7db7d535872f74e900167d7",
    "stone_place":"4ec831592ae2bcbac1b4047a9f9f72a2de5ca834",
    "stone_hit":"ef859078b24917d4a9d12e84c2a63d08bef04d97",
    "stone_break":"7afc0a50da1e1f92499c9c45c7ea912808d9a9ea",
    "zombie_a":"65b762da90c8b192ee065692fcd50068f571b3fc",
    "zombie_b":"66a961b791a166340350a5f4d6029d6d0cae214b",
    "grass_a":"6d68d66730c285e0c866c71b0cfcdf065ad96e42",
    "grass_b":"269587652f4143877ba240bba36fadd3fccbe603",
}
WORDS=(
    (.52,2.5,"Keep moving!"),(6.1,8.9,"Seriously?!"),(11.3,14.1,"Come on... oh no!"),
    (16.9,19.5,"Stone. Now."),(22.1,24.7,"Almost there!"),(28.5,31.2,"Wait. My pickaxe."),
    (34,37.4,"Break. Break!"),(40.25,43.6,"Bridge is closed."),
)
CUES=[
    (.32,"zombie_a",.50),(2.23,"zombie_b",.53),(4.23,"zombie_a",.61),
    (6.54,"zombie_b",.37),(8.80,"zombie_a",.65),(11.15,"sand_place",.9),
    (13.12,"sand_land",.81),(14.21,"zombie_b",.56),(16.78,"zombie_a",.56),
    (19.05,"stone_place",.95),(21.36,"grass_b",.45),(22.62,"stone_hit",.56),
    (23.52,"stone_hit",.62),(25.04,"grass_a",.61),(26.10,"zombie_a",.64),
    (29.57,"zombie_b",.68),(31.77,"zombie_a",.53),(38.45,"stone_break",1),
    (39.32,"zombie_b",.64),(41.05,"zombie_a",.39),
]
CUES.extend((.2+i*.32,"grass_a" if i%2 else "grass_b",.52) for i in range(15))
CUES.extend((t,"stone_hit",.83) for t in (33.2,34.3,35.45,36.6,37.65))

def acquire(name,folder):
    output=folder/f"{name}.ogg"
    if not output.exists():
        digest=SOUNDS[name]
        error=None
        for _ in range(3):
            try:
                with urlopen(f"https://resources.download.minecraft.net/{digest[:2]}/{digest}",timeout=18) as response:
                    content=response.read(2_000_000)
                if hashlib.sha1(content).hexdigest()!=digest:
                    raise ValueError(f"Unexpected Minecraft sound digest: {name}")
                output.write_bytes(content)
                break
            except OSError as cause:
                error=cause
        else:
            raise RuntimeError(f"Could not fetch official SFX {name}") from error
    return output

def encode(frames, output, start, end):
    work=output.parent.parent/"mix"
    work.mkdir(parents=True,exist_ok=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    duration=(end-start)/FPS
    begin,finish=start/FPS,end/FPS
    args=["ffmpeg","-hide_banner","-loglevel","error","-y",
          "-framerate",str(FPS),"-start_number",str(start),"-i",str(frames/"%05d.png"),
          "-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
    includes=[]
    for cue,name,volume in sorted(CUES):
        if cue>=finish or cue<begin-1.2:
            continue
        wave=acquire(name,work)
        args.extend(["-i",str(wave)])
        includes.append((cue,volume))
    tracks=["[1:a]aformat=sample_rates=48000:channel_layouts=stereo[silence]"]
    outputs=["[silence]"]
    for index,(cue,volume) in enumerate(includes,2):
        delta=cue-begin
        delay=max(0,round(1000*delta))
        trim=f"atrim=start={max(0,-delta):.6f},asetpts=PTS-STARTPTS," if delta<0 else ""
        tracks.append(f"[{index}:a]{trim}aformat=sample_rates=48000:channel_layouts=stereo,"
                      f"adelay={delay}:all=1,volume={volume}[a{index}]")
        outputs.append(f"[a{index}]")
    mix="".join(outputs)+f"amix=inputs={len(outputs)}:normalize=0,alimiter=limit=.89:latency=1[audio]"
    captions=[]
    for index,(a,b,line) in enumerate(WORDS):
        if a>=finish or b<begin:
            continue
        text=work/f"caption-{index}.txt"
        text.write_text(line,encoding="utf-8")
        captions.append(f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                        f"textfile={text}:fontcolor=white:fontsize=22:borderw=2:bordercolor=black:"
                        f"box=1:boxcolor=black@0.62:boxborderw=8:x=(w-tw)/2:y=h*.82:"
                        f"enable='between(t,{max(0,a-begin):.6f},{b-begin:.6f})'")
    args.extend(["-filter_complex",";".join((*tracks,mix)),"-map","0:v","-map","[audio]"])
    if captions:
        args.extend(["-vf",",".join(captions)])
    args.extend(["-t",f"{duration:.8f}","-c:v","libx264","-threads","2","-preset","veryfast",
                 "-crf","19","-g","24","-pix_fmt","yuv420p","-c:a","flac",str(output)])
    subprocess.run(args,check=True)

if __name__=="__main__":
    frames,output,a,b=sys.argv[1:]
    encode(Path(frames),Path(output),int(a),int(b))
