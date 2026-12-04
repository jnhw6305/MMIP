"""Benchmark full image stitching without cache, cache miss, and cache hit."""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

from mmip_agent.tools import ToolCache, stitch_images

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "outputs" / "cache_full"
CACHE = OUT / "store"
PHOTOS = [str((ROOT / "outputs" / "stage9_photos" / f"photo_{i}.png").resolve()) for i in range(1, 4)]
TARGET = str((OUT / "panorama.png").resolve())
KWARGS = {"paths": PHOTOS, "output_path": TARGET, "overlap_px": 200}


def sha256(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    started = time.perf_counter()
    no_cache_result = stitch_images(**KWARGS)
    no_cache_ms = (time.perf_counter() - started) * 1000
    no_cache_hash = sha256(TARGET)

    cache = ToolCache(str(CACHE))
    miss_result, miss_hit, miss_seconds = cache.call("stitch_images", KWARGS, use_cache=True)
    miss_hash = sha256(TARGET)

    hit_result, hit_hit, hit_seconds = cache.call("stitch_images", KWARGS, use_cache=True)
    hit_hash = sha256(TARGET)

    payload = {
        "task": "stitch three 520x300 images with 200 px overlap",
        "without_cache": {"elapsed_ms": round(no_cache_ms, 4), "cache_hit": False, "function_executed": True, "result": no_cache_result, "sha256": no_cache_hash},
        "cache_miss": {"elapsed_ms": round(miss_seconds * 1000, 4), "cache_hit": miss_hit, "function_executed": True, "result": miss_result, "sha256": miss_hash},
        "cache_hit": {"elapsed_ms": round(hit_seconds * 1000, 4), "cache_hit": hit_hit, "function_executed": False, "result": hit_result, "sha256": hit_hash},
        "all_results_equal": no_cache_result == miss_result == hit_result,
        "all_images_identical": len({no_cache_hash, miss_hash, hit_hash}) == 1,
        "hit_speedup_vs_no_cache": round(no_cache_ms / max(hit_seconds * 1000, 1e-9), 2),
        "hit_speedup_vs_miss": round(miss_seconds / max(hit_seconds, 1e-9), 2),
    }
    (OUT / "benchmark.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
