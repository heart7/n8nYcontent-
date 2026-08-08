# Importable workflow skeletons

Starter JSON files to import into your *self-hosted* n8n
(**Workflows ▸ ⋯ ▸ Import from File**). They are intentionally skeletal — trigger, init,
folder-creation, key Ollama/media-worker calls, quality gate, and reject branch are wired;
the long per-scene production + publish chains are described in `../n8n-workflow-spec.md`
for you to build out against your live services.

## Import order
1. `WF4-error-handler.json` — import + **publish** first.
2. `WF1-production-qc-publish.json` — then Settings ▸ set **Error Workflow = WF4**.
3. `WF2-discovery-scoring.json`
4. `WF3-pattern-analysis-learning.json`

## Before they run
- Set env vars used by expressions: `MEDIA_WORKER_URL`, `OLLAMA_HOST`,
  `OLLAMA_MODEL_MAIN`, `OLLAMA_MODEL_FACT` (already in `.env`).
- Create the YouTube OAuth2 + Pixabay credentials in n8n.
- These use **Execute Command** and **HTTP → media-worker/Ollama**, so they ONLY work on
  self-hosted n8n — they will not import usefully into n8n Cloud.
