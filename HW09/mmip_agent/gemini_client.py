"""Minimal Gemini REST client used by the real-model assignment experiment.

The API key is read only from GEMINI_API_KEY or GOOGLE_API_KEY and is never
included in saved experiment files.
"""
from __future__ import annotations

import json
import os
import socket
import base64
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GeminiResult:
    model: str
    elapsed_ms: float
    text: str
    raw: dict


def _interaction_text(raw: dict) -> str:
    text_parts = []
    for step in raw.get("steps", []):
        if step.get("type") == "model_output":
            for block in step.get("content", []):
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))
    return "".join(text_parts)


def _api_key() -> str:
    key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Set GEMINI_API_KEY or GOOGLE_API_KEY before running the live experiment.")
    return key


def generate(prompt: str, model: str | None = None) -> GeminiResult:
    model = model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    body = json.dumps({
        "model": model,
        "input": prompt,
        "response_format": {"type": "text", "mime_type": "application/json"},
    }).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": _api_key()},
    )
    started = time.perf_counter()
    raw = None
    retry_delays = (5, 10, 20, 40)
    for attempt in range(len(retry_delays) + 1):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                raw = json.loads(response.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            if exc.code in (429, 503) and attempt < len(retry_delays):
                delay = retry_delays[attempt]
                print(f"Gemini HTTP {exc.code}; retrying in {delay}s ({attempt + 1}/{len(retry_delays)})...", flush=True)
                time.sleep(delay)
                continue
            raise RuntimeError(f"Gemini HTTP {exc.code}: {detail[:800]}") from exc
        except (TimeoutError, socket.timeout) as exc:
            if attempt < len(retry_delays):
                delay = retry_delays[attempt]
                print(f"Gemini timed out; retrying in {delay}s ({attempt + 1}/{len(retry_delays)})...", flush=True)
                time.sleep(delay)
                continue
            raise RuntimeError("Gemini request timed out after all retries. Check API availability, quota, or network filtering.") from exc
    if raw is None:
        raise RuntimeError("Gemini returned no response after all retries.")
    elapsed = (time.perf_counter() - started) * 1000
    text = _interaction_text(raw)
    return GeminiResult(model=model, elapsed_ms=round(elapsed, 2), text=text, raw=raw)


def transcribe_audio(path: str, mime_type: str = "audio/mp4") -> GeminiResult:
    """Transcribe a local audio file with Gemini's transcription model."""
    model = os.environ.get("GEMINI_TRANSCRIBE_MODEL", "gemini-3.5-transcribe")
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    audio_b64 = base64.b64encode(open(path, "rb").read()).decode("ascii")
    body = json.dumps({
        "model": model,
        "input": [
            {"type": "text", "text": "Transcribe this audio verbatim in Traditional Chinese. Return only the transcript."},
            {"type": "audio", "data": audio_b64, "mime_type": mime_type},
        ],
    }).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": _api_key()})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini transcription HTTP {exc.code}: {detail[:800]}") from exc
    return GeminiResult(model=model, elapsed_ms=round((time.perf_counter() - started) * 1000, 2), text=_interaction_text(raw).strip(), raw=raw)


def synthesize_speech(text: str, output_path: str) -> GeminiResult:
    """Generate a real WAV file with Gemini Flash-Lite TTS."""
    model = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")
    url = "https://generativelanguage.googleapis.com/v1beta/interactions"
    body = json.dumps({
        "model": model,
        "input": [{"type": "user_input", "content": [{"type": "text", "text": text}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": "Charon"}]},
    }).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": _api_key()})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini TTS HTTP {exc.code}: {detail[:800]}") from exc
    audio_data = None
    for step in raw.get("steps", []):
        if step.get("type") == "model_output":
            for block in step.get("content", []):
                if block.get("type") == "audio" and block.get("data"):
                    audio_data = block["data"]
                    break
    if not audio_data:
        raise RuntimeError("Gemini TTS returned no audio block")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    Path(output_path).write_bytes(base64.b64decode(audio_data))
    return GeminiResult(model=model, elapsed_ms=round((time.perf_counter() - started) * 1000, 2), text=text, raw=raw)

