# HW9 需求與證據對照表

檢核日期：2026/11/27

## 作業一：LLM AI Agent（基礎 20／進階 10）

| 配分 | 要求 | 狀態 | 主要證據 |
|---:|---|---|---|
| 5 | 設計 5 個 Function、實際呼叫、回傳截圖、用途說明 | 已完成 | `mmip_agent/tools.py`、`evidence/hw1_function_returns_1.png`、`evidence/hw1_function_returns_2.png` |
| 5 | 至少 2 個任務；每個至少使用 2 Function；五個皆被使用 | 已完成 | `outputs/two_text_tasks/trace.json`、`evidence/hw1_two_independent_tasks.png` |
| 10 | ReAct 知道 5 Function；同任務至少兩種問法 | 已完成 | `outputs/model_react/*/trace.json`、`evidence/model_react_comparison.png` |
| 5 | 第二個 LLM × 三種 Prompting，共六種測試與討論 | 已完成 | `outputs/gemini/`、`outputs/ollama/`、`evidence/real_llm_six_tests.png` |
| 5 | 展開一組完整 ReAct 流程 | 已完成 | `outputs/model_react/gemini/trace.json`、`outputs/model_react/ollama/trace.json` |

## 作業二：多模態 AI Agent（基礎 20／進階 20）

| 配分 | 要求 | 狀態 | 主要證據 |
|---:|---|---|---|
| 3 | 至少 3 個影像 Function、實際呼叫、回傳截圖、用途說明 | 已完成 | `image_info`、`transform_image`、`stitch_images`、`evidence/hw2_function_returns_1.png`、`evidence/hw2_function_returns_2.png` |
| 7 | ReAct 知道 8 Function 並完成 Image Stitching | 已完成 | `outputs/stage8_image_react/ollama/trace.json`、`evidence/stage8_image_react.png` |
| 10 | 第 9 個從網路取得照片 Function，再完成指定影像任務 | 已完成 | `outputs/stage9_acquisition_react/ollama/trace.json`、`evidence/hw2_web_acquisition_react.png` |
| 10 | Cache 前後速度與表現比較 | 已完成 | `outputs/cache_full/benchmark.json`、`evidence/full_cache_benchmark.png` |
| 10 | STT 與 TTS 對話式 Agent | 已完成 | `outputs/voice_agent/result.json`、`agent_reply.wav`、`evidence/true_voice_agent.png` |

作業二任務為影像取得、拼接、邊緣處理及語音互動，與作業一文字分析任務不同。

## 作業三：更全能的 AI Agent（基礎 20／進階 10）

| 配分 | 要求 | 狀態 | 主要證據 |
|---:|---|---|---|
| 6 | 設計 2 Skills，以商用及開源 Agent 測試並說明用途 | 已完成 | `skills/*/SKILL.md`、`outputs/skill_tests/`、`evidence/agent_skills_comparison.png` |
| 4 | 影像任務至少使用 1 Skill | 已完成 | Panorama 與 quality audit 測試 Trace |
| 10 | Skill 無適合程式後，Agent 自行撰寫程式碼完成任務 | 已完成 | `outputs/dynamic_code/*/trace.json` 與 `generated_code.py` |
| 5 | 展開 ReAct，證明每次從 2 Skills、11 Functions、自行撰寫中抉擇 | 已完成 | `outputs/full_action_space_react/trace.json`、`evidence/hw3_full_action_space_react.png` |
