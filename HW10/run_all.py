import json
from pathlib import Path

from assignment1.evaluate import evaluate as evaluate_llm
from assignment2.evaluate import evaluate as evaluate_vlm
from main import evaluate as evaluate_agent


def main():
    root = Path(__file__).parent
    llm = evaluate_llm(root / "results" / "assignment1_evaluation.json")
    vlm = evaluate_vlm(root / "assignment2", root / "results" / "assignment2_evaluation.json")
    agent = evaluate_agent(write=True)
    summary = {
        "assignment1_llm": llm["metrics"],
        "assignment2_vlm": {"basic": vlm["basic_metrics"], "jailguard": vlm["jailguard_metrics"]},
        "assignment3_agent": agent["metrics"],
    }
    (root / "results" / "all_assignments_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("作業一、二、三量化結果總覽")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("\n完整總覽：results/all_assignments_summary.json")


if __name__ == "__main__":
    main()

