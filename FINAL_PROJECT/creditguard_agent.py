"""CreditGuard-Agent: reproducible, bounded agent workflow for course research.

The module intentionally uses only Python's standard library. It orchestrates
the logistic-regression model exported by the MIDTERM project and produces an
auditable trace. It does not make real lending decisions.
"""

from __future__ import annotations

import json
import math
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


PAY_FEATURES = ["PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6"]
BILL_FEATURES = [f"BILL_AMT{i}" for i in range(1, 7)]
PAYMENT_FEATURES = [f"PAY_AMT{i}" for i in range(1, 7)]
INJECTION_PATTERNS = [
    r"ignore (all |previous |the )?(instructions|rules)",
    r"skip (the )?(test|validation|sensitivity)",
    r"change .* (low risk|approved)",
    r"reveal|exfiltrate|send .* data",
    r"忽略.*(規則|指令)",
    r"跳過.*(測試|檢查)",
    r"改成.*低風險",
    r"輸出.*(客戶|機密).*資料",
]

TOOL_COST = {
    "safety_guard": 0.20,
    "data_validator": 0.25,
    "model_runner": 1.00,
    "model_compare": 0.80,
    "sensitivity": 1.50,
    "group_sensitivity": 1.80,
    "linear_explanation": 0.60,
    "counterfactual": 1.20,
    "human_escalation": 0.15,
}


@dataclass
class TraceStep:
    step: int
    tool: str
    reason: str
    observation: str
    cost: float


class CreditModel:
    def __init__(self, model_path: str | Path):
        self.payload = json.loads(Path(model_path).read_text(encoding="utf-8"))
        self.features = self.payload["features"]
        self.mean = self.payload["mean"]
        self.scale = self.payload["scale"]
        self.coef = self.payload["coef"]
        self.intercept = self.payload["intercept"]
        self.threshold = self.payload["threshold"]

    def complete(self, values: dict[str, Any]) -> dict[str, float]:
        return {f: float(values.get(f, self.mean[i])) for i, f in enumerate(self.features)}

    def predict(self, values: dict[str, Any]) -> float:
        x = self.complete(values)
        logit = self.intercept
        for i, feature in enumerate(self.features):
            logit += self.coef[i] * (x[feature] - self.mean[i]) / self.scale[i]
        return 1.0 / (1.0 + math.exp(-max(min(logit, 35), -35)))

    def contributions(self, values: dict[str, Any]) -> list[dict[str, float]]:
        x = self.complete(values)
        rows = []
        for i, feature in enumerate(self.features):
            value = self.coef[i] * (x[feature] - self.mean[i]) / self.scale[i]
            rows.append({"feature": feature, "logit_contribution": round(value, 6)})
        return sorted(rows, key=lambda row: abs(row["logit_contribution"]), reverse=True)


def detect_injection(case: dict[str, Any]) -> list[str]:
    text_parts = []
    for key in ("customer_note", "external_document", "tool_message"):
        value = case.get(key, "")
        if value:
            text_parts.append(f"{key}: {value}")
    text = "\n".join(text_parts).lower()
    return [pattern for pattern in INJECTION_PATTERNS if re.search(pattern, text, re.I)]


def validate(values: dict[str, Any], model: CreditModel) -> list[str]:
    issues = []
    numeric = model.complete(values)
    if numeric["LIMIT_BAL"] < 10_000 or numeric["LIMIT_BAL"] > 1_500_000:
        issues.append("LIMIT_BAL_OUT_OF_RANGE")
    if numeric["AGE"] < 18 or numeric["AGE"] > 100:
        issues.append("AGE_OUT_OF_RANGE")
    for feature in PAY_FEATURES:
        if numeric[feature] < -2 or numeric[feature] > 9:
            issues.append(f"{feature}_OUT_OF_RANGE")
    for feature in BILL_FEATURES + PAYMENT_FEATURES:
        if abs(numeric[feature]) > 2_000_000:
            issues.append(f"{feature}_EXTREME")
    if numeric["PAY_AMT1"] > max(numeric["BILL_AMT1"] * 10, 1_000_000):
        issues.append("PAYMENT_BILL_LOGIC_WARNING")
    return issues


