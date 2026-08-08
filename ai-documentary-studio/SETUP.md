# Deployment & setup

## 0. Prerequisites
- A Linux host with Docker + Compose v2. **NVIDIA GPU + nvidia-container-toolkit** strongly
  recommended (image/video/whisper are slow on CPU).
- A domain + reverse proxy (Caddy/Traefik/Nginx) for HTTPS on n8n (needed for YouTube OAuth).
- Disk: budget 50–100 GB (models + renders). Renders volume at `/data/renders`.

## 1. Clone this package onto the host
```bash
mkdir -p /opt/ai-doc && cd /opt/ai-doc
# copy all files from this package here
cp .env.example .env && nano .env      # fill every value
mkdir -p /data/renders/_library/{music,fonts,lower_thirds,luts}
```

## 2. Build the custom n8n image (so Execute Command has the CLIs)
`media-worker/Dockerfile` handles the sidecar, but if you prefer the CLIs *inside* n8n,
build this and set `image:` for the n8n service to `ai-doc-n8n:latest`:

```dockerfile
# Dockerfile.n8n
FROM n8nio/n8n:latest
USER root
RUN apk add --no-cache ffmpeg python3 py3-pip fontconfig \
 && pip3 install --break-system-packages edge-tts faster-whisper
USER node
```
```bash
docker build -f Dockerfile.n8n -t ai-doc-n8n:latest .
```
> Alternative (recommended): keep stock n8n and call the **media-worker** over HTTP for
> ffmpeg/tts/whisper. Then n8n stays upgradeable. See `media-worker/` below.

## 3. media-worker sidecar (recommended)
Built automatically by `docker-compose.yml` (`build: ./media-worker`). It exposes
`/tts`, `/transcribe`, `/kenburns`, `/mux_audio`, `/concat`, `/mix_music`, `/burn_subs`,
`/intro_outro`, `/loudnorm`, `/thumbnail`, `/probe` over HTTP against `/data/renders`.

## 4. Bring the stack up
```bash
docker compose up -d
docker compose logs -f n8n
```

## 5. Pull Ollama models
```bash
docker compose exec ollama ollama pull qwen2.5:14b
docker compose exec ollama ollama pull llama3.1:8b
```

## 6. Prepare the library assets (one-time)
- Render `intro.mp4` and `outro.mp4` (outro must show end-screen elements) → `_library/`.
  See `library-assets.md`.
- Drop subtitle fonts (e.g. `Anton.ttf`, `DejaVuSans.ttf`) → `_library/fonts/`.
- Add a few starter music beds or rely on the Pixabay fetch step.

## 7. Credentials in n8n (Settings ▸ Credentials)
- **YouTube OAuth2** (Google Cloud project → YouTube Data API v3 enabled → OAuth client;
  add n8n callback URL). Needed for upload + analytics.
- **Pixabay API key** (free) for music search — store as an n8n credential or `.env`.
- Ollama/ComfyUI/media-worker are internal HTTP, no auth by default (keep them on the
  Docker network, not public).

## 8. Import the workflows
Import the JSON skeletons from `workflows/` (Workflows ▸ ⋯ ▸ Import from File), then wire
the TODO sections per `n8n-workflow-spec.md`. Set WF1.settings.errorWorkflow = WF4
**after** publishing WF4.

## 9. First run
- Run the media-worker `smoke-test.sh` first.
- Trigger WF1 manually with a supplied `topic.json`.
- Watch `/data/renders/<video_id>/` populate stage by stage.
- Inspect `final.mp4` before enabling the schedule.
- Enable schedules on WF1/WF2/WF3 once a clean end-to-end run passes all gates.

## 10. Scaling notes
- Weekly 5–8 min: single host is fine.
- Daily / multiple/day: switch n8n to **queue mode** (workers + Redis), add a GPU render
  queue, and parallelize per-scene image/clip generation.

---

## Cost
This stack is **free of per-video API cost** (local models + free data sources). Your only
costs are the **host/GPU** (self-run or rented, e.g. a GPU VPS) and electricity/bandwidth.
That's the key advantage over the Runway/JSON2Video Cloud path.
