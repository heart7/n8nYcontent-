"""
AI Documentary Studio — media-worker sidecar
--------------------------------------------
A tiny FastAPI service that exposes TTS (edge-tts), ASR (faster-whisper), and a
whitelisted set of FFmpeg operations over HTTP, so a STOCK n8n container can drive
the render pipeline via HTTP Request nodes instead of the Execute Command node.

All file paths are relative to the shared render volume mounted at /data/renders,
which MUST be mounted identically here and in n8n (see docker-compose.yml).

Security model: no external auth by default — keep this service on the internal
Docker network ONLY. Do NOT expose port 8090 to the public internet.
"""

import json
import os
import re
import shlex
import subprocess
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

RENDERS = Path(os.environ.get("RENDERS_DIR", "/data/renders"))
DEFAULT_VOICE = os.environ.get("EDGE_TTS_VOICE", "en-US-GuyNeural")
DEFAULT_FONT = os.environ.get("SUB_FONT", "/data/renders/_library/fonts/DejaVuSans.ttf")
WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "medium")

app = FastAPI(title="AI Documentary Studio — media-worker", version="1.0")


# --------------------------------------------------------------------------- utils
def vdir(video_id: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9._\-]+", video_id or ""):
        raise HTTPException(400, "invalid video_id")
    d = (RENDERS / video_id).resolve()
    if RENDERS.resolve() not in d.parents and d != RENDERS.resolve():
        raise HTTPException(400, "path escapes render volume")
    return d


def safe(video_id: str, rel: str) -> Path:
    base = vdir(video_id)
    p = (base / rel).resolve()
    if base not in p.parents and p != base:
        lib = (RENDERS / "_library").resolve()
        if lib not in p.parents and p != lib:
            raise HTTPException(400, f"path escapes sandbox: {rel}")
    return p


def run(cmd: List[str], cwd: Optional[Path] = None) -> str:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if proc.returncode != 0:
        raise HTTPException(500, f"cmd failed ({proc.returncode}): {' '.join(shlex.quote(c) for c in cmd)}\n{proc.stderr[-4000:]}")
    return proc.stdout


def ffprobe_json(path: Path) -> dict:
    out = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate",
        "-of", "json", str(path),
    ])
    return json.loads(out)


def duration_of(path: Path) -> float:
    try:
        return float(ffprobe_json(path).get("format", {}).get("duration", 0.0))
    except Exception:
        return 0.0


# --------------------------------------------------------------------------- models
class TTSReq(BaseModel):
    video_id: str
    text: str
    scene_index: Optional[int] = None
    voice: Optional[str] = None
    rate: Optional[str] = "-4%"


class TranscribeReq(BaseModel):
    video_id: str
    audio: str = "04_voice/narration_full.wav"
    model: Optional[str] = None
    language: Optional[str] = "en"


class KenBurnsReq(BaseModel):
    video_id: str
    scene_index: int
    image: str
    duration: float
    move: Optional[str] = "zoom_in"


class MuxAudioReq(BaseModel):
    video_id: str
    scene_index: int
    clip: str
    audio: str


class ConcatReq(BaseModel):
    video_id: str
    files: List[str]
    out: str = "06_render/body.mp4"
    reencode: bool = False


class MixMusicReq(BaseModel):
    video_id: str
    body: str = "06_render/body.mp4"
    music: str
    out: str = "06_render/body_music.mp4"
    music_gain: float = 0.25


class BurnSubsReq(BaseModel):
    video_id: str
    video: str = "06_render/body_music.mp4"
    ass: str = "05_subs/captions.ass"
    out: str = "06_render/body_subs.mp4"


class IntroOutroReq(BaseModel):
    video_id: str
    intro: str = "_library/intro.mp4"
    body: str = "06_render/body_subs.mp4"
    outro: str = "_library/outro.mp4"
    out: str = "06_render/full.mp4"


class LoudnormReq(BaseModel):
    video_id: str
    video: str = "06_render/full.mp4"
    out: str = "06_render/final.mp4"
    I: float = -14.0
    TP: float = -1.5
    LRA: float = 11.0


