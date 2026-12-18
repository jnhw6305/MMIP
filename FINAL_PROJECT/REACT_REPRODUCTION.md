# ReAct 方法移植與正式比較

## 可追溯來源

- 原始論文：Yao et al. (2023), ReAct: Synergizing Reasoning and Acting in Language Models, ICLR 2023. https://arxiv.org/abs/2210.03629
- 作者公開實作：https://github.com/ysymyth/ReAct
- 固定版本：`6bdb3a1fd38b8188fc7ba4102969fe483df8fdc9`
- 主要參考迴圈：該版本 `hotpotqa.ipynb` 的 `webthink`，本地保存在 `vendor/ReAct/`，保留MIT授權。

本專案重現方法並移植任務，不宣稱重現原論文原始模型、資料集與分數，也不把此基準稱為所有公開Agent的代表。

## 保留與調整

|項目|作者公開程式|本專案|
|---|---|---|
|工作迴圈|編號Thought→Action→Observation|保留；每步一個工具|
|下一步決定|模型依先前觀察產生行動|保留|
|觀察|真實環境回傳|真實HGB、RF、資料及敏感性工具；丟棄模型虛構觀察|
|解析失敗|額外一次Action-only生成|保留並計入請求預算|
|語言模型|text-davinci-002|相同Gemini 3.1 Flash-Lite用於三LLM組|
|任務與工具|HotpotQA、Search/Lookup/Finish|信用風險工具與JSON參數|
|示例|六個問答示例|兩個信用任務訓練示例，三LLM組共用|
|最多步數|7|三LLM組均9行動／9生成請求|
|每次輸出上限|100 tokens|三LLM組均700 tokens|

## 自製貢獻與消融

1. `react`：公開ReAct迴圈的信用風險任務移植，含共同政策與可選verify工具。
2. `creditguard_no_verifier`：相同迴圈與工具，加上信用領域的工具選擇與避免重複檢查策略。
3. `creditguard`：相同領域規劃，加上結案數值證據驗證／報告編譯。缺少證據時拒絕結案；證據齊備時可修正LLM提案，修正項目明確記錄。
4. `fixed`：完整固定流程，作為速度與數值政策正確性的強基準。

驗證器讀取Agent已收集的工具結果；不讀gold、不讀測試標籤、不隱藏執行額外模型。最終正確率包含驗證器的幫助，不能解讀成LLM自身推理正確率。LLM仍自主選擇工具與參數。

## 執行

使用具有requirements-ml.txt套件的Python環境；本機為Python3.12。需環境變數GEMINI_API_KEY，不得寫入程式或commit。
正式版本見requirements-react-lock.txt；若重現訓練模型，應使用同一環境，因joblib模型不保證跨scikit-learn版本相容。

```powershell
python benchmark_react.py --prepare
python benchmark_react.py --smoke
python -m unittest discover -s tests -v
python benchmark_react.py --run
python benchmark_react.py --summarize
python audit_react.py
python report_react.py
python plot_react.py
```

準備案例會排除上一輪Agent用過的15名客戶。正式提示、示例、案例與原始碼雜湊在跑測試前保存。已存在的run檔不會重跑；若改變設定，應建立新輸出目錄，不要混用不同實驗。

## 證據

輸出目錄：`outputs/react_port/`

- `source_provenance.json`：原始程式commit、檔案雜湊、保留與修改部分。
- `protocol.json`：預先固定設定、主要與次要指標。
- `run_manifest.json`：本次程式、案例及示例雜湊。
- `runs/*.json`：逐步模型輸出、真實觀察、最終提案、驗證修正與token。
- `summary.csv`：四組比較。
- `scenario_breakdown.csv`：不同情境結果。
- `paired_statistics.json`：預先指定的ReAct對CreditGuard配對檢定。
- `matched_completed_comparison.csv`：排除服務失敗後同一批已完成案例比較。
- `RESULTS.md`：中文報告方法、結果、歸因與限制。
- `dashboard.html`：可用瀏覽器展示的結果。
- `REPORT_SECTION.md`：含來源、結果及消融歸因的中文實驗章。
- `verification_events.csv`：每次強制驗證的原始提案、缺少證據與修正。
- `react_comparison.png/svg`：可插入簡報或報告的比較圖。

`--summarize`使用已保存原始回應離線重算評分，不呼叫API；可確切重播本次結果。重新呼叫遠端模型，即使temperature=0也不保證逐字一致，因此保留完整模型輸出與modelVersion作為證據。

三來源注入目前為文字層級模擬，包含模擬工具附加文字，不是第三方工具被實際攻陷。此研究沒有真正的外洩工具，不能由ASR推論資料外洩防護成效。
