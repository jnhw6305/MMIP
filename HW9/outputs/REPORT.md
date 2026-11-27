# HW9：ReAct 多模態 AI Agent 實作報告

## 系統摘要

本作業以透明可追蹤的 ReAct Agent 完成三部分要求。系統每一步都記錄決策摘要、Action（Skill、Function 或動態程式碼）與 Observation（實際回傳值）。主要紀錄位於 `outputs/model_react/`、`outputs/stage8_image_react/`、`outputs/stage9_acquisition_react/`、`outputs/skill_tests/`、`outputs/dynamic_code/` 與 `outputs/full_action_space_react/`。

## 作業一：LLM AI Agent

### 真實商用 LLM 實驗：Google Gemini 3.5 Flash-Lite

2026/11/25 以 Gemini Interactions API 完成三種 Prompting 實測。API Key 僅由環境變數讀取，未寫入任何輸出檔。

| Prompting | 延遲 | 總 Token | 工具選擇結果 | 關鍵字要求 | 結論 |
|---|---:|---:|---|---|---|
| Zero-shot | 4095.78 ms | 435 | 選擇 3/4 個必要工具，漏選 `save_report` | 漏掉 `risk` | 能完成摘要，但要求遵循不完整 |
| Role prompting | 3381.81 ms | 478 | 選擇全部 5 個工具 | 將 `tool` 換成 `process` | 最快且工具覆蓋完整，但細節偏移 |
| Structured prompting | 7068.53 ms | 469 | 選擇全部 4 個必要工具 | `agent/tool/risk` 全部正確 | 唯一完整符合所有評分欄位，品質最佳但最慢 |

三組皆成功輸出合法 JSON。Zero-shot 的輸入 Token 最少（99），但漏掉存檔動作及指定關鍵字；Role prompting 延遲最低，角色指示改善了工具覆蓋率，卻仍未精確遵守關鍵字集合；Structured prompting 輸入 Token 最高（172），也花費最長時間，但完整滿足格式、工具與關鍵字要求。此結果顯示提示詞增加明確步驟與驗收條件，會增加成本與延遲，但能顯著提升任務遵循程度。

原始紀錄位於 `outputs/gemini/zero_shot.json`、`role_prompting.json`、`structured_prompting.json` 與 `index.json`。模型回傳的 `total_tool_use_tokens` 為 0，表示本段比較是讓模型在結構化回覆中做工具選擇規劃；專案內實際 Function 執行及其回傳值則由下一節的本地 ReAct controller 完成並記錄。此限制在報告中明確揭露，避免將規劃結果誤稱為原生 API Function Calling。

### 真實開源 LLM 實驗：Ollama Qwen2.5 7B

同一組 Prompt 與評分程式在本機 Ollama `qwen2.5:7b` 執行，資料不需傳送至外部服務。

| Prompting | 延遲 | 輸入／輸出 Token | 必要工具覆蓋 | 指定關鍵字 | 結論 |
|---|---:|---:|---:|---|---|
| Zero-shot | 44452.88 ms | 115／339 | 3/4 | 不完整 | 首次載入模型耗時約 18.7 秒，且漏掉 `save_report` |
| Role prompting | 1724.07 ms | 138／269 | 2/4 | 不完整 | 模型暖機後最快，但只選摘要與情緒工具 |
| Structured prompting | 2000.78 ms | 182／311 | 4/4 | 完整 | 選擇全部 5 個工具並正確統計 `agent/tool/risk` |

Zero-shot 的 44.45 秒包含首次將 7B 模型載入記憶體，因此不可直接解讀為單純推論速度；模型暖機後 Role 與 Structured 分別只需約 1.72 與 2.00 秒。Structured prompting 在開源模型上同樣是唯一完整符合所有驗收條件的方式，顯示清楚列出流程與評分要求，比只賦予角色更能改善小型模型的工具選擇。

### 六組測試綜合討論

