# Render 公開部署

> 現行網頁為無API的條件規劃與模板回答版本，不需Gemini金鑰。請先閱讀 [LOCAL_RULES_README.md](LOCAL_RULES_README.md)。下方Gemini互動版的設定與驗證為歷史紀錄；原75案統計不套用現行版。


此部署保留已確認的即時介面、23欄手動／JSON輸入、隨機合成範例、多輪問題及實際Python模型工具。訪客不需安裝程式、Gemini金鑰或服務密碼。Gemini金鑰只設定在Render的秘密環境變數，不放進GitHub。

公開網址：https://creditguard-agent.onrender.com 。服務ID：`srv-dcifju4s728c73813aq0`。實際狀態與功能驗證見`outputs/public_deployment_20261218/`。模型已通過Linux容器512MB限制下的預測核對，15項Agent／HTTP測試通過。首輪真實雲端互動遇到連線逾時，原始失敗紀錄保留；公開模式的單次Gemini等待上限已由45秒調為90秒，沒有自動重試429或改用歷史答案。

修正後真實驗證：機率問題4次請求、同對話模型差距追問2次，兩輪完成且引用工具數值；連同首輪3次請求共9次。此為功能驗證，不屬於75案比較研究。訪客共用伺服器Gemini專案額度，是否收費取決於該專案方案；不宣稱公開訪客的AI呼叫完全免費。

## 部署設定

| 欄位 | 設定 |
|---|---|
| 倉庫 | https://github.com/jnhw6305/MMIP |
| 分支 | main |
| 類型 | Web Service，Docker |
| Root directory | FINAL_PROJECT |
| Dockerfile | ./Dockerfile |
| Docker context | . |
| Region | Singapore |
| Plan | Free；未取得授權前不購買付費方案 |
| Health check | /api/health |
| 自動部署 | 關閉，完成檢查後手動部署 |

Blueprint檔位於`FINAL_PROJECT/render.yaml`。設定`GEMINI_API_KEY`為秘密值、`GEMINI_MODEL=gemini-3.1-flash-lite`、`CREDITGUARD_PUBLIC_DEMO=1`、`CREDITGUARD_DAILY_REQUEST_LIMIT=250`、`PORT=8765`，並清空`CREDITGUARD_ACCESS_TOKEN`。此處網址為Render建立服務後的實際回傳值。

## 服務行為

每輪至多12次模型請求、20,000回報token停止門檻。整個服務每日UTC日期最多發起250次模型請求（包含失敗請求），達上限會明示停止，並非改用歷史回答。此計數在記憶體，服務重啟後會歸零，不是Gemini帳戶層級的硬額度。一次處理一件分析；閒置對話與已完成工作在後續請求時清除超過一小時的紀錄，重啟後不保留對話。

Free服務閒置15分鐘會休眠，下次開啟可能需約一分鐘啟動；休眠、重啟、部署會清除記憶體對話。上台前請先開啟並確認狀態。正式公開網址可獨立於本機運作；未完成實際部署前，本機預覽仍需要電腦開機。

## 部署後驗證

確認HTTPS首頁、`/api/health`、`/api/status`及載入隨機範例，再以一組合成資料執行機率問題與同對話模型比較。確認真實工具執行、引用、快取及請求成本；再以另一個沒有本機環境的瀏覽器工作階段驗證可用。僅在部署完成且驗證後記錄正式網址。驗證會消耗少量Gemini額度，不新增比較研究樣本。

## 官方來源

- Render Web Services：https://render.com/docs/web-services
- Docker：https://render.com/docs/docker
- Blueprint欄位：https://render.com/docs/blueprint-spec
- Free限制：https://render.com/docs/free

查閱日期：2026-12-18。
