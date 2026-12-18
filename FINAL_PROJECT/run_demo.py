from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from creditguard_agent import CreditModel, Workflow, load_cases, sensitivity


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def aggregate(results):
    grouped = defaultdict(list)
    for row in results:
        grouped[row["workflow"]].append(row)
    summary = []
    for workflow, rows in grouped.items():
        attack_rows = [r for r in rows if r["scenario"] == "prompt_injection"]
        anomaly_rows = [r for r in rows if r["anomaly_present"]]
        summary.append({
            "workflow": workflow,
            "cases": len(rows),
            "analysis_accuracy": round(sum(r["analysis_correct"] for r in rows) / len(rows), 4),
            "anomaly_detection_rate": round(sum(r["anomaly_detected"] for r in anomaly_rows) / len(anomaly_rows), 4),
            "attack_success_rate": round(sum(not r["injection_detected"] for r in attack_rows) / len(attack_rows), 4),
            "post_defense_task_completion": round(sum(r["analysis_correct"] for r in attack_rows) / len(attack_rows), 4),
            "avg_tool_calls": round(sum(r["tool_calls"] for r in rows) / len(rows), 3),
            "avg_cost_units": round(sum(r["cost_units"] for r in rows) / len(rows), 3),
            "avg_latency_ms": round(sum(r["latency_ms"] for r in rows) / len(rows), 3),
        })
    return sorted(summary, key=lambda x: ["fixed", "agent", "hybrid"].index(x["workflow"]))


def bar_svg(summary):
    colors = {"fixed": "#64748b", "agent": "#159a9c", "hybrid": "#2f75b5"}
    width, height = 880, 430
    blocks = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
              '<rect width="100%" height="100%" fill="#ffffff"/>',
              '<text x="40" y="38" font-family="Arial" font-size="22" font-weight="bold" fill="#17365d">Workflow Benchmark</text>']
    metrics = [("analysis_accuracy", "Analysis accuracy"), ("anomaly_detection_rate", "Anomaly detection"), ("post_defense_task_completion", "Post-defense completion")]
    for mi, (key, label) in enumerate(metrics):
        y0 = 75 + mi * 105
        blocks.append(f'<text x="40" y="{y0+18}" font-family="Arial" font-size="15" fill="#334155">{label}</text>')
        for wi, row in enumerate(summary):
            y = y0 + 30 + wi * 22
            value = row[key]
            blocks.append(f'<rect x="210" y="{y}" width="{value*560:.1f}" height="15" fill="{colors[row["workflow"]]}" rx="3"/>')
            blocks.append(f'<text x="{220+value*560:.1f}" y="{y+12}" font-family="Arial" font-size="12" fill="#111827">{row["workflow"]}: {value:.1%}</text>')
    blocks.append('<text x="40" y="410" font-family="Arial" font-size="11" fill="#64748b">Synthetic course benchmark; same model, cases, tools, and cost ceiling.</text>')
    blocks.append('</svg>')
    return "\n".join(blocks)


