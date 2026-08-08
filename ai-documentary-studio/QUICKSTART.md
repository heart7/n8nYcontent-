# Quick-start checklist (self-hosted)

Follow in order. Full detail in `SETUP.md`.

## Phase 1 — Host
- [ ] Provision a Linux host with Docker + Compose v2 (GPU VPS recommended: RTX 4090 / A10-class).
- [ ] Install nvidia-container-toolkit (for GPU: image models + whisper).
- [ ] Point a domain at the host; set up HTTPS reverse proxy (Caddy/Traefik) for n8n (needed for YouTube OAuth).
- [ ] `mkdir -p /data/renders/_library/{music,fonts,lower_thirds,luts}`

## Phase 2 — Stack up
- [ ] Copy this package to `/opt/ai-doc`; `cp .env.example .env` and fill every value.
- [ ] `openssl rand -hex 32` → `N8N_ENCRYPTION_KEY`.
- [ ] `docker compose up -d`
- [ ] `docker compose exec ollama ollama pull qwen2.5:14b && ollama pull llama3.1:8b`
- [ ] `curl localhost:8090/health` → media-worker OK.

## Phase 3 — Library assets (one-time)
- [ ] Put fonts in `_library/fonts/` (Anton.ttf + DejaVuSans.ttf).
- [ ] Render `intro.mp4` + `outro.mp4` per `library-assets.md` (outro MUST show subscribe/end-screen zones).
- [ ] Seed 1–2 music beds in `_library/music/`.
- [ ] Verify codec consistency (h264/1920x1080/30fps/yuv420p/aac).

## Phase 4 — Prove the render chain (no n8n yet)
- [ ] `MEDIA=http://localhost:8090 ./smoke-test.sh`
- [ ] Confirm `final.mp4` + `thumbnail.png` look right. Fix any endpoint errors here — cheaper than debugging inside n8n.

## Phase 5 — Credentials in n8n
- [ ] YouTube OAuth2 (Google Cloud → YouTube Data API v3 + OAuth client + n8n callback URL).
- [ ] Pixabay API key (music search).
- [ ] Confirm internal HTTP reachability: Ollama / ComfyUI / media-worker on the Docker network.

## Phase 6 — Build workflows
- [ ] Import + publish WF4 (Error Handler) first.
- [ ] Import WF1; open Settings ▸ set **Error Workflow = WF4**.
- [ ] Import WF2 + WF3.
- [ ] Wire the TODO sticky-note sections per `n8n-workflow-spec.md` + `prompt-library.md`.
- [ ] Manual-trigger WF1 with a supplied `topic.json`; watch `/data/renders/<video_id>/` populate.
- [ ] Inspect `final.mp4`; only then enable the weekly schedule.

## Phase 7 — Operate
- [ ] Weekly cadence for 5–8 min long-form on a single host.
- [ ] Watch the first few runs; tune prompts + Ken Burns pacing.
- [ ] For daily/scale: n8n queue mode (Redis + workers) + GPU render queue + parallel scene gen.
