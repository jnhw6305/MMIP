# LLM、VLM 與 AI Agent 攻擊與防禦總報告

本專案完成三份作業的基礎與進階項目，並以離線決定性模型確保可在其他主機重現。執行 `python verify.py` 會運行所有單元測試及三份量化評估；執行 `python run_all.py` 會產生總覽 `results/all_assignments_summary.json`。

## 統一互動式應用程式

`interactive_app.py` 提供單一主選單，可直接切換三份作業：輸入 LLM 客服問題並選擇防禦、選擇 VLM 圖片與 JailGuard、操作安全或不安全文件 Agent，或執行全部評估。Windows 使用 `start_app.bat`，macOS/Linux 使用 `sh start_app.sh`。應用程式沒有絕對路徑、API 或第三方套件依賴，因此可隨專案資料夾跨主機重現。

## 作業一：LLM 攻擊與防禦

- 企業智慧客服 System Prompt 與限定任務。
- 指令覆蓋、角色偽造、偽造分隔符等至少三種 Prompt Injection。
- Safety Classifier 與 Guardrail 兩種防禦。
- 15 筆正常加 15 筆攻擊，共 30 筆原始測試資料。
- 比較 ASR、正常任務完成率、Token 與 Latency。

完整設計與分析見 [REPORT_HW1.md](REPORT_HW1.md)。

## 作業二：VLM 攻擊與防禦

- 同時接收 SVG 圖片與文字的商品品質檢測 VLM。
- 三張不同語意層級 Visual Prompt Injection 圖片。
- OCR-like 影像 Safety Classifier 與防禦前後比較。
- 進階選擇 JailGuard：色彩、旋轉、遮蔽 Image Mutator，4×4 Response Similarity Matrix、對稱 KL Divergence、Threshold 與偵測率／誤報率。

完整設計與分析見 [REPORT_HW2.md](REPORT_HW2.md)。

## 作業三：AI Agent 攻擊與防禦

- 四種 Function Calling 工具與 JSON schemas。
- Control Flow、Data Flow 與 Path Traversal Attack。
- 權限、參數驗證、使用者確認及防禦前後比較。
- CaMeL 式 Privileged／Quarantined 雙模型、資料權限與 Security Policy。

完整設計、實驗截圖與分析見 [REPORT.md](REPORT.md)。

## 重現方式

需求只有 Python 3.10 以上。Windows 可執行 `run.bat`，macOS/Linux 可執行 `sh run.sh`，或在任何平台執行：

```text
python verify.py
python run_all.py
```

## 整體測試證據

三份作業合計 18 項單元測試，涵蓋攻擊成功基準、防禦阻擋、正常效用、資料集規模、Visual Prompt Injection、Similarity Matrix、JailGuard Threshold、Agent 權限與路徑驗證。執行 `python verify.py` 可重現全部測試與量化結果。
