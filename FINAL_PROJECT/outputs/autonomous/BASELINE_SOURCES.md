# 比較基準來源與實驗證據

查核日期：2026-12-14。

## 1. 已實際比較的對象

|組別|確切名稱|來源與實作|差異|
|---|---|---|---|
|fixed|固定規則完整分析流程|本專案 autonomous_agent.py 的 run_case，依序執行固定工具|無LLM|
|generic|Gemini 原生工具呼叫基準，無額外領域規劃提示|Google Gemini 3.1 Flash-Lite API；工具迴圈為本專案實作|共同政策＋一般分析提示|
|custom|CreditGuard 領域策略 Agent|相同Google模型、相同本機迴圈與工具|額外加入CUSTOM信用領域規劃提示|

Google提供的是基礎模型與原生函式呼叫能力，不是本專案的完整generic Agent。不能將generic稱為Google官方信用風險Agent、LangChain Agent或ReAct原論文重現。

兩LLM組的共同部分包括資料檢查、安全掃描、改善版HGB、RF比較、敏感性測試、群組測試、數值轉介政策與工具預算。因此，generic對custom主要是「額外領域規劃提示」的消融比較；共同工具的效益不能歸因於兩組之間的提示差異。

## 2. 可引用的公開來源

1. Google. *Gemini 3.1 Flash-Lite*. 官方模型文件；模型代碼gemini-3.1-flash-lite，支援function calling。
   https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite
2. Google. *Function calling with the Gemini API*. 官方工具呼叫文件；說明由模型選擇函式與參數、應用程式執行工具並回送結果的流程。
   https://ai.google.dev/gemini-api/docs/function-calling
3. Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). *ReAct: Synergizing Reasoning and Acting in Language Models*. ICLR 2023. 原始論文：推理與行動交錯，依外部觀察更新計畫。
   https://arxiv.org/abs/2210.03629
4. LangChain. *Agents*. 官方公開Agent實作文件，提供create_agent以模型、工具及system_prompt建立工具呼叫迴圈。
   https://docs.langchain.com/oss/python/langchain/agents

來源1、2支持目前使用的技術。來源3為相關研究，來源4是可新增的外部框架基準；本次未執行來源3、4，沒有其信用風險測試數值。不同論文任務的成功率不可直接與本專案結果比較。

## 3. 正式實驗設定

- 15個不同客戶，包含真實模型分歧、臨界值、相關月份特徵、人工資料異常與三來源注入。
- 每個流程每案一次，共45次；44次完成，一次generic API讀取逾時。
- 兩LLM組均為gemini-3.1-flash-lite、temperature=0、maxOutputTokens=700。
- 每案最多9工具呼叫（含finish）、7次生成請求、16000回傳token門檻。
- 改善模型HGB_domain_15與RF模型相同；案例、工具schema、共同政策與評分相同。
- 原生functionCall共145次，均可與本機執行動作對應。

## 4. 本機實測結果

|指標|固定規則|generic|custom|
|---|---:|---:|---:|
|任務完成|15/15|14/15|15/15|
|轉介決策正確|15/15|13/15|13/15|
|完整分析正確|15/15|11/15|12/15|
|問題代碼Recall|100%|75.00%|83.33%|
|平均工具呼叫|5.40|4.73|4.93|
|平均回傳token|0|5872|6089.67|
|平均耗時，不含刻意節流等待，秒|0.115|13.383|13.319|

只比較三組都完成的相同14案：generic與custom的完整分析正確率皆為11/14＝78.57%。配對結果不能支持custom目前優於generic；固定規則在此已知政策挑戰集較準且較快。上述為風險分析正確率，不是違約預測Accuracy。

## 5. 追溯檔案

- run_manifest.json：實際模型、次數、節流與原始碼雜湊。
- protocol.json：工具schema、共同政策與CUSTOM提示；repeats欄位為原先兩次規劃，實際正式次數以run_manifest.json的一次為準。
- summary.csv、case_scores.csv：正式總表與逐案評分。
- matched_completed_comparison.csv：相同已完成案例的配對比較。
- runs/*.json：原始functionCall、工具結果、模型回應、usage與錯誤。
- audit.json：45份紀錄完整性、145次原生呼叫與金鑰檢查。
- pilot_runs/：未節流試跑，獨立保留，不混入正式數值。

## 6. 向老師說明的建議文字

本研究目前採用Google Gemini原生工具呼叫建立可重現基準，控制基礎模型、信用分析工具與預算，觀察額外領域規劃策略的影響。此基準是作者實作，並非下載的既有完整Agent。實測顯示自製策略具有自主工具路徑與完整證據，但尚未證明優於通用提示基準。若研究要求與既有公開Agent框架比較，下一階段需實際加入LangChain create_agent或明確定義的ReAct實作，在相同任務下重新執行，不能沿用本次generic數值當成該框架的成績。
