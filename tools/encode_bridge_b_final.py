"""Encode native B final shot ranges and mix one continuous vanilla audio track."""
import json
import subprocess as sp
import sys
from pathlib import Path
from encode_bridge_red import WORDS, CUES, acquire

FPS=30
DURATION=44
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def encode(frames, output,a,b):
    output.parent.mkdir(parents=True,exist_ok=True)
    filters=["scale=out_color_matrix=bt709"]
    for i,(start,end,line) in enumerate(WORDS):
        if start>=b/FPS or end<a/FPS: continue
        p=output.parent/f"caption-{i}.txt"
        p.write_text(line,encoding="utf-8")
        filters.append(f"drawtext=fontfile={FONT}:textfile={p}:fontcolor=white:fontsize=58:borderw=5:bordercolor=black:box=1:boxcolor=black@0.60:boxborderw=18:x=(w-tw)/2:y=h*.84:enable='between(t,{max(0,start-a/FPS):.8f},{end-a/FPS:.8f})'")
    sp.run(["ffmpeg","-v","error","-y","-framerate",str(FPS),"-start_number",str(a),"-i",str(frames/"%05d.png"),"-frames:v",str(b-a),"-vf",",".join(filters),"-an","-c:v","libx264","-threads","4","-preset","fast","-crf","16","-g","60","-pix_fmt","yuv420p","-color_primaries","bt709","-colorspace","bt709","-color_trc","bt709",str(output)],check=True)

def audio(output):
    work=output.parent/"sounds";work.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-v","error","-y","-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
    tracks=["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[silence]"]
    labels=["[silence]"]
    for i,(t,name,vol) in enumerate(sorted(CUES),1):
        args+=["-i",str(acquire(name,work))]
        tracks.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={round(t*1000)}:all=1,volume={vol}[a{i}]")
        labels.append(f"[a{i}]")
    tracks.append("".join(labels)+f"amix=inputs={len(labels)}:normalize=0,alimiter=limit=.89:latency=1[audio]")
    args+=["-filter_complex_threads","2","-filter_complex",";".join(tracks),"-map","[audio]","-t",str(DURATION),"-c:a","aac","-b:a","192k",str(output)]
    sp.run(args,check=True)

def assemble(shots,output):
    output.parent.mkdir(parents=True,exist_ok=True)
    clips=sorted(shots.glob("B_*.mp4"))
    cursor=0
    for p in clips:
        start,end=map(int,p.stem.split("_")[1:])
        assert start==cursor, (start,cursor)
        probe=json.loads(sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,nb_frames,avg_frame_rate","-of","json",str(p)]))["streams"][0]
        assert int(probe["nb_frames"])==end-start and (probe["width"],probe["height"])==(1080,1920) and probe["avg_frame_rate"]=="30/1",probe
        cursor=end
    assert cursor==DURATION*FPS,cursor
    listing=shots/"concat.txt"
    listing.write_text("".join(f"file '{p.resolve()}'\n" for p in clips))
    mix=output.parent.parent/"B_audio.m4a";audio(mix)
    sp.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",str(listing),"-i",str(mix),"-map","0:v:0","-map","1:a:0","-c","copy","-movflags","+faststart",str(output)],check=True)
    sp.run(["ffmpeg","-v","error","-i",str(output),"-f","null","-"],check=True)
    report=json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(output)]))
    v=next(x for x in report["streams"] if x["codec_type"]=="video")
    a=next(x for x in report["streams"] if x["codec_type"]=="audio")
    assert int(v["nb_frames"])==1320 and abs(float(report["format"]["duration"])-44)<.1
    print(json.dumps({"duration":report["format"]["duration"],"frames":v["nb_frames"],"resolution":[v["width"],v["height"]],"fps":v["avg_frame_rate"],"audio":a["codec_name"],"segments":len(clips)}))

if __name__=="__main__":
    if sys.argv[1]=="encode": encode(Path(sys.argv[2]),Path(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
    elif sys.argv[1]=="assemble": assemble(Path(sys.argv[2]),Path(sys.argv[3]))
