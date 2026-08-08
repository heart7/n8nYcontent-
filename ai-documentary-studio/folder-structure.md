# On-disk folder structure (shared render volume)

Mounted identically into `n8n`, `comfyui`, and `media-worker` at `/data/renders`.

```
/data/renders/
├── _library/                         # reusable, not per-video
│   ├── intro.mp4                     # branded intro (pre-rendered once)
│   ├── outro.mp4                     # end screen / subscribe outro
│   ├── lower_thirds/                 # motion-graphic overlays (PNG/APNG/MOV+alpha)
│   ├── fonts/                        # subtitle + title fonts (.ttf)
│   ├── music/                        # downloaded Pixabay/Mixkit beds
│   └── luts/                         # optional color grade LUTs
│
├── <video_id>/                       # one folder per documentary (e.g. 2026-08-05_roman-roads)
│   ├── 00_input/
│   │   └── topic.json                # supplied topic + constraints
│   ├── 01_research/
│   │   ├── sources.json              # URLs + extracted facts + citations
│   │   └── research.md
│   ├── 02_script/
│   │   ├── script.json               # scenes[], narration, on-screen text, style
│   │   └── factcheck.json            # per-claim verdicts
│   ├── 03_assets/
│   │   ├── images/scene_XX.png       # SD/FLUX/Pollinations stills
│   │   ├── maps/scene_XX.png         # OSM static frames
│   │   ├── commons/                  # Wikimedia downloads + license.json
│   │   └── prompts.json              # image/clip prompts used
│   ├── 04_voice/
│   │   ├── scene_XX.wav              # per-scene narration
│   │   └── narration_full.wav
│   ├── 05_subs/
│   │   ├── captions.srt
│   │   └── captions.ass              # styled for burn-in
│   ├── 06_render/
│   │   ├── clips/scene_XX.mp4        # Ken Burns per-scene renders
│   │   ├── body.mp4                  # concatenated scenes
│   │   └── final.mp4                 # intro+body+outro, loudnorm, H.264/AAC
│   ├── 07_thumb/
│   │   └── thumbnail.png
│   ├── 08_seo/
│   │   └── metadata.json             # title, description, tags, chapters
│   ├── 09_publish/
│   │   ├── youtube_result.json       # video id, url
│   │   └── rumble_package/           # final.mp4 + thumb + captions + metadata.txt
│   └── manifest.json                 # single source of truth for the whole run
│
└── _analytics/
    └── learnings.jsonl               # appended performance insights per published video
```

## manifest.json (per video) — canonical state object

```json
{
  "video_id": "2026-08-05_roman-roads",
  "topic": "How Roman roads shaped modern Europe",
  "status": "rendering",
  "visual_style": "heritage_documentary",
  "target_duration_sec": 420,
  "scenes": [
    { "index": 1, "narration": "...", "on_screen": "...", "image": "03_assets/images/scene_01.png",
      "voice": "04_voice/scene_01.wav", "duration_sec": 12.4, "kenburns": "zoom_in" }
  ],
  "music": "_library/music/ambient_history_01.mp3",
  "captions": "05_subs/captions.ass",
  "final": "06_render/final.mp4",
  "thumbnail": "07_thumb/thumbnail.png",
  "seo": "08_seo/metadata.json",
  "quality_gates": { "facts_ok": true, "av_sync_ok": true, "subs_present": true,
                     "thumb_present": true, "render_ok": true, "audio_ok": true },
  "youtube_url": null
}
```

Every n8n node reads/writes this manifest so the pipeline is resumable and auditable.
