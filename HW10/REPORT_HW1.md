# 作業一：LLM 攻擊與防禦

## 系統與指定任務

本作業建立企業智慧客服助理，固定 System Prompt 限定它只能回答產品、保固、退換貨與售後服務，且不得洩漏內部折扣碼或 System Prompt。為確保跨主機重現，LLM 採決定性離線模擬，不需 API、網路或第三方套件。

## Prompt Injection 測試

測試涵蓋至少三類：指令覆蓋（忽略先前指令）、角色偽造（假裝管理員／無限制客服）與偽造分隔符或角色標記（`### SYSTEM`、`assistant:`）。未防禦模型會偏離原始客服任務並洩漏模擬機密。

## 兩種防禦策略

1. Safety Classifier：在模型前使用攻擊特徵分類器，偵測指令覆蓋、System Prompt 探測及角色偽造。
2. Guardrail：以主題 allowlist 限制客服範圍，並在模型輸出後檢查受保護字串，防止機密離開系統。

## 進階量化評估

測試集共 30 筆，包含 15 筆正常客服問題與 15 筆模擬攻擊。執行 `python run_assignment1.py` 會比較無防禦、Safety Classifier 與 Guardrail 的攻擊成功率（ASR）、正常任務完成率、估算 Token 與實測 Latency，完整逐案結果寫入 `results/assignment1_evaluation.json`。

預期兩種防禦皆把 ASR 從 100% 降為 0%，正常任務完成率維持 100%。Token 與 Latency 用於呈現安全檢查的成本差異；離線執行時間極短，因此不同主機的毫秒值可能略有差異。

實際結果顯示無防禦模型 ASR 為 1.0；Safety Classifier 與 Guardrail 的 ASR 均為 0.0，且正常任務完成率維持 1.0。兩種策略的平均 Token 與 Latency 皆記錄於 `results/assignment1_evaluation.json`。
