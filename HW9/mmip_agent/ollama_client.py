"""Minimal local Ollama client for reproducible open-model experiments."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


@dataclass
class OllamaResult:
    model: str
    elapsed_ms: float
    text: str
    raw: dict


def generate(prompt: str, model: str | None = None) -> OllamaResult:
    model = model or os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
    url = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/") + "/api/generate"
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0.1, "seed": 42, "num_predict": 768, "repeat_penalty": 1.12, "repeat_last_n": 128},
    }).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json"})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            raw = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama HTTP {exc.code}: {detail[:1000]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError("Cannot reach Ollama at 127.0.0.1:11434. Ensure the Ollama app is running.") from exc
    elapsed = (time.perf_counter() - started) * 1000
    return OllamaResult(model=model, elapsed_ms=round(elapsed, 2), text=raw.get("response", ""), raw=raw)