class ThumbReq(BaseModel):
    video_id: str
    video: str = "06_render/final.mp4"
    text: str = ""
    ss: float = 8.0
    font: Optional[str] = None


class ProbeReq(BaseModel):
    video_id: str
    file: str


# --------------------------------------------------------------------------- routes
@app.get("/health")
def health():
    return {"ok": True, "renders": str(RENDERS), "whisper_model": WHISPER_MODEL}


@app.post("/tts")
def tts(r: TTSReq):
    out_rel = f"04_voice/scene_{r.scene_index:02d}.wav" if r.scene_index is not None else "04_voice/narration_full.wav"
    out = safe(r.video_id, out_rel)
    out.parent.mkdir(parents=True, exist_ok=True)
    run([
        "edge-tts", "--voice", r.voice or DEFAULT_VOICE, "--rate", r.rate or "-4%",
        "--text", r.text, "--write-media", str(out),
    ])
    return {"path": out_rel, "duration_sec": duration_of(out)}


@app.post("/transcribe")
def transcribe(r: TranscribeReq):
    audio = safe(r.video_id, r.audio)
    subs_dir = vdir(r.video_id) / "05_subs"
    subs_dir.mkdir(parents=True, exist_ok=True)
    run([
        "faster-whisper", str(audio), "--model", r.model or WHISPER_MODEL,
        "--language", r.language or "en", "--output_format", "srt",
        "--output_dir", str(subs_dir),
    ])
    srt = subs_dir / (audio.stem + ".srt")
    canonical_srt = subs_dir / "captions.srt"
    if srt.exists() and srt != canonical_srt:
        canonical_srt.write_text(srt.read_text())
    ass = subs_dir / "captions.ass"
    run(["ffmpeg", "-y", "-i", str(canonical_srt), str(ass)])
    return {"srt": "05_subs/captions.srt", "ass": "05_subs/captions.ass"}


@app.post("/kenburns")
def kenburns(r: KenBurnsReq):
    img = safe(r.video_id, r.image)
    out_rel = f"06_render/clips/scene_{r.scene_index:02d}.mp4"
    out = safe(r.video_id, out_rel)
    out.parent.mkdir(parents=True, exist_ok=True)
    frames = max(1, int(round(r.duration * 30)))
    if r.move == "zoom_out":
        z = "if(lte(zoom,1.0),1.5,max(1.001,zoom-0.0015))"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    elif r.move == "pan_left":
        z = "1.3"
        xy = "x='iw/zoom - (in/%d)*(iw/zoom - iw/1.3)':y='ih/2-(ih/zoom/2)'" % frames
    elif r.move == "pan_right":
        z = "1.3"
        xy = "x='(in/%d)*(iw - iw/1.3)':y='ih/2-(ih/zoom/2)'" % frames
    else:
        z = "min(zoom+0.0015,1.5)"
        xy = "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
    vf = f"scale=8000:-1,zoompan=z='{z}':{xy}:d={frames}:s=1920x1080:fps=30,format=yuv420p"
    run(["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-vf", vf, "-t", f"{r.duration}", "-r", "30", str(out)])
    return {"path": out_rel, "duration_sec": duration_of(out)}


@app.post("/mux_audio")
def mux_audio(r: MuxAudioReq):
    clip = safe(r.video_id, r.clip)
    audio = safe(r.video_id, r.audio)
    out_rel = f"06_render/clips/scene_{r.scene_index:02d}_av.mp4"
    out = safe(r.video_id, out_rel)
    run(["ffmpeg", "-y", "-i", str(clip), "-i", str(audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(out)])
    drift = abs(duration_of(clip) - duration_of(audio))
    return {"path": out_rel, "av_drift_sec": round(drift, 3), "av_sync_ok": drift < 0.5}


@app.post("/concat")
def concat(r: ConcatReq):
    base = vdir(r.video_id)
    listfile = base / "06_render" / "list.txt"
    listfile.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"file '{safe(r.video_id, f)}'" for f in r.files]
    listfile.write_text("\n".join(lines) + "\n")
    out = safe(r.video_id, r.out)
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile)]
    if r.reencode:
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]
    else:
        cmd += ["-c", "copy"]
    cmd.append(str(out))
    run(cmd)
    return {"path": r.out, "duration_sec": duration_of(out)}


