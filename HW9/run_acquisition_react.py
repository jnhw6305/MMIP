"""Nine-function ReAct stage: acquire photos, stitch, then process the panorama."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Callable

from mmip_agent import gemini_client, ollama_client
from mmip_agent.tools import acquire_images, image_info, stitch_images, transform_image

ROOT = Path(__file__).parent.resolve()
PHOTO_DIR = ROOT / "outputs" / "stage9_photos"
PANORAMA = ROOT / "outputs" / "stage9_panorama.png"
EDGES = ROOT / "outputs" / "stage9_panorama_edges.png"
WEB_IMAGE_URL = "https://picsum.photos/seed/mmip-hw9/1400/500"

TOOL_DOCS = {
    "read_text": "Read text.",
    "keyword_count": "Count text keywords.",
    "summarize_text": "Summarize text.",
    "sentiment_score": "Score text sentiment.",
    "save_report": "Save a text report.",
    "image_info": {"path": "path returned by acquire_images"},
    "transform_image": {"path": "stitched panorama", "output_path": "outputs/stage9_panorama_edges.png", "operation": "edges"},
    "stitch_images": {"paths": "three acquired paths", "output_path": "outputs/stage9_panorama.png", "overlap_px": 200},
    "acquire_images": {"output_dir": "outputs/stage9_photos", "count": 3, "width": 520, "height": 300, "source_url": WEB_IMAGE_URL},
}


def parse(text: str) -> dict:
    action = json.loads(text)
    if action.get("type") not in {"tool", "final"}:
        raise ValueError(f"Invalid action: {action}")
    if action["type"] == "tool" and action.get("name") not in TOOL_DOCS:
        raise ValueError(f"Unknown tool: {action.get('name')}")
    return action


def run(provider: str, max_turns: int = 10, user_task: str | None = None) -> Path:
    out = ROOT / "outputs" / "stage9_acquisition_react" / provider
    out.mkdir(parents=True, exist_ok=True)
    trace = out / "trace.json"
    generate: Callable = gemini_client.generate if provider == "gemini" else ollama_client.generate
    acquired_paths: list[str] = []
    inspected: set[str] = set()
    stitched = False
    transformed = False
    history: list[dict] = []

    task = user_task or "Acquire three overlapping 520x300 photos, inspect each acquired image, stitch them left-to-right with 200 px overlap into outputs/stage9_panorama.png, then create an edge image at outputs/stage9_panorama_edges.png."
    rules = f"""You are a ReAct controller with exactly 9 functions.
User task: {task}
Operational completion criteria: acquire three overlapping 520x300 photos, inspect each acquired image, stitch them left-to-right with 200 px overlap into outputs/stage9_panorama.png, then create an edge image at outputs/stage9_panorama_edges.png. Finish only after every requested stage succeeds.
Available functions:
{json.dumps(TOOL_DOCS, ensure_ascii=False, indent=2)}

Return ONLY one JSON action per turn:
{{"type":"tool","name":"acquire_images","arguments":{{"output_dir":"outputs/stage9_photos","count":3,"width":520,"height":300,"source_url":"{WEB_IMAGE_URL}"}},"decision_summary":"reason"}}
{{"type":"tool","name":"image_info","arguments":{{"path":"path returned by acquire_images"}},"decision_summary":"reason"}}
{{"type":"tool","name":"stitch_images","arguments":{{"paths":["three returned paths"],"output_path":"outputs/stage9_panorama.png","overlap_px":200}},"decision_summary":"reason"}}
{{"type":"tool","name":"transform_image","arguments":{{"path":"outputs/stage9_panorama.png","output_path":"outputs/stage9_panorama_edges.png","operation":"edges"}},"decision_summary":"reason"}}
{{"type":"final","answer":"result","decision_summary":"why complete"}}

Use Observation paths exactly. Acquire once, inspect each photo once, stitch once, transform once, then final. Select only relevant functions from all nine. Give concise decision summaries, not hidden chain-of-thought.
"""
    started = time.perf_counter()
    for turn in range(1, max_turns + 1):
        prompt = rules + "\nExecution history:\n" + json.dumps(history, ensure_ascii=False, indent=2) + "\nChoose the next action."
        response = generate(prompt)
        action = parse(response.text)
        event = {"turn": turn, "model": response.model, "elapsed_ms": response.elapsed_ms, "action": action}
        print(f"Turn {turn}: {action['type']} {action.get('name', '')}", flush=True)
        if action["type"] == "final":
            if not (acquired_paths and len(inspected) == 3 and stitched and transformed):
                event["observation"] = {"error": "Cannot finish; acquisition, inspection, stitching, and edge transformation must all succeed."}
                history.append(event); continue
            event["observation"] = {"completed": True, "panorama": str(PANORAMA), "edges": str(EDGES)}
            history.append(event); break
        name, args = action["name"], action.get("arguments", {})
        try:
            if name == "acquire_images":
                if acquired_paths:
                    observation = {"error": "Images were already acquired", "paths": acquired_paths}
                else:
                    observation = acquire_images(str(PHOTO_DIR), 3, 520, 300, WEB_IMAGE_URL)
                    acquired_paths = [str(Path(p).resolve()) for p in observation["paths"]]
            elif name == "image_info":
                candidate = str((ROOT / str(args["path"])).resolve()) if not Path(str(args["path"])).is_absolute() else str(Path(str(args["path"])).resolve())
                if candidate not in acquired_paths:
                    observation = {"error": "Use one exact path returned by acquire_images", "paths": acquired_paths}
                elif candidate in inspected:
                    observation = {"error": "This image was already inspected", "inspected": sorted(inspected)}
                else:
                    observation = image_info(candidate); inspected.add(candidate)
            elif name == "stitch_images":
                if len(inspected) != 3:
                    observation = {"error": "Inspect all acquired images first", "inspected_count": len(inspected)}
                else:
                    observation = stitch_images(acquired_paths, str(PANORAMA), 200); stitched = True
            elif name == "transform_image":
                if not stitched:
                    observation = {"error": "Stitch the panorama first"}
                else:
                    observation = transform_image(str(PANORAMA), str(EDGES), "edges"); transformed = True
            else:
                observation = {"error": f"{name} is irrelevant to this image task."}
        except Exception as exc:
            observation = {"error": f"{type(exc).__name__}: {exc}"}
        event["observation"] = observation
        history.append(event)
    else:
        raise RuntimeError("Acquisition agent did not finish within the turn limit")

    payload = {
        "provider": provider,
        "user_task": task,
        "task_source": "STT transcript" if user_task else "typed default",
        "action_space_count": len(TOOL_DOCS),
        "action_space": list(TOOL_DOCS),
        "acquisition_completed": bool(acquired_paths),
        "all_inputs_inspected": len(inspected) == 3,
        "stitch_completed": stitched,
        "transformation_completed": transformed,
        "panorama": str(PANORAMA),
        "edges": str(EDGES),
        "total_elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "events": history,
    }
    trace.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Trace: {trace}")
    print(f"Panorama: {PANORAMA}")
    print(f"Edges: {EDGES}")
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    args = parser.parse_args()
    run(args.provider)