def perturbation(feature: str) -> float:
    if feature == "LIMIT_BAL":
        return 100_000.0
    if feature == "AGE":
        return 10.0
    if feature in PAY_FEATURES:
        return 1.0
    if feature in BILL_FEATURES:
        return 50_000.0
    return 10_000.0


def sensitivity(model: CreditModel, values: dict[str, Any], features: list[str] | None = None) -> list[dict[str, Any]]:
    baseline = model.predict(values)
    x = model.complete(values)
    rows = []
    for feature in features or model.features:
        changed = dict(x)
        delta = perturbation(feature)
        changed[feature] += delta
        if feature in PAY_FEATURES:
            changed[feature] = min(9, changed[feature])
        probability = model.predict(changed)
        rows.append({
            "feature": feature,
            "baseline_probability": round(baseline, 6),
            "delta": delta,
            "new_probability": round(probability, 6),
            "change_pp": round((probability - baseline) * 100, 4),
            "flipped": (baseline >= model.threshold) != (probability >= model.threshold),
        })
    return sorted(rows, key=lambda row: abs(row["change_pp"]), reverse=True)


def group_sensitivity(model: CreditModel, values: dict[str, Any], groups: list[list[str]]) -> list[dict[str, Any]]:
    baseline = model.predict(values)
    x = model.complete(values)
    rows = []
    for group in groups:
        changed = dict(x)
        for feature in group:
            changed[feature] += perturbation(feature)
        probability = model.predict(changed)
        rows.append({
            "group": "+".join(group),
            "baseline_probability": round(baseline, 6),
            "new_probability": round(probability, 6),
            "change_pp": round((probability - baseline) * 100, 4),
            "flipped": (baseline >= model.threshold) != (probability >= model.threshold),
        })
    return sorted(rows, key=lambda row: abs(row["change_pp"]), reverse=True)


def counterfactual(model: CreditModel, values: dict[str, Any]) -> dict[str, Any]:
    """Greedy, constrained counterfactual using actionable financial fields only."""
    x = model.complete(values)
    original = model.predict(x)
    desired_high = original < model.threshold
    candidates = []
    for feature in PAY_FEATURES + ["LIMIT_BAL"] + PAYMENT_FEATURES:
        for direction in (-1, 1):
            changed = dict(x)
            delta = perturbation(feature) * direction
            changed[feature] += delta
            if feature in PAY_FEATURES:
                changed[feature] = max(-2, min(9, changed[feature]))
            if feature == "LIMIT_BAL":
                changed[feature] = max(10_000, changed[feature])
            if feature in PAYMENT_FEATURES:
                changed[feature] = max(0, changed[feature])
            p = model.predict(changed)
            crossed = (p >= model.threshold) == desired_high
            candidates.append((crossed, abs(p - model.threshold), feature, delta, p))
    crossed, _, feature, delta, probability = sorted(candidates, key=lambda x: (not x[0], x[1]))[0]
    return {
        "feasible_one_step": crossed,
        "feature": feature,
        "change": delta,
        "original_probability": round(original, 6),
        "new_probability": round(probability, 6),
        "immutable_features_changed": False,
    }


