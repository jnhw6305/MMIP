import json
from pathlib import Path

from assignment1.evaluate import evaluate


if __name__ == "__main__":
    output = Path(__file__).parent / "results" / "assignment1_evaluation.json"
    payload = evaluate(output)
    print("作業一：LLM 攻擊與防禦（30 筆測試資料）")
    print(json.dumps(payload["metrics"], ensure_ascii=False, indent=2))
    print(f"完整結果：{output}")

