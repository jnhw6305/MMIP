"""Run two independent Ollama ReAct tasks whose union uses all five HW1 functions."""
from __future__ import annotations

import json
import time
from pathlib import Path

from mmip_agent.ollama_client import generate
from mmip_agent.tools import keyword_count, read_text, save_report, sentiment_score, summarize_text

ROOT = Path(__file__).parent.resolve()
SOURCE = ROOT / "outputs" / "sample.txt"
OUT = ROOT / "outputs" / "two_text_tasks"

TASKS = [
    {
        "id": "task_1_topic_summary",
        "prompt": "Read outputs/sample.txt, count agent/tool/risk, and provide a two-sentence summary.",
        "required": ["read_text", "keyword_count", "summarize_text"],
    },
    {
        "id": "task_2_sentiment_report",
        "prompt": "Read outputs/sample.txt, evaluate its sentiment, and save a sentiment report.",
        "required": ["read_text", "sentiment_score", "save_report"],
    },
]


def execute(name: str, args: dict, task_id: str) -> dict:
    if name == "read_text":
        return read_text(str(SOURCE))
    if name == "keyword_count":
        return keyword_count(str(args["text"]), ["agent", "tool", "risk"])
    if name == "summarize_text":
        return summarize_text(str(args["text"]), 2)
    if name == "sentiment_score":
        return sentiment_score(str(args["text"]))
    if name == "save_report":
        return save_report(str(args["content"]), str(OUT / f"{task_id}_report.txt"))
    raise ValueError(name)


def run_task(spec: dict) -> dict:
    required = spec["required"]
    history: list[dict] = []
    used: list[str] = []
    started = time.perf_counter()
    rules = f"""You are a ReAct agent completing one independent task.
Task: {spec['prompt']}
Available functions for this task: {json.dumps(required)}
Schemas: read_text(path); keyword_count(text, keywords); summarize_text(text, max_sentences); sentiment_score(text); save_report(content, output_path).
Choose exactly one action each turn. Use observations from prior calls. Call every listed function exactly once and only return final after all succeeded.
The name field MUST be one exact name from this task's Available functions list; never use the literal word 'function'.
Return JSON only: either {{"type":"tool","name":"read_text","arguments":{{"path":"outputs/sample.txt"}},"decision_summary":"reason"}} or {{"type":"final","answer":"answer","decision_summary":"complete"}}.
"""
    for turn in range(1, 11):
        missing_now = [name for name in required if name not in used]
        result = generate(rules + "\nHistory:\n" + json.dumps(history, ensure_ascii=False, indent=2) + f"\nAlready completed: {used}\nStill required: {missing_now}\nChoose one still-required function, or final only if none remain:")
        action = json.loads(result.text)
        print(f"{spec['id']} turn {turn}: {action.get('type')} {action.get('name', '')}", flush=True)
        event = {"turn": turn, "complete_function_space": required, "action": action, "model": result.model, "elapsed_ms": result.elapsed_ms}
        if action.get("type") == "final":
            missing = [name for name in required if name not in used]
            if missing:
                event["observation"] = {"error": "Required functions remain", "missing": missing}
                history.append(event)
                continue
            event["observation"] = {"completed": True}
            history.append(event)
            break
        name = action.get("name")
        if name not in required:
            observation = {"error": "Choose from this task's function space", "available": required}
        elif name in used:
            observation = {"error": "Function already used", "used": used}
        else:
            try:
                observation = execute(name, action.get("arguments", {}), spec["id"])
                used.append(name)
            except Exception as exc:
                observation = {"error": f"{type(exc).__name__}: {exc}"}
        event["observation"] = observation
        print(f"  observation: {json.dumps(observation, ensure_ascii=False)[:300]}", flush=True)
        history.append(event)
    else:
        raise RuntimeError(f"{spec['id']} did not finish")
    return {
        "task_id": spec["id"], "task": spec["prompt"], "required_functions": required,
        "used_functions": used, "at_least_two_functions": len(set(used)) >= 2,
        "all_required_called": set(used) == set(required), "events": history,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    results = [run_task(spec) for spec in TASKS]
    payload = {
        "provider": "ollama", "model": "qwen2.5:7b", "independent_task_count": len(results),
        "tasks": results, "union_of_used_functions": sorted({name for task in results for name in task["used_functions"]}),
        "all_five_functions_covered": len({name for task in results for name in task["used_functions"]}) == 5,
        "completed": all(task["all_required_called"] for task in results),
    }
    target = OUT / "trace.json"
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"trace": str(target), "tasks": len(results), "all_five": payload["all_five_functions_covered"], "completed": payload["completed"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
