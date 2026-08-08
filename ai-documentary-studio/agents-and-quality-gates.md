# Agents, data contracts & quality gates

## Agent pipeline order

```
1  Trend Intelligence  ─┐
2  Topic Manager        ├─► 3 Research ─► 4 Fact Checker ─►(gate)
3  Research             │
4  Fact Checker         │
5  Script Writer  ◄─────┘
6  Scene Planner
7  Style Selector
8  Asset Generator ─► (image models / OSM / Commons)
9  Voice Generator (edge-tts)
10 Music Selector ─► (Pixabay download)
11 Subtitle Generator (faster-whisper)
12 FFmpeg Editor  ─► (render clips ► body ► music ► subs ► intro/outro ► loudnorm)
13 Thumbnail Generator
14 SEO Generator
15 Publisher (YouTube upload + Rumble package)
16 Analytics & Learning (scheduled, separate workflow)
```

## Contracts

Every agent reads and writes the per-video `manifest.json`. Keep each agent's JSON small
and typed. Between LLM agents, validate with a schema node; on parse failure, re-ask once
with the error appended, then fail the run into the error workflow.

## Quality gates (hard rejects)

Implemented as an **IF / Switch** wall before Publisher. Any failure → mark manifest
`status="rejected"`, write reason, notify, stop (do NOT upload).

| Gate | Check | How |
|---|---|---|
| Facts supported | `factcheck.pass === true` and no core claim `unsupported` | Fact Checker output |
| A/V sync | `abs(video_duration - narration_duration) < 0.5s` per scene and overall | ffprobe both |
| Subtitles present | `05_subs/captions.ass` exists & non-empty & line count > 0 | fs check |
| Thumbnail present | `07_thumb/thumbnail.png` exists & > 10 KB | fs check |
| Render OK | `06_render/final.mp4` exists, ffprobe shows video+audio streams, duration ≈ target | ffprobe |
| Audio levels | integrated loudness within −14 ±1 LUFS, true peak ≤ −1.0 dBTP | loudnorm print |

## End screen (mandatory)

The Script Writer MUST end narration with the summary + comment invitation + the exact
subscribe line. The FFmpeg Editor MUST append `_library/outro.mp4` which shows end-screen
elements (subscribe button zone, next-video card area). Gate: reject if outro missing
from `list_final.txt`.

## Error handling

- Dedicated **Error Trigger** workflow: captures failed node, video_id, stage; writes to
  `_analytics/errors.jsonl`; sends a notification (email/Slack/Telegram).
- Set it as each main workflow's `settings.errorWorkflow` after publishing it.
- Renders are **resumable**: because state lives in `manifest.json` + files on disk, a
  re-run skips stages whose outputs already exist.
