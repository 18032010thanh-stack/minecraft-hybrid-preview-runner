#!/usr/bin/env python3
"""Encode exact native frame spans, collect proofs, and assemble checked films."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
FPS=30
WIDTH,HEIGHT=1080,1920


def sha(path: Path) -> str:
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n")


def command(args: list[str]) -> str:
    result=subprocess.run([str(v) for v in args],capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {result.stderr[-6000:]}")
    return result.stdout


def png_size(path: Path) -> tuple[int,int]:
    with path.open("rb") as f:b=f.read(24)
    if b[:8]!=b"\x89PNG\r\n\x1a\n":raise ValueError(f"Not a PNG: {path}")
    return struct.unpack(">II",b[16:24])


def episode_id(value) -> str:
    value=str(int(value)).zfill(2)
    if value not in ("01","02","03","04","05"):raise ValueError("Invalid episode")
    return value


def native_manifest(directory: Path, start: int | None = None, end: int | None = None, check_bytes: bool = True) -> dict:
    m=json.loads((directory/"manifest.json").read_text())
    if [int(m["width"]),int(m["height"]),int(m["fps"])]!=[WIDTH,HEIGHT,FPS]:
        raise ValueError(f"Unexpected native profile: {directory}")
    records=m["frames"]
    ids=[int(q["frame"]) for q in records]
    if ids!=sorted(set(ids)):raise ValueError("Unordered or duplicated native frame IDs")
    if start is not None and ids!=list(range(start,end)):
        raise ValueError(f"Missing/unexpected frames: expected [{start},{end}), got {ids[:4]}...{ids[-4:]}")
    if not m.get("source_sha256"):raise ValueError("Missing source identity in native manifest")
    receipt=json.loads((directory/"receipt.json").read_text())
    if receipt.get("engine") not in ("CYCLES","BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
        raise ValueError("Missing genuine Blender renderer receipt")
    if check_bytes:
        for record in records:
            path=directory/f'{int(record["frame"]):06d}.png'
            if png_size(path)!=(WIDTH,HEIGHT):raise ValueError(f"Non-native frame size: {path}")
            if sha(path)!=record["sha256"]:raise ValueError(f"Frame checksum mismatch: {path}")
    return m


def probe_video(path: Path, expected_frames: int, audio_required: bool = False) -> dict:
    raw=json.loads(command(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",path]))
    video=next(s for s in raw["streams"] if s["codec_type"]=="video")
    count=int(video.get("nb_read_frames",video.get("nb_frames",0)))
    if [int(video["width"]),int(video["height"]),count]!=[WIDTH,HEIGHT,expected_frames]:
        raise ValueError(f"Video dimensions/count failed: {path}: {video}")
    for field in ("avg_frame_rate","r_frame_rate"):
        num,den=map(int,video[field].split("/"))
        if num!=FPS*den:raise ValueError(f"Non-CFR30 {field}: {path}")
    if video.get("pix_fmt")!="yuv420p":raise ValueError("Expected yuv420p delivery")
    for field in ("color_space","color_transfer","color_primaries"):
        if video.get(field)!="bt709":raise ValueError(f"Missing bt709 {field}: {path}")
    if video.get("color_range")!="tv":raise ValueError("Expected limited-range Rec.709 video")
    duration=float(video.get("duration",raw["format"]["duration"]))
    if abs(duration-expected_frames/FPS)>1/FPS/20:raise ValueError("Incorrect encoded duration")
    audio=[s for s in raw["streams"] if s["codec_type"]=="audio"]
    if audio_required and (len(audio)!=1 or int(audio[0]["sample_rate"])!=48000 or int(audio[0]["channels"])!=2):
        raise ValueError("Expected one 48 kHz stereo soundtrack")
    return {"width":WIDTH,"height":HEIGHT,"fps":FPS,"frames":count,"duration_seconds":duration,"codec":video["codec_name"],"pixel_format":video["pix_fmt"],"color_space":"bt709","color_transfer":"bt709","color_primaries":"bt709","color_range":"tv","audio_present":bool(audio),"audio_codec":audio[0]["codec_name"] if audio else None,"audio_sample_rate":int(audio[0]["sample_rate"]) if audio else None,"audio_channels":int(audio[0]["channels"]) if audio else None,"decoded_frame_count_verified":True}


def encode_chunk(a) -> dict:
    directory=a.frames.resolve();out=a.out.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    episode=episode_id(a.episode)
    if not 0<=a.start<a.end:raise ValueError("Invalid half-open chunk range")
    manifest=native_manifest(directory,a.start,a.end)
    if episode_id(manifest["episode"])!=episode:raise ValueError("Episode mismatch")
    count=a.end-a.start
    command(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-y","-framerate",str(FPS),"-start_number",str(a.start),"-i",str(directory/"%06d.png"),"-frames:v",str(count),"-vf","scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1","-c:v","libx264","-preset","medium","-crf","18","-threads","2","-r",str(FPS),"-g","60","-keyint_min","60","-sc_threshold","0","-color_range","tv","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709","-video_track_timescale","30000","-movflags","+faststart",str(out)])
    checked=probe_video(out,count)
    result={"episode":episode,"start":a.start,"end":a.end,"range_semantics":"start inclusive, end exclusive","video_path":out.name,"video_sha256":sha(out),"native_manifest_sha256":sha(directory/"manifest.json"),"native_receipt_sha256":sha(directory/"receipt.json"),"source_sha256":manifest["source_sha256"],"github_sha":manifest.get("source_commit") or os.environ.get("GITHUB_SHA"),"github_run_id":manifest.get("run_id") or os.environ.get("GITHUB_RUN_ID"),"encoding_commit":os.environ.get("GITHUB_SHA"),"encoding_run_id":os.environ.get("GITHUB_RUN_ID"),"validation":checked}
    write_json(out.with_suffix(".json"),result)
    return result


def discover_chunks(directory: Path) -> list[tuple[Path,dict]]:
    result=[]
    for p in sorted(directory.rglob("chunk.json")):
        item=json.loads(p.read_text())
        video=p.parent/item["video_path"]
        if sha(video)!=item["video_sha256"]:raise ValueError(f"Encoded shard checksum failed: {video}")
        if sha(p.parent/"manifest.json")!=item["native_manifest_sha256"]:raise ValueError("Native manifest identity changed in transit")
        if sha(p.parent/"receipt.json")!=item["native_receipt_sha256"]:raise ValueError("Blender receipt identity changed in transit")
        result.append((p,item))
    return result


def concat_line(path: Path) -> str:
    # ffmpeg concat format has its own quoting rules; no shell is involved.
    return "file '"+str(path.resolve()).replace("'","'\\''")+"'\n"


def soundtrack(episode: str, out: Path, duration: float) -> dict:
    from audio import generate
    return generate(episode,out,duration)


def mux_clip(video: Path, wav: Path, output: Path, start: int, end: int) -> dict:
    n=end-start
    command(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-y","-i",str(video),"-ss",f"{start/FPS:.9f}","-i",str(wav),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-ac","2","-frames:v",str(n),"-t",f"{n/FPS:.9f}","-color_range","tv","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709","-video_track_timescale","30000","-movflags","+faststart",str(output)])
    return probe_video(output,n,True)


def collect_proof(a) -> dict:
    from PIL import Image,ImageDraw,ImageFont
    request=json.loads(a.request.read_text())
    if request["mode"]!="proof":raise ValueError("Proof collector requires proof mode")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    chunks=discover_chunks(a.artifacts)
    entries=[]
    frame_paths={}
    priority_frames={}
    # Native and compact artifacts both contain manifests. Only the former has
    # pixels; select actual native frames and deduplicate their matching hashes.
    for p in sorted(a.artifacts.rglob("manifest.json")):
        m=json.loads(p.read_text())
        if not m.get("frames"):continue
        first=p.parent/f'{int(m["frames"][0]["frame"]):06d}.png'
        if not first.exists():continue
        native_manifest(p.parent,check_bytes=True)
        episode=episode_id(m["episode"])
        ids=[int(q["frame"]) for q in m["frames"]]
        if len(ids)<=12 or ids!=list(range(ids[0],ids[-1]+1)):
            priority_frames.setdefault(episode,set()).update(ids)
        for q in m["frames"]:
            key=(episode,int(q["frame"]))
            if key in frame_paths and frame_paths[key][1]!=q["sha256"]:raise ValueError("Conflicting proof frames")
            frame_paths[key]=(p.parent/f'{int(q["frame"]):06d}.png',q["sha256"])
    font_path=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    font=ImageFont.truetype(str(font_path),18) if font_path.exists() else ImageFont.load_default()
    with tempfile.TemporaryDirectory(prefix="stickman-proof-audio-") as temp:
        scores={}
        for p,item in chunks:
            episode=item["episode"]
            if episode not in scores:
                module=importlib.import_module(f"stickman.ep{episode}")
                wav=Path(temp)/f"EP{episode}.wav"
                soundtrack(episode,wav,float(module.DURATION));scores[episode]=wav
            name=f'EP{episode}_F{item["start"]:06d}_F{item["end"]-1:06d}_PROOF.mp4'
            checked=mux_clip(p.parent/item["video_path"],scores[episode],out/name,item["start"],item["end"])
            entries.append({"episode":episode,"start":item["start"],"end":item["end"],"path":name,"sha256":sha(out/name),"validation":checked})
    for episode in sorted({key[0] for key in frame_paths}):
        ids=sorted(key[1] for key in frame_paths if key[0]==episode)
        # Preserve the deliberately chosen story stills. Sampling the combined
        # list by index would let one 90-frame motion window crowd out later
        # action beats. Add only a few representative motion poses to the board.
        selected=set(priority_frames.get(episode,set()))
        for _,item in chunks:
            if item["episode"]!=episode:continue
            for frame in (item["start"],(item["start"]+item["end"]-1)//2,item["end"]-1):
                if (episode,frame) in frame_paths:selected.add(frame)
        if not selected:
            selected={ids[round(i*(len(ids)-1)/min(11,len(ids)-1))] for i in range(min(12,len(ids)))} if len(ids)>1 else set(ids)
        selected=sorted(selected)
        if len(selected)>20:selected=[selected[round(i*(len(selected)-1)/19)] for i in range(20)]
        cols=min(4,len(selected));rows=math.ceil(len(selected)/cols)
        sheet=Image.new("RGB",(cols*284,rows*520),(11,18,29));draw=ImageDraw.Draw(sheet)
        for i,frame in enumerate(selected):
            x=(i%cols)*284+7;y=(i//cols)*520
            with Image.open(frame_paths[(episode,frame)][0]) as im:
                sheet.paste(im.convert("RGB").resize((270,480),Image.Resampling.LANCZOS),(x,y+32))
            draw.text((x,y+6),f"EP{episode}  {frame/FPS:.3f}s  F{frame}",font=font,fill=(232,241,249))
        contact=f"EP{episode}_NATIVE_PROOF_CONTACT.jpg"
        sheet.save(out/contact,quality=94,subsampling=0)
        # Preserve two full-size inspection frames as well as the review sheet.
        for frame in sorted({selected[0],selected[len(selected)//2]}):
            shutil.copyfile(frame_paths[(episode,frame)][0],out/f"EP{episode}_F{frame:06d}_NATIVE.png")
        entries.append({"episode":episode,"contact_sheet":contact,"native_frames_available":len(ids),"displayed_frames":selected})
    result={"stage":"NATIVE_PROOF_REVIEW_REQUIRED","final_count":0,"github_sha":os.environ.get("GITHUB_SHA"),"github_run_id":os.environ.get("GITHUB_RUN_ID"),"request_sha256":sha(a.request),"native_profile":{"width":WIDTH,"height":HEIGHT,"fps":FPS},"outputs":entries,"note":"Contact sheets resize genuine native Blender frames for inspection. Videos contain the original synchronized authored soundtrack. Workflow success is not a visual or motion approval."}
    write_json(out/"PROOF_INDEX.json",result)
    return result


def assemble_final(a) -> dict:
    request=json.loads(a.request.read_text())
    if request["mode"]!="full":raise ValueError("Final assembly requires full mode")
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    chunks=discover_chunks(a.artifacts)
    if not chunks:raise ValueError("No encoded native shards found")
    episodes=sorted({episode_id(j["episode"]) for j in request["jobs"]})
    results=[]
    for episode in episodes:
        module=importlib.import_module(f"stickman.ep{episode}")
        count=round(float(module.DURATION)*FPS)
        selected=sorted([(p,d) for p,d in chunks if d["episode"]==episode],key=lambda q:q[1]["start"])
        cursor=0;identity=None
        for p,item in selected:
            if item["start"]!=cursor:raise ValueError(f"EP{episode} gap/overlap at {cursor}")
            cursor=item["end"]
            signature=json.dumps(item["source_sha256"],sort_keys=True)
            if identity is None:identity=signature
            elif identity!=signature:raise ValueError("Mixed source identities across final shards")
            if os.environ.get("GITHUB_SHA") and item.get("github_sha")!=os.environ["GITHUB_SHA"]:
                raise ValueError("Shard commit mismatch; cross-commit reuse requires an explicit independent equivalence check")
        if cursor!=count:raise ValueError(f"Incomplete EP{episode}: {cursor}/{count}")
        wav=out/f"EP{episode}_ORIGINAL_SCORE.wav"
        audio_receipt=soundtrack(episode,wav,float(module.DURATION))
        title=re.sub(r"[^A-Z0-9]+","_",str(module.TITLE).upper()).strip("_")
        filename=f"EP{episode}_{title}_1080P30.mp4"
        with tempfile.TemporaryDirectory(prefix="stickman-assembly-") as temp:
            listing=Path(temp)/"concat.txt"
            listing.write_text("".join(concat_line(p.parent/d["video_path"]) for p,d in selected))
            command(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-y","-f","concat","-safe","0","-i",str(listing),"-i",str(wav),"-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","256k","-ar","48000","-ac","2","-frames:v",str(count),"-t",f"{count/FPS:.9f}","-color_range","tv","-colorspace","bt709","-color_trc","bt709","-color_primaries","bt709","-video_track_timescale","30000","-movflags","+faststart",str(out/filename)])
        checked=probe_video(out/filename,count,True)
        # Audio gets one explicit decode check; probe_video already decoded and
        # counted the entire video, so do not decode that stream a second time.
        command(["ffmpeg","-hide_banner","-loglevel","error","-xerror","-i",str(out/filename),"-map","0:a:0","-f","null","-"])
        record={"episode":episode,"title":module.TITLE,"filename":filename,"sha256":sha(out/filename),"bytes":(out/filename).stat().st_size,"validation":checked,"audio":audio_receipt,"source_sha256":json.loads(identity),"shards":[{"start":d["start"],"end":d["end"],"video_sha256":d["video_sha256"],"manifest_sha256":d["native_manifest_sha256"]} for _,d in selected],"status":"TECHNICAL_CANDIDATE_PENDING_VISUAL_MOTION_REVIEW"}
        write_json(out/f"EP{episode}_ASSEMBLY_RECEIPT.json",record)
        results.append(record)
    result={"stage":"FULL_NATIVE_TECHNICAL_CANDIDATE","github_sha":os.environ.get("GITHUB_SHA"),"github_run_id":os.environ.get("GITHUB_RUN_ID"),"request_sha256":sha(a.request),"episodes":results,"aesthetic_approval":"pending real-time image/motion/audio review; not implied by a successful workflow"}
    write_json(out/"ASSEMBLY_INDEX.json",result)
    return result


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    c=sub.add_parser("chunk")
    c.add_argument("--frames",type=Path,required=True);c.add_argument("--out",type=Path,required=True)
    c.add_argument("--episode",required=True);c.add_argument("--start",type=int,required=True);c.add_argument("--end",type=int,required=True)
    for name in ("proof","final"):
        q=sub.add_parser(name);q.add_argument("--artifacts",type=Path,required=True);q.add_argument("--request",type=Path,required=True);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    r=encode_chunk(a) if a.command=="chunk" else collect_proof(a) if a.command=="proof" else assemble_final(a)
    if a.command=="chunk":print(json.dumps({"episode":r["episode"],"start":r["start"],"end":r["end"],"video_sha256":r["video_sha256"]}))
    else:print(json.dumps({"stage":r["stage"],"outputs":len(r.get("outputs",r.get("episodes",[])))}))


if __name__=="__main__":main()
