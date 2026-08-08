# Image generation (Asset Generator) — options

Per-scene stills feed the Ken Burns step. Pick ONE backend; all write PNGs to
`03_assets/images/scene_XX.png` on the shared volume.

---

## Option A — Pollinations (keyless, easiest, external)

n8n HTTP Request (per scene):
```
GET https://image.pollinations.ai/prompt/{{ encodeURIComponent($json.prompt) }}?width=1920&height=1080&nologo=true&seed={{ $json.seed }}
```
Save the binary response to `03_assets/images/scene_XX.png`. Reuse one base `seed` +
scene offset and prepend the `style_descriptor` for consistency.

---

## Option B — ComfyUI (local SD/FLUX, best control, GPU)

1. Build a workflow graph in ComfyUI once; export as **API format** JSON.
2. From n8n: `POST {{$env.COMFYUI_URL}}/prompt` with the graph (prompt + seed injected)
   → returns `prompt_id`; poll `GET /history/{{prompt_id}}` → output filename.
3. Map ComfyUI's output dir onto the shared volume, or fetch via `/view?filename=...`.

Consistency: fix seed base per video, prepend `style_descriptor`, consistent negative
(`text, watermark, logo, deformed, extra limbs, blurry`), IP-Adapter for recurring
subjects.

---

## Option C — Maps & archival (asset_type != image)

- **OpenStreetMap** static frame → `03_assets/maps/scene_XX.png`.
- **Wikimedia Commons** (public-domain / CC):
  ```
  GET https://commons.wikimedia.org/w/api.php?action=query&generator=search&
      gsrsearch={{topic}}&gsrnamespace=6&prop=imageinfo&iiprop=url|extmetadata&format=json
  ```
  Store license/attribution from `extmetadata` → `03_assets/commons/license.json` and
  append required credits in the SEO description. **Respect the license.**

---

## Recommendation
Start on **Pollinations** to validate the pipeline with no GPU, then switch to
**ComfyUI/FLUX** for production quality + consistency. Keep Commons/OSM as supplementary
factual asset types.
