"""Eight-function model-driven ReAct image-stitching stage for HW09."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Callable

from mmip_agent import gemini_client, ollama_client
from mmip_agent.tools import image_info, stitch_images, transform_image

ROOT = Path(__file__).parent.resolve()
PHOTO_DIR = ROOT / "outputs" / "photos"
PHOTOS = [(PHOTO_DIR / f"photo_{i}.png").resolve() for i in range(1, 4)]

TOOL_DOCS = {
    "read_text": "Read UTF-8 text. Irrelevant unless the task needs a text file.",
    "keyword_count": "Count keywords in text. Irrelevant to image stitching.",
    "summarize_text": "Summarize text. Irrelevant to image stitching.",
    "sentiment_score": "Score text sentiment. Irrelevant to image stitching.",
    "save_report": "Save a text report. Optional after completing another task.",
    "image_info": {"path": "one of outputs/photos/photo_1.png, photo_2.png, photo_3.png"},
    "transform_image": {"path": "string", "output_path": "string", "operation": "resize|grayscale|edges", "width": "optional integer"},
    "stitch_images": {"paths": "three ordered photo paths", "output_path": "outputs/stage8_panorama.png", "overlap_px": 200},
}


def normalized_photo(value: str) -> Path:
    candidate = (ROOT / value).resolve() if not Path(value).is_absolute() else Path(value).resolve()
    if candidate not in PHOTOS:
        raise ValueError("path must identify one of the three provided photos")
    return candidate


def parse_action(text: str) -> dict:
    action = json.loads(text)
    if action.get("type") not in {"tool", "final"}:
        raise ValueError(f"Invalid action: {action}")
    if action["type"] == "tool" and action.get("name") not in TOOL_DOCS:
        raise ValueError(f"Unknown tool: {action.get('name')}")
    return action


def run(provider: str, max_turns: int = 9) -> Path:
    output_dir = ROOT / "outputs" / "stage8_image_react" / provider
    output_dir.mkdir(parents=True, exist_ok=True)
    panorama = ROOT / "outputs" / "stage8_panorama.png"
    trace_path = output_dir / "trace.json"
    generate: Callable = gemini_client.generate if provider == "gemini" else ollama_client.generate
    inspected: list[str] = []
    stitched = False
    history: list[dict] = []

    rules = f"""You are a ReAct controller with exactly 8 available functions.
Task: Inspect all three ordered overlapping images, then stitch them left-to-right into outputs/stage8_panorama.png using 200 px overlap. Finish only after successful stitching.
Inputs: outputs/photos/photo_1.png, outputs/photos/photo_2.png, outputs/photos/photo_3.png
Available functions:
{json.dumps(TOOL_DOCS, ensure_ascii=False, indent=2)}

Choose one action per turn and return ONLY valid JSON:
{{"type":"tool","name":"image_info","arguments":{{"path":"outputs/photos/photo_1.png"}},"decision_summary":"reason"}}
or
{{"type":"tool","name":"stitch_images","arguments":{{"paths":["outputs/photos/photo_1.png","outputs/photos/photo_2.png","outputs/photos/photo_3.png"],"output_path":"outputs/stage8_panorama.png","overlap_px":200}},"decision_summary":"reason"}}
or
{{"type":"final","answer":"result","decision_summary":"why complete"}}

Inspect each image exactly once before stitching. Select only relevant functions from the eight-function action space. Give concise decision summaries, not hidden chain-of-thought.
"""
    started = time.perf_counter()
    for turn in range(1, max_turns + 1):
        prompt = rules + "\nExecution history:\n" + json.dumps(history, ensure_ascii=False, indent=2) + "\nChoose the next action."
        result = generate(prompt)
        action = parse_action(result.text)
        event = {"turn": turn, "model": result.model, "elapsed_ms": result.elapsed_ms, "action": action}
        print(f"Turn {turn}: {action['type']} {action.get('name', '')}", flush=True)
        if action["type"] == "final":
            if not stitched:
                event["observation"] = {"error": "Cannot finish before successful stitching."}
                history.append(event); continue
            event["observation"] = {"completed": True, "panorama": str(panorama)}
            history.append(event); break
        name, args = action["name"], action.get("arguments", {})
        try:
            if name == "image_info":
                photo = normalized_photo(str(args["path"]))
                key = photo.name
                if key in inspected:
                    observation = {"error": f"{key} was already inspected", "inspected": inspected}
                else:
                    observation = image_info(str(photo)); inspected.append(key)
            elif name == "stitch_images":
                if set(inspected) != {p.name for p in PHOTOS}:
                    observation = {"error": "Inspect all three images first", "inspected": inspected}
                else:
                    observation = stitch_images([str(p) for p in PHOTOS], str(panorama), 200); stitched = True
            elif name == "transform_image":
                observation = {"error": "No transformation is required for this stitching task; choose image_info or stitch_images."}
            else:
                observation = {"error": f"{name} is a text function and is irrelevant to this image task."}
        except Exception as exc:
            observation = {"error": f"{type(exc).__name__}: {exc}"}
        event["observation"] = observation
        history.append(event)
    else:
        raise RuntimeError("Image agent did not finish within the turn limit")

    payload = {
        "provider": provider,
        "action_space_count": len(TOOL_DOCS),
        "action_space": list(TOOL_DOCS),
        "inspected": inspected,
        "all_inputs_inspected": set(inspected) == {p.name for p in PHOTOS},
        "stitch_completed": stitched,
        "panorama": str(panorama),
        "total_elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "events": history,
    }
    trace_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Trace: {trace_path}")
    print(f"Panorama: {panorama}")
    return trace_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    args = parser.parse_args()
    run(args.provider)
