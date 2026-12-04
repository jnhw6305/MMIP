from __future__ import annotations

import hashlib
import io
import json
import math
import struct
import time
import wave
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps


def read_text(path: str) -> dict:
    """Read a UTF-8 text file."""
    text = Path(path).read_text(encoding="utf-8")
    return {"characters": len(text), "text": text}


def keyword_count(text: str, keywords: list[str]) -> dict:
    """Count case-insensitive keyword occurrences."""
    lower = text.lower()
    return {k: lower.count(k.lower()) for k in keywords}


def summarize_text(text: str, max_sentences: int = 2) -> dict:
    """Extract the first informative sentences as a deterministic summary."""
    chunks = [x.strip() for x in text.replace("!", ".").replace("?", ".").split(".") if x.strip()]
    return {"summary": ". ".join(chunks[:max_sentences]) + ("." if chunks else "")}


def sentiment_score(text: str) -> dict:
    """Return a tiny lexicon-based sentiment score for reproducible testing."""
    positive = {"good", "great", "clear", "success", "useful", "fast", "excellent"}
    negative = {"bad", "slow", "error", "fail", "unclear", "risk"}
    words = [w.strip(".,:;!?()[]").lower() for w in text.split()]
    pos, neg = sum(w in positive for w in words), sum(w in negative for w in words)
    return {"positive": pos, "negative": neg, "score": pos - neg, "label": "positive" if pos > neg else "negative" if neg > pos else "neutral"}


