from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from .tools import TOOLS, ToolCache


@dataclass
class Step:
    thought: str
    action: str
    observation: dict


class ReactAgent:
    """Transparent deterministic ReAct controller for assignment demonstration."""

    def __init__(self, policy: str, output_dir: str):
        self.policy = policy
        self.output_dir = Path(output_dir); self.output_dir.mkdir(parents=True, exist_ok=True)
        self.cache = ToolCache(str(self.output_dir / "cache"))
        self.steps: list[Step] = []

    def act(self, thought: str, action: str, **kwargs) -> dict:
        result, hit, elapsed = self.cache.call(action, kwargs, use_cache=False)
        result = {**result, "cache_hit": hit, "elapsed_ms": round(elapsed * 1000, 3)}
        self.steps.append(Step(thought, action, result)); return result

    def save_trace(self, name: str) -> str:
        path = self.output_dir / f"{name}.json"
        payload = {"policy": self.policy, "action_space": {"skills": 2, "functions": list(TOOLS), "dynamic_code": True}, "steps": [asdict(s) for s in self.steps]}
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"); return str(path)

    def dynamic_sepia_rounded(self, source: str, target: str) -> dict:
        """Dynamic-code fallback: this operation intentionally has no registered function."""
        code = "ImageOps.colorize(ImageOps.grayscale(Image.open(source)), '#3b2616', '#f4d6a0')"
        im = eval(code, {"__builtins__": {}, "Image": Image, "ImageOps": ImageOps}, {"source": source})
        radius = 34
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=255)
        im.putalpha(mask); im.save(target)
        result = {"saved": target, "generated_code": code, "reason": "No registered function provides sepia toning plus rounded corners."}
        self.steps.append(Step("Checked 2 skills and 11 functions; none implements the requested composite style.", "dynamic_code", result))
        return result