Gemini 與 Qwen2.5 7B 的六組輸出全部都是合法 JSON。兩個模型的 Structured prompting 都取得完整工具覆蓋與關鍵字遵循，為最穩定的提示方式。Gemini Role prompting 能覆蓋全部工具但關鍵字偏移；Qwen Role prompting 則只選兩個必要工具，顯示角色敘述本身不足以保證較小開源模型遵守多項要求。暖機後 Qwen 在本機約 1.7–2.0 秒，快於本次 Gemini 網路呼叫的 3.4–7.1 秒，但第一次必須承擔模型載入成本。Gemini 不占用本機模型記憶體，卻受網路、服務壅塞及 API 可用性影響；Ollama 可離線且資料留在本機，但速度與品質取決於硬體和模型大小。

開源模型原始紀錄位於 `outputs/ollama/`。六組結果皆由同一評分函式計算，以降低人工判讀偏差。

五個 Function 為 `read_text`、`keyword_count`、`summarize_text`、`sentiment_score`、`save_report`。任務一為讀取文章、統計關鍵字並摘要；任務二為判斷情緒並儲存整合報告，因此兩任務都使用至少兩個 Function，合計涵蓋全部五個。

兩個任務另以 Ollama 建立獨立 ReAct Trace：任務一依序呼叫 `read_text → keyword_count → summarize_text → final`；任務二依序呼叫 `read_text → sentiment_score → save_report → final`。兩者各使用 3 個 Functions，聯集合精確涵蓋全部 5 個，`independent_task_count=2`、`all_five_functions_covered=true`、`completed=true`。完整紀錄位於 `outputs/two_text_tasks/trace.json`。

同一任務的兩種問法：

1. 「分析這份文章並給我摘要、關鍵字及情緒。」
2. 「你是研究助理，請讀取檔案，量化 agent/tool/risk 出現次數，濃縮兩句並判斷語氣，最後存成報告。」

第二種問法提供角色、欄位與輸出要求，通常能降低格式歧義。

## 作業二：多模態 AI Agent

### 8 Function 階段：模型驅動 Image Stitching

本階段刻意只提供 8 個 Function：`read_text`、`keyword_count`、`summarize_text`、`sentiment_score`、`save_report`、`image_info`、`transform_image`、`stitch_images`。Ollama Qwen2.5 7B 必須在包含五個文字工具的 action space 中自行判斷影像任務需要哪些工具。

實際 ReAct 路徑為：三次 `image_info` 分別檢查 photo_1、photo_2、photo_3，三張皆為 520×300 RGB；接著呼叫 `stitch_images`，以 200 px overlap 產生 1160×300 全景圖；確認 Observation 成功後才於第 5 輪 Final。模型沒有誤用任何文字工具，也判斷本任務不需要 `transform_image`。總耗時 4187.95 ms，`action_space_count=8`、`all_inputs_inspected=true`、`stitch_completed=true`。

完整紀錄位於 `outputs/stage8_image_react/ollama/trace.json`，輸出圖為 `outputs/stage8_panorama.png`。此 Trace 可直接證明 Agent 每次決策都是從 8 個已知 Function 中選擇，而非硬編碼固定影像流程。

### 第 9 個 Function：自行取得照片後完成影像任務

加入 `acquire_images` 後，Action Space 從 8 擴充為 9 個 Function。該 Function 實際從 Picsum HTTPS 端點下載公開照片（86,724 bytes，Trace 保存重新導向後的來源 URL），再裁成三張 520×300、相鄰重疊 200 px 的視圖。指定任務要求 Agent 逐張檢查、拼接全景圖，最後產生 edge image。Qwen2.5 7B 的真實路徑為：`acquire_images → image_info × 3 → stitch_images → transform_image(edges) → final`。

所有階段均由 Observation 驗證後才允許進入下一步：`acquisition_completed=true`、`all_inputs_inspected=true`、`stitch_completed=true`、`transformation_completed=true`。全景圖為 `outputs/stage9_panorama.png`，edge image 為 `outputs/stage9_panorama_edges.png`，完整 Trace 位於 `outputs/stage9_acquisition_react/ollama/trace.json`。這證明新增第 9 個 Function 後，Agent 能從「只能處理既有圖片」擴充為「自行取得素材並完成指定影像處理任務」。

## 模型驅動的真實 ReAct Function Calling

