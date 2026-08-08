# Prompt library

All LLM prompts target Ollama (Qwen2.5 / Llama3.1). Each agent returns **strict JSON**
matching the contract in `agents-and-quality-gates.md`. Use n8n's Structured Output
parser or a `Try parse JSON / else re-ask` loop.

Global system preamble (prepend to every agent):
```
You are part of an automated documentary studio. Output ONLY valid JSON matching the
requested schema — no prose, no markdown fences. Be factual. Never fabricate sources,
quotes, dates, or statistics. If unsure, mark confidence low. Never copy copyrighted
text, scripts, narration, or branding from any source; produce original expression only.
```

---

## 1. Trend Intelligence
```
Analyze GENERALIZED patterns from successful faceless documentary videos of the last 24
months for the niche "{{niche}}". Identify pacing, structure, hook styles, thumbnail
composition tropes, and editing rhythm as ABSTRACT principles only. Do NOT reference or
reproduce any specific video, script, or creator's expression.
Return: { "hooks": [...], "structure": [...], "pacing_notes": "...",
"thumbnail_principles": [...], "editing_rhythm": "..." }
```

## 2. Topic Manager
```
Given the channel history {{recent_topics}} and the trend principles {{trends}}, choose
ONE documentary topic that is fresh, evergreen, and has strong public-domain source
coverage. Return: { "topic": "...", "angle": "...", "why_now": "...",
"est_duration_sec": 420 }
```

## 3. Research
```
Research the topic "{{topic}}" using ONLY reliable, citable sources (Wikipedia REST,
Wikimedia, primary references). Extract 12-20 concrete facts, each with a source URL.
Return: { "summary": "...", "facts": [ { "claim": "...", "source_url": "...",
"confidence": 0-1 } ] }
```

## 4. Fact Checker (second model)
```
Independently verify each claim below against general knowledge and the provided source
URLs. Flag anything unsupported, exaggerated, or date-inconsistent.
Claims: {{facts}}
Return: { "verdicts": [ { "claim": "...", "status": "supported|unsupported|uncertain",
"note": "..." } ], "pass": true|false }
```
Gate: if any core claim is `unsupported`, set `pass:false` → reject.

## 5. Script Writer
```
Write an ORIGINAL long-form documentary narration for "{{topic}}", ~{{words}} words,
using only verified facts {{verified_facts}}. Warm, authoritative narrator voice. Break
into scenes of 8-18s of narration each. End with: a summary, an invitation to comment,
and exactly this line: "If you enjoyed this documentary, please like this video and
subscribe for more original documentaries every week."
Return: { "title_working": "...", "scenes": [ { "index": 1, "narration": "...",
"on_screen_text": "...", "visual_intent": "..." } ] }
```

## 6. Scene Planner
```
For each scene, specify the visual approach: image vs map vs archival(Commons), the
Ken Burns move (zoom_in|zoom_out|pan_left|pan_right), and any lower-third/motion-graphic.
Scenes: {{scenes}}
Return: { "scenes": [ { "index": 1, "asset_type": "image|map|commons",
"kenburns": "zoom_in", "overlay": null } ] }
```

## 7. Style Selector
```
Pick ONE visual style for this documentary that best fits topic + trend principles:
[modern_explainer, heritage_documentary, retro_print, paper_craft].
Return: { "visual_style": "...", "style_descriptor": "concise phrase to prepend to every
image prompt", "reason": "..." }
```

## 8. Asset Generator (image prompt builder)
```
Build an image-generation prompt for each scene. Prepend the style descriptor
"{{style_descriptor}}". Keep composition documentary-appropriate; no on-image text; no
real logos or trademarked characters. 16:9.
Scenes: {{scenes}}
Return: { "prompts": [ { "index": 1, "prompt": "...", "negative": "text, watermark,
logo, deformed", "asset_type": "image" } ] }
```

## 9. Voice Generator (config, not LLM)
```
edge-tts --voice {{EDGE_TTS_VOICE}} --text "<scene narration>" \
  --write-media 04_voice/scene_XX.wav --rate=-4%
```

## 10. Music Selector
```
Given topic mood "{{mood}}" and style "{{visual_style}}", choose search keywords for a
royalty-free background bed and the desired energy curve.
Return: { "keywords": ["ambient","historical"], "energy": "low-build",
"bpm_range": [60,90] }
```
(Then n8n queries Pixabay Music API with the keywords and downloads to `_library/music`.)

## 11. Subtitle Generator (config, not LLM)
```
faster-whisper 04_voice/narration_full.wav --model medium --language en \
  --output_format srt --output_dir 05_subs
# then convert SRT->ASS with chosen style (font, outline, position)
```

## 12. Thumbnail Generator
```
Propose a thumbnail concept: 3-5 word overlay text (high contrast), focal subject, and
color mood. No clickbait falsehoods.
Return: { "overlay_text": "...", "focal": "...", "palette": ["#...","#..."] }
```

## 13. SEO Generator
```
Create YouTube metadata for "{{title_working}}". 
Return: { "title": "<=70 chars, compelling, accurate", "description": "2-3 paragraphs +
timestamps + sources", "tags": ["...","..."], "chapters": [ { "t": "00:00",
"label": "Intro" } ] }
```

## 14. Analytics & Learning
```
Given last 10 videos' metrics {{metrics}} (CTR, avg view duration, retention curve,
subscriber conversion), extract 3-5 CONCRETE, actionable changes for future videos
(hook length, pacing, thumbnail contrast, topic angle). 
Return: { "learnings": ["..."], "prompt_adjustments": { "hook": "...", "pacing": "..." } }
```
Append `learnings` to `_analytics/learnings.jsonl`; feed `prompt_adjustments` into the
next run's Trend/Script agents.
