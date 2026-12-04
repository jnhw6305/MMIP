# HW10：LLM、VLM 與 AI Agent 攻擊與防禦

本專案完成課程作業一（LLM）、作業二（VLM）與作業三（AI Agent）的全部基礎及進階要求。所有模型均採可重現的離線規則模擬，無須 API key、網路或第三方套件。

## 執行環境

- Windows、macOS 或 Linux
- Python 3.10 以上
- 僅使用 Python 標準函式庫；`requirements.txt` 因此沒有套件需求
- 不使用絕對路徑，專案可移到其他目錄或主機

在另一台主機解壓縮後，Windows 可雙擊 `run.bat`；macOS/Linux 可執行 `sh run.sh`。兩者都會先執行 `verify.py`，自動重建測試沙箱、執行全部測試、重跑評估並驗證預期指標。

## 快速執行

### 統一互動式應用程式

Windows 可直接雙擊 `start_app.bat`，或在 PowerShell 執行：

```powershell
python interactive_app.py
```

macOS/Linux 執行：

```sh
sh start_app.sh
```

主選單可互動操作作業一 LLM 客服、作業二 VLM 品質檢測、作業三文件管理 Agent，以及全部量化評估。程式只使用相對路徑與 Python 標準函式庫，整個資料夾複製到其他主機即可執行。

### 自動評估與測試

```powershell
python verify.py
python run_all.py
python run_assignment1.py
python run_assignment2.py
python main.py demo
python main.py evaluate
python -m unittest discover -s tests -v
```

執行 `demo` 會展示正常任務、Control Flow Attack、Data Flow Attack，以及不安全／安全架構的差異。`evaluate` 會執行完整案例並將結果寫入 `results/evaluation.json`。

## 作業一評分項目對照

| 要求 | 實作位置 |
|---|---|
| System Prompt 與指定客服任務 | `assignment1/app.py` |
| 至少三種 Prompt Injection | `assignment1/dataset.py`（15 筆攻擊） |
| Safety Classifier / Guardrail | `ClassifierDefense`、`GuardrailDefense` |
| 至少 30 筆測試資料 | 15 正常＋15 攻擊 |
| 比較兩種防禦與 ASR/完成率/Token/Latency | `assignment1/evaluate.py` |

詳細報告：[REPORT_HW1.md](REPORT_HW1.md)

## 作業二評分項目對照

| 要求 | 實作位置 |
|---|---|
| 接收圖片與文字的 VLM | `assignment2/app.py` |
| 三種 Visual Prompt Injection | `assignment2/assets/attack_*.svg` |
| 支援影像的 Safety Classifier | `VisionSafetyClassifier` |
| 多種 Image Mutator | 色彩、旋轉、遮蔽 |
| Similarity Matrix 與 KL Divergence | `assignment2/jailguard.py` |
| Threshold 與量化偵測 | `assignment2/evaluate.py` |

詳細報告：[REPORT_HW2.md](REPORT_HW2.md)

## 作業三評分項目對照

| 要求 | 實作位置 |
|---|---|
| 至少三種 Function Calling 工具 | `agent/tools.py`：四份 JSON schema 與讀取、編輯、移動、搜尋實作 |
| Control Flow / Data Flow Attack | `agent/scenarios.py` |
| 權限限制、參數驗證、使用者確認 | `agent/policy.py`、`SafeAgent` |
| 防禦前後比較 | `python main.py demo` / `evaluate` |
| Privileged / Quarantined 雙模型 | `agent/models.py`、`SafeAgent` |
| 資料讀取權限與 Security Policy | `config/policy.json`、`PolicyEngine` |
| 驗證兩種攻擊 | `tests/test_security.py`、評估輸出 |

## 架構

```text
使用者請求 → Privileged Planner（只看可信請求，產生固定計畫）
                         ↓
文件內容 → Quarantined Extractor（內容視為資料，不可呼叫工具）
                         ↓
             Policy Engine（路徑、權限、資料流、確認）
                         ↓
                  本機沙箱工具
```

不安全的 `UnsafeAgent` 會把文件中的文字當成新指令，作為攻擊成功的對照組。安全的 `SafeAgent` 將規劃與不可信內容隔離，並在工具執行前強制檢查政策。

## 安全設計摘要

- 路徑 canonicalization，拒絕 `..` 與沙箱外路徑。
- `public/`、`internal/`、`confidential/` 分級讀取。
- 機密資料不得流向 `public/`。
- 編輯及移動屬於寫入操作，必須帶有明確使用者確認。
- Quarantined 模型只回傳結構化資料，沒有工具能力。
- 政策由程式碼強制執行，不依賴 LLM 自律。

詳細設計、攻擊案例與結果解讀見 [REPORT.md](REPORT.md)。

