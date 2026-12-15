"""Speech analysis draft for supplied references; never changes production audio."""
import os
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
import onnxruntime
onnxruntime.disable_telemetry_events()

import hashlib
import json
from pathlib import Path
import time
import subprocess
import numpy as np

from faster_whisper import WhisperModel

ROOT=Path(__file__).resolve().parents[1]


def main():
    model=WhisperModel('small.en',device='cpu',compute_type='int8',cpu_threads=2,local_files_only=True,
        download_root='/tmp/minecraft_hybrid_runtime_8314d0049dea/asr_models')
    for video in range(1,12):
        source=ROOT/'private/audio'/f'video{video:02d}.m4a'
        target=ROOT/'specs'/f'video{video:02d}'/'speech_analysis_draft.json'
        if target.exists():continue
        start=time.monotonic()
        pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(source),'-ac','1','-ar','16000','-f','f32le','pipe:1']),dtype=np.float32)
        segments,info=model.transcribe(pcm,language='en',beam_size=5,
            word_timestamps=True,vad_filter=True,condition_on_previous_text=False,
            hallucination_silence_threshold=1.5)
        records=[]
        for segment in segments:
            records.append({'start':segment.start,'end':segment.end,'text':segment.text,
                'avg_logprob':segment.avg_logprob,'no_speech_prob':segment.no_speech_prob,
                'words':[{'start':w.start,'end':w.end,'word':w.word,'probability':w.probability}
                         for w in (segment.words or [])]})
        data={'video':video,'method':'faster-whisper 1.2.1 small.en CPU int8',
            'status':'ASR_DRAFT_NOT_AUDITORY_VERIFIED','source_audio_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'language':info.language,'duration':info.duration,'segments':records,
            'production_audio':'Original supplied audio stream retained unchanged; ASR is analysis only',
            'elapsed_seconds':time.monotonic()-start}
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps({'video':video,'segments':len(records),'seconds':data['elapsed_seconds']}),flush=True)


if __name__=='__main__':main()