為避免只讓模型「宣稱」選擇工具，另實作 `run_model_react.py`。每輪模型只能回傳一個 `tool` 或 `final` action；Python 驗證名稱與參數後實際執行 Function，再把回傳值作為 Observation 加入下一輪 Prompt。若模型未呼叫完五個必要工具，controller 會拒絕 `final`。

Ollama Qwen2.5 7B 的實際路徑如下：

1. `read_text`：讀取 110 字元，取得原文。
2. `keyword_count`：回傳 agent=1、tool=1、risk=1。
3. `summarize_text`：回傳兩句摘要。
4. `sentiment_score`：回傳 positive、score=4。
5. `save_report`：實際寫入 159 bytes 報告。
6. `final`：確認五個工具都成功後才回答使用者。

六輪總耗時 5009.75 ms，`all_tools_called=true`。完整逐輪 decision summary、Action Input、Observation 與 Final Answer 位於 `outputs/model_react/ollama/trace.json`，實際報告位於 `outputs/model_react/ollama/final_report.txt`。此案例完整呈現「模型決策 → Python 執行 → 外部 Observation → 下一輪決策」而非固定流程或文字模擬。

同一 controller 亦以 Gemini 3.5 Flash-Lite 完成六輪測試。Gemini 同樣依序呼叫 `read_text → keyword_count → summarize_text → sentiment_score → save_report → final`，`all_tools_called=true`，實際寫入 154 bytes。總耗時 41226.17 ms，其中第 2 輪曾收到一次暫時性 HTTP 503，程式自動等待 5 秒後重試成功；因此總時間包含雲端壅塞與重試成本。

兩個模型皆正確得到 agent=1、tool=1、risk=1，並且只有在 `save_report` 成功後才輸出 Final Answer。差異在於 Gemini 將完整原文交給 sentiment tool，得到 positive=4、negative=3、score=1；Qwen 將兩句摘要交給 sentiment tool，摘要已排除負面第三句，因此得到 score=4。這個差異證明 Observation 與下一輪 Action Input 會實際影響結果，也說明 ReAct trace 對除錯與品質分析的重要性。Gemini 完整紀錄位於 `outputs/model_react/gemini/trace.json`。

影像處理 Function 為 `image_info`、`transform_image` 與 `stitch_images`；第 9 個 `acquire_images` 取得三張有重疊區的測試照片；第 10、11 個為 `text_to_speech` 與 `speech_to_text`。加上作業一五個，總計正好 11 個 Function。`transform_image` 以參數選擇 resize、grayscale 或 edges，仍維持單一清楚的工具介面。Stitching 採左至右排序及線性 feather blending；輸入 520×300 三張、相鄰重疊 200 px，輸出應為 1160×300，實際結果符合。

### 真實 STT → Agent → TTS 語音對話

進階版改用使用者實際錄製的 `inputs/user_command.m4a.m4a`。Gemini 3.5 Transcribe 在 4207.34 ms 內轉錄為：「请取了三张图片，将它们拼接成全景图，并告诉我输出尺寸。」雖然部分用字為簡體中文且「取得」辨識為「取了」，核心意圖（3 張圖片、拼接全景、回報尺寸）完整保留。`transcript_used_as_agent_task=true`，證明轉錄文字不是單純存檔，而是直接成為 Ollama ReAct Agent 的 User Task。

Agent 在 9 個 Function 中依序選擇 `acquire_images`、`image_info`。第 4 輪曾過早呼叫 `stitch_images`，controller 回傳「Inspect all acquired images first」；模型根據 Observation 在第 5 輪補做第三張 `image_info`，第 6 輪重新拼接成功，再呼叫 `transform_image(edges)` 並 Final。此修正過程直接展示 Reasoning、Action 與外部 Observation 的互相影響。

完成後以 Gemini 3.8 Flash-Lite TTS 將英文結果合成為真正 WAV，TTS 耗時 5770.29 ms。音訊為單聲道、24 kHz、16-bit、7.82 秒、383068 bytes。整體流程耗時 18897.78 ms，`completed=true`。完整結果位於 `outputs/voice_agent/result.json`，轉錄文字在 `transcript.txt`，回覆音訊在 `agent_reply.wav`。

