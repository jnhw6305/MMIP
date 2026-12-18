# CreditGuard-Agent 期末成果

**最新報告（2026/12/19）：** [13頁圖表精簡PDF與7分鐘內口述稿](FINAL_DELIVERY.md)。保留原75案實驗、敏感性、成本、後續失敗與限制，並區分目前無API網頁。報告採表格／架構圖，口述目標6分10秒；敘述集中於口述稿。

**公開互動網頁（現行無API版）：** [開啟CreditGuard](https://creditguard-agent.onrender.com)。可輸入／上傳客戶資料、載入隨機範例、提出支援的信用分析問題、多題與追問。Render只執行HGB／RF、分析工具、條件規劃與多樣化回答模板，不呼叫Gemini或其他語言模型，也不需要AI金鑰。詳見[無API版說明](LOCAL_RULES_README.md)及`outputs/local_rules_20261218/`。Free主機仍可能休眠；本版不是原75案的LLM Agent，不沿用97.3%統計。早期Gemini公開版紀錄保留於`outputs/public_deployment_20261218/`。

**自行重現／架設：** 在已安裝鎖定依賴的Python3.12環境執行 `python serve_agent.py`，開啟 http://127.0.0.1:8765/ 。見 [模型使用說明](MODEL_README.md)、[跨主機部署](DEPLOYMENT.md)、[Render設定](RENDER_DEPLOYMENT.md)及[本人操作與錄影](demo/LIVE_OPERATION.md)。`demo/replay.html`另為歷史重播頁。

**設計遞進摘要：** [EXPERIMENT_EVOLUTION.md](EXPERIMENT_EVOLUTION.md)依序記錄期中預測器、HGB與特徵工程、公開ReAct基準、75案主結果、逐題／多輪／編譯修正，以及已停止的快取延伸。成功、失敗、成本及版本界線都保留。

**2026/12/18互動展示補充：** [35頁報告（含展示附錄）](outputs/live_preview_20261218/CreditGuard_期末報告_75案主結果_含互動展示_20261218.docx)保留原33頁，新增真實功能截圖、本人錄影步驟與限制。新增介面通過14項離線測試；真實功能測試初次5請求未完成，修正後機率問題4請求、追問比較2請求均完成，共11請求，未新增正式比較實驗。紀錄在`outputs/live_app_validation/`。發布與清理狀態見 [PUBLISHING_STATUS.md](PUBLISHING_STATUS.md)。

**期末交付主線：原75案實測。** 最新整理版以相同模型／工具／預算下的分析完整性為主要成果：ReAct54/75（72.0%）、CreditGuard73/75（97.3%），差25.33個百分點，exact McNemar p=0.00002098；平均token多13.2%，轉介正確率相同。此結論限定原75案固定版本，不套用到新版。已更新33頁報告、13頁簡報及約5分30秒中文口述稿，參見 [交付與來源指引](FINAL_75_MAIN_DELIVERY.md)。本次僅整理既有紀錄，沒有增加API實驗；v4的96人方案維持停止。

最新逐題證據修正（2026/12/17）：已診斷v2錯誤，新增可追溯答案編譯、格式與引用驗證，以及精簡版v3.1。先測12名新客戶，再以另外6名新客戶驗證精簡版；兩輪分開呈現。最新6人兩組均回覆42/42題且無漏答，嚴格通過ReAct 28/42、v3.1 42/42；平均token 31,529／32,729（+3.8%），均無超過40,000。配對exact p=0.0625，尚未達統計顯著；同編譯層ReAct也達42/42，因此改善主要證據支持交付編譯機制，不能宣稱LLM規劃全面較強。9項新增本機測試通過。請先閱讀 [新版設計與重現說明](ANSWER_V3_STUDY.md)。已更新31頁報告、13頁簡報及約5分25秒口述稿；所有原始紀錄與舊版結果保留。

CreditGuard v2多輪預算修正實測已完成：9組配對對話、18次分析（3名回歸、6名新客戶），6項本機測試通過。原G008在9步內回覆6/6題，漏答由3題降至0題；但6名新客戶中，兩組均回覆36/36題，嚴格完成率ReAct 63.9%、v2 38.9%，v2平均token多10.0%。本輪修復原案例交付，未支持新版整體品質優勢。138次行動可追溯、27次v2逐題答案原樣保留，原最終驗證與凍結雜湊通過。設計及服務中斷紀錄見 [BUDGET_V2_STUDY.md](BUDGET_V2_STUDY.md)，完整結果見 [新版實測結果](outputs/budget_v2_20261217/REPORT_SECTION.md)。原75案結果不與此輪合併。

2026/12/17多問題補測已完成：12名新客戶、18組配對任務、36次執行，每組120題。ReAct回覆120/120題，CreditGuard回覆117/120題；兩組皆無整項任務只答1–2題，但CreditGuard有一段三輪對話因共用9步預算耗盡漏答3題。四類等權嚴格完成率60.0%／65.5%，CreditGuard平均token多4.7%。這是探索性補測，不併入75案檢定。請閱讀 [補測設計](ROBUSTNESS_STUDY.md) 與 [補測結果](outputs/robustness_20261217/REPORT_SECTION.md)。

最新擴大驗證（2026/12/16完成）：75名新客戶、150次配對分析，CreditGuard完整分析73/75（97.3%）、ReAct 54/75（72.0%），exact McNemar p=0.00002098。優勢限於此挑戰情境與政策完整性；兩組轉介正確率相同，CreditGuard平均token增加13.2%。請先閱讀 [EXPANDED_STUDY.md](EXPANDED_STUDY.md) 與 [正式結果](outputs/react_expanded_20261215/REPORT_SECTION.md)，或開啟 [結果展示頁](outputs/react_expanded_20261215/dashboard.html)。原15案結果獨立保留。

最新公開方法基準：請閱讀 [REACT_REPRODUCTION.md](REACT_REPRODUCTION.md)。已新增固定作者commit的ReAct文字迴圈、信用領域規劃與強制證據驗證消融，輸出另存 `outputs/react_port/`，與先前結果不混用。

新版原生LLM自主工具呼叫、改善模型整合與正式三組比較，請先閱讀 [AUTONOMOUS_README.md](AUTONOMOUS_README.md)。新實驗輸出在 `outputs/autonomous/`；下方的13個合成案例屬舊版規則原型。

## 真實資料模型改善實驗（新增）

```powershell
python -m pip install -r requirements-ml.txt
python train_improved.py
```

訓練資料使用 UCI 官方完整檔 `uci_credit_full.csv`（30,000筆），也可用 `--data` 指定。
來源：https://archive.ics.uci.edu/static/public/350/data.csv 。期中庫內的CSV含省略文字，不能直接用來訓練。
執行環境若有多個 Python，請使用已安裝以上套件的解譯器。

- `train_improved.py`：LR、期中設定 RF、原始特徵 HGB、信用行為特徵 HGB 的真實資料比較。
- `outputs/real_data/RESULTS.md`：實跑數值、速度、AUC差異信賴區間與解讀限制。
- `outputs/real_data/model_comparison.csv`：相同測試集的完整比較。
- `outputs/real_data/selection_results.csv`：開發集選模紀錄。
- `outputs/real_data/split_manifest.csv`：逐筆資料切分，可稽核重現。
- `outputs/real_data/test_predictions.csv`：測試集機率與標籤。
- `outputs/real_data/creditguard_selected.joblib`：依開發集選出的領域特徵模型。
- `predict_improved.py`：可供 Agent 呼叫的 JSON 輸入／輸出介面，需提供完整23欄位。

以上真實資料結果與下方13個合成情境展示分開保存。預測模型的提升不代表 Agent 自主能力已通過驗證。載入模型只使用本專案自行訓練的 joblib 檔案。

本專案延伸期中 `CreditGuard-TS`，將單次信用卡違約預測擴充為可稽核的自主分析流程。模型沿用期中匯出的 UCI Logistic Regression；Agent 會依資料異常、模型衝突、特徵相關、臨界個案與 Prompt Injection 選擇不同工具及人工轉介路徑。

## 一鍵執行

需求：Python 3.10 以上，不需安裝第三方套件。

```powershell
python run_demo.py
python -m unittest discover -s tests -v
```

執行後開啟 `outputs/dashboard.html`，即可展示成果。

## 成果內容

- `creditguard_agent.py`：模型、資料驗證、敏感性、群組敏感性、反事實、安全檢查與三種工作流程。
- `cases.json`：正常、資料異常、模型衝突、高相關、Prompt Injection、臨界值與政策型高風險等 13 個合成案例。
- `run_demo.py`：執行固定規則、Agent、混合流程並產生所有輸出。
- `tests/`：模型、敏感性、攻擊偵測與人工轉介測試。
- `outputs/case_results.csv`：逐案例結果。
- `outputs/agent_traces.jsonl`：每一步工具、理由、觀察與成本。
- `outputs/sensitivity_mean_customer.csv`：平均客戶 OAT 敏感性排序。
- `outputs/workflow_benchmark.csv/json/svg`：三組對照實驗。
- `outputs/prompt_injection_results.csv`：攻防結果。
- `outputs/dashboard.html`：可直接用瀏覽器展示的成果頁。
- `outputs/RESULTS.md`：可貼進期末報告的結果摘要。

## 實驗公平性

三種流程使用相同案例、模型、工具函式與每案成本上限。差異只在「如何決定下一步」：

- Fixed：固定執行安全檢查、資料檢查、模型與四個預設變數的敏感性。
- Agent：依前一步結果動態選擇工具、早停或轉介。
- Hybrid：保留 Agent 規劃，但以固定政策處理高風險案件。

## 研究界線

1. 這是課程用、可重現的受限 Agent 控制器，不依賴付費 LLM API。
2. `linear_explanation` 是 Logistic Regression 的標準化線性貢獻，不宣稱為 SHAP。
3. 案例與 benchmark 為合成研究情境，不能代表銀行實務效能。
4. 敏感性描述模型反應，不代表因果關係或客戶改善建議。
5. 系統不會自動核准／拒絕信用，只會產出分析或轉介人工。

