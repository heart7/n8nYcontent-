# media-worker

FastAPI sidecar that lets a **stock** n8n container drive the render pipeline over HTTP
(no custom n8n image, no Execute Command node needed).

## Endpoints (all POST unless noted; paths are relative to the per-video folder)
| Endpoint | Does | Key QC field returned |
|---|---|---|
| `GET /health` | liveness | — |
| `/tts` | edge-tts narration → wav | `duration_sec` |
| `/transcribe` | faster-whisper → captions.srt + .ass | `srt`, `ass` |
| `/kenburns` | still → motion clip (zoom/pan) | `duration_sec` |
| `/mux_audio` | attach scene narration to clip | `av_sync_ok`, `av_drift_sec` |
| `/concat` | join scene clips → body | `duration_sec` |
| `/mix_music` | duck music under narration | `duration_sec` |
| `/burn_subs` | burn styled ASS subtitles | — |
| `/intro_outro` | prepend intro / append outro, encode | `duration_sec` |
| `/loudnorm` | two-pass EBU R128 → final.mp4 | `measured` |
| `/thumbnail` | grab frame + title overlay | `thumb_present`, `bytes` |
| `/probe` | ffprobe sanity for render gate | `has_video`, `has_audio`, `duration_sec` |

## n8n usage
Use an **HTTP Request** node per step: method POST, URL `{{$env.MEDIA_WORKER_URL}}/kenburns`,
JSON body from the manifest. Loop per-scene steps with **Loop Over Items**. Feed the
returned QC fields into the quality-gate Switch before Publisher.

## Security
No auth. Bind to the internal Docker network only — never publish 8090 publicly. Path
inputs are sandboxed to `/data/renders` (traversal blocked), but treat topic/script text
as untrusted and keep the service private.

## Build & run
Built automatically by the root `docker-compose.yml` (`build: ./media-worker`). Standalone:
```bash
docker build -t ai-doc-media-worker ./media-worker
docker run --rm -p 8090:8090 -v /data/renders:/data/renders ai-doc-media-worker
curl localhost:8090/health
```

## GPU note
faster-whisper uses GPU if the container sees CUDA. CPU works but is slower; drop
`--model medium` to `small`/`base` if CPU-bound.
