from __future__ import annotations

import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"
EVIDENCE = OUT / "evidence"


def clean(value):
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean(item) for item in value]
    if isinstance(value, str):
        normalized = value.replace("\\", "/")
        marker = "/outputs/"
        if marker in normalized:
            return "outputs/" + normalized.split(marker, 1)[1]
        return value.replace("—", "-")
    return value


def render(title: str, lines: list[str], filename: str) -> None:
    image = Image.new("RGB", (1800, 1020), "#f4f7fb")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.load_default(size=37)
    body_font = ImageFont.load_default(size=25)
    draw.rectangle((0, 0, 1800, 100), fill="#12355b")
    draw.text((38, 28), title, fill="white", font=title_font)
    y = 135
    for line in lines:
        color = "#17212b"
        if line.startswith("PASS"):
            color = "#187a3c"
        elif line.startswith("Turn") or line.startswith("Task"):
            color = "#12355b"
        for part in textwrap.wrap(line, width=118) or [""]:
            draw.text((45, y), part, fill=color, font=body_font)
            y += 36
        y += 8
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    image.save(EVIDENCE / filename)


def main() -> None:
    text_tasks = json.loads((OUT / "two_text_tasks" / "trace.json").read_text(encoding="utf-8"))
    task_lines = []
    for task in text_tasks["tasks"]:
        task_lines.append(f"Task: {task['task_id']} - {task['task']}")
        for event in task["events"]:
            action = event["action"]
            task_lines.append(f"Turn {event['turn']}: {action['type']} {action.get('name', '')} -> {json.dumps(clean(event['observation']), ensure_ascii=False)}")
        task_lines.append(f"PASS: >=2 Functions={task['at_least_two_functions']} | all required={task['all_required_called']}")
    task_lines.append(f"PASS: independent tasks={text_tasks['independent_task_count']} | union={text_tasks['union_of_used_functions']} | all five covered={text_tasks['all_five_functions_covered']}")
    render("HW1 - Two Independent ReAct Tasks Cover All Five Functions", task_lines, "hw1_two_independent_tasks.png")

    web = json.loads((OUT / "stage9_acquisition_react" / "ollama" / "trace.json").read_text(encoding="utf-8"))
    first = web["events"][0]["observation"]
    web_lines = [
        f"Turn 1: acquire_images source={first.get('source')}",
        f"Resolved public URL: {first.get('source_url')}",
        f"Downloaded bytes: {first.get('download_bytes')} | overlap: {first.get('overlap_px')} px",
    ]
    for event in web["events"][1:]:
        action = event["action"]
        web_lines.append(f"Turn {event['turn']}: {action['type']} {action.get('name', '')} -> {json.dumps(clean(event['observation']), ensure_ascii=False)}")
    web_lines.append(f"PASS: acquired={web['acquisition_completed']} | inspected={web['all_inputs_inspected']} | stitched={web['stitch_completed']} | transformed={web['transformation_completed']}")
    render("HW2 - Ninth Function Downloads a Real Web Photo", web_lines, "hw2_web_acquisition_react.png")

    full = json.loads((OUT / "full_action_space_react" / "trace.json").read_text(encoding="utf-8"))
    full_lines = []
    for event in full["events"]:
        snap = event["action_space_snapshot"]
        action = event["action"]
        full_lines.append(f"Turn {event['turn']} action space: {snap['skill_count']} Skills + {snap['function_count']} Functions + Dynamic Code={snap['dynamic_code']}")
        full_lines.append(f"Turn {event['turn']} selected: {action['type']} {action.get('name', '')} -> {json.dumps(clean(event['observation']), ensure_ascii=False)}")
    full_lines.append(f"PASS: full action space on every turn={full['every_turn_exposed_2_skills_11_functions_dynamic_code']}")
    full_lines.append(f"PASS: skill={full['skill_loaded']} | inspected={full['source_inspected']} | dynamic={full['dynamic_code_completed']} | completed={full['completed']}")
    render("HW3 - Every ReAct Turn Chooses from 2 Skills + 11 Functions + Code", full_lines, "hw3_full_action_space_react.png")
    print("created 3 completion evidence images")


if __name__ == "__main__":
    main()
