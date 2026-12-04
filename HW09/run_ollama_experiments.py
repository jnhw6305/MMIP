from __future__ import annotations

import json
from pathlib import Path

from mmip_agent.ollama_client import generate

ROOT = Path(__file__).parent
OUT = ROOT / "outputs" / "ollama"
ARTICLE = "The AI agent is useful and fast. Clear tool feedback improves success. A slow or unclear process creates risk."
TOOLS = ["read_text", "keyword_count", "summarize_text", "sentiment_score", "save_report"]

BASE = f"""Analyze this document: {ARTICLE}
Available functions: {', '.join(TOOLS)}.
Return valid JSON with keys: decision_summary, selected_functions, function_arguments, summary, keyword_counts, sentiment, final_answer.
Do not claim a function result unless it can be derived from the supplied document."""

PROMPTS = {
    "zero_shot": BASE,
    "role_prompting": "You are a careful ReAct document-analysis agent. Explain concise tool-selection reasons, not hidden chain-of-thought.\n" + BASE,
    "structured_prompting": """Follow this observable process:
1. Observe the document and available functions.
2. Select the smallest sufficient function sequence.
3. State concise decision summaries for each selection.
4. Produce the requested JSON result.
Evaluation requires keyword counts for agent, tool, risk; a two-sentence summary; sentiment; and a save_report action.
""" + BASE,
}


def score(payload: dict) -> dict:
    selected = payload.get("selected_functions", [])
    required = {"keyword_count", "summarize_text", "sentiment_score", "save_report"}
    return {
        "valid_required_keys": all(k in payload for k in ("selected_functions", "summary", "keyword_counts", "sentiment", "final_answer")),
        "required_function_coverage": len(required.intersection(selected)),
        "mentions_all_keywords": all(k in payload.get("keyword_counts", {}) for k in ("agent", "tool", "risk")),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    index = []
    for style, prompt in PROMPTS.items():
        print(f"[{len(index) + 1}/3] Starting {style} with Ollama...", flush=True)
        result = generate(prompt)
        try:
            parsed = json.loads(result.text)
        except json.JSONDecodeError:
            parsed = {"parse_error": True, "raw_text": result.text}
        record = {
            "provider": "Ollama local open model",
            "model": result.model,
            "prompt_style": style,
            "prompt": prompt,
            "elapsed_ms": result.elapsed_ms,
            "response": parsed,
            "score": score(parsed),
            "usage_metadata": {
                "prompt_eval_count": result.raw.get("prompt_eval_count"),
                "eval_count": result.raw.get("eval_count"),
                "total_duration_ns": result.raw.get("total_duration"),
                "load_duration_ns": result.raw.get("load_duration"),
            },
        }
        path = OUT / f"{style}.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        index.append({"style": style, "file": str(path), "elapsed_ms": result.elapsed_ms, "score": record["score"]})
        print(f"[{len(index)}/3] Completed {style}: {result.elapsed_ms} ms -> {path}", flush=True)
    (OUT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
