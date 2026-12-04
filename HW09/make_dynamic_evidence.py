from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"


def main() -> None:
    records = []
    for provider in ("ollama", "gemini"):
        path = OUT / "dynamic_code" / provider / "trace.json"
        records.append(json.loads(path.read_text(encoding="utf-8")))

    canvas = Image.new("RGB", (1600, 860), "#f4f7fb")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=38)
    heading = ImageFont.load_default(size=27)
    body = ImageFont.load_default(size=23)
    draw.rectangle((0, 0, 1600, 105), fill="#12355b")
    draw.text((42, 30), "Dynamic Code Generation: 2 Skills + 11 Functions + Self-Written Code", fill="white", font=title)

    x_positions = (55, 815)
    for x, item in zip(x_positions, records):
        provider = item["provider"].upper()
        counts = item["action_space_counts"]
        draw.rounded_rectangle((x, 145, x + 700, 775), radius=24, fill="white", outline="#b9c8dc", width=3)
        draw.text((x + 30, 175), f"{provider} / {item['model']}", fill="#12355b", font=heading)
        rows = [
            ("Complete action space", f"{counts['skills']} Skills / {counts['functions']} Functions / Dynamic Code"),
            ("Selected action", item["decision"]["selected_action"]),
            ("Safety validation", "PASS" if item["code_validation_passed"] else "FAIL"),
            ("Transparent corners", "PASS" if item["transparent_corners_verified"] else "FAIL"),
            ("Task completed", "PASS" if item["completed"] else "FAIL"),
            ("Elapsed", f"{item['elapsed_ms']:.2f} ms"),
            ("Generated output", "sepia_rounded.png"),
        ]
        y = 245
        for label, value in rows:
            draw.text((x + 35, y), label, fill="#52677f", font=body)
            draw.text((x + 310, y), str(value), fill="#17212b", font=body)
            draw.line((x + 30, y + 37, x + 670, y + 37), fill="#e1e7ef", width=1)
            y += 63
        draw.text((x + 35, 700), "Decision evidence: existing Skills/Functions lack the", fill="#52677f", font=body)
        draw.text((x + 35, 732), "combined sepia + transparent rounded-corner effect.", fill="#52677f", font=body)

    target = OUT / "evidence" / "dynamic_code_comparison.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(target)
    print(target)


if __name__ == "__main__":
    main()
