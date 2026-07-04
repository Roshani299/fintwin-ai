---
title: FinTwin AI
emoji: 📒
colorFrom: green
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# FinTwin AI — Autonomous Digital CFO
# Application link: https://huggingface.co/spaces/lookinforoshani/fintwin-ai
A single-page finance dashboard (ledger, collections, invoice OCR, a
what-if cash-flow simulator, and an "Ask the CFO" chat) backed by a small
FastAPI proxy that talks to the Anthropic API on the server side, so the
API key never reaches the browser.

## How it's wired

- `static/index.html` — the entire frontend (vanilla HTML/CSS/JS + Chart.js).
  Every AI feature calls `fetch("/api/messages", ...)`.
- `main.py` — FastAPI app. `/api/messages` forwards that request to
  Anthropic's Messages API using a server-side API key, then mounts
  `static/` to serve the frontend itself.

## Required setup

This Space needs one secret to actually answer AI requests:

1. Go to **Settings → Variables and secrets** on this Space.
2. Add a new secret named `ANTHROPIC_API_KEY` with your Anthropic API key
   (from [console.anthropic.com](https://console.anthropic.com)).
3. Restart the Space.

Without this secret, the dashboard still loads and works (ledger, collections,
simulator math, activity log, dark mode all run client-side), but the AI
calls will fail and fall back to the built-in cached/offline responses
already written into the frontend.

Optional: set a `MODEL_ID` variable to change which model the proxy calls
(defaults to a fast, inexpensive model — see `main.py`).

## Local development

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...
uvicorn main:app --reload --port 7860
```

Then open http://localhost:7860
