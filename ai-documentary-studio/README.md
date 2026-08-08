# AI Documentary Studio — Self-Hosted Build Package

An enterprise-grade, fully self-hosted pipeline that produces one original long-form
documentary on a schedule, uploads to YouTube, and packages a Rumble bundle — using a
100% free/local stack (n8n + FFmpeg + Ollama + Edge-TTS + Faster-Whisper + local
Stable Diffusion/FLUX or Pollinations).

> **Why self-hosted?** FFmpeg, Ollama, local image models, Edge-TTS and Faster-Whisper
> all need shell/binary + GPU access. Managed n8n Cloud cannot run them. This package
> targets **self-hosted n8n in Docker** where the Execute Command node and a shared
> render volume are available.

---

## 1. High-level architecture

```
                          ┌─────────────────────────────────────────────┐
                          │                 n8n (orchestrator)           │
                          │   Schedule ► Agents ► Quality Gates ► Publish │
                          └───────┬───────────────┬───────────────┬──────┘
                                  │               │               │
            ┌─────────────────────┘               │               └───────────────────┐
            ▼                                      ▼                                    ▼
   ┌────────────────┐                    ┌──────────────────┐                 ┌──────────────────┐
   │  Ollama (LLM)  │                    │  Media services  │                 │  Render worker   │
   │  Qwen/Gemma/   │                    │  Edge-TTS (voice)│                 │  FFmpeg (CPU/GPU)│
   │  Llama         │                    │  Faster-Whisper  │                 │  Ken Burns,      │
   │  research,     │                    │  (subtitles)     │                 │  transitions,    │
   │  script, SEO   │                    │  SD/FLUX or      │                 │  subtitles,      │
   │  fact-check    │                    │  Pollinations    │                 │  loudnorm, x264  │
   └────────────────┘                    │  (images/clips)  │                 └──────────────────┘
                                         └──────────────────┘
                                  │
                    Free data sources (HTTP): Wikimedia Commons, OpenStreetMap,
                    Pixabay/Mixkit music, Wikipedia REST
                                  │
                                  ▼
                     Shared volume  /data/renders/<video_id>/
                                  │
                                  ▼
                  YouTube Data API upload  +  Rumble package folder
                                  │
                                  ▼
                  Analytics learning loop (YouTube Analytics ► Ollama ► notes DB)
```

## 2. Component roles

| Layer | Tool | Purpose |
|---|---|---|
| Orchestration | **n8n** (self-hosted, queue mode optional) | schedule, agent chaining, quality gates, publish |
| Reasoning | **Ollama** (Qwen2.5 / Gemma2 / Llama3.1) | research synthesis, script, fact-check, scene plan, SEO |
| Voice | **Edge-TTS** (or Piper for fully offline) | narration WAV per scene + full track |
| Subtitles | **Faster-Whisper** | transcribe narration → SRT/ASS |
| Images | **Stable Diffusion / FLUX (ComfyUI)** or **Pollinations** | per-scene stills for Ken Burns |
| Optional clips | **SD Video / AnimateDiff** or a clip API | short motion inserts |
| Maps | **OpenStreetMap** static tiles | geographic context frames |
| Stock/archive | **Wikimedia Commons** | public-domain / CC imagery |
| Music | **Pixabay Music / Mixkit** | royalty-free background bed |
| Assembly | **FFmpeg** | Ken Burns, motion graphics, transitions, subtitles, intro/outro, loudnorm, H.264/AAC |
| Publish | **YouTube Data API v3** | upload + metadata + thumbnail |
| Rumble | packaged folder | manual/API upload bundle |
| Learning | **YouTube Analytics API** → Ollama | retention/CTR feedback into prompt notes |

## 3. Files in this package

| File | What it is |
|---|---|
| `docker-compose.yml` | Full stack: n8n, Ollama, ComfyUI, TTS/ASR sidecar, FFmpeg worker |
| `.env.example` | All secrets/config (copy to `.env`) |
| `folder-structure.md` | On-disk layout of the shared render volume |
| `ffmpeg-templates.md` | Copy-paste FFmpeg commands (Ken Burns, subs, loudnorm, concat, thumbnail) |
| `prompt-library.md` | System + user prompts for every agent |
| `n8n-workflow-spec.md` | Node-by-node spec of the four workflows |
| `agents-and-quality-gates.md` | Agent contracts (I/O JSON) + reject rules |
| `image-generation.md` | Pollinations / ComfyUI / Commons+OSM options |
| `library-assets.md` | Intro/outro + lower-third FFmpeg recipes |
| `smoke-test.sh` | End-to-end media-worker test before wiring n8n |
| `QUICKSTART.md` | 7-phase deployment checklist |
| `SETUP.md` | Step-by-step deployment + credential setup |
| `media-worker/` | FastAPI sidecar (TTS/ASR/FFmpeg over HTTP) |
| `workflows/` | Importable n8n workflow JSON skeletons (WF1–WF4) |

## 4. Realistic cadence

Per your choice: **one 5–8 min documentary, weekly/occasionally** (not daily).
Long-form daily is not viable on a single render host — an 8-min render with dozens of
Ken Burns stills + Whisper + loudnorm is CPU/GPU-heavy and can take 20–90 min per video.
Weekly cadence keeps one render host comfortable. Scale to daily only with a GPU render
farm + queue-mode n8n workers.

See `SETUP.md` to deploy.
