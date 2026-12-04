"""Model-driven selection and safe execution of dynamically generated Pillow code."""
from __future__ import annotations

import argparse
import ast
import json
import time
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageOps

from mmip_agent import gemini_client, ollama_client
from mmip_agent.tools import TOOLS, image_info

ROOT = Path(__file__).parent.resolve()
SOURCE = ROOT / "outputs" / "stage9_panorama.png"

SKILLS = {
    "panorama-planner": "Plan and verify horizontal panorama stitching.",
    "image-quality-auditor": "Audit image dimensions, brightness, edge content, and integrity.",
}

FORBIDDEN_NODES = (ast.Import, ast.ImportFrom, ast.With, ast.Try, ast.Lambda, ast.Global, ast.Nonlocal)
FORBIDDEN_NAMES = {"eval", "exec", "open", "compile", "__import__", "input", "globals", "locals", "os", "sys", "subprocess", "ImageFilter"}


def validate_code(code: str) -> None:
    tree = ast.parse(code, mode="exec")
    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            raise ValueError(f"Forbidden syntax: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN_NAMES:
            raise ValueError(f"Forbidden name: {node.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError(f"Forbidden private attribute: {node.attr}")
    if "OUTPUT_PATH" not in code or ".save" not in code:
        raise ValueError("Generated code must save to OUTPUT_PATH")


def run(provider: str) -> Path:
    generate: Callable = gemini_client.generate if provider == "gemini" else ollama_client.generate
    out = ROOT / "outputs" / "dynamic_code" / provider
    out.mkdir(parents=True, exist_ok=True)
    target = out / "sepia_rounded.png"
    trace = out / "trace.json"
    function_descriptions = {
        name: (func.__doc__ or "").strip().splitlines()[0]
        for name, func in TOOLS.items()
    }
    prompt = f"""Choose one action for this image task from the complete action space.
Task: Apply a true sepia color tone AND transparent rounded corners to the existing panorama. Save a PNG.
Input image information: {json.dumps(image_info(str(SOURCE)), ensure_ascii=False)}

2 Agent Skills:
{json.dumps(SKILLS, ensure_ascii=False, indent=2)}

11 Functions:
{json.dumps(function_descriptions, ensure_ascii=False, indent=2)}
Important: transform_image supports only resize, grayscale, and edges. No function supplies sepia plus rounded corners.

Third option: dynamic_code. If and only if no Skill or Function implements the requested composite effect, write new Pillow code.
The code environment already provides Image, ImageOps, ImageDraw, INPUT_PATH, and OUTPUT_PATH. Do not import anything, access the network, or use literal filesystem paths. The code must call .save(OUTPUT_PATH).
Use only real Pillow APIs. A valid approach is Image.open, ImageOps.grayscale, ImageOps.colorize with dark '#704214' and light '#fff1c1', convert('RGBA'), Image.new('L', size, 0), ImageDraw.Draw(mask).rounded_rectangle(..., fill=255), putalpha(mask), and save. Do not invent a sepia_tone API and do not reference ImageFilter.
Generate code equivalent to this API sequence: img=Image.open(INPUT_PATH).convert('RGB'); gray=ImageOps.grayscale(img); sepia=ImageOps.colorize(gray, '#704214', '#fff1c1').convert('RGBA'); mask=Image.new('L', sepia.size, 0); draw=ImageDraw.Draw(mask); draw.rounded_rectangle((0, 0, sepia.size[0]-1, sepia.size[1]-1), radius=40, fill=255); sepia.putalpha(mask); sepia.save(OUTPUT_PATH). Do not call colorize as an Image method.

Return ONLY JSON:
{{"considered":{{"skills":["assessment"],"functions":["assessment"],"dynamic_code":"assessment"}},"selected_action":"skill|function|dynamic_code","selection_reason":"concise reason","code":"Python code when dynamic_code is selected"}}
"""
    started = time.perf_counter()
    attempts = []
    current_prompt = prompt
    decision = None
    response = None
    code = ""
    for attempt_number in range(1, 4):
        response = generate(current_prompt)
        decision = json.loads(response.text)
        if decision.get("selected_action") != "dynamic_code":
            raise RuntimeError(f"Model selected {decision.get('selected_action')} even though the capability is absent")
        code = str(decision.get("code", ""))
        try:
            validate_code(code)
            attempts.append({"attempt": attempt_number, "code": code, "validation": "passed"})
            break
        except ValueError as exc:
            attempts.append({"attempt": attempt_number, "code": code, "validation": "rejected", "observation": str(exc)})
            print(f"Validation Observation {attempt_number}: {exc}")
            current_prompt = prompt + f"""

Previous generated code was rejected by the safety validator.
Validator Observation: {exc}
Previous code:
{code}
Return corrected JSON. Remove all imports and use only the already-provided Image, ImageOps, ImageDraw, INPUT_PATH, and OUTPUT_PATH names.
"""
    else:
        raise RuntimeError("Dynamic code failed safety validation after three attempts")
    scope = {
        "__builtins__": {},
        "Image": Image,
        "ImageOps": ImageOps,
        "ImageDraw": ImageDraw,
        "INPUT_PATH": str(SOURCE),
        "OUTPUT_PATH": str(target),
    }
    try:
        exec(compile(code, "<dynamic_image_code>", "exec"), scope, scope)
    except Exception as first_runtime_error:
        attempts.append({"attempt": len(attempts) + 1, "code": code, "validation": "passed", "runtime": "rejected", "observation": f"{type(first_runtime_error).__name__}: {first_runtime_error}"})
        repaired = False
        for runtime_attempt in range(1, 5):
            repair_prompt = prompt + f"""

The previous code passed safety validation but failed at runtime.
Runtime Observation: {type(first_runtime_error).__name__}: {first_runtime_error}
Previous code:
{code}
Return corrected JSON. Do not import. Create an RGBA result and use a grayscale rounded-corner mask as its alpha channel; then save normally to OUTPUT_PATH without a transparency integer argument.
Use ImageOps.grayscale followed by ImageOps.colorize; there is no ImageOps.sepia_tone. Use ImageDraw.Draw(mask).rounded_rectangle to create the alpha mask. Only use the provided names.
Follow the exact valid API sequence stated in the original prompt; specifically call ImageOps.colorize(gray, '#704214', '#fff1c1'), never gray.colorize or image.colorize.
"""
            response = generate(repair_prompt)
            decision = json.loads(response.text)
            code = str(decision.get("code", ""))
            try:
                validate_code(code)
                scope = {"__builtins__": {}, "Image": Image, "ImageOps": ImageOps, "ImageDraw": ImageDraw, "INPUT_PATH": str(SOURCE), "OUTPUT_PATH": str(target)}
                exec(compile(code, "<dynamic_image_code>", "exec"), scope, scope)
                attempts.append({"attempt": len(attempts) + 1, "code": code, "validation": "passed", "runtime": "passed"})
                repaired = True
                break
            except Exception as exc:
                attempts.append({"attempt": len(attempts) + 1, "code": code, "validation": "passed_or_rejected", "runtime": "rejected", "observation": f"{type(exc).__name__}: {exc}"})
                first_runtime_error = exc
        if not repaired:
            raise RuntimeError("Dynamic code failed after runtime repair attempts")
    if not target.exists():
        raise RuntimeError("Dynamic code did not create the requested output")
    result_info = image_info(str(target))
    with Image.open(target) as result_image:
        has_alpha = result_image.mode == "RGBA" and result_image.getextrema()[3][0] == 0
    payload = {
        "provider": provider,
        "model": response.model,
        "action_space": {"skills": list(SKILLS), "functions": list(TOOLS), "dynamic_code": True},
        "action_space_counts": {"skills": len(SKILLS), "functions": len(TOOLS), "dynamic_code": 1},
        "decision": decision,
        "code_attempts": attempts,
        "generated_code": code,
        "code_validation_passed": True,
        "output": str(target),
        "output_info": result_info,
        "transparent_corners_verified": has_alpha,
        "completed": target.exists() and has_alpha,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }
    trace.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "generated_code.py").write_text(code, encoding="utf-8")
    print(f"{provider}: selected={decision['selected_action']}, validation=true, transparent_corners={has_alpha}, completed={payload['completed']}")
    print(f"Trace: {trace}")
    print(f"Output: {target}")
    return trace


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    args = parser.parse_args()
    run(args.provider)
