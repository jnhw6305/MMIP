# HW09 — ReAct 多模態 AI Agent

本目錄為「多模態影像資料處理」第 9 次作業，涵蓋 Function Calling、ReAct、Agent Skills、影像拼接、快取、語音互動與動態程式碼生成。

## 作業要求完成情形

### 作業一：LLM AI Agent

- 5 個文字 Functions：`read_text`、`keyword_count`、`summarize_text`、`sentiment_score`、`save_report`
- 2 個獨立任務，每個任務使用至少 2 個 Functions，合計涵蓋全部 5 個
- Gemini 與 Ollama 各測試 Zero-shot、Role prompting、Structured prompting，共 6 組
- 模型逐輪選擇 Function，Python 執行後將 Observation 回傳模型，再產生 Final Answer

### 作業二：多模態 AI Agent

- 影像 Functions：`image_info`、`transform_image`、`stitch_images`
- 從 8 Function Action Space 完成 Image Stitching
- 第 9 個 `acquire_images` Function 透過 HTTPS 取得網路照片，再完成檢查、拼接與 edge processing
- Cache disabled、miss、hit 的速度與結果一致性比較
- 真實 Gemini STT → Ollama ReAct Agent → Gemini TTS 對話流程

### 作業三：Agent Skills 與 Dynamic Code

- 2 個 Skills：`panorama-planner`、`image-quality-auditor`
- Gemini 與 Ollama 的 Progressive Disclosure 測試
- Agent 發現既有 Skill／Function 無法同時完成 sepia 與透明圓角後選擇 `dynamic_code`
- 多輪 Trace 證明每輪皆從 2 Skills、11 Functions、Dynamic Code 中抉擇

## 主要目錄

```text
HW09/
├─ mmip_agent/                 # 11 Functions、Gemini/Ollama clients
├─ skills/                     # 兩個 Agent Skills
├─ inputs/                     # 語音輸入樣本
├─ outputs/
│  ├─ evidence/               # 報告用證據圖
│  ├─ traces/                 # 主要 JSON Trace
│  ├─ results/                # 影像與語音成果
│  ├─ REPORT.md               # 完整實作報告
│  └─ REQUIREMENTS_CHECK.md    # 作業需求與證據對照
├─ run_*.py                    # 各階段實驗程式
└─ requirements.txt
```

## 安裝

需求：Python 3.12+、Ollama、`qwen2.5:7b`，以及可使用 Gemini API 的環境。

```powershell
pip install -r requirements.txt
ollama pull qwen2.5:7b
```

Gemini 金鑰僅透過環境變數提供，不寫入程式或輸出：

```powershell
$env:GEMINI_API_KEY = "YOUR_KEY"
```

## 主要執行方式

```powershell
# 作業一：兩模型 × 三種 prompting
python run_gemini_experiments.py
python run_ollama_experiments.py

# 兩個獨立文字任務與完整 Function Calling ReAct
python run_two_text_tasks.py
python run_model_react.py --provider ollama
python run_model_react.py --provider gemini

# 作業二：8 Function stitching、第 9 個網路圖片 Function、Cache、語音
python run_image_react.py --provider ollama
python run_acquisition_react.py --provider ollama
python run_cache_benchmark.py
python run_voice_agent.py inputs/user_command.m4a.m4a

# 作業三：Skills、Dynamic Code、完整 Action Space
python run_skill_tests.py --provider ollama
python run_skill_tests.py --provider gemini
python run_dynamic_code_react.py --provider ollama
python run_dynamic_code_react.py --provider gemini
python run_full_action_space_react.py
```

## 主要結果

- 完整報告：[outputs/REPORT.md](outputs/REPORT.md)
- 需求對照：[outputs/REQUIREMENTS_CHECK.md](outputs/REQUIREMENTS_CHECK.md)
- 證據圖：[outputs/evidence](outputs/evidence)
- 主要 Trace：[outputs/traces](outputs/traces)
- 成果檔：[outputs/results](outputs/results)

## 安全與可重現性

- Repository 不包含 Gemini API Key 或其他憑證。
- Dynamic Code 執行前會進行 AST 驗證，並在限制環境中執行。
- Trace 保存模型選擇、Function arguments、Observation、驗證旗標與耗時。
- 網路影像 Trace 保存解析後來源 URL 與下載 byte 數。
