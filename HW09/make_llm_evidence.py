from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"


def main() -> None:
    rows = []
    for provider in ("gemini", "ollama"):
        for item in json.loads((OUT / provider / "index.json").read_text(encoding="utf-8")):
            rows.append((provider, item))
    im = Image.new("RGB", (1500, 620), "#f7f9fc")
    d = ImageDraw.Draw(im)
    title = ImageFont.load_default(size=34)
    font = ImageFont.load_default(size=24)
    d.rectangle((0, 0, 1500, 90), fill="#12355b")
    d.text((35, 25), "Real LLM Experiment: Gemini vs Ollama (3 Prompt Styles)", fill="white", font=title)
    headers = ["Provider", "Prompting", "Latency(ms)", "Tools", "Keywords", "Valid JSON"]
    xs = [40, 230, 540, 760, 920, 1120]
    for x, h in zip(xs, headers): d.text((x, 125), h, fill="#12355b", font=font)
    y = 175
    for provider, item in rows:
        score = item["score"]
        values = [provider, item["style"], f"{item['elapsed_ms']:.2f}", f"{score['required_function_coverage']}/4", "PASS" if score["mentions_all_keywords"] else "MISS", "PASS" if score["valid_required_keys"] else "FAIL"]
        for x, value in zip(xs, values): d.text((x, y), value, fill="#17212b", font=font)
        d.line((35, y + 34, 1460, y + 34), fill="#d7dee8", width=1)
        y += 62
    target = OUT / "evidence" / "real_llm_six_tests.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    im.save(target)
    print(target)


if __name__ == "__main__":
    main()
