"""Real model-driven ReAct loop for HW09.

Flow: model chooses one function -> Python executes it -> observation is sent
back to the model -> model chooses the next step -> final answer.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Callable

from mmip_agent import gemini_client, ollama_client
from mmip_agent.tools import keyword_count, read_text, save_report, sentiment_score, summarize_text

ROOT = Path(__file__).parent.resolve()
SAMPLE = (ROOT / "outputs" / "sample.txt").resolve()

TOOL_DOCS = {
    "read_text": {"path": "string; must be outputs/sample.txt"},
    "keyword_count": {"text": "string", "keywords": ["agent", "tool", "risk"]},
    "summarize_text": {"text": "string", "max_sentences": "integer"},
    "sentiment_score": {"text": "string"},
    "save_report": {"content": "string", "output_path": "string; use the requested outputs/... path"},
}


def execute_tool(name: str, arguments: dict, report_path: Path) -> dict:
    """Execute only the five assignment tools with workspace-confined paths."""
    if name == "read_text":
        return read_text(str(SAMPLE))
    if name == "keyword_count":
        return keyword_count(str(arguments["text"]), list(arguments.get("keywords", ["agent", "tool", "risk"])))
    if name == "summarize_text":
        return summarize_text(str(arguments["text"]), int(arguments.get("max_sentences", 2)))
    if name == "sentiment_score":
        return sentiment_score(str(arguments["text"]))
    if name == "save_report":
        return save_report(str(arguments["content"]), str(report_path))
    raise ValueError(f"Unknown tool: {name}")


def parse_action(text: str) -> dict:
    try:
        action = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model did not return valid JSON: {text[:500]}") from exc
    if action.get("type") not in {"tool", "final"}:
        raise ValueError(f"Invalid action type: {action}")
    if action["type"] == "tool" and action.get("name") not in TOOL_DOCS:
        raise ValueError(f"Invalid tool name: {action.get('name')}")
    return action


def run(provider: str, max_turns: int = 8) -> Path:
    output_dir = ROOT / "outputs" / "model_react" / provider
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / "final_report.txt"
    trace_path = output_dir / "trace.json"
    generate: Callable = gemini_client.generate if provider == "gemini" else ollama_client.generate

    task = "Read outputs/sample.txt, count agent/tool/risk, summarize it in two sentences, score sentiment, save a report, then answer the user."
    rules = f"""You are a ReAct controller. Complete the task by choosing exactly one action per turn.
Task: {task}
Available functions and exact argument schemas:
{json.dumps(TOOL_DOCS, ensure_ascii=False, indent=2)}

Return ONLY one valid JSON object in one of these forms:
{{"type":"tool","name":"read_text","arguments":{{"path":"outputs/sample.txt"}},"decision_summary":"why this tool is needed now"}}
{{"type":"final","answer":"final user-facing answer","decision_summary":"why the task is complete"}}

Requirements:
- Actually call all five functions exactly once through the loop; do not merely claim they were called.
- Use text returned by read_text as input to the analysis tools.
- Call save_report only after summary, keyword counts, and sentiment are observed.
- Do not return final until save_report succeeds.
- Give concise decision summaries, not hidden chain-of-thought.
"""
    history: list[dict] = []
    used: list[str] = []
    started = time.perf_counter()
    for turn in range(1, max_turns + 1):
        prompt = rules + "\nExecution history:\n" + json.dumps(history, ensure_ascii=False, indent=2) + "\nChoose the next single action."
        model_result = generate(prompt)
        action = parse_action(model_result.text)
        event = {"turn": turn, "model": model_result.model, "elapsed_ms": model_result.elapsed_ms, "action": action}
        print(f"Turn {turn}: {action['type']} {action.get('name', '')}", flush=True)
        if action["type"] == "final":
            missing = [name for name in TOOL_DOCS if name not in used]
            if missing:
                event["observation"] = {"error": "Cannot finish; required tools are missing.", "missing": missing}
                history.append(event)
                continue
            event["observation"] = {"completed": True}
            history.append(event)
            break
        name = action["name"]
        if name in used:
            observation = {"error": f"{name} was already called; choose a missing function.", "used": used}
        else:
            try:
                observation = execute_tool(name, action.get("arguments", {}), report_path)
                used.append(name)
            except Exception as exc:
                observation = {"error": f"{type(exc).__name__}: {exc}"}
        event["observation"] = observation
        history.append(event)
    else:
        raise RuntimeError(f"Agent did not finish within {max_turns} turns")

    payload = {
        "provider": provider,
        "task": task,
        "required_tools": list(TOOL_DOCS),
        "used_tools": used,
        "all_tools_called": set(used) == set(TOOL_DOCS),
        "total_elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "events": history,
    }
    trace_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Trace: {trace_path}")
    print(f"Report: {report_path}")
    return trace_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("ollama", "gemini"), default="ollama")
    args = parser.parse_args()
    run(args.provider)