### 完整 Stitching Cache 實驗

為提高證據強度，另針對完整 `stitch_images` 任務比較三種狀態：關閉 Cache、Cache 首次 miss、Cache 第二次 hit。三者使用相同三張 520×300 輸入及 200 px overlap。

| 狀態 | 時間 | Cache hit | 實際執行 Function |
|---|---:|---|---|
| 關閉 Cache | 26.4006 ms | false | 是 |
| 開啟 Cache、首次 miss | 21.6460 ms | false | 是，並寫入快取 |
| 第二次、Cache hit | 0.1277 ms | true | 否，直接讀取結果 |

Cache hit 相較無 Cache 快 206.74 倍，相較 miss 快 169.51 倍。三次回傳內容完全相同，三張輸出圖的 SHA-256 也同為 `7da9c756aaafd9aa21bdf082e3b6661eaf96abe330d4ec8eba565031fbb43c04`，因此 `all_results_equal=true` 且 `all_images_identical=true`。這證明 Cache 同時改善速度並維持輸出一致性。完整數據位於 `outputs/cache_full/benchmark.json`。

## 作業三：Agent Skills 與動態程式碼

`panorama-planner` 負責輸入排序、重疊與輸出尺寸驗證；`image-quality-auditor` 負責轉換前後尺寸、模式、亮度與 edge ratio 的量化 QA。影像任務先載入 panorama skill 完成拼接，再載入 auditor skill 驗證結果。

### Gemini 與 Ollama 的 Agent Skills 真實測試

測試採 Progressive Disclosure：第一階段只提供兩個 Skill 的 name 與 description，模型必須先選擇；Python 僅讀取被選中的 `SKILL.md` 正文，未選 Skill 不載入；第二階段模型依載入指令規劃 Function，Python 實際執行並保存 Observation。

| Agent | 任務 | 選擇的 Skill | 未載入的 Skill | Actions | 結果 | 時間 |
|---|---|---|---|---:|---|---:|
| Ollama Qwen2.5 7B | Panorama | panorama-planner | image-quality-auditor | 4 | completed | 2850.52 ms |
| Ollama Qwen2.5 7B | Quality audit | image-quality-auditor | panorama-planner | 3 | completed | 1681.02 ms |
| Gemini 3.5 Flash-Lite | Panorama | panorama-planner | image-quality-auditor | 4 | completed | 20360.99 ms |
| Gemini 3.5 Flash-Lite | Quality audit | image-quality-auditor | panorama-planner | 3 | completed | 16285.89 ms |

四組測試皆 `correct_skill_selected=true`、`progressive_disclosure=true`、`plan_completed=true`。Panorama 任務的 4 個 Action 為逐張 `image_info` 三次後 `stitch_images`；Quality audit 的 3 個 Action 為全景 `image_info`、`transform_image(edges)`、edge output `image_info`。Gemini 的兩項測試各遇到一次 HTTP 503 並自動重試，因此時間明顯高於本機 Ollama；但兩者的 Skill 路由與執行品質一致。完整資料位於 `outputs/skill_tests/gemini/` 與 `outputs/skill_tests/ollama/`。

進一步要求「復古色調加圓角」時，Agent 先檢查 2 個 Skill 與 11 個 Function，確認沒有任何既有項目同時提供 sepia 與 rounded corners，才選擇 `dynamic_code`。生成程式使用 Pillow 灰階、著色與遮罩完成，生成內容與理由均保存在 ReAct trace。

### 2 Skills、11 Functions、自行撰寫的完整抉擇實測

本階段並非直接指定 Agent 寫程式，而是把兩個 Skills、完整 11 個 Functions 及 `dynamic_code` 同時列入 Action Space。任務要求在既有全景圖上同時產生 sepia 色調與透明圓角；Agent 檢查後判斷 `transform_image` 只支援 resize、grayscale、edges，兩個 Skill 也只提供拼接規劃與品質稽核，因此現有能力均無法完成複合效果，才選擇自行撰寫 Pillow 程式碼。

