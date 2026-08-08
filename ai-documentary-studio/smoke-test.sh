#!/usr/bin/env bash
# AI Documentary Studio — end-to-end smoke test for the media-worker.
# Runs a tiny 2-scene pipeline against a live media-worker to prove the render chain
# works BEFORE you wire up n8n. Requires: curl, jq, and a running media-worker.
#
# Usage:  MEDIA=http://localhost:8090 ./smoke-test.sh
set -euo pipefail

MEDIA="${MEDIA:-http://localhost:8090}"
VID="smoketest_$(date +%s)"
BASE="/data/renders/$VID"

echo "== media-worker health =="
curl -fsS "$MEDIA/health" | jq .

echo "== prepare folders =="
mkdir -p "$BASE"/{03_assets/images,04_voice,05_subs,06_render/clips,07_thumb}

echo "== make two placeholder stills (requires ffmpeg on THIS host) =="
if command -v ffmpeg >/dev/null; then
  ffmpeg -y -f lavfi -i color=c=0x264653:s=1920x1080 -frames:v 1 "$BASE/03_assets/images/scene_01.png"
  ffmpeg -y -f lavfi -i color=c=0x2A9D8F:s=1920x1080 -frames:v 1 "$BASE/03_assets/images/scene_02.png"
else
  echo "  (ffmpeg not on host; ensure scene_01.png / scene_02.png already exist)"
fi

post() { curl -fsS -H 'content-type: application/json' -d "$2" "$MEDIA$1"; }

echo "== 1. TTS per scene =="
post /tts "{\"video_id\":\"$VID\",\"scene_index\":1,\"text\":\"This is the first scene of a smoke test documentary.\"}" | jq .
post /tts "{\"video_id\":\"$VID\",\"scene_index\":2,\"text\":\"And this is the second and final scene.\"}" | jq .

echo "== 2. Ken Burns clips =="
post /kenburns "{\"video_id\":\"$VID\",\"scene_index\":1,\"image\":\"03_assets/images/scene_01.png\",\"duration\":4,\"move\":\"zoom_in\"}" | jq .
post /kenburns "{\"video_id\":\"$VID\",\"scene_index\":2,\"image\":\"03_assets/images/scene_02.png\",\"duration\":4,\"move\":\"zoom_out\"}" | jq .

echo "== 3. mux audio onto clips =="
post /mux_audio "{\"video_id\":\"$VID\",\"scene_index\":1,\"clip\":\"06_render/clips/scene_01.mp4\",\"audio\":\"04_voice/scene_01.wav\"}" | jq .
post /mux_audio "{\"video_id\":\"$VID\",\"scene_index\":2,\"clip\":\"06_render/clips/scene_02.mp4\",\"audio\":\"04_voice/scene_02.wav\"}" | jq .

echo "== 4. concat body =="
post /concat "{\"video_id\":\"$VID\",\"files\":[\"06_render/clips/scene_01_av.mp4\",\"06_render/clips/scene_02_av.mp4\"],\"out\":\"06_render/body.mp4\",\"reencode\":true}" | jq .

echo "== 5. loudnorm -> final =="
post /loudnorm "{\"video_id\":\"$VID\",\"video\":\"06_render/body.mp4\",\"out\":\"06_render/final.mp4\"}" | jq .

echo "== 6. thumbnail =="
post /thumbnail "{\"video_id\":\"$VID\",\"video\":\"06_render/final.mp4\",\"text\":\"SMOKE TEST\"}" | jq .

echo "== 7. probe final (render gate) =="
post /probe "{\"video_id\":\"$VID\",\"file\":\"06_render/final.mp4\"}" | jq '{duration_sec, has_video, has_audio}'

echo "== DONE =="
echo "Inspect: $BASE/06_render/final.mp4  and  $BASE/07_thumb/thumbnail.png"
