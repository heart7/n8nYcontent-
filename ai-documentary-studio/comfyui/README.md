# ComfyUI Asset Generator integration

`scene-image.api.json` is an **API-format** ComfyUI graph (SDXL) the Asset
Generator step uses to render one still per scene at 1920×1088 (16:9-ish, crop
to 1080 in the Ken Burns step).

## How n8n drives it (per scene, inside a Loop Over Items)

1. **Prepare graph** — a Code/Set node loads this JSON and replaces:
   - `__POSITIVE_PROMPT__` → `{{ style_descriptor }} , {{ scene.prompt }}`
   - `__NEGATIVE_PROMPT__` → `text, watermark, logo, deformed, extra limbs, blurry`
   - `__SEED__` (node `3.inputs.seed`) → `base_seed + scene_index` (consistency)
   - `__FILENAME_PREFIX__` → `<video_id>/scene_<XX>`
2. **Queue** — `POST {{$env.COMFYUI_URL}}/prompt` with `{ "prompt": <graph> }`
   → returns `{ "prompt_id": "..." }`.
3. **Poll** — `GET {{$env.COMFYUI_URL}}/history/{{prompt_id}}` until the entry
   exists; read the output image filename from
   `history[prompt_id].outputs["9"].images[0].filename`.
4. **Fetch/serve** — either map ComfyUI's `output/` dir onto the shared
   `/data/renders` volume so the file lands at
   `03_assets/images/scene_XX.png` directly, or
   `GET {{$env.COMFYUI_URL}}/view?filename=<name>&type=output` and save the
   binary to `03_assets/images/scene_XX.png`.

## Customising
- Swap `ckpt_name` (node `4`) for your installed checkpoint — FLUX users should
  export a FLUX graph from their own ComfyUI instead; node IDs will differ.
- Bump `steps`/`cfg` (node `3`) for quality vs speed.
- For character/subject consistency across scenes, add an IP-Adapter node fed by
  a reference image and re-export.

## Fallback
If you have no GPU, skip ComfyUI and use the Pollinations HTTP option in
`../image-generation.md` — same output path, no local model.