def save_report(content: str, output_path: str) -> dict:
    """Save a UTF-8 report."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return {"saved": str(path), "bytes": path.stat().st_size}


def acquire_images(output_dir: str, count: int = 3, width: int = 520, height: int = 300, source_url: str | None = None) -> dict:
    """Acquire one web photo and split it into ordered overlapping views, or generate an offline fallback."""
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    step = 320
    panorama_width = width + (count - 1) * step
    if source_url:
        request = urllib.request.Request(source_url, headers={"User-Agent": "MMIP-HW09-Agent/1.0"})
        with urllib.request.urlopen(request, timeout=45) as response:
            downloaded = response.read()
            final_url = response.geturl()
        with Image.open(io.BytesIO(downloaded)) as original:
            source_image = original.convert("RGB")
            scale = max(panorama_width / source_image.width, height / source_image.height)
            resized = source_image.resize((round(source_image.width * scale), round(source_image.height * scale)), Image.Resampling.LANCZOS)
            left = max(0, (resized.width - panorama_width) // 2)
            top = max(0, (resized.height - height) // 2)
            panorama = resized.crop((left, top, left + panorama_width, top + height))
        source = "web download"
    else:
        panorama = Image.new("RGB", (panorama_width, height), "#dceeff")
        d = ImageDraw.Draw(panorama)
        for x in range(panorama.width):
            c = (60 + x * 120 // panorama.width, 130 + x * 60 // panorama.width, 200)
            d.line((x, 0, x, height), fill=c)
        d.polygon([(0, 240), (230, 95), (430, 240), (700, 70), (panorama.width, 230), (panorama.width, height), (0, height)], fill="#355f43")
        d.ellipse((panorama.width - 150, 25, panorama.width - 80, 95), fill="#ffd166")
        source = "offline synthetic fallback"
        final_url = None
    paths = []
    for i in range(count):
        crop = panorama.crop((i * step, 0, i * step + width, height))
        p = out / f"photo_{i+1}.png"; crop.save(p); paths.append(str(p))
    return {"source": source, "source_url": final_url, "download_bytes": len(downloaded) if source_url else None, "paths": paths, "overlap_px": width - step}


def image_info(path: str) -> dict:
    """Inspect image metadata and basic brightness statistics."""
    with Image.open(path) as im:
        arr = np.asarray(im.convert("L"))
        return {"path": path, "size": list(im.size), "mode": im.mode, "mean_brightness": round(float(arr.mean()), 2), "std_brightness": round(float(arr.std()), 2)}


def _resize_image(path: str, output_path: str, width: int) -> dict:
    with Image.open(path) as im:
        height = round(im.height * width / im.width)
        result = im.resize((width, height), Image.Resampling.LANCZOS)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True); result.save(output_path)
    return {"saved": output_path, "size": [width, height]}


def _grayscale_image(path: str, output_path: str) -> dict:
    with Image.open(path) as im:
        result = ImageOps.grayscale(im); Path(output_path).parent.mkdir(parents=True, exist_ok=True); result.save(output_path)
    return {"saved": output_path, "mode": "L"}


def _detect_edges(path: str, output_path: str) -> dict:
    with Image.open(path) as im:
        result = ImageOps.grayscale(im).filter(ImageFilter.FIND_EDGES)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True); result.save(output_path)
        edge_ratio = float((np.asarray(result) > 40).mean())
    return {"saved": output_path, "edge_ratio": round(edge_ratio, 4)}


def transform_image(path: str, output_path: str, operation: str, width: int | None = None) -> dict:
    """Apply one registered image operation: resize, grayscale, or edges."""
    if operation == "resize" and width:
        return {"operation": operation, **_resize_image(path, output_path, width)}
    if operation == "grayscale":
        return {"operation": operation, **_grayscale_image(path, output_path)}
    if operation == "edges":
        return {"operation": operation, **_detect_edges(path, output_path)}
    raise ValueError("operation must be resize, grayscale, or edges; resize also needs width")


def stitch_images(paths: list[str], output_path: str, overlap_px: int = 200) -> dict:
    """Stitch ordered, equally-sized overlapping images with linear feather blending."""
    images = [Image.open(p).convert("RGB") for p in paths]
    try:
        h = min(im.height for im in images); images = [im.crop((0, 0, im.width, h)) for im in images]
        total_w = sum(im.width for im in images) - overlap_px * (len(images) - 1)
        canvas = np.zeros((h, total_w, 3), dtype=np.float32); weight = np.zeros((h, total_w, 1), dtype=np.float32)
        x = 0
        for im in images:
            arr = np.asarray(im, dtype=np.float32); w = im.width
            alpha = np.ones((h, w, 1), dtype=np.float32)
            if x > 0: alpha[:, :overlap_px, 0] = np.linspace(0, 1, overlap_px)
            canvas[:, x:x+w] += arr * alpha; weight[:, x:x+w] += alpha; x += w - overlap_px
        result = Image.fromarray(np.uint8(np.clip(canvas / np.maximum(weight, 1e-6), 0, 255)))
        Path(output_path).parent.mkdir(parents=True, exist_ok=True); result.save(output_path)
        return {"saved": output_path, "size": list(result.size), "images": len(paths), "overlap_px": overlap_px}
    finally:
        for im in images: im.close()


def text_to_speech(text: str, output_path: str, seconds: float = 1.2) -> dict:
    """Create a deterministic WAV response and transcript sidecar for an offline voice demo."""
    rate, frequency = 16000, 440
    frames = int(rate * seconds)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(output_path, "wb") as wav:
        wav.setparams((1, 2, rate, frames, "NONE", "not compressed"))
        for i in range(frames):
            envelope = min(1.0, i / 800, (frames - i) / 800)
            value = int(9000 * envelope * math.sin(2 * math.pi * frequency * i / rate))
            wav.writeframesraw(struct.pack("<h", value))
    Path(output_path + ".txt").write_text(text, encoding="utf-8")
    return {"saved": output_path, "duration_s": seconds, "sample_rate": rate, "spoken_text": text}


def speech_to_text(audio_path: str) -> dict:
    """Transcribe demo audio from its deterministic sidecar (offline STT adapter)."""
    sidecar = Path(audio_path + ".txt")
    if not sidecar.exists():
        raise ValueError("Offline demo STT requires the .txt sidecar produced by text_to_speech")
    with wave.open(audio_path, "rb") as wav:
        duration = wav.getnframes() / wav.getframerate()
    return {"transcript": sidecar.read_text(encoding="utf-8"), "duration_s": round(duration, 3), "engine": "offline deterministic adapter"}


TOOLS: dict[str, Callable] = {
    "read_text": read_text,
    "keyword_count": keyword_count,
    "summarize_text": summarize_text,
    "sentiment_score": sentiment_score,
    "save_report": save_report,
    "acquire_images": acquire_images,
    "image_info": image_info,
    "transform_image": transform_image,
    "stitch_images": stitch_images,
    "text_to_speech": text_to_speech,
    "speech_to_text": speech_to_text,
}


class ToolCache:
    def __init__(self, directory: str):
        self.directory = Path(directory); self.directory.mkdir(parents=True, exist_ok=True)

    def call(self, name: str, kwargs: dict, use_cache: bool = True) -> tuple[dict, bool, float]:
        key = hashlib.sha256(json.dumps([name, kwargs], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        cache_path = self.directory / f"{key}.json"
        started = time.perf_counter()
        if use_cache and cache_path.exists():
            return json.loads(cache_path.read_text(encoding="utf-8")), True, time.perf_counter() - started
        result = TOOLS[name](**kwargs)
        cache_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return result, False, time.perf_counter() - started

