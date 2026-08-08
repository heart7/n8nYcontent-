# FFmpeg command templates

All commands assume CWD `/data/renders/<video_id>` and fonts in `/data/renders/_library/fonts`.
Run them from the n8n **Execute Command** node (self-hosted) or the media-worker HTTP API.

---

## 1. Ken Burns still → clip (zoom-in)

Turns a single still into an N-second motion clip at 1080p/30fps. `d=` = frames = sec×fps.

```bash
ffmpeg -y -loop 1 -i 03_assets/images/scene_01.png \
  -vf "scale=8000:-1,zoompan=z='min(zoom+0.0015,1.5)':d=372:s=1920x1080:fps=30, \
       format=yuv420p" \
  -t 12.4 -r 30 06_render/clips/scene_01.mp4
```

Zoom-out variant: `z='if(lte(zoom,1.0),1.5,max(1.001,zoom-0.0015))'`.
Pan variant: add `x='iw/2-(iw/zoom/2)+sin(in/60)*80'` inside zoompan.

## 2. Burn a scene's narration audio onto its clip

```bash
ffmpeg -y -i 06_render/clips/scene_01.mp4 -i 04_voice/scene_01.wav \
  -c:v copy -c:a aac -b:a 192k -shortest 06_render/clips/scene_01_av.mp4
```

## 3. Add a motion-graphic lower-third overlay (with alpha)

```bash
ffmpeg -y -i 06_render/clips/scene_01_av.mp4 -i _library/lower_thirds/title_bar.mov \
  -filter_complex "[0:v][1:v]overlay=40:H-h-60:enable='between(t,1,5)'" \
  -c:a copy 06_render/clips/scene_01_lt.mp4
```

## 4. Concatenate all scene clips (concat demuxer)

Build `06_render/list.txt`:
```
file 'clips/scene_01_av.mp4'
file 'clips/scene_02_av.mp4'
...
```
Then:
```bash
ffmpeg -y -f concat -safe 0 -i 06_render/list.txt -c copy 06_render/body.mp4
```
(If codecs/params differ, re-encode instead of `-c copy`.)

## 5. Crossfade transitions between two clips (xfade)

```bash
ffmpeg -y -i clips/scene_01_av.mp4 -i clips/scene_02_av.mp4 \
  -filter_complex "[0][1]xfade=transition=fade:duration=0.8:offset=11.6, \
                   acrossfade=d=0.8" out.mp4
```

## 6. Mix a continuous background music bed under narration (ducking)

`sidechaincompress` ducks music when narration is present.

```bash
ffmpeg -y -i 06_render/body.mp4 -i _library/music/ambient_history_01.mp3 \
  -filter_complex "[1:a]volume=0.25[m]; \
     [0:a][m]sidechaincompress=threshold=0.03:ratio=8:attack=200:release=800[a]" \
  -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k 06_render/body_music.mp4
```

## 7. Burn styled subtitles (ASS) into the video

```bash
ffmpeg -y -i 06_render/body_music.mp4 \
  -vf "ass=05_subs/captions.ass:fontsdir=_library/fonts" \
  -c:a copy 06_render/body_subs.mp4
```

## 8. Prepend intro + append outro (end screen)

```bash
# list_final.txt:
#   file '_library/intro.mp4'
#   file '06_render/body_subs.mp4'
#   file '_library/outro.mp4'
ffmpeg -y -f concat -safe 0 -i 06_render/list_final.txt \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k 06_render/full.mp4
```

## 9. Loudness normalization to broadcast target (EBU R128, -14 LUFS for YouTube)

Two-pass for accuracy:
```bash
# Pass 1 — measure
ffmpeg -i 06_render/full.mp4 -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null -
# Pass 2 — apply (plug measured values in)
ffmpeg -y -i 06_render/full.mp4 \
  -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=<mi>:measured_TP=<mtp>:measured_LRA=<mlra>:measured_thresh=<mth>:offset=<off>:linear=true" \
  -c:v copy -c:a aac -b:a 192k 06_render/final.mp4
```

## 10. Thumbnail composition (grab frame + overlay title text)

```bash
ffmpeg -y -ss 8 -i 06_render/final.mp4 -frames:v 1 07_thumb/base.png
ffmpeg -y -i 07_thumb/base.png \
  -vf "drawtext=fontfile=_library/fonts/Anton.ttf:text='ROMAN ROADS':fontcolor=white: \
       fontsize=120:borderw=6:bordercolor=black:x=(w-tw)/2:y=h-th-80" \
  07_thumb/thumbnail.png
```

## 11. QC probes for quality gates

```bash
# Duration + stream sanity
ffprobe -v error -show_entries format=duration:stream=codec_type -of json 06_render/final.mp4
# Integrated loudness re-check (audio gate)
ffmpeg -i 06_render/final.mp4 -af loudnorm=print_format=json -f null - 2>&1 | tail -20
# A/V sync heuristic: compare video duration vs narration_full.wav duration (< 0.5s drift)
```

Output spec for YouTube/Rumble: **H.264 High profile, yuv420p, 1920×1080, 30fps,
CRF 18, AAC 192k, -14 LUFS.**
