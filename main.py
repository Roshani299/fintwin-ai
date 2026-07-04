"""
FinTwin AI — backend proxy for Hugging Face Spaces (Docker SDK).

Why this exists:
The frontend (static/index.html) calls fetch("/api/messages", ...) instead of
calling api.anthropic.com directly. That's on purpose — a browser has no safe
place to keep an API key, so this tiny FastAPI server holds the real key
(as a Space secret, never shipped to the browser) and forwards requests to
Anthropic on the frontend's behalf.

Nothing else about the app changes: the request/response shape matches the
Anthropic Messages API exactly, so all four call sites in index.html
(draft reminder, CFO chat, invoice OCR, scenario interpretation) work as-is.
"""

import os
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

app = FastAPI(title="FinTwin AI Proxy")

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"

# The model is chosen here on the server, not by the frontend, so:
#  - the deployed app always uses a real, currently-available model id
#  - you can change models for everyone by editing one env var, no frontend edits
# Set MODEL_ID as a Space secret/variable to override. Defaults to a fast,
# inexpensive model that's a good fit for a demo like this.
MODEL_ID = os.environ.get("MODEL_ID", "claude-haiku-4-5-20251001")

MAX_TOKENS_CAP = 1200  # hard ceiling regardless of what the frontend requests


@app.post("/api/messages")
async def proxy_messages(request: Request):
    if not ANTHROPIC_API_KEY:
        return JSONResponse(
            {"error": "Server is missing ANTHROPIC_API_KEY. Add it as a Space secret and restart the Space."},
            status_code=500,
        )

    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body"}, status_code=400)

    # Override/cap fields server-side rather than trusting the client.
    body["model"] = MODEL_ID
    body["max_tokens"] = min(int(body.get("max_tokens", 500) or 500), MAX_TOKENS_CAP)

    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(ANTHROPIC_URL, json=body, headers=headers)
    except httpx.RequestError as e:
        return JSONResponse({"error": f"Could not reach Anthropic API: {e}"}, status_code=502)

    # Forward Anthropic's response (and status code) straight through —
    # the frontend already knows how to read it and already has a
    # graceful fallback for non-200s.
    try:
        payload = resp.json()
    except Exception:
        payload = {"error": "Non-JSON response from Anthropic API"}
    return JSONResponse(content=payload, status_code=resp.status_code)


@app.get("/healthz")
async def healthz():
    return {"ok": True, "model": MODEL_ID, "key_configured": bool(ANTHROPIC_API_KEY)}


# Serve the frontend last so it doesn't shadow the API routes above.
app.mount("/", StaticFiles(directory="static", html=True), name="static")
