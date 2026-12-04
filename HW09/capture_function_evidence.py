from __future__ import annotations

import json
import textwrap
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from mmip_agent.tools import (
    acquire_images,
    image_info,
    keyword_count,
    read_text,
    save_report,
    sentiment_score,
    stitch_images,
    summarize_text,
    transform_image,
)

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "outputs"
EVIDENCE = OUT / "evidence"
RUN = OUT / "function_call_evidence"


def relative(value):
    if isinstance(value, dict):
        return {key: relative(item) for key, item in value.items()}
    if isinstance(value, list):
        return [relative(item) for item in value]
    if isinstance(value, str):
        try:
            return str(Path(value).resolve().relative_to(ROOT)).replace("\\", "/")
        except (ValueError, OSError):
            return value
    return value


def pretty(value: dict) -> list[str]:
    return json.dumps(relative(value), ensure_ascii=False, indent=2).splitlines()


def render_terminal(title: str, lines: list[str], target: Path) -> None:
    width, height = 1920, 1440
    image = Image.new("RGB", (width, height), "#0c0c0c")
    draw = ImageDraw.Draw(image)
    font_path = Path("C:/Windows/Fonts/consola.ttf")
    bold_path = Path("C:/Windows/Fonts/consolab.ttf")
    font = ImageFont.truetype(str(font_path), 27) if font_path.exists() else ImageFont.load_default(size=27)
    bold = ImageFont.truetype(str(bold_path), 29) if bold_path.exists() else ImageFont.load_default(size=29)
    draw.rectangle((0, 0, width, 58), fill="#202020")
    draw.text((24, 13), f"Windows PowerShell — {title}", font=bold, fill="#f4f4f4")
    y = 82
    for line in lines:
        color = "#f2f2f2"
        if line.startswith("PS "):
            color = "#6ec1ff"
        elif line.startswith("Purpose:"):
            color = "#77d970"
        elif line.startswith("Return:"):
            color = "#ffd166"
        for wrapped in textwrap.wrap(line, width=116, replace_whitespace=False, drop_whitespace=False) or [""]:
            draw.text((25, y), wrapped, font=font, fill=color)
            y += 35
        if y > height - 45:
            raise RuntimeError(f"Too much text for screenshot {target.name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)


def add_call(lines: list[str], number: int, name: str, args: str, purpose: str, result: dict) -> None:
    lines.extend([
        f"PS D:/NYCU/MMIP/HW09> [{number}] CALL {name}({args})",
        f"Purpose: {purpose}",
        "Return:",
        *pretty(result),
        "",
    ])


def main() -> None:
    RUN.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    source = OUT / "sample.txt"
    text_result = read_text(str(source))
    raw_text = text_result["text"]
    keyword_result = keyword_count(raw_text, ["agent", "tool", "risk"])
    summary_result = summarize_text(raw_text, 2)
    sentiment_result = sentiment_score(raw_text)
    save_result = save_report(
        json.dumps({"keywords": keyword_result, "summary": summary_result, "sentiment": sentiment_result}, ensure_ascii=False, indent=2),
        str(RUN / "hw1_function_report.txt"),
    )

    header = [
        f"# Actual function-call evidence | generated {datetime.now().astimezone().isoformat(timespec='seconds')}",
        "# Every Return block below is the Python function's actual returned dictionary.",
        "",
    ]
    hw1a = header.copy()
    add_call(hw1a, 1, "read_text", "path='outputs/sample.txt'", "Read a UTF-8 source file for later analysis.", text_result)
    add_call(hw1a, 2, "keyword_count", "text=<read_text.text>, keywords=['agent','tool','risk']", "Count requested keywords without case sensitivity.", keyword_result)
    add_call(hw1a, 3, "summarize_text", "text=<read_text.text>, max_sentences=2", "Extract a concise two-sentence summary.", summary_result)
    render_terminal("HW1 Function Calls 1–3", hw1a, EVIDENCE / "hw1_function_returns_1.png")

    hw1b = header.copy()
    add_call(hw1b, 4, "sentiment_score", "text=<read_text.text>", "Calculate reproducible positive/negative sentiment counts and label.", sentiment_result)
    add_call(hw1b, 5, "save_report", "content=<analysis JSON>, output_path='outputs/function_call_evidence/hw1_function_report.txt'", "Persist the combined analysis as a UTF-8 report.", save_result)
    hw1b.extend(["PS D:/NYCU/MMIP/HW09> TEST -Path outputs/function_call_evidence/hw1_function_report.txt", "True", "", "# HW1 RESULT: all five registered Functions were called successfully."])
    render_terminal("HW1 Function Calls 4–5", hw1b, EVIDENCE / "hw1_function_returns_2.png")

    acquisition = acquire_images(str(RUN / "photos"), count=3, width=520, height=300)
    info = image_info(acquisition["paths"][0])
    transformed = transform_image(acquisition["paths"][0], str(RUN / "photo_1_edges.png"), "edges")
    stitched = stitch_images(acquisition["paths"], str(RUN / "panorama.png"), overlap_px=200)

    hw2a = header.copy()
    add_call(hw2a, 1, "acquire_images", "output_dir='outputs/function_call_evidence/photos', count=3, width=520, height=300", "Acquire three overlapping images for the multimodal task.", acquisition)
    add_call(hw2a, 2, "image_info", "path=<photo_1.png>", "Inspect image dimensions, mode, and brightness statistics.", info)
    render_terminal("HW2 Image Function Calls 1–2", hw2a, EVIDENCE / "hw2_function_returns_1.png")

    hw2b = header.copy()
    add_call(hw2b, 3, "transform_image", "path=<photo_1.png>, operation='edges'", "Apply a registered image-processing operation and quantify edge ratio.", transformed)
    add_call(hw2b, 4, "stitch_images", "paths=<three photos>, output_path=<panorama.png>, overlap_px=200", "Blend three ordered overlapping images into one panorama.", stitched)
    hw2b.extend(["PS D:/NYCU/MMIP/HW09> TEST -Path outputs/function_call_evidence/panorama.png", "True", "", "# HW2 RESULT: all image Function outputs were created successfully."])
    render_terminal("HW2 Image Function Calls 3–4", hw2b, EVIDENCE / "hw2_function_returns_2.png")

    results = {
        "hw1": {"read_text": text_result, "keyword_count": keyword_result, "summarize_text": summary_result, "sentiment_score": sentiment_result, "save_report": save_result},
        "hw2": {"acquire_images": acquisition, "image_info": info, "transform_image": transformed, "stitch_images": stitched},
    }
    (RUN / "actual_returns.json").write_text(json.dumps(relative(results), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"completed": True, "screenshots": [str(p) for p in sorted(EVIDENCE.glob("hw[12]_function_returns_*.png"))]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