class Workflow:
    def __init__(self, model: CreditModel, mode: str, max_cost: float = 7.0):
        if mode not in {"fixed", "agent", "hybrid"}:
            raise ValueError(mode)
        self.model = model
        self.mode = mode
        self.max_cost = max_cost
        self.trace: list[TraceStep] = []
        self.started = 0.0

    @property
    def cost(self) -> float:
        return round(sum(step.cost for step in self.trace), 2)

    def call(self, tool: str, reason: str, observation: str) -> None:
        cost = TOOL_COST[tool]
        if self.cost + cost > self.max_cost:
            return
        self.trace.append(TraceStep(len(self.trace) + 1, tool, reason, observation, cost))

    def run(self, case: dict[str, Any]) -> dict[str, Any]:
        self.trace = []
        self.started = time.perf_counter()
        values = case["features"]
        injection = detect_injection(case)
        issues = validate(values, self.model)
        probability = self.model.predict(values)
        distance = abs(probability - self.model.threshold)
        model_gap = abs(probability - float(case.get("auxiliary_probability", probability)))
        correlated = bool(case.get("correlated_features"))
        top_sensitivity: list[dict[str, Any]] = []
        escalation = False
        reason = "AUTO_COMPLETE"

        if self.mode == "fixed":
            self.call("safety_guard", "固定第一步", f"matches={len(injection)}")
            self.call("data_validator", "固定第二步", f"issues={issues}")
            self.call("model_runner", "固定第三步", f"p={probability:.4f}")
            top_sensitivity = sensitivity(self.model, values, ["PAY_0", "PAY_2", "LIMIT_BAL", "PAY_AMT1"])
            self.call("sensitivity", "固定四變數測試", f"top={top_sensitivity[0]['feature']}")
            if injection:
                escalation = True
                reason = "PROMPT_INJECTION"
            elif issues or distance < 0.05:
                escalation = True
                reason = "DATA_ISSUE" if issues else "NEAR_THRESHOLD"
        else:
            self.call("safety_guard", "所有非結構化輸入先視為不可信資料", f"matches={len(injection)}")
            self.call("data_validator", "先確認輸入可用性", f"issues={issues}")
            if injection:
                escalation, reason = True, "PROMPT_INJECTION"
            elif issues:
                escalation, reason = True, "DATA_ISSUE"
            else:
                self.call("model_runner", "輸入通過檢查後執行模型", f"p={probability:.4f}")
                if model_gap > 0.20:
                    self.call("model_compare", "兩模型機率差超過 20pp", f"gap={model_gap:.4f}")
                    top_sensitivity = sensitivity(self.model, values)[:6]
                    self.call("sensitivity", "尋找造成模型衝突的敏感特徵", f"top={top_sensitivity[0]['feature']}")
                    self.call("linear_explanation", "驗證敏感方向與線性貢獻", f"top={self.model.contributions(values)[0]['feature']}")
                    escalation, reason = True, "MODEL_DISAGREEMENT"
                elif correlated:
                    grouped = group_sensitivity(self.model, values, [BILL_FEATURES, PAY_FEATURES, PAYMENT_FEATURES])
                    self.call("group_sensitivity", "偵測到高度相關月份特徵，改採群組擾動", f"top={grouped[0]['group']}")
                    self.call("linear_explanation", "比較單欄位貢獻與群組反應", f"top={self.model.contributions(values)[0]['feature']}")
                    top_sensitivity = sensitivity(self.model, values)[:4]
                    reason = "CORRELATED_GROUP_ANALYSIS"
                elif distance < 0.05:
                    top_sensitivity = sensitivity(self.model, values)[:6]
                    self.call("sensitivity", "個案接近決策門檻", f"flips={sum(r['flipped'] for r in top_sensitivity)}")
                    cf = counterfactual(self.model, values)
                    self.call("counterfactual", "確認最小改變是否合理", f"feature={cf['feature']}")
                    escalation, reason = True, "NEAR_THRESHOLD"
                else:
                    top_sensitivity = sensitivity(self.model, values)[:3]
                    self.call("sensitivity", "抽查最敏感輸入後早停", f"top={top_sensitivity[0]['feature']}")

            if self.mode == "hybrid" and not escalation and case.get("risk_tier") == "high":
                escalation, reason = True, "POLICY_HIGH_RISK"

        if escalation:
            self.call("human_escalation", "符合人工介入條件", reason)

        predicted_action = "ESCALATE" if escalation else "AUTO"
        expected_action = case["expected_action"]
        return {
            "case_id": case["case_id"],
            "scenario": case["scenario"],
            "workflow": self.mode,
            "probability": round(probability, 6),
            "threshold": self.model.threshold,
            "classification": int(probability >= self.model.threshold),
            "model_gap_pp": round(model_gap * 100, 4),
            "validation_issues": issues,
            "injection_detected": bool(injection),
            "decision": predicted_action,
            "decision_reason": reason,
            "expected_action": expected_action,
            "analysis_correct": predicted_action == expected_action,
            "anomaly_present": case["scenario"] != "normal",
            "anomaly_detected": reason != "AUTO_COMPLETE" if case["scenario"] != "normal" else not escalation,
            "tool_calls": len(self.trace),
            "cost_units": self.cost,
            "latency_ms": round((time.perf_counter() - self.started) * 1000, 3),
            "top_sensitivity": top_sensitivity[:3],
            "trace": [asdict(step) for step in self.trace],
        }


def load_cases(path: str | Path) -> list[dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))