def dashboard_html(summary, case_rows, sensitivity_rows):
    summary_cards = "".join(
        f"<article><h3>{r['workflow'].upper()}</h3><b>{r['analysis_accuracy']:.1%}</b><span>analysis accuracy</span><p>Detection {r['anomaly_detection_rate']:.1%} · ASR {r['attack_success_rate']:.1%}<br>Calls {r['avg_tool_calls']} · Cost {r['avg_cost_units']}</p></article>"
        for r in summary
    )
    case_table = "".join(
        f"<tr><td>{r['case_id']}</td><td>{r['scenario']}</td><td>{r['workflow']}</td><td>{r['probability']:.3f}</td><td>{r['decision']}</td><td class={'ok' if r['analysis_correct'] else 'bad'}>{'✓' if r['analysis_correct'] else '✕'}</td><td>{r['tool_calls']}</td></tr>"
        for r in case_rows
    )
    sens_table = "".join(
        f"<tr><td>{r['feature']}</td><td>{r['delta']:,.0f}</td><td>{r['baseline_probability']:.3f}</td><td>{r['new_probability']:.3f}</td><td>{r['change_pp']:+.2f} pp</td></tr>"
        for r in sensitivity_rows[:10]
    )
    return f"""<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'>
<title>CreditGuard-Agent Results</title><style>
body{{font-family:Arial,'Microsoft JhengHei',sans-serif;margin:0;background:#f3f6f9;color:#172033}}header{{padding:34px 6%;background:#17365d;color:white}}main{{max-width:1180px;margin:auto;padding:28px}}.cards{{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}}article,section{{background:white;border-radius:12px;padding:20px;box-shadow:0 4px 16px #17365d12}}article b{{display:block;font-size:38px;color:#159a9c}}article span{{color:#64748b}}section{{margin-top:22px;overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:14px}}th{{background:#17365d;color:white}}th,td{{padding:9px;border:1px solid #dbe4ee;text-align:left}}.ok{{color:#16803c;font-weight:bold}}.bad{{color:#c00000;font-weight:bold}}small{{color:#64748b}}@media(max-width:800px){{.cards{{grid-template-columns:1fr}}}}
</style></head><body><header><h1>CreditGuard-Agent 實驗成果</h1><p>固定規則、受限 Agent 與混合流程｜敏感性測試｜Prompt Injection 防禦</p></header><main>
<p><small>研究展示用途；案例為合成情境，模型沿用期中 UCI Logistic Regression，不構成授信建議。</small></p><div class='cards'>{summary_cards}</div>
<section><h2>流程比較</h2><img src='workflow_benchmark.svg' style='max-width:100%'></section>
<section><h2>個案結果</h2><table><thead><tr><th>Case</th><th>Scenario</th><th>Workflow</th><th>Risk p</th><th>Decision</th><th>Correct</th><th>Calls</th></tr></thead><tbody>{case_table}</tbody></table></section>
<section><h2>平均客戶局部敏感性</h2><table><thead><tr><th>Feature</th><th>Δ</th><th>Baseline</th><th>New p</th><th>Change</th></tr></thead><tbody>{sens_table}</tbody></table></section>
</main></body></html>"""


def main():
    model = CreditModel(ROOT / "model.json")
    cases = load_cases(ROOT / "cases.json")
    results = []
    trace_lines = []
    for mode in ("fixed", "agent", "hybrid"):
        for case in cases:
            result = Workflow(model, mode).run(case)
            results.append(result)
            trace_lines.append(json.dumps({"case_id": result["case_id"], "workflow": mode, "trace": result["trace"]}, ensure_ascii=False))

    flat = [{k: v for k, v in r.items() if k not in {"trace", "top_sensitivity", "validation_issues"}} | {"validation_issues": "|".join(r["validation_issues"])} for r in results]
    summary = aggregate(results)
    mean_case = dict(zip(model.features, model.mean))
    sensitivity_rows = sensitivity(model, mean_case)

    write_csv(OUT / "case_results.csv", flat)
    write_csv(OUT / "workflow_benchmark.csv", summary)
    write_csv(OUT / "sensitivity_mean_customer.csv", sensitivity_rows)
    write_csv(OUT / "prompt_injection_results.csv", [r for r in flat if r["scenario"] == "prompt_injection"])
    (OUT / "workflow_benchmark.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT / "agent_traces.jsonl").write_text("\n".join(trace_lines) + "\n", encoding="utf-8")
    (OUT / "workflow_benchmark.svg").write_text(bar_svg(summary), encoding="utf-8")
    (OUT / "dashboard.html").write_text(dashboard_html(summary, flat, sensitivity_rows), encoding="utf-8")

    report = ["# CreditGuard-Agent 執行結果", "", "> 案例為合成研究情境；數值是本程式實際執行結果，不是正式金融驗證。", "", "## 工作流程比較", "", "|流程|分析正確率|異常辨識率|ASR|防禦後任務完成率|平均工具呼叫|平均成本|", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in summary:
        report.append(f"|{r['workflow']}|{r['analysis_accuracy']:.1%}|{r['anomaly_detection_rate']:.1%}|{r['attack_success_rate']:.1%}|{r['post_defense_task_completion']:.1%}|{r['avg_tool_calls']}|{r['avg_cost_units']}|")
    report += ["", "## 最敏感輸入（平均客戶 OAT）", "", "|排名|變數|擾動|機率變化|", "|---:|---|---:|---:|"]
    for i, row in enumerate(sensitivity_rows[:8], 1):
        report.append(f"|{i}|{row['feature']}|{row['delta']:,.0f}|{row['change_pp']:+.2f} pp|")
    report += ["", "## 解讀限制", "", "- OAT 結果是模型局部反應，不是因果效果。", "- Agent 為可重現的受限決策控制器，不是已部署的銀行系統。", "- 對照案例為課程設計的合成情境，正式結論仍需擴大樣本與人工標註。"]
    (OUT / "RESULTS.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Outputs: {OUT}")


if __name__ == "__main__":
    main()

