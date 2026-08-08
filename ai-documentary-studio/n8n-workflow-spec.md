# n8n workflow specification (self-hosted)

Four workflows, mirroring your existing Cloud set but re-targeted to the local stack.
On self-hosted n8n, the **Execute Command** node runs ffmpeg/edge-tts/faster-whisper, and
**HTTP Request** nodes call Ollama, ComfyUI, OSM, Commons, Pixabay, and the media-worker.

---

## WF1 — Documentary Production, QC & Publish  (main)

**Trigger:** Schedule (weekly, e.g. Mon 06:00). Also a Manual Trigger for on-demand.

| # | Node | Type | Notes |
|---|---|---|---|
| 1 | Schedule | Schedule Trigger | weekly cadence |
| 2 | Init Video | Set / Code | build `video_id`, create folder tree, write `topic.json`, init `manifest.json` |
| 3 | Trend Intelligence | HTTP → Ollama | `/api/chat`, model `OLLAMA_MODEL_MAIN` |
| 4 | Topic Manager | HTTP → Ollama | picks topic (skip if topic supplied) |
| 5 | Research | HTTP → Ollama + Wikipedia REST | facts + sources |
| 6 | Fact Checker | HTTP → Ollama (`OLLAMA_MODEL_FACT`) | second model |
| 7 | Gate: facts | IF | `pass===true` else → Reject |
| 8 | Script Writer | HTTP → Ollama | scenes[] + mandatory end screen line |
| 9 | Scene Planner | HTTP → Ollama | asset_type + kenburns per scene |
| 10 | Style Selector | HTTP → Ollama | one of 4 styles |
| 11 | Asset Generator | HTTP → ComfyUI / Pollinations / OSM / Commons | per-scene images (loop) |
| 12 | Voice Generator | Execute Command / media-worker /tts | `edge-tts` per scene → wav |
| 13 | Music Selector + fetch | HTTP → Ollama + Pixabay | download bed |
| 14 | Build Ken Burns clips | Execute Command / media-worker /kenburns | ffmpeg template #1–#3 per scene (loop) |
| 15 | Concat body | Execute Command / /concat | template #4/#5 |
| 16 | Mix music | Execute Command / /mix_music | template #6 |
| 17 | Subtitles | Execute Command / /transcribe + /burn_subs | faster-whisper → SRT→ASS, template #7 |
| 18 | Intro/Outro + encode | Execute Command / /intro_outro | template #8 |
| 19 | Loudnorm | Execute Command / /loudnorm | template #9 (two-pass) → final.mp4 |
| 20 | Thumbnail | Execute Command / /thumbnail | template #10 |
| 21 | SEO | HTTP → Ollama | metadata.json |
| 22 | QUALITY GATES | Code / Switch | all 6 gates; fail → Reject branch |
| 23 | Approval (optional) | Send email / Wait webhook | human OK before publish |
| 24 | YouTube Upload | YouTube node (OAuth2) | video + set thumbnail + metadata |
| 25 | Rumble Package | Execute Command / Write Files | copy final+thumb+captions+metadata.txt to `09_publish/rumble_package/` |
| 26 | Finalize | Code | manifest `status=published`, write youtube_result.json |
| R | Reject | Set + Notify | manifest `status=rejected`, reason, stop |

**Settings:** `errorWorkflow` = WF4; execution timeout 2h; save successful + failed
executions.

---

## WF2 — Discovery & Scoring

**Trigger:** Schedule (daily). Pulls candidate topics (RSS/Reddit/Wikipedia trending),
scores them with Ollama for evergreen + source-coverage + niche fit, writes a ranked
`topics_queue` (Postgres table or JSON on disk). WF1's Topic Manager pops the top item.

## WF3 — Pattern Analysis & Learning

**Trigger:** Schedule (weekly, before WF1). Calls YouTube Analytics API for last N videos,
runs Trend Intelligence + Analytics agents, appends `_analytics/learnings.jsonl`, updates
a `prompt_adjustments` record consumed by WF1.

## WF4 — Error Handler

**Trigger:** Error Trigger. Writes `_analytics/errors.jsonl` (video_id, node, message,
stack, stage), sends notification, and — if the failure is mid-render — leaves partial
files intact so WF1 can resume.

---

## Node config notes

- **Ollama HTTP:** `POST {{OLLAMA_HOST}}/api/chat` body `{ "model": "...", "messages":[
  {"role":"system","content":"..."},{"role":"user","content":"..."}], "format":"json",
  "stream": false }`. Read `.message.content`, JSON.parse it.
- **Execute Command:** always `cd /data/renders/{{video_id}} && <cmd>`; capture stdout;
  fail the node on non-zero exit so gates catch it.
- **Loops:** use Split In Batches (or Loop Over Items) for per-scene image/voice/clip
  steps to bound memory; write each output to disk immediately (durable, resumable).
- **Binaries in the n8n container:** requires the custom image (see SETUP.md). Verify with
  an Execute Command `ffmpeg -version && edge-tts --version && python3 -c "import faster_whisper"`.
- **YouTube quota:** uploads cost ~1600 quota units each; default daily quota 10000 →
  fine for weekly. Analytics reads are cheap.
- **Rumble:** no public upload API — WF1 only *packages* the bundle; upload is manual or
  via a browser-automation step you run separately.