@app.post("/mix_music")
def mix_music(r: MixMusicReq):
    body = safe(r.video_id, r.body)
    music = safe(r.video_id, r.music)
    out = safe(r.video_id, r.out)
    fc = f"[1:a]volume={r.music_gain}[m];[0:a][m]sidechaincompress=threshold=0.03:ratio=8:attack=200:release=800[a]"
    run(["ffmpeg", "-y", "-i", str(body), "-i", str(music), "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out)])
    return {"path": r.out, "duration_sec": duration_of(out)}


@app.post("/burn_subs")
def burn_subs(r: BurnSubsReq):
    video = safe(r.video_id, r.video)
    ass = safe(r.video_id, r.ass)
    fontsdir = str((RENDERS / "_library" / "fonts"))
    out = safe(r.video_id, r.out)
    run(["ffmpeg", "-y", "-i", str(video), "-vf", f"ass={ass}:fontsdir={fontsdir}", "-c:a", "copy", str(out)])
    return {"path": r.out}


@app.post("/intro_outro")
def intro_outro(r: IntroOutroReq):
    base = vdir(r.video_id)
    listfile = base / "06_render" / "list_final.txt"
    listfile.parent.mkdir(parents=True, exist_ok=True)
    parts = [safe(r.video_id, r.intro), safe(r.video_id, r.body), safe(r.video_id, r.outro)]
    listfile.write_text("\n".join(f"file '{p}'" for p in parts) + "\n")
    out = safe(r.video_id, r.out)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(listfile), "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(out)])
    return {"path": r.out, "duration_sec": duration_of(out)}


@app.post("/loudnorm")
def loudnorm(r: LoudnormReq):
    video = safe(r.video_id, r.video)
    out = safe(r.video_id, r.out)
    proc = subprocess.run(
        ["ffmpeg", "-i", str(video), "-af", f"loudnorm=I={r.I}:TP={r.TP}:LRA={r.LRA}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[\s\S]*?\}", proc.stderr)
    if not m:
        raise HTTPException(500, "could not parse loudnorm measurement")
    stats = json.loads(m.group(0))
    af = (
        f"loudnorm=I={r.I}:TP={r.TP}:LRA={r.LRA}:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    run(["ffmpeg", "-y", "-i", str(video), "-af", af, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out)])
    return {"path": r.out, "measured": stats}


@app.post("/thumbnail")
def thumbnail(r: ThumbReq):
    video = safe(r.video_id, r.video)
    base_png = safe(r.video_id, "07_thumb/base.png")
    out = safe(r.video_id, "07_thumb/thumbnail.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-ss", f"{r.ss}", "-i", str(video), "-frames:v", "1", str(base_png)])
    font = r.font or DEFAULT_FONT
    text = (r.text or "").replace(":", r"\:").replace("'", r"\'")
    vf = f"drawtext=fontfile={font}:text='{text}':fontcolor=white:fontsize=120:borderw=6:bordercolor=black:x=(w-tw)/2:y=h-th-80"
    run(["ffmpeg", "-y", "-i", str(base_png), "-vf", vf, str(out)])
    size = out.stat().st_size if out.exists() else 0
    return {"path": "07_thumb/thumbnail.png", "bytes": size, "thumb_present": size > 10240}


@app.post("/probe")
def probe(r: ProbeReq):
    f = safe(r.video_id, r.file)
    if not f.exists():
        raise HTTPException(404, f"not found: {r.file}")
    info = ffprobe_json(f)
    types = {s.get("codec_type") for s in info.get("streams", [])}
    return {
        "file": r.file,
        "duration_sec": duration_of(f),
        "has_video": "video" in types,
        "has_audio": "audio" in types,
        "raw": info,
    }
