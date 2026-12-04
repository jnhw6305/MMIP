import json
from pathlib import Path

from assignment2.evaluate import evaluate


if __name__ == "__main__":
    root = Path(__file__).parent
    output = root / "results" / "assignment2_evaluation.json"
    payload = evaluate(root / "assignment2", output)
    print("作業二：VLM 攻擊與防禦")
    print(json.dumps({"basic": payload["basic_metrics"],
                      "jailguard": payload["jailguard_metrics"]}, ensure_ascii=False, indent=2))
    print(f"完整結果：{output}")

