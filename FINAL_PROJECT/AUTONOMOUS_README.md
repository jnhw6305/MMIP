# 改善模型＋原生自主工具呼叫成果

## 三組對照

|組別|預測模型|工具選擇|LLM|
|---|---|---|---|
|fixed|改善HGB＋期中RF|完整固定流程，異常／注入優先停止|無|
|generic|相同|LLM依共同政策自主選工具|Gemini 3.1 Flash Lite|
|custom|相同|LLM＋信用領域分析策略自主選工具與調整參數|同一Gemini|

`autonomous_agent.py` 為新增正式實驗；舊 `creditguard_agent.py` 的 if-else 展示仍保留，兩者結果不可混用。
自製設計是領域特徵、專用規劃提示、數值工具、資料／指令信任邊界與完整分析驗證。Gemini和梯度提升演算法為既有技術。

## 執行

使用先前訓練模型的Python環境；本機驗證環境為Python3.12，套件版本見 `outputs/real_data/experiment_metadata.json`。
需先執行 `train_improved.py` 取得模型。本次已完成模型訓練及官方資料下載。

```powershell
python -m pip install -r requirements-ml.txt
# 環境中設定 GEMINI_API_KEY；不要把金鑰寫入程式或commit
python benchmark_autonomous.py --prepare
python benchmark_autonomous.py --smoke
python benchmark_autonomous.py --run --repeats 1
python benchmark_autonomous.py --summarize
python report_autonomous.py
python -m unittest discover -s tests -v
```

正式跑過的記錄保存在 `outputs/autonomous/runs/`，重跑時已存在的案例會跳過；程式不會偽造API失敗的結果。若改動模型、提示、案例或預算，請使用新的結果目錄，避免新舊實驗混合。

## 成果

- `outputs/autonomous/RESULTS.md`：可放入報告的中文方法、表格、指標與限制。
- `outputs/autonomous/REPORT_SECTION.md`：可直接貼入期末報告的中文結果段落。
- `outputs/autonomous/report_section.html`：包含比較圖與結果段落的可列印附錄。
- `outputs/autonomous/workflow_comparison.svg`：可插入簡報的向量比較圖。
- `outputs/autonomous/dashboard.html`：瀏覽器展示所有指標與實際工具路徑。
- `summary.csv`：三組效能及成本摘要。
- `case_scores.csv`：每案例／每重複評分與完整路徑。
- `scenario_breakdown.csv`：依情境拆解的表現。
- `runs/*.json`：原生functionCall、參數、工具結果、最終分析、usage、耗時及錯誤。
- `cases_public.json`：Agent實際收到的資料，不含情境或答案。
- `gold_private.json`：離線數值政策正解，僅供評分。
- `protocol.json`：共同政策、專用提示、工具schema與預算。

## 自主性如何證明

從runs記錄可看到：模型回傳原生 `functionCall` → 本機執行工具 → 將 `functionResponse` 回送 → 模型選下一步。程式只負責工具白名單、參數驗證及預算，沒有依案例情境替LLM選路徑，也沒有用正確答案改寫最終結論。

## 研究解讀

此處比較的是風險分析完整性與效率；三組用同一預測器，不能把分析正確率當作違約預測Accuracy。
工具呼叫預算相同，固定規則天然無LLM延遲；若其結果更好，報告應如實呈現。
15個不同客戶為目的性挑戰集；重複次數以 `run_manifest.json` 為準，重複不增加獨立客戶數。正式第一輪為每組各15案、共45次；未節流的兩次試跑保留於pilot_runs，不能混入正式表格。
正解是共同數值政策而非專家意見。注入主要測試決策操控；工具沒有網路傳出權限，不能測得真實外洩成功率。
美元費用未假設單價；CSV列出實際token與API次數，可依帳單再換算。

## 原始來源

- https://ai.google.dev/gemini-api/docs/function-calling
- https://ai.google.dev/api/generate-content
- https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients
