# Deployment status & known tuning spots

Last updated: 2026-08-08. This file tracks what is done, what is untested, and the
specific spots that will likely need adjustment when you deploy on your own host.

## Status summary

| Area | State |
|---|---|
| Repository package (25 files) | ✅ Pushed to `main` under `ai-documentary-studio/` |
| Architecture, docs, prompts, quality gates | ✅ Complete |
| docker-compose, .env.example, media-worker (app.py + Dockerfile) | ✅ Complete, **untested on a host** |
| FFmpeg templates, intro/outro recipes, smoke-test.sh | ✅ Complete, **unrun** |
| Caddy reverse-proxy config | ✅ Complete, **unrun** |
| ComfyUI Asset Generator graph + integration doc | ✅ Complete, **unrun** |
| WF1 skeleton (`WF1-production-qc-publish.json`) | ✅ Imports cleanly |
| WF1 full (`WF1-production-qc-publish-full.json`) | ✅ Built, **NOT run end-to-end** — see tuning spots |
| WF2 / WF3 / WF4 | ✅ Skeletons, wire per `n8n-workflow-spec.md` |
| Deployment on a real host (QUICKSTART phases 1–7) | ⬜ Not started — needs your server |

> Nothing in this package has been executed against FFmpeg / Ollama / ComfyUI /
> Edge-TTS / Faster-Whisper. It is correct-by-construction but must be proven on
> the host with `smoke-test.sh` and a first manual WF1 run.

## Known tuning spots in WF1-full (fix on your host)

### 1. "Save Scene Image" — binary write method
The node currently writes the downloaded PNG to disk via a base64 heredoc in an
Execute Command node. Depending on how your n8n build returns the HTTP binary,
prefer replacing it with a **Write Binary File** node:
- Set the HTTP "Generate Scene Image" node response to **File**.
- Add a **Write Binary File** node writing `$binary.data` to
  `/data/renders/<video_id>/03_assets/images/scene_XX.png`.
This is more robust than shell base64 round-tripping.

### 2. "YouTube Upload" — file source + metadata mapping
n8n's YouTube node cannot read a server path directly. Before it:
- Add a **Read Binary File** node reading `06_render/final.mp4`.
- Point the YouTube node's file/binary property at that node's output.
- Map `description` and `tags` from the "SEO Metadata (Ollama)" node
  (`JSON.parse($json.message.content).description` / `.tags`).
- Set the thumbnail in a follow-up step (YouTube "set thumbnail") using
  `07_thumb/thumbnail.png`.

### 3. Music bed
`Mix Music Bed` references `_library/music/ambient_history_01.mp3`. Either seed
that file, or wire the Pixabay download step so `Pick Music Bed` returns a real
path and pass it into the mix node dynamically.

### 4. Ken Burns image aspect
`comfyui/scene-image.api.json` renders 1920×1088; the Ken Burns step scales/crops
to 1920×1080. If you switch to Pollinations (1920×1080) no crop is needed.

### 5. Execution time
A 5–8 min documentary = many sequential Ken Burns + Whisper + loudnorm steps and
can take 20–90 min. `EXECUTIONS_TIMEOUT=7200` (2h) is set in docker-compose;
raise if needed. Do a single manual run before enabling the weekly schedule.

## Deviations from the original master prompt (by design)

- **Cadence:** targets weekly 5–8 min, not daily long-form (single-host render limits).
- **Rumble:** packaged only — no public upload API; upload is manual or via
  browser automation.
- **Cloud vs self-host:** the whole stack requires self-hosted n8n; it cannot run
  on n8n Cloud (no FFmpeg / local models / shell).

## Next actions (on your host)
1. QUICKSTART phases 1–5 (host, stack up, models, library assets, credentials).
2. `smoke-test.sh` → confirm `final.mp4` + `thumbnail.png`.
3. Import `WF1-production-qc-publish-full.json`; apply tuning spots 1–3 above.
4. Manual WF1 run with a supplied `topic.json`; inspect output.
5. Import WF2/WF3/WF4, publish WF4, set it as WF1's error workflow, then enable schedules.
