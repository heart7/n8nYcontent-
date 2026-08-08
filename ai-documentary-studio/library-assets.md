# Building the reusable `_library/` assets (one-time)

These are rendered once and reused by every video. Put outputs in
`/data/renders/_library/`. Adjust brand text/colors/fonts to your channel.

Assumptions: 1920×1080, 30fps, H.264/AAC (must match scene clips so concat `-c copy` works).
Fonts live in `_library/fonts/` (e.g. `Anton.ttf` for titles, `DejaVuSans.ttf` for body).

---

## 1. Intro (branded, ~5s)

```bash
cd /data/renders/_library
ffmpeg -y -f lavfi -i color=c=0x0B1E33:s=1920x1080:d=5:r=30 \
  -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 \
  -vf "drawtext=fontfile=fonts/Anton.ttf:text='BEYOND THE MAP':fontcolor=white:\
fontsize=140:x=(w-tw)/2:y=(h-th)/2:alpha='if(lt(t,2),t/2,1)':borderw=4:bordercolor=black,\
drawtext=fontfile=fonts/DejaVuSans.ttf:text='Original Documentaries':fontcolor=0xC9D6E5:\
fontsize=48:x=(w-tw)/2:y=(h/2)+110:alpha='if(lt(t,2.5),max(0\,(t-1)/1.5),1)'" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -t 5 \
  -c:a aac -b:a 192k -shortest intro.mp4
```

---

## 2. Outro / end screen (~18s) — MANDATORY subscribe elements

```bash
cd /data/renders/_library
ffmpeg -y -f lavfi -i color=c=0x0B1E33:s=1920x1080:d=18:r=30 \
  -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000 \
  -vf "drawtext=fontfile=fonts/Anton.ttf:text='THANKS FOR WATCHING':fontcolor=white:\
fontsize=110:x=(w-tw)/2:y=140:borderw=4:bordercolor=black,\
drawtext=fontfile=fonts/DejaVuSans.ttf:text='Like • Comment • Subscribe':fontcolor=0xFFD166:\
fontsize=64:x=(w-tw)/2:y=300,\
drawbox=x=140:y=520:w=520:h=300:color=0xFFFFFF@0.10:t=fill,\
drawtext=fontfile=fonts/DejaVuSans.ttf:text='Subscribe':fontcolor=white:fontsize=44:\
x=140+(520-tw)/2:y=520+(300-th)/2,\
drawbox=x=1260:y=520:w=520:h=300:color=0xFFFFFF@0.10:t=fill,\
drawtext=fontfile=fonts/DejaVuSans.ttf:text='Watch Next':fontcolor=white:fontsize=44:\
x=1260+(520-tw)/2:y=520+(300-th)/2" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -t 18 \
  -c:a aac -b:a 192k -shortest outro.mp4
```

The two `drawbox` rectangles mark the **Subscribe** (left) and **Watch Next** (right)
zones for YouTube end-screen elements. Quality gate: the pipeline rejects a render whose
`list_final.txt` does not include `outro.mp4`.

---

## 3. Lower-third title bar (reusable overlay)

```bash
cd /data/renders/_library/lower_thirds
ffmpeg -y -f lavfi -i color=c=black@0.0:s=1920x1080:d=1 \
  -vf "drawbox=x=40:y=880:w=900:h=140:color=0x0B1E33@0.75:t=fill" \
  -frames:v 1 title_bar.png
```

---

## 4. Fonts & music (drop-in)

- Fonts: download `Anton` (titles); `DejaVuSans` ships in the media-worker image.
- Music: the Music Selector step queries Pixabay → `_library/music/`. Seed a couple
  manually so early runs aren't blocked.

---

## 5. Verify library consistency

```bash
for f in intro.mp4 outro.mp4; do
  ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,pix_fmt \
    -of default=noprint_wrappers=1 /data/renders/_library/$f; echo "---"; done
```
Target: `h264 / 1920 / 1080 / 30/1 / yuv420p` + `aac`.
