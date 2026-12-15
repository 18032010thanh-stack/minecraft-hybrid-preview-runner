# Original07 authored SFX candidate

The 22-second track is a new procedural foley design. It contains no borrowed
recordings, reference speech, music or generated visual media. The optional
dialogue in the original story spec is intentionally absent from this candidate.
It has passed technical checks; subjective audition and synchronisation review
against the rendered picture are still pending.

## Regenerate

Install the versions in `requirements-audio.txt`, with FFmpeg/ffprobe on PATH.
The measured environment used FFmpeg 7.1.6, numpy 2.3.5 and scipy 1.17.0.

```bash
python3 tools/synthesize_original07_audio.py \
  --cue-plan specs/original07_sound_cues.json \
  --out /private/scratch/MINECRAFT_ORIGINAL07_SFX_CANDIDATE_22S.wav
```

The generator also writes a JSON technical report next to the WAV. Its seed is
7007. The same environment produced the same WAV SHA-256 twice. Sample-exact
byte reproduction also depends on the dependency/FFmpeg versions.

## Sound design and timing

The cue plan has 71 sound events and one deliberate silence interval. Resonant
wood/metal transients carry the piston impacts. Filtered noise supplies travel,
return, cloth, wings and breath; no continuous tonal background is added.
Short authored cartoon clucks accompany the chicken. Event levels and small
detuning vary the repeated mechanism. Stereo positions are modest and use
positive equal-power gains so mono playback does not cancel the foley.

Each event begins on an integer 30 fps frame: 1,600 samples per frame at 48 kHz.
The peck strikes at frame 498, then the silence hold runs from frame 502 through
the boundary at 522. Relief breath follows that pause. The final manual lever
click and slow extension accompany the chicken's takeover of the machine.

For the initial visual canary (frames 400–411), use samples 640000–659200, with
the latter endpoint excluded. That is exactly 0.4 seconds. For the peck canary
(494–505), use samples 790400–809600. Do not align either segment from a rounded
whole-second offset.

## Measured candidate

- 22.000 seconds; 1,056,000 samples per channel; equivalent to 660 frames.
- Stereo 48 kHz, 24-bit PCM WAV; 6,336,102 bytes.
- Integrated loudness −20.05 LUFS; true peak −1.99 dBTP; LRA 4.7 LU.
- The central silence interval contains zero samples after normalisation.
- FFmpeg used dynamic loudness normalisation; it was not a constant gain pass.
- No visual or subjective audio approval is implied by these measurements.

The complete measured cue list, checksums and tool versions are in
`evidence/original07_audio_technical.json`. Audio media remains in private
scratch and the user's saved files; this repository stores the editable source
and technical evidence.
