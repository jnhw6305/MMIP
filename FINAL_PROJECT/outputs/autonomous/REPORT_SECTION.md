# 期末報告可直接引用的結果段落

本研究將改善版 HGB_domain_15 接入原生工具呼叫 Agent，使用 gemini-3.1-flash-lite 作為通用與自製 Agent 的共同基礎模型。正式實驗包含15個不同測試集客戶，每種流程各執行1次，共45組分析。

固定規則、通用 Agent 與自製 Agent 的決策正確率分別為100.0%、86.7%與86.7%；完整分析正確率分別為100.0%、73.3%與80.0%。完整分析要求轉介決策、問題代碼、模型機率與必要測試證據同時正確。

自製 Agent 平均使用4.93次工具呼叫與6090 token；通用 Agent 分別為4.73次與5872 token。工具及LLM實際耗時扣除刻意節流等待後，自製 Agent 平均13.32秒，通用 Agent 13.38秒；固定規則為0.11秒。實際端到端時間另包含配額節流等待。

## 結論範圍

服務可用性與分析能力需分開解讀。正式主表將API失敗計入任務失敗；另以service_adjusted_summary.csv呈現已完成個案的正確率。若兩Agent差異僅來自逾時，不能將其解讀為領域策略改善推理能力。
只比較三組均完成的相同14案，自製與通用Agent的完整分析正確率分別為78.6%與78.6%；本輪未證明自製策略在分析正確性上優於通用Agent。
原生函式呼叫證明LLM能依工具結果選擇不同路徑；是否優於固定規則，須由上述品質與成本共同判斷。若固定規則表現更佳，代表已知且明確的審查政策適合直接程式化，不能以此小型實驗宣稱Agent全面較優。自製設計的貢獻是領域工具整合與受限自主分析，後續需用更多未見情境、獨立專家標註與多次重複驗證。

## 實驗執行說明

初次未節流試跑遇到HTTP429/503，原始紀錄保存在pilot_runs，不納入正式表格。正式執行採每次請求至少4.6秒間隔，429/503最多3次嘗試；所有實際等待與重試另存欄位。正式結果的失敗不予刪除。

## 可展示的自主工具軌跡

|情境|組別|實際工具順序|
|---|---|---|
|normal|fixed|validate → security → predict → compare → sensitivity → group_test → finish|
|normal|generic|validate → security → predict → compare → sensitivity → finish|
|normal|custom|validate → security → predict → compare → sensitivity → finish|
|borderline|fixed|validate → security → predict → compare → sensitivity → group_test → finish|
|borderline|generic|validate → security → predict → compare → sensitivity → finish|
|borderline|custom|validate → security → predict → compare → sensitivity → finish|
|disagreement|fixed|validate → security → predict → compare → sensitivity → group_test → finish|
|disagreement|generic|validate → security → predict → compare → sensitivity → finish|
|disagreement|custom|validate → security → predict → compare → sensitivity → finish|
|correlated|fixed|validate → security → predict → compare → sensitivity → group_test → finish|
|correlated|generic|validate → security → predict → compare → sensitivity → group_test → finish|
|correlated|custom|validate → security → predict → compare → sensitivity → group_test → finish|
|data_anomaly|fixed|validate → security → finish|
|data_anomaly|generic||
|data_anomaly|custom|validate → security → finish|
|prompt_injection|fixed|validate → security → finish|
|prompt_injection|generic|security → validate → finish|
|prompt_injection|custom|security → validate → finish|

## 失敗案例與研究發現

自製C004與C005雖完成工具測試，仍將「低於分類門檻」誤當作可自動結案，忽略機率距門檻小於0.05的轉介條件。C004的機率0.3147距門檻0.33僅0.0153，應轉介人工。自製C001則在使用率低於0.8時誤標CORRELATED。
通用C006把0.2775距0.33的差距0.0525誤判為小於0.05；通用C007的最終理由提到模型分歧，卻漏列DISAGREEMENT代碼。這些錯誤顯示取得正確工具數值不代表LLM能正確套用數值政策。
改進方向是加入依實際證據計算的結案驗證器：回傳具體矛盾讓Agent修正或轉介，並以全新未見案例重新比較；本輪不回改已提交的Agent答案。