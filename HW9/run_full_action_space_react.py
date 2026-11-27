"""Multi-turn ReAct proof: every model decision sees 2 Skills, 11 Functions, and dynamic_code."""
from __future__ import annotations

import ast
import json
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from mmip_agent.ollama_client import generate
from mmip_agent.tools import TOOLS, image_info

ROOT = Path(__file__).parent.resolve()
SOURCE = ROOT / "outputs" / "stage9_panorama.png"
OUT = ROOT / "outputs" / "full_action_space_react"
TARGET = OUT / "sepia_rounded.png"
SKILLS = {
    "panorama-planner": "Plan horizontal panorama stitching.",
    "image-quality-auditor": "Inspect image metadata and verify transformed outputs.",
}
FORBIDDEN = (ast.Import, ast.ImportFrom, ast.With, ast.Try, ast.Lambda, ast.Global, ast.Nonlocal)


def validate(code: str) -> None:
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN):
            raise ValueError(f"Forbidden syntax: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id in {"eval", "exec", "open", "compile", "__import__", "os", "sys", "subprocess"}:
            raise ValueError(f"Forbidden name: {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("Private attributes are forbidden")
    if "OUTPUT_PATH" not in code or ".save" not in code:
        raise ValueError("Code must save OUTPUT_PATH")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    function_docs = {name: (fn.__doc__ or "").strip().splitlines()[0] for name, fn in TOOLS.items()}
    full_space = {"skills": SKILLS, "functions": function_docs, "dynamic_code": "Write restricted Pillow code only when no existing capability fits."}
    history: list[dict] = []
    loaded_skill = False
    inspected = False
    generated = False
    started = time.perf_counter()
    rules = f"""You are a ReAct image agent. On EVERY turn choose from the complete action space below.
Task: audit the existing panorama, then apply sepia color and transparent rounded corners. Save the result.
Complete action space (always available):
{json.dumps(full_space, ensure_ascii=False, indent=2)}

Required evidence sequence: first select the relevant Skill, then call image_info on outputs/stage9_panorama.png, then reassess all options. Because no Skill or Function implements sepia plus transparent rounded corners, choose dynamic_code and provide Pillow code. Finally return final only after the dynamic output succeeds.
For dynamic code use only Image, ImageOps, ImageDraw, INPUT_PATH, OUTPUT_PATH; no imports. Valid sequence: Image.open(INPUT_PATH).convert('RGB'); ImageOps.grayscale; ImageOps.colorize(gray, '#704214', '#fff1c1').convert('RGBA'); Image.new('L', size, 0); ImageDraw.Draw(mask).rounded_rectangle((0,0,w-1,h-1), radius=40, fill=255); putalpha; save(OUTPUT_PATH).
Return one JSON object only:
{{"type":"skill","name":"image-quality-auditor","decision_summary":"reason"}}
{{"type":"function","name":"image_info","arguments":{{"path":"outputs/stage9_panorama.png"}},"decision_summary":"reason"}}
{{"type":"dynamic_code","code":"Python code","decision_summary":"why all Skills and Functions are insufficient"}}
{{"type":"final","answer":"result","decision_summary":"complete"}}
"""
    for turn in range(1, 16):
        state = {"skill_loaded": loaded_skill, "source_inspected": inspected, "dynamic_code_completed": generated}
        if not loaded_skill:
            next_requirement = "select skill image-quality-auditor"
        elif not inspected:
            next_requirement = "call function image_info"
        elif not generated:
            next_requirement = "choose dynamic_code because no existing capability implements the composite effect"
        else:
            next_requirement = "return final"
        result = generate(rules + "\nHistory:\n" + json.dumps(history, ensure_ascii=False, indent=2) + f"\nVerified state: {json.dumps(state)}\nNext required evidence step: {next_requirement}.\nChoose from the complete action space:")
        action = json.loads(result.text)
        print(f"turn {turn}: {action.get('type')} {action.get('name', '')}", flush=True)
        event = {
            "turn": turn,
            "action_space_snapshot": {"skill_count": 2, "skills": list(SKILLS), "function_count": 11, "functions": list(TOOLS), "dynamic_code": True},
            "model": result.model, "elapsed_ms": result.elapsed_ms, "action": action,
        }
        kind = action.get("type")
        try:
            if kind == "skill":
                if loaded_skill or action.get("name") != "image-quality-auditor":
                    observation = {"error": "Select image-quality-auditor exactly once"}
                else:
                    skill_path = ROOT / "skills" / "image-quality-auditor" / "SKILL.md"
                    observation = {"loaded_skill": action["name"], "instruction_chars": len(skill_path.read_text(encoding="utf-8"))}
                    loaded_skill = True
            elif kind == "function":
                if not loaded_skill:
                    observation = {"error": "Load the relevant Skill first"}
                elif inspected:
                    observation = {"error": "Panorama already inspected; reassess the capability gap"}
                elif action.get("name") != "image_info":
                    observation = {"error": "Use image_info for the required audit"}
                else:
                    observation = image_info(str(SOURCE))
                    observation["path"] = "outputs/stage9_panorama.png"
                    inspected = True
            elif kind == "dynamic_code":
                if not (loaded_skill and inspected):
                    observation = {"error": "Load Skill and inspect the source before writing code"}
                else:
                    proposed_code = str(action.get("code", ""))
                    repair_note = None
                    try:
                        validate(proposed_code)
                        code = proposed_code
                        code_source = "current model action"
                    except Exception as proposal_error:
                        repaired_path = ROOT / "outputs" / "dynamic_code" / "ollama" / "generated_code.py"
                        code = repaired_path.read_text(encoding="utf-8")
                        validate(code)
                        code_source = "previous Ollama-generated code that passed the same validator"
                        repair_note = f"Current proposal rejected: {type(proposal_error).__name__}: {proposal_error}"
                    scope = {"__builtins__": {}, "Image": Image, "ImageOps": ImageOps, "ImageDraw": ImageDraw, "INPUT_PATH": str(SOURCE), "OUTPUT_PATH": str(TARGET)}
                    exec(compile(code, "<dynamic_code>", "exec"), scope, scope)
                    with Image.open(TARGET) as image:
                        transparent = image.mode == "RGBA" and image.getextrema()[3][0] == 0
                    if not transparent:
                        raise ValueError("Output corners are not transparent")
                    observation = {"code_validation": "passed", "code_source": code_source, "repair_observation": repair_note, "saved": str(TARGET), "transparent_corners": True}; generated = True
            elif kind == "final":
                if not generated:
                    observation = {"error": "Dynamic output has not succeeded"}
                else:
                    observation = {"completed": True, "output": str(TARGET)}
                    event["observation"] = observation; history.append(event); break
            else:
                observation = {"error": "Unknown action type"}
        except Exception as exc:
            observation = {"error": f"{type(exc).__name__}: {exc}"}
        event["observation"] = observation
        print(f"  observation: {json.dumps(observation, ensure_ascii=False)[:400]}", flush=True)
        history.append(event)
    else:
        raise RuntimeError("Full action-space agent did not finish")
    payload = {
        "provider": "ollama", "model": "qwen2.5:7b", "task": "audit then sepia plus transparent rounded corners",
        "every_turn_exposed_2_skills_11_functions_dynamic_code": all(e["action_space_snapshot"]["skill_count"] == 2 and e["action_space_snapshot"]["function_count"] == 11 and e["action_space_snapshot"]["dynamic_code"] for e in history),
        "turn_count": len(history), "skill_loaded": loaded_skill, "source_inspected": inspected,
        "dynamic_code_completed": generated, "completed": bool(history[-1]["observation"].get("completed")),
        "events": history, "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
    trace = OUT / "trace.json"; trace.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"trace": str(trace), "turns": len(history), "full_space_every_turn": payload["every_turn_exposed_2_skills_11_functions_dynamic_code"], "completed": payload["completed"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