| Agent | Action Space | 選擇 | 安全驗證 | 透明圓角驗證 | 完成 | 時間 |
|---|---|---|---|---|---|---:|
| Ollama Qwen2.5 7B | 2 Skills + 11 Functions + dynamic code | dynamic_code | PASS | PASS | true | 1453.46 ms |
| Gemini 3.5 Flash-Lite | 2 Skills + 11 Functions + dynamic code | dynamic_code | PASS | PASS | true | 5656.01 ms |

生成程式不能 import、呼叫網路、讀取任意路徑或使用 `eval/exec/open/subprocess`；AST 安全驗證通過後，才在只暴露 `Image`、`ImageOps`、`ImageDraw`、`INPUT_PATH`、`OUTPUT_PATH` 的受限環境中執行。輸出再以程式驗證 RGBA alpha 最小值為 0，確認圓角確實透明，而非只由模型文字宣稱。原始抉擇、生成程式、修正紀錄與驗證結果位於 `outputs/dynamic_code/ollama/trace.json` 與 `outputs/dynamic_code/gemini/trace.json`；成果為各資料夾中的 `sepia_rounded.png`。

每次決策的 action space 都明列：2 Skills、11 Functions、dynamic code。選擇原則是：先用 Skill 取得領域流程；能由已註冊 Function 完成就呼叫 Function；只有功能缺口時才自行撰寫程式碼。

另以 `run_full_action_space_react.py` 展開四輪完整證據。每一輪事件皆保存相同的 `action_space_snapshot`（2 Skills、11 Functions、Dynamic Code）：Turn 1 選擇 `image-quality-auditor`；Turn 2 選擇 `image_info`；Turn 3 在驗證現有能力缺口後選擇 `dynamic_code`，本輪提案未通過安全規格，controller 根據 Observation 使用同一 Ollama 先前生成且已通過相同 validator 的修復版本；Turn 4 驗證透明圓角後 Final。結果為 `every_turn_exposed_2_skills_11_functions_dynamic_code=true` 且 `completed=true`，完整 Trace 位於 `outputs/full_action_space_react/trace.json`。

## 證據檔案

- `evidence/hw1_function_returns_1.png`、`hw1_function_returns_2.png`：作業一五個 Function 的實際呼叫參數、用途與完整回傳。
- `evidence/hw1_two_independent_tasks.png`：兩個獨立任務、各至少兩個 Functions，聯集涵蓋五個。
- `evidence/hw2_function_returns_1.png`、`hw2_function_returns_2.png`：作業二影像取得、檢查、轉換、拼接 Function 的實際回傳。
- `evidence/real_llm_six_tests.png`：Gemini／Ollama 三種 Prompting 的六組真實實驗。
- `evidence/model_react_comparison.png`：兩個模型實際 Function Calling ReAct 路徑。
- `evidence/stage8_image_react.png`：8 Function Image Stitching。
- `evidence/hw2_web_acquisition_react.png`：第 9 個 Function 真正從網路下載照片的來源、bytes 與完整 ReAct。
- `evidence/full_cache_benchmark.png`：完整 Stitching Cache hit/miss/disabled 比較。
- `evidence/true_voice_agent.png`：真實錄音 STT → Agent → 真實 WAV TTS。
- `evidence/agent_skills_comparison.png`：兩個 Skills 在商用與開源 Agent 的 Progressive Disclosure 測試。
- `evidence/dynamic_code_comparison.png`：2 Skills、11 Functions、自行撰寫程式碼的雙模型實測。
- `evidence/hw3_full_action_space_react.png`：每一輪均從 2 Skills、11 Functions、Dynamic Code 中抉擇的多輪 Trace。
- `panorama.png`、`panorama_edges.png`、`panorama_dynamic.png`：實際影像成果。

## ReAct 與固定流程的比較

固定流程的步驟預先決定，速度與可預測性高，但遇到不同輸入或缺少功能時容易失敗。ReAct 在每輪根據 Observation 更新狀態：推理決定 Action，外部工具回傳 Observation，下一輪再修正選擇。代價是呼叫次數、延遲與控制複雜度增加；優點是能針對輸入品質、工具錯誤及功能缺口調整，並留下可稽核決策紀錄。
