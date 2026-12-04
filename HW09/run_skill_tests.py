"""Progressive-disclosure Agent Skill tests with Gemini or Ollama."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Callable

from mmip_agent import gemini_client, ollama_client
from mmip_agent.tools import image_info, stitch_images, transform_image

ROOT = Path(__file__).parent.resolve()
SKILL_ROOT = ROOT / "skills"
PHOTOS = [str((ROOT / "outputs" / "stage9_photos" / f"photo_{i}.png").resolve()) for i in range(1, 4)]
PANORAMA = str((ROOT / "outputs" / "skill_panorama.png").resolve())
EDGES = str((ROOT / "outputs" / "skill_panorama_edges.png").resolve())

SKILLS = {
    "panorama-planner": "Plan and verify ordered overlapping images for horizontal panorama stitching. Use for image-stitching tasks; do not use for unrelated single-image edits.",
    "image-quality-auditor": "Audit brightness, dimensions, edge content, and output integrity of image-processing results. Use after transformations or stitching when measurable QA is required.",
}

TASKS = {
    "panorama": "Inspect three ordered overlapping photos and create a verified horizontal panorama.",
    "audit": "Audit the panorama dimensions and brightness, create an edge map, and report measurable output quality.",
}


def parse_json(text: str) -> dict:
    return json.loads(text)


def expected_skill(task: str) -> str:
    return "panorama-planner" if task == "panorama" else "image-quality-auditor"


def execute_plan(task: str, actions: list[dict]) -> list[dict]:
    observations = []
    for index, action in enumerate(actions, 1):
        name = action.get("name")
        args = action.get("arguments", {})
        if name == "image_info":
            requested = str(args.get("path", ""))
            allowed = PHOTOS + [PANORAMA, EDGES]
            resolved = str((ROOT / requested).resolve()) if requested and not Path(requested).is_absolute() else str(Path(requested).resolve())
            if resolved not in allowed:
                raise ValueError(f"Unsafe or unexpected image_info path: {requested}")
            result = image_info(resolved)
        elif name == "stitch_images" and task == "panorama":
            result = stitch_images(PHOTOS, PANORAMA, 200)
        elif name == "transform_image" and task == "audit":
            result = transform_image(PANORAMA, EDGES, "edges")
        else:
            raise ValueError(f"Invalid action for {task}: {name}")
        observations.append({"step": index, "action": action, "observation": result})
    return observations


def run_one(provider: str, task: str) -> Path:
    generate: Callable = gemini_client.generate if provider == "gemini" else ollama_client.generate
    out = ROOT / "outputs" / "skill_tests" / provider
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{task}.json"
    started = time.perf_counter()

    selection_prompt = f"""Select exactly one Agent Skill for this task.
Task: {TASKS[task]}
Available Skill metadata only:
{json.dumps(SKILLS, ensure_ascii=False, indent=2)}
Return only JSON: {{"selected_skill":"name","selection_reason":"concise reason"}}.
Do not claim to have read SKILL.md yet."""
    selection_result = generate(selection_prompt)
    selection = parse_json(selection_result.text)
    selected = selection.get("selected_skill")
    if selected not in SKILLS:
        raise ValueError(f"Model selected unknown skill: {selected}")
    selected_path = SKILL_ROOT / selected / "SKILL.md"
    raw_skill_text = selected_path.read_text(encoding="utf-8")
    skill_text = raw_skill_text.split("---", 2)[-1].strip()

    if task == "panorama":
        action_requirements = "Call image_info once for each of the three photos, then stitch_images once."
        paths = PHOTOS
    else:
        if not Path(PANORAMA).exists():
            stitch_images(PHOTOS, PANORAMA, 200)
        action_requirements = "Call image_info for the panorama, transform_image with operation edges, then image_info for the edge output."
        paths = [PANORAMA, EDGES]

    plan_prompt = f"""The selected skill has now been loaded through progressive disclosure.
Task: {TASKS[task]}
Selected Skill: {selected}
Loaded SKILL.md:
---
{skill_text}
---
Available image functions: image_info, transform_image, stitch_images.
Safe image paths: {json.dumps(paths, ensure_ascii=False)}
Required observable plan: {action_requirements}
Return only JSON: {{"skill_applied":"name","actions":[{{"name":"function","arguments":{{}}}}],"expected_checks":["check"]}}.
Use exact safe paths and do not include unrelated actions."""
    plan_result = generate(plan_prompt)
    plan = parse_json(plan_result.text)
    observations = execute_plan(task, plan.get("actions", []))

    required_count = 4 if task == "panorama" else 3
    payload = {
        "provider": provider,
        "model": plan_result.model,
        "task": TASKS[task],
        "available_skill_metadata": SKILLS,
        "selection": selection,
        "expected_skill": expected_skill(task),
        "correct_skill_selected": selected == expected_skill(task),
        "loaded_skill": selected,
        "loaded_skill_path": str(selected_path),
        "unselected_skill_not_loaded": [name for name in SKILLS if name != selected],
        "progressive_disclosure": True,
        "plan": plan,
        "observations": observations,
        "required_action_count": required_count,
        "action_count": len(observations),
        "plan_completed": len(observations) == required_count,
        "total_elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{provider} {task}: skill={selected}, actions={len(observations)}, completed={payload['plan_completed']} -> {target}")
    return target


def main(provider: str) -> None:
    run_one(provider, "panorama")
    run_one(provider, "audit")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    args = parser.parse_args()
    main(args.provider)
